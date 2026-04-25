from app.dto.user_dto import UserDTO
from app.models.user import User
from typing import Optional, List


def to_dto(user: User) -> UserDTO:
    roles_list: List[str] = []
    if user.roles:
        roles_list = [r for r in user.roles.split(",") if r]
    profile_name = None
    if hasattr(user, 'profile') and user.profile:
        profile_name = user.profile.name
    return UserDTO(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        login=user.login,
        roles=roles_list,
        photo=user.photo,
        profile_id=getattr(user, 'profile_id', None),
        profile_name=profile_name,
        is_deleted=user.is_deleted,
        date_deleted=user.date_deleted,
        deleted_by=user.deleted_by,
    )


def from_create(first_name: Optional[str], last_name: Optional[str], email: str, login: str, hashed_password: str, roles: Optional[List[str]], photo: Optional[str], profile_id: Optional[str] = None) -> User:
    roles_str = ",".join(roles) if roles else "User"
    return User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        login=login,
        hashed_password=hashed_password,
        roles=roles_str,
        photo=photo,
        profile_id=profile_id,
    )
