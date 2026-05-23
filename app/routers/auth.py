from fastapi import APIRouter, Depends, HTTPException, Response, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from typing import Any
from datetime import datetime, timedelta
import httpx
import urllib.parse
import secrets

from ..database import get_db
from .. import schemas
from app.config import settings
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    verify_token,
    authenticate_user,
    hash_password,
    get_current_user,
)
from app.services.profile_service import ProfileService
from app.mappers.user_mapper import to_dto, from_create
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, response: Response, db: Session = Depends(get_db)):
    # uniqueness checks
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.login == user.login).first():
        raise HTTPException(status_code=400, detail="Login already registered")

    hashed = hash_password(user.password)
    new_user = from_create(
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        login=user.login,
        hashed_password=hashed,
        roles=user.roles,
        photo=user.photo,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access = create_access_token(new_user.id)
    refresh = create_refresh_token(new_user.id)
    
    # save refresh token and expiry to database
    new_user.refresh_token = refresh
    new_user.refresh_token_expires = datetime.utcnow() + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    db.commit()
    
    # set httpOnly cookies
    response.set_cookie("access_token", access, httponly=True, samesite="lax", max_age=60 * 60 * 24)
    response.set_cookie("refresh_token", refresh, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)
    return {"data": to_dto(new_user), "access_token": access}


@router.post("/login")
def login(request: Request, payload: schemas.LoginRequest, response: Response, db: Session = Depends(get_db)):
    if not payload.email and not payload.login:
        raise HTTPException(status_code=400, detail="Either email or login is required")

    # Always clear any stale cookies the browser may have sent, regardless of
    # whether they are valid.  This guarantees a clean session on every login.
    response.delete_cookie("access_token",  httponly=True, samesite="lax")
    response.delete_cookie("refresh_token", httponly=True, samesite="lax")

    # If a (possibly stale) refresh token arrived, invalidate it in the DB so
    # the old session can never be reused after a fresh login.
    old_refresh = request.cookies.get("refresh_token")
    if old_refresh:
        try:
            old_payload = verify_token(old_refresh)
            old_user_id = old_payload.get("sub")
            if old_user_id:
                old_user = db.query(User).filter(User.id == old_user_id).first()
                if old_user and old_user.refresh_token == old_refresh:
                    old_user.refresh_token = None
                    old_user.refresh_token_expires = None
                    db.commit()
        except Exception:
            pass  # expired / invalid token – nothing to invalidate

    user = authenticate_user(
        db, 
        email=payload.email, 
        login=payload.login, 
        password=payload.password
    )
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    
    # save refresh token and expiry to database
    user.refresh_token = refresh
    user.refresh_token_expires = datetime.utcnow() + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    db.commit()
    
    # Fetch user permissions
    profile_service = ProfileService(db)
    permissions = profile_service.get_user_permissions(user.profile_id) if user.profile_id else {}
    
    # Build user DTO with permissions
    user_dto = to_dto(user)
    user_dto.permissions = permissions
    
    response.set_cookie("access_token", access, httponly=True, samesite="lax", max_age=60 * 60 * 24)
    response.set_cookie("refresh_token", refresh, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)
    return {
        "access_token": access, 
        "token_type": "bearer",
        "user": user_dto
    }


@router.post("/refresh")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Missing refresh token")
    
    # verify token signature
    try:
        payload = verify_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    
    # fetch user from db and verify token matches AND hasn't expired
    user = db.query(User).get(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    if not user.refresh_token or user.refresh_token != token:
        raise HTTPException(status_code=401, detail="Refresh token mismatch")
    
    if user.refresh_token_expires and datetime.utcnow() > user.refresh_token_expires:
        raise HTTPException(status_code=401, detail="Refresh token expired")
    
    # generate new tokens
    access = create_access_token(user_id)
    new_refresh = create_refresh_token(user_id)
    
    # update refresh token in database
    user.refresh_token = new_refresh
    user.refresh_token_expires = datetime.utcnow() + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    db.commit()
    
    response.set_cookie("access_token", access, httponly=True, samesite="lax", max_age=60 * 60 * 24)
    response.set_cookie("refresh_token", new_refresh, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)
    return {"access_token": access, "token_type": "bearer"}


@router.post("/check")
def check_tokens(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    refresh_token = request.cookies.get("refresh_token")

    access_token_state = False
    refresh_token_state = False

    if access_token:
        try:
            verify_token(access_token)
            access_token_state = True
        except Exception:
            access_token_state = False

    if refresh_token:
        try:
            payload = verify_token(refresh_token)
            user_id = payload.get("sub")
            if user_id:
                user = db.query(User).get(user_id)
                if (
                    user
                    and user.refresh_token
                    and user.refresh_token == refresh_token
                    and (
                        not user.refresh_token_expires
                        or datetime.utcnow() <= user.refresh_token_expires
                    )
                ):
                    refresh_token_state = True
        except Exception:
            refresh_token_state = False

    return {
        "accessToken": access_token if access_token_state else None,
        "accessTokenState": access_token_state,
        "refreshTokenState": refresh_token_state,
    }


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    # optionally clear the refresh token from database
    token = request.cookies.get("refresh_token")
    if token:
        try:
            payload = verify_token(token)
            user_id = payload.get("sub")
            if user_id:
                user = db.query(User).get(user_id)
                if user:
                    user.refresh_token = None
                    user.refresh_token_expires = None
                    db.commit()
        except Exception:
            pass  # token may be invalid; just proceed with logout
    
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"message": "Logged out"}


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user info with permissions"""
    profile_service = ProfileService(db)
    permissions = profile_service.get_user_permissions(user.profile_id) if user.profile_id else {}
    
    user_dto = to_dto(user)
    user_dto.permissions = permissions
    
    return {"user": user_dto}


# ─────────────────────────────────────────────────────────────
# Google OAuth 2.0
# ─────────────────────────────────────────────────────────────

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"
GOOGLE_SCOPES = "openid email profile"


@router.get("/google")
def google_login():
    """Redirect the browser to Google's OAuth consent screen."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=501, detail="Google OAuth not configured")

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": GOOGLE_SCOPES,
        "access_type": "offline",
        "prompt": "select_account",
    }
    url = GOOGLE_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return RedirectResponse(url)


@router.get("/google/callback")
async def google_callback(
    code: str = None,
    error: str = None,
    response: Response = None,
    db: Session = Depends(get_db),
):
    """Handle Google OAuth callback: exchange code, upsert user, set cookies."""
    frontend_url = settings.FRONTEND_URL.rstrip("/")

    if error or not code:
        return RedirectResponse(f"{frontend_url}/auth/google/callback?error=access_denied")

    # 1. Exchange authorization code for tokens
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )

    if token_response.status_code != 200:
        return RedirectResponse(f"{frontend_url}/auth/google/callback?error=token_exchange_failed")

    token_data = token_response.json()
    google_access_token = token_data.get("access_token")

    # 2. Fetch user info from Google
    async with httpx.AsyncClient() as client:
        userinfo_response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {google_access_token}"},
        )

    if userinfo_response.status_code != 200:
        return RedirectResponse(f"{frontend_url}/auth/google/callback?error=userinfo_failed")

    google_user = userinfo_response.json()
    email: str = google_user.get("email", "").lower()
    first_name: str = google_user.get("given_name", "")
    last_name: str = google_user.get("family_name", "")
    photo: str = google_user.get("picture", "")

    if not email:
        return RedirectResponse(f"{frontend_url}/auth/google/callback?error=no_email")

    # 3. Upsert user in database
    db_user = db.query(User).filter(User.email == email, User.is_deleted == False).first()

    if db_user is None:
        # Auto-register: generate random login and hashed password (user won't use password login)
        login_base = email.split("@")[0]
        login = login_base
        suffix = 0
        while db.query(User).filter(User.login == login).first():
            suffix += 1
            login = f"{login_base}{suffix}"

        db_user = from_create(
            first_name=first_name,
            last_name=last_name,
            email=email,
            login=login,
            hashed_password=hash_password(secrets.token_urlsafe(32)),
            roles=["User"],
            photo=photo,
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
    else:
        # Update photo if changed
        if photo and db_user.photo != photo:
            db_user.photo = photo
            db.commit()

    # 4. Issue app tokens
    access = create_access_token(db_user.id)
    refresh = create_refresh_token(db_user.id)

    db_user.refresh_token = refresh
    db_user.refresh_token_expires = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    db.commit()

    # 5. Set httpOnly cookies and redirect to frontend callback page
    redirect = RedirectResponse(f"{frontend_url}/auth/google/callback?success=true")
    redirect.set_cookie("access_token", access, httponly=True, samesite="lax", max_age=60 * 60 * 24)
    redirect.set_cookie("refresh_token", refresh, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 7)
    return redirect
