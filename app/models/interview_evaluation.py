"""Models for interview evaluations (RH, Technical, Manager)."""

import uuid
from enum import Enum
from sqlalchemy import Column, String, DateTime, Integer, Text, Boolean, ForeignKey, Float
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base


class DisponibiliteEnum(str, Enum):
    immediate = "immediate"
    un_mois = "un_mois"
    deux_mois = "deux_mois"
    trois_mois_plus = "trois_mois_plus"


class InterviewDecisionEnum(str, Enum):
    en_attente = "en_attente"
    accepte = "accepte"
    refuse = "refuse"


class InterviewEvaluationRH(Base):
    """
    Évaluation d'entretien RH.
    Notes sur 5 pour: communication, experience, formation, motivation, comportement
    + disponibilité + commentaire libre
    Inclut aussi la planification de l'entretien.
    """
    __tablename__ = "interview_evaluations_rh"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    candidature_id = Column(String(36), ForeignKey('candidatures.id'), nullable=False, unique=True)
    evaluator_id = Column(String(36), ForeignKey('users.id'), nullable=True)  # nullable car créé avant évaluation

    # Planification de l'entretien
    date_entretien = Column(DateTime, nullable=True)
    duree_minutes = Column(Integer, nullable=True, default=60)
    lieu = Column(String(500), nullable=True)
    meet_link = Column(String(500), nullable=True)
    interviewer_email = Column(String(200), nullable=True)
    notes_entretien = Column(Text, nullable=True)
    convocation_sent = Column(Boolean, nullable=False, default=False)
    convocation_sent_at = Column(DateTime, nullable=True)
    google_event_id = Column(String(500), nullable=True)  # Google Calendar event ID

    # Scores sur 5
    score_communication = Column(Float, nullable=True)  # 0-5
    score_experience = Column(Float, nullable=True)  # 0-5
    score_formation = Column(Float, nullable=True)  # 0-5
    score_motivation = Column(Float, nullable=True)  # 0-5
    score_comportement = Column(Float, nullable=True)  # 0-5

    # Disponibilité
    disponibilite = Column(SAEnum(DisponibiliteEnum), nullable=True)

    # Commentaire libre
    commentaire = Column(Text, nullable=True)

    # Décision
    decision = Column(
        SAEnum(InterviewDecisionEnum),
        nullable=False,
        default=InterviewDecisionEnum.en_attente
    )

    # Metadata
    date_evaluation = Column(DateTime, nullable=False, default=datetime.utcnow)
    date_modification = Column(DateTime, nullable=True, onupdate=datetime.utcnow)

    # Soft delete
    is_deleted = Column(Boolean, nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)

    # Closure flag
    is_closed = Column(Boolean, nullable=False, default=False)

    # Relationships
    candidature = relationship("Candidature", backref="evaluation_rh")
    evaluator = relationship("User", foreign_keys=[evaluator_id])


class InterviewEvaluationTechnique(Base):
    """
    Évaluation d'entretien Technique.
    Points forts, points faibles, note compétence technique sur 5, commentaire
    Inclut aussi la planification de l'entretien.
    """
    __tablename__ = "interview_evaluations_technique"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    candidature_id = Column(String(36), ForeignKey('candidatures.id'), nullable=False, unique=True)
    evaluator_id = Column(String(36), ForeignKey('users.id'), nullable=True)  # nullable car créé avant évaluation

    # Planification de l'entretien
    date_entretien = Column(DateTime, nullable=True)
    duree_minutes = Column(Integer, nullable=True, default=60)
    lieu = Column(String(500), nullable=True)
    meet_link = Column(String(500), nullable=True)
    interviewer_email = Column(String(200), nullable=True)
    notes_entretien = Column(Text, nullable=True)
    convocation_sent = Column(Boolean, nullable=False, default=False)
    convocation_sent_at = Column(DateTime, nullable=True)
    google_event_id = Column(String(500), nullable=True)  # Google Calendar event ID

    # Points forts et faibles
    points_forts = Column(Text, nullable=True)
    points_faibles = Column(Text, nullable=True)

    # Score compétence technique sur 5
    score_competence_technique = Column(Float, nullable=True)  # 0-5

    # Commentaire libre
    commentaire = Column(Text, nullable=True)

    # Décision
    decision = Column(
        SAEnum(InterviewDecisionEnum),
        nullable=False,
        default=InterviewDecisionEnum.en_attente
    )

    # Metadata
    date_evaluation = Column(DateTime, nullable=False, default=datetime.utcnow)
    date_modification = Column(DateTime, nullable=True, onupdate=datetime.utcnow)

    # Soft delete
    is_deleted = Column(Boolean, nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)

    # Closure flag
    is_closed = Column(Boolean, nullable=False, default=False)

    # Relationships
    candidature = relationship("Candidature", backref="evaluation_technique")
    evaluator = relationship("User", foreign_keys=[evaluator_id])


class InterviewEvaluationManager(Base):
    """
    Évaluation d'entretien Manager.
    Comment aire + décision accepter/refuser
    Inclut aussi la planification de l'entretien.
    """
    __tablename__ = "interview_evaluations_manager"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    candidature_id = Column(String(36), ForeignKey('candidatures.id'), nullable=False, unique=True)
    evaluator_id = Column(String(36), ForeignKey('users.id'), nullable=True)  # nullable car créé avant évaluation

    # Planification de l'entretien
    date_entretien = Column(DateTime, nullable=True)
    duree_minutes = Column(Integer, nullable=True, default=60)
    lieu = Column(String(500), nullable=True)
    meet_link = Column(String(500), nullable=True)
    interviewer_email = Column(String(200), nullable=True)
    notes_entretien = Column(Text, nullable=True)
    convocation_sent = Column(Boolean, nullable=False, default=False)
    convocation_sent_at = Column(DateTime, nullable=True)
    google_event_id = Column(String(500), nullable=True)  # Google Calendar event ID

    # Commentaire libre
    commentaire = Column(Text, nullable=True)

    # Décision
    decision = Column(
        SAEnum(InterviewDecisionEnum),
        nullable=False,
        default=InterviewDecisionEnum.en_attente
    )

    # Metadata
    date_evaluation = Column(DateTime, nullable=False, default=datetime.utcnow)
    date_modification = Column(DateTime, nullable=True, onupdate=datetime.utcnow)

    # Soft delete
    is_deleted = Column(Boolean, nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)

    # Closure flag
    is_closed = Column(Boolean, nullable=False, default=False)

    # Relationships
    candidature = relationship("Candidature", backref="evaluation_manager")
    evaluator = relationship("User", foreign_keys=[evaluator_id])
