import uuid
import sqlalchemy as sa
from enum import Enum
from sqlalchemy import Column, String, DateTime, Float, Enum as SAEnum, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base


class TypeContratEnum(str, Enum):
    CDI = "CDI"
    CDD = "CDD"
    CIVP = "CIVP"


class OfferStatusEnum(str, Enum):
    ouverte = "ouverte"
    en_evaluation = "en_evaluation"
    cloturee = "cloturee"


class CandidatureStatusEnum(str, Enum):
    # État initial
    en_attente = "en_attente"
    
    # États d'évaluation
    evaluation_rh = "evaluation_rh"
    evaluation_technique = "evaluation_technique"
    evaluation_manager = "evaluation_manager"
    
    # États de refus
    refuse = "refuse"
    refuse_evaluation_rh = "refuse_evaluation_rh"
    refuse_evaluation_technique = "refuse_evaluation_technique"
    refuse_evaluation_manager = "refuse_evaluation_manager"
    
    # État final d'acceptation
    accepte = "accepte"
    


class Offer(Base):
    __tablename__ = "offers"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    date_creation = Column(DateTime, nullable=False, default=datetime.utcnow)
    date_deadline = Column(DateTime, nullable=True)
    description = Column(String(10000), nullable=True)
    salary = Column(Float, nullable=True)
    niveau = Column(String, nullable=True)
    experience_domain = Column(String, nullable=True)
    type_contrat = Column(Text, nullable=True)
    image = Column(Text, nullable=True)  # Store base64 encoded image

    status = Column(SAEnum(OfferStatusEnum), nullable=False, default=OfferStatusEnum.ouverte)
    is_closed = Column(sa.Boolean(), nullable=False, default=False)

    # soft delete
    is_deleted = Column(sa.Boolean(), nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)
    deleted_by = Column(String(36), nullable=True)


class Candidature(Base):
    __tablename__ = "candidatures"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    offer_id = Column(String(36), ForeignKey('offers.id'), nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    date_naissance = Column(sa.Date(), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    status = Column(SAEnum(CandidatureStatusEnum), nullable=False, default=CandidatureStatusEnum.en_attente)
    user_id = Column(String(36), nullable=True, index=True)

    # soft delete
    is_deleted = Column(sa.Boolean(), nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)
    deleted_by = Column(String(36), nullable=True)

    # Relationships
    attachments = relationship("Attachment", backref="candidature", lazy="joined")


class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    candidature_id = Column(String(36), ForeignKey('candidatures.id'), nullable=False)
    file_name = Column(String, nullable=False)
    file_url = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # 'cv' or 'lettre'
    uploaded_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # soft delete
    is_deleted = Column(sa.Boolean(), nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)
    deleted_by = Column(String(36), nullable=True)


class CandidatureEvaluation(Base):
    __tablename__ = "candidature_evaluations"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    candidature_id = Column(String(36), ForeignKey('candidatures.id'), nullable=False)
    evaluator_id = Column(String(36), ForeignKey('users.id'), nullable=False)
    
    # Scores par critère (sur 5)
    score_competences_techniques = Column(Float, nullable=True)  # Technical skills
    score_soft_skills = Column(Float, nullable=True)  # Soft skills (communication, teamwork, etc.)
    score_experience = Column(Float, nullable=True)  # Relevant experience
    score_formation = Column(Float, nullable=True)  # Education/training
    score_motivation = Column(Float, nullable=True)  # Motivation and interest
    score_adequation_poste = Column(Float, nullable=True)  # Job fit
    
    # Note globale calculée (moyenne des scores)
    score_global = Column(Float, nullable=True)
    
    # Commentaires et observations
    commentaires = Column(Text, nullable=True)
    points_forts = Column(Text, nullable=True)  # Strengths
    points_faibles = Column(Text, nullable=True)  # Weaknesses
    
    # Recommandation
    recommandation = Column(String(50), nullable=True)  # "accepter", "refuser", "entretien", "en_attente"
    
    # Métadonnées
    date_evaluation = Column(DateTime, nullable=False, default=datetime.utcnow)
    date_modification = Column(DateTime, nullable=True)
    
    # Soft delete
    is_deleted = Column(sa.Boolean(), nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)
