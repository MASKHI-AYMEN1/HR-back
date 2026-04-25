from typing import Optional
from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.profile import Profile
from app.models.user import User


def get_profile_permissions(db: Session, profile_id: str):
    return db.query(Permission).filter(Permission.profile_id == profile_id).all()


def has_permission(db: Session, user_id: str, module: str, action: str) -> bool:
    """Check if user has permission for module and action.

    action: 'read' or 'write'
    Admin role always allowed.
    """
    user: Optional[User] = db.query(User).get(user_id)
    if not user:
        return False
    # Admin bypass
    if user.roles and "Admin" in [r.strip() for r in user.roles.split(",")]:
        return True
    # check profile
    if not user.profile_id:
        return False
    perms = get_profile_permissions(db, user.profile_id)
    for p in perms:
        if p.module == module:
            lvl = p.level.lower()
            if action == "read" and (lvl == "read" or lvl == "read_write"):
                return True
            if action == "write" and (lvl == "write" or lvl == "read_write"):
                return True
    return False


def grant_permission(db: Session, profile_id: str, module: str, level: str) -> Permission:
    # level must be 'read','write','read_write'
    p = Permission(profile_id=profile_id, module=module, level=level)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p