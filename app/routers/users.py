from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import schemas, models
from ..database import get_db
from app.services import auth_service, user_service

router = APIRouter(
    prefix="/api/v1/users",
    tags=["users"],
    dependencies=[Depends(auth_service.get_current_user)],
)


@router.get("/me", response_model=schemas.UserResponse)
def get_user_details(current_user: models.user.User = Depends(auth_service.get_current_user), db: Session = Depends(get_db)):
    """Get current user details."""
    return schemas.UserResponse(data=user_service.get_user(db, current_user.id))


@router.put("/me", response_model=schemas.UserResponse)
def update_me(user: schemas.UserUpdate, current_user: models.user.User = Depends(auth_service.get_current_user), db: Session = Depends(get_db)):
    """Update current user profile."""
    return schemas.UserResponse(data=user_service.update_me(db, current_user, user))


@router.post("/", response_model=schemas.UserResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new user."""
    return schemas.UserResponse(data=user_service.create_user(db, user))


@router.get("/{user_id}", response_model=schemas.UserResponse)
def read_user(user_id: str, db: Session = Depends(get_db)):
    """Get a user by ID."""
    return schemas.UserResponse(data=user_service.get_user(db, user_id))


@router.put("/{user_id}", response_model=schemas.UserResponse)
def update_user(user_id: str, user: schemas.UserUpdate, db: Session = Depends(get_db)):
    """Update a user."""
    return schemas.UserResponse(data=user_service.update_user(db, user_id, user))


@router.delete("/{user_id}", response_model=schemas.UserResponse)
def delete_user(user_id: str, current_user: models.user.User = Depends(auth_service.get_current_user), db: Session = Depends(get_db)):
    """Soft delete a user."""
    return schemas.UserResponse(data=user_service.delete_user(db, user_id, current_user.id))


@router.get("/", response_model=schemas.UsersListResponse)
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all users."""
    return schemas.UsersListResponse(data=user_service.list_users(db, skip, limit))

