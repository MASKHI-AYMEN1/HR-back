from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.profile import Profile
from app.models.permission import Permission
from app.dto.profile_dto import ProfileCreate, ProfileUpdate


class ProfileService:
    def __init__(self, db: Session):
        self.db = db

    def create_profile(self, profile_data: ProfileCreate) -> Profile:
        """Create a new profile with permissions"""
        profile = Profile(
            name=profile_data.name,
            description=profile_data.description
        )
        self.db.add(profile)
        self.db.flush()

        # Add permissions
        for perm_data in profile_data.permissions:
            permission = Permission(
                profile_id=profile.id,
                module=perm_data.module,
                level=perm_data.level
            )
            self.db.add(permission)

        self.db.commit()
        self.db.refresh(profile)
        return profile

    def get_profile(self, profile_id: str) -> Optional[Profile]:
        """Get profile by ID"""
        return self.db.query(Profile).filter(Profile.id == profile_id).first()

    def get_profile_by_name(self, name: str) -> Optional[Profile]:
        """Get profile by name"""
        return self.db.query(Profile).filter(Profile.name == name).first()

    def list_profiles(self, skip: int = 0, limit: int = 100) -> List[Profile]:
        """List all profiles"""
        return self.db.query(Profile).offset(skip).limit(limit).all()

    def count_profiles(self) -> int:
        """Count total profiles"""
        return self.db.query(Profile).count()

    def update_profile(self, profile_id: str, profile_data: ProfileUpdate) -> Optional[Profile]:
        """Update profile and its permissions"""
        profile = self.get_profile(profile_id)
        if not profile:
            return None

        # Update basic fields
        if profile_data.name is not None:
            profile.name = profile_data.name
        if profile_data.description is not None:
            profile.description = profile_data.description

        # Update permissions if provided
        if profile_data.permissions is not None:
            # Delete existing permissions
            self.db.query(Permission).filter(Permission.profile_id == profile_id).delete()
            
            # Add new permissions
            for perm_data in profile_data.permissions:
                permission = Permission(
                    profile_id=profile.id,
                    module=perm_data.module,
                    level=perm_data.level
                )
                self.db.add(permission)

        self.db.commit()
        self.db.refresh(profile)
        return profile

    def delete_profile(self, profile_id: str) -> bool:
        """Delete profile"""
        profile = self.get_profile(profile_id)
        if not profile:
            return False

        self.db.delete(profile)
        self.db.commit()
        return True

    def get_user_permissions(self, user_profile_id: str) -> dict:
        """Get all permissions for a user's profile organized by module"""
        if not user_profile_id:
            return {}

        permissions = self.db.query(Permission).filter(
            Permission.profile_id == user_profile_id
        ).all()

        # Organize permissions by module
        permissions_dict = {}
        for perm in permissions:
            permissions_dict[perm.module] = perm.level

        return permissions_dict
