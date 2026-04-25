"""Service pour gérer la machine d'états des candidatures."""

from typing import Dict, List, Optional
from fastapi import HTTPException
from app.models.offer import CandidatureStatusEnum


class CandidatureStateMachine:
    """
    Machine d'états pour les transitions de statut de candidature.
    
    Workflow:
    1. en_attente (initial)
       - Accepter → evaluation_rh
       - Refuser → refuse
    
    2. evaluation_rh
       - Accepter → evaluation_technique
       - Refuser → refuse_evaluation_rh
    
    3. evaluation_technique
       - Accepter → evaluation_manager
       - Refuser → refuse_evaluation_technique
    
    4. evaluation_manager
       - Accepter → accepte
       - Refuser → refuse_evaluation_manager
    
    États finaux: refuse, refuse_evaluation_rh, refuse_evaluation_technique, 
                  refuse_evaluation_manager, accepte
    """
    
    # Définition des transitions possibles
    TRANSITIONS: Dict[CandidatureStatusEnum, Dict[str, CandidatureStatusEnum]] = {
        CandidatureStatusEnum.en_attente: {
            "accepter": CandidatureStatusEnum.evaluation_rh,
            "refuser": CandidatureStatusEnum.refuse,
        },
        CandidatureStatusEnum.evaluation_rh: {
            "accepter": CandidatureStatusEnum.evaluation_technique,
            "refuser": CandidatureStatusEnum.refuse_evaluation_rh,
        },
        CandidatureStatusEnum.evaluation_technique: {
            "accepter": CandidatureStatusEnum.evaluation_manager,
            "refuser": CandidatureStatusEnum.refuse_evaluation_technique,
        },
        CandidatureStatusEnum.evaluation_manager: {
            "accepter": CandidatureStatusEnum.accepte,
            "refuser": CandidatureStatusEnum.refuse_evaluation_manager,
        },
    }
    
    # États finaux (ne peuvent plus changer)
    FINAL_STATES = {
        CandidatureStatusEnum.refuse,
        CandidatureStatusEnum.refuse_evaluation_rh,
        CandidatureStatusEnum.refuse_evaluation_technique,
        CandidatureStatusEnum.refuse_evaluation_manager,
        CandidatureStatusEnum.accepte,
    }
    
    @classmethod
    def can_transition(cls, current_status: CandidatureStatusEnum, action: str) -> bool:
        """Vérifie si une transition est possible."""
        if current_status in cls.FINAL_STATES:
            return False
        
        transitions = cls.TRANSITIONS.get(current_status, {})
        return action in transitions
    
    @classmethod
    def get_next_status(
        cls, 
        current_status: CandidatureStatusEnum, 
        action: str
    ) -> CandidatureStatusEnum:
        """
        Obtient le prochain statut basé sur le statut actuel et l'action.
        
        Args:
            current_status: Le statut actuel de la candidature
            action: L'action à effectuer ("accepter" ou "refuser")
        
        Returns:
            Le nouveau statut
        
        Raises:
            HTTPException: Si la transition n'est pas valide
        """
        if current_status in cls.FINAL_STATES:
            raise HTTPException(
                status_code=400,
                detail=f"La candidature est dans un état final ({current_status.value}) et ne peut plus être modifiée."
            )
        
        if action not in ["accepter", "refuser"]:
            raise HTTPException(
                status_code=400,
                detail=f"Action invalide: {action}. Utilisez 'accepter' ou 'refuser'."
            )
        
        transitions = cls.TRANSITIONS.get(current_status)
        if not transitions:
            raise HTTPException(
                status_code=400,
                detail=f"Aucune transition définie pour le statut {current_status.value}."
            )
        
        next_status = transitions.get(action)
        if not next_status:
            raise HTTPException(
                status_code=400,
                detail=f"Transition invalide: impossible de '{action}' depuis le statut '{current_status.value}'."
            )
        
        return next_status
    
    @classmethod
    def get_available_actions(cls, current_status: CandidatureStatusEnum) -> List[str]:
        """Retourne les actions disponibles pour un statut donné."""
        if current_status in cls.FINAL_STATES:
            return []
        
        return list(cls.TRANSITIONS.get(current_status, {}).keys())
    
    @classmethod
    def is_final_state(cls, status: CandidatureStatusEnum) -> bool:
        """Vérifie si un statut est un état final."""
        return status in cls.FINAL_STATES
    
    @classmethod
    def get_workflow_info(cls) -> dict:
        """Retourne des informations sur le workflow complet."""
        return {
            "workflow": {
                "initial_state": CandidatureStatusEnum.en_attente.value,
                "states": {
                    "en_attente": {
                        "name": "En attente",
                        "description": "Candidature soumise, en attente d'une première évaluation",
                        "actions": list(cls.TRANSITIONS[CandidatureStatusEnum.en_attente].keys()),
                    },
                    "evaluation_rh": {
                        "name": "Évaluation RH",
                        "description": "En cours d'évaluation par les ressources humaines",
                        "actions": list(cls.TRANSITIONS[CandidatureStatusEnum.evaluation_rh].keys()),
                    },
                    "evaluation_technique": {
                        "name": "Évaluation Technique",
                        "description": "En cours d'évaluation technique",
                        "actions": list(cls.TRANSITIONS[CandidatureStatusEnum.evaluation_technique].keys()),
                    },
                    "evaluation_manager": {
                        "name": "Évaluation Manager",
                        "description": "En cours d'évaluation par le manager",
                        "actions": list(cls.TRANSITIONS[CandidatureStatusEnum.evaluation_manager].keys()),
                    },
                    "refuse": {
                        "name": "Refusé",
                        "description": "Candidature refusée lors de la première évaluation",
                        "actions": [],
                        "final": True,
                    },
                    "refuse_evaluation_rh": {
                        "name": "Refusé - Évaluation RH",
                        "description": "Candidature refusée lors de l'évaluation RH",
                        "actions": [],
                        "final": True,
                    },
                    "refuse_evaluation_technique": {
                        "name": "Refusé - Évaluation Technique",
                        "description": "Candidature refusée lors de l'évaluation technique",
                        "actions": [],
                        "final": True,
                    },
                    "refuse_evaluation_manager": {
                        "name": "Refusé - Évaluation Manager",
                        "description": "Candidature refusée lors de l'évaluation manager",
                        "actions": [],
                        "final": True,
                    },
                    "accepte": {
                        "name": "Accepté",
                        "description": "Candidature acceptée",
                        "actions": [],
                        "final": True,
                    },
                },
            }
        }
