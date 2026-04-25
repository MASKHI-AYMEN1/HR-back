from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict
from app.database import get_db
from app.services.profile_service import ProfileService
from app.dto.profile_dto import (
    ProfileCreate, 
    ProfileUpdate, 
    ProfileResponse, 
    ProfileListResponse
)

router = APIRouter(prefix="/api/v1/profiles", tags=["profiles"])

# Available modules in the application
AVAILABLE_MODULES = [
    {"key": "dashboard", "label": "Dashboard"},
    {"key": "offers", "label": "Offres"},
    {"key": "candidatures", "label": "Candidatures"},
    {"key": "evaluations", "label": "Évaluations"},
    {"key": "interviews", "label": "Entretiens"},
    {"key": "users", "label": "Utilisateurs"},
    {"key": "profiles", "label": "Profils"},
    {"key": "calendar", "label": "Calendrier"},
]

# Available permission levels
PERMISSION_LEVELS = [
    {"key": "", "label": "Aucun accès"},
    {"key": "read", "label": "Lecture"},
    {"key": "write", "label": "Écriture"},
    {"key": "admin", "label": "Administrateur"},
]


def get_profile_service(db: Session = Depends(get_db)) -> ProfileService:
    return ProfileService(db)


@router.get("/modules")
def get_available_modules():
    """Get list of available modules in the application"""
    return {"modules": AVAILABLE_MODULES}


@router.get("/permission-levels")
def get_permission_levels():
    """Get list of available permission levels"""
    return {"levels": PERMISSION_LEVELS}


@router.post("/", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
def create_profile(
    profile_data: ProfileCreate,
    service: ProfileService = Depends(get_profile_service)
):
    """Create a new profile with permissions"""
    # Check if profile name already exists
    existing = service.get_profile_by_name(profile_data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile name already exists"
        )
    
    return service.create_profile(profile_data)


@router.get("/", response_model=ProfileListResponse)
def list_profiles(
    skip: int = 0,
    limit: int = 100,
    service: ProfileService = Depends(get_profile_service)
):
    """List all profiles"""
    profiles = service.list_profiles(skip, limit)
    total = service.count_profiles()
    return ProfileListResponse(profiles=profiles, total=total)


@router.get("/{profile_id}", response_model=ProfileResponse)
def get_profile(
    profile_id: str,
    service: ProfileService = Depends(get_profile_service)
):
    """Get profile by ID"""
    profile = service.get_profile(profile_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    return profile


@router.put("/{profile_id}", response_model=ProfileResponse)
def update_profile(
    profile_id: str,
    profile_data: ProfileUpdate,
    service: ProfileService = Depends(get_profile_service)
):
    """Update profile"""
    profile = service.update_profile(profile_id, profile_data)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    return profile


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile(
    profile_id: str,
    service: ProfileService = Depends(get_profile_service)
):
    """Delete profile"""
    success = service.delete_profile(profile_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
