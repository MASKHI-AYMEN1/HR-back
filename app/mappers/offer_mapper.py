from app.dto.offer_dto import OfferDTO
from app.models.offer import Offer, TypeContratEnum
from typing import Optional
from datetime import datetime
import json


def _deserialize_type_contrat(raw_value):
    if raw_value is None:
        return []

    def extract_enum_value(value):
        """Extract the enum value from various formats."""
        if not value:
            return None
        if isinstance(value, TypeContratEnum) or hasattr(value, 'value'):
            return value.value
        
        # Handle string representations like 'TypeContrat.CDI'
        value_str = str(value)
        if '.' in value_str:
            # Extract the part after the last dot (e.g., 'CDI' from 'TypeContrat.CDI')
            enum_value = value_str.split('.')[-1]
            # Validate it's a valid enum value
            if enum_value in ['CDI', 'CDD', 'CIVP']:
                return enum_value
        
        return value_str

    if isinstance(raw_value, list):
        result = []
        for value in raw_value:
            extracted = extract_enum_value(value)
            if extracted:
                result.append(extracted)
        return result

    if isinstance(raw_value, TypeContratEnum):
        return [raw_value.value]

    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not stripped:
            return []
        if stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    result = []
                    for value in parsed:
                        extracted = extract_enum_value(value)
                        if extracted:
                            result.append(extracted)
                    return result
            except Exception:
                pass
        extracted = extract_enum_value(stripped)
        return [extracted] if extracted else []

    return [str(raw_value)]


def _serialize_type_contrat(values):
    if not values:
        return None

    def extract_enum_value(value):
        """Extract clean enum value from various formats."""
        if not value:
            return None
        if isinstance(value, TypeContratEnum):
            return value.value
        if hasattr(value, 'value'):
            return value.value
        
        # Handle string representations like 'TypeContrat.CDI' or 'typeContrat.CDI'
        value_str = str(value)
        if '.' in value_str:
            # Extract the part after the last dot (e.g., 'CDI' from 'TypeContrat.CDI')
            enum_value = value_str.split('.')[-1]
            # Validate it's a valid enum value
            if enum_value in ['CDI', 'CDD', 'CIVP']:
                return enum_value
        
        return value_str

    normalized = []
    for value in values:
        extracted = extract_enum_value(value)
        if extracted:
            normalized.append(extracted)

    if not normalized:
        return None

    return json.dumps(normalized)


def to_dto(offer: Offer) -> OfferDTO:
    return OfferDTO(
        id=offer.id,
        title=offer.title,
        date_creation=offer.date_creation,
        date_deadline=offer.date_deadline,
        description=offer.description,
        salary=offer.salary,
        niveau=offer.niveau,
        experience_domain=offer.experience_domain,
        type_contrat=_deserialize_type_contrat(offer.type_contrat),
        image=offer.image,
        status=offer.status,
        is_closed=offer.is_closed,
        is_deleted=offer.is_deleted,
        date_deleted=offer.date_deleted,
        deleted_by=offer.deleted_by,
    )


def from_create(
    title: str,
    date_creation: Optional[datetime],
    date_deadline: Optional[datetime],
    description: Optional[str],
    salary: Optional[float],
    niveau: Optional[str],
    experience_domain: Optional[str],
    type_contrat,
    image: Optional[str] = None,
) -> Offer:
    return Offer(
        title=title,
        date_creation=date_creation or datetime.utcnow(),
        date_deadline=date_deadline,
        description=description,
        salary=salary,
        niveau=niveau,
        experience_domain=experience_domain,
        type_contrat=_serialize_type_contrat(type_contrat),
        image=image,
    )
