"""Service layer for user-related business logic."""

from typing import Optional, List
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.user import User
from app.mappers.user_mapper import to_dto, from_create
from app.dto.user_dto import UserDTO
from app import schemas
from app.services import auth_service


def get_user(db: Session, user_id: str) -> UserDTO:
    """Get a user by ID."""
    db_user = db.query(User).filter(
        User.id == user_id,
        User.is_deleted == False
    ).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    return to_dto(db_user)


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get a user by email."""
    return db.query(User).filter(User.email == email).first()


def get_user_by_login(db: Session, login: str) -> Optional[User]:
    """Get a user by login."""
    return db.query(User).filter(User.login == login).first()


def create_user(db: Session, data: schemas.UserCreate) -> UserDTO:
    """Create a new user."""
    # Check email and login uniqueness
    if get_user_by_email(db, data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if get_user_by_login(db, data.login):
        raise HTTPException(status_code=400, detail="Login already registered")

    hashed = auth_service.hash_password(data.password)
    new_user = from_create(
        first_name=data.first_name,
        last_name=data.last_name,
        email=data.email,
        login=data.login,
        hashed_password=hashed,
        roles=data.roles,
        photo=data.photo,
        profile_id=data.profile_id,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return to_dto(new_user)


def update_user(
    db: Session,
    user_id: str,
    data: schemas.UserUpdate
) -> UserDTO:
    """Update a user."""
    db_user = db.query(User).filter(
        User.id == user_id,
        User.is_deleted == False
    ).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    # Ensure email/login unique if changed
    if data.email and data.email != db_user.email:
        if get_user_by_email(db, data.email):
            raise HTTPException(status_code=400, detail="Email already registered")
    if data.login and data.login != db_user.login:
        if get_user_by_login(db, data.login):
            raise HTTPException(status_code=400, detail="Login already registered")

    if data.first_name is not None:
        db_user.first_name = data.first_name
    if data.last_name is not None:
        db_user.last_name = data.last_name
    if data.email is not None:
        db_user.email = data.email
    if data.login is not None:
        db_user.login = data.login
    if data.photo is not None:
        db_user.photo = data.photo
    if data.roles is not None:
        db_user.roles = ",".join(data.roles)
    if data.password:
        db_user.hashed_password = auth_service.hash_password(data.password)
    if data.profile_id is not None:
        db_user.profile_id = data.profile_id or None

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return to_dto(db_user)


def update_me(
    db: Session,
    current_user: User,
    data: schemas.UserUpdate
) -> UserDTO:
    """Update current user's profile."""
    db_user = db.query(User).filter(
        User.id == current_user.id,
        User.is_deleted == False
    ).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if data.email and data.email != db_user.email:
        if get_user_by_email(db, data.email):
            raise HTTPException(status_code=400, detail="Email already registered")
    if data.login and data.login != db_user.login:
        if get_user_by_login(db, data.login):
            raise HTTPException(status_code=400, detail="Login already registered")

    if data.first_name is not None:
        db_user.first_name = data.first_name
    if data.last_name is not None:
        db_user.last_name = data.last_name
    if data.email is not None:
        db_user.email = data.email
    if data.login is not None:
        db_user.login = data.login
    if data.photo is not None:
        db_user.photo = data.photo
    if data.password:
        db_user.hashed_password = auth_service.hash_password(data.password)

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return to_dto(db_user)


def delete_user(
    db: Session,
    user_id: str,
    deleted_by: Optional[str] = None
) -> UserDTO:
    """Soft delete a user."""
    db_user = db.query(User).filter(
        User.id == user_id,
        User.is_deleted == False
    ).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    db_user.is_deleted = True
    db_user.date_deleted = datetime.utcnow()
    if deleted_by:
        db_user.deleted_by = deleted_by

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return to_dto(db_user)


def list_users(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> List[UserDTO]:
    """List all non-deleted users."""
    users = (
        db.query(User)
        .filter(User.is_deleted == False)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [to_dto(u) for u in users]
