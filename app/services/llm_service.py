"""Service layer for LLM-based CV comparison using Groq."""

from typing import List, Dict, Optional
import os
import json
from groq import Groq

# Initialize Groq client
# Get API key from environment variable: GROQ_API_KEY
# Free tier: https://console.groq.com/keys
client = None

def get_groq_client():
    """Get or create Groq client."""
    global client
    if client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY environment variable not set. "
                "Get your free API key at: https://console.groq.com/keys"
            )
        client = Groq(api_key=api_key)
    return client


def compare_cvs_with_llm(
    offer_title: str,
    offer_description: str,
    candidates: List[Dict[str, str]],
    criteria: Optional[List[str]] = None
) -> Dict:
    """
    Compare CVs using Groq LLM (free tier).
    
    Args:
        offer_title: Job offer title
        offer_description: Job offer description
        candidates: List of dicts with 'name', 'email', 'cv_content'
        criteria: Optional list of evaluation criteria
    
    Returns:
        Dict with comparison results, rankings, and recommendations
    """
    if not candidates:
        return {
            "error": "No candidates to compare",
            "ranking": [],
            "analysis": "",
            "recommendation": ""
        }
    
    # Build prompt for LLM
    prompt = f"""Tu es un expert en recrutement RH. Analyse les CVs suivants pour le poste : "{offer_title}"

Description du poste :
{offer_description}

Candidats à comparer :
"""
    
    for i, candidate in enumerate(candidates, 1):
        prompt += f"\n--- Candidat {i}: {candidate.get('name', 'Inconnu')} ---\n"
        prompt += f"Email: {candidate.get('email', 'N/A')}\n"
        prompt += f"Contenu du CV:\n{candidate.get('cv_content', 'CV non disponible')[:2000]}\n"
    
    criteria_text = ", ".join(criteria) if criteria else "compétences, expérience, formation, adéquation au poste"
    
    prompt += f"""
Critères d'évaluation : {criteria_text}

Fais une analyse comparative détaillée et fournis :

1. **Classement** : Classe les candidats du meilleur au moins adapté (format: 1. Nom - Score/100)

2. **Analyse détaillée** : Pour chaque candidat, analyse :
   - Points forts
   - Points faibles
   - Adéquation au poste
   - Score global sur 100

3. **Comparaison** : Compare directement les candidats entre eux

4. **Recommandation finale** : Quel candidat recommandes-tu et pourquoi ?

Formate ta réponse en JSON avec cette structure :
{{
  "ranking": [
    {{"name": "Nom", "score": 85, "position": 1}},
    ...
  ],
  "detailed_analysis": {{
    "Nom candidat 1": {{
      "strengths": ["point fort 1", "point fort 2"],
      "weaknesses": ["point faible 1"],
      "fit_score": 85,
      "summary": "Résumé de l'analyse"
    }},
    ...
  }},
  "comparison": "Texte de comparaison directe entre les candidats",
  "recommendation": "Recommandation finale avec justification"
}}
"""
    
    try:
        groq_client = get_groq_client()
        
        # Call Groq API with Llama 3 model (free tier)
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un expert RH spécialisé dans l'analyse de CVs et le recrutement. Tu fournis des analyses objectives, détaillées et professionnelles."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",  # Free model, very capable (Latest)
            temperature=0.3,  # Lower temperature for more consistent results
            max_tokens=4096,
        )
        
        response_text = chat_completion.choices[0].message.content
        
        # Try to extract JSON from response
        try:
            # Find JSON in response (might be wrapped in markdown code blocks)
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                result = json.loads(json_text)
            else:
                # If no JSON found, return raw response
                result = {
                    "ranking": [],
                    "detailed_analysis": {},
                    "comparison": response_text,
                    "recommendation": "Voir l'analyse complète ci-dessus"
                }
        except json.JSONDecodeError:
            # If JSON parsing fails, return structured response with raw text
            result = {
                "ranking": [],
                "detailed_analysis": {},
                "comparison": response_text,
                "recommendation": "Analyse disponible dans le champ 'comparison'"
            }
        
        # Add metadata
        result["model"] = "llama-3.3-70b-versatile"
        result["provider"] = "Groq (Free)"
        result["candidates_count"] = len(candidates)
        
        return result
        
    except Exception as e:
        return {
            "error": f"Erreur lors de l'analyse LLM: {str(e)}",
            "ranking": [],
            "detailed_analysis": {},
            "comparison": "",
            "recommendation": "",
            "note": "Vérifiez que GROQ_API_KEY est définie. Obtenez une clé gratuite sur https://console.groq.com/keys"
        }


def analyze_single_cv(
    cv_content: str,
    offer_title: str,
    offer_description: str
) -> Dict:
    """
    Analyze a single CV against a job offer using LLM.
    
    Args:
        cv_content: Content of the CV
        offer_title: Job offer title
        offer_description: Job offer description
    
    Returns:
        Dict with analysis results
    """
    prompt = f"""Analyse ce CV pour le poste de "{offer_title}".

Description du poste :
{offer_description}

Contenu du CV :
{cv_content[:3000]}

Fournis une analyse détaillée en JSON :
{{
  "overall_score": 75,
  "strengths": ["compétence 1", "expérience pertinente"],
  "weaknesses": ["manque X", "peu d'expérience en Y"],
  "key_skills_match": ["Python", "Django", "FastAPI"],
  "experience_relevance": "Description de la pertinence de l'expérience",
  "recommendation": "Recommandation d'embauche (Oui/Non/Peut-être) avec justification"
}}
"""
    
    try:
        groq_client = get_groq_client()
        
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un expert RH. Analyse les CVs de manière objective et professionnelle."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.3,
            max_tokens=2048,
        )
        
        response_text = chat_completion.choices[0].message.content
        
        # Extract JSON
        json_start = response_text.find('{')
        json_end = response_text.rfind('}') + 1
        
        if json_start >= 0 and json_end > json_start:
            json_text = response_text[json_start:json_end]
            result = json.loads(json_text)
        else:
            result = {
                "overall_score": 0,
                "analysis": response_text,
            }
        
        return result
        
    except Exception as e:
        return {
            "error": f"Erreur lors de l'analyse: {str(e)}",
            "overall_score": 0
        }


def generate_interview_questions(
    offer_title: str,
    offer_description: str,
    candidate_name: str = None,
    cv_content: str = None,
    num_questions: int = 10
) -> Dict:
    """
    Generate interview questions for a job offer, optionally tailored to a specific candidate.
    
    Args:
        offer_title: Job offer title
        offer_description: Job offer description
        candidate_name: Optional candidate name
        cv_content: Optional CV content to personalize questions
        num_questions: Number of questions to generate (default: 10)
    
    Returns:
        Dict with generated interview questions categorized by type
    """
    if candidate_name and cv_content:
        prompt = f"""Tu es un expert RH. Génère {num_questions} questions d'entretien pertinentes pour le poste de "{offer_title}" et pour le candidat {candidate_name}.

Description du poste :
{offer_description}

CV du candidat :
{cv_content[:2000]}

Génère des questions variées qui :
1. Correspondent au poste et aux compétences requises
2. Sont adaptées au profil du candidat (basées sur son CV)
3. Permettent d'évaluer ses compétences techniques et comportementales
4. Explorent son expérience et sa motivation

Formate ta réponse en JSON avec cette structure :
{{
  "candidate_specific": true,
  "candidate_name": "{candidate_name}",
  "questions": [
    {{
      "id": 1,
      "category": "Technique",
      "question": "Question sur une technologie mentionnée dans le CV",
      "follow_up": "Question de suivi optionnelle",
      "evaluation_tips": "Points à évaluer dans la réponse"
    }},
    {{
      "id": 2,
      "category": "Expérience",
      "question": "Question sur une expérience spécifique du CV",
      "follow_up": "Question complémentaire",
      "evaluation_tips": "Ce qu'il faut rechercher"
    }},
    {{
      "id": 3,
      "category": "Comportementale",
      "question": "Question sur une soft skill pertinente",
      "follow_up": "Question de relance",
      "evaluation_tips": "Indicateurs de qualité"
    }},
    {{
      "id": 4,
      "category": "Motivation",
      "question": "Question sur la motivation pour ce poste",
      "follow_up": "",
      "evaluation_tips": "Éléments à noter"
    }}
  ],
  "interview_structure": "Suggestion d'organisation de l'entretien",
  "key_points_to_verify": ["Point à vérifier 1", "Point à vérifier 2"]
}}

Catégories à utiliser : Technique, Expérience, Comportementale, Motivation, Projet, Culture d'entreprise
"""
    else:
        prompt = f"""Tu es un expert RH. Génère {num_questions} questions d'entretien génériques mais pertinentes pour le poste de "{offer_title}".

Description du poste :
{offer_description}

Génère des questions variées qui permettent d'évaluer :
1. Les compétences techniques requises
2. L'expérience pertinente
3. Les soft skills et comportements
4. La motivation et l'adéquation culturelle

Formate ta réponse en JSON avec cette structure :
{{
  "candidate_specific": false,
  "questions": [
    {{
      "id": 1,
      "category": "Technique",
      "question": "Question technique pertinente",
      "follow_up": "Question de suivi optionnelle",
      "evaluation_tips": "Points à évaluer dans la réponse"
    }},
    ...
  ],
  "interview_structure": "Suggestion d'organisation de l'entretien",
  "key_competencies": ["Compétence 1", "Compétence 2"]
}}

Catégories à utiliser : Technique, Expérience, Comportementale, Motivation, Projet, Culture d'entreprise
"""
    
    try:
        groq_client = get_groq_client()
        
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un expert RH spécialisé dans la conduite d'entretiens d'embauche. Tu crées des questions pertinentes, ouvertes et permettant d'évaluer les compétences et l'adéquation des candidats."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,  # Higher temperature for more creative questions
            max_tokens=3072,
        )
        
        response_text = chat_completion.choices[0].message.content
        
        # Extract JSON
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                result = json.loads(json_text)
            else:
                result = {
                    "questions": [],
                    "raw_response": response_text
                }
        except json.JSONDecodeError:
            result = {
                "questions": [],
                "raw_response": response_text,
                "error": "Could not parse JSON response"
            }
        
        # Add metadata
        result["model"] = "llama-3.3-70b-versatile"
        result["provider"] = "Groq (Free)"
        result["offer_title"] = offer_title
        
        return result
        
    except Exception as e:
        return {
            "error": f"Erreur lors de la génération des questions: {str(e)}",
            "questions": [],
            "note": "Vérifiez que GROQ_API_KEY est définie. Obtenez une clé gratuite sur https://console.groq.com/keys"
        }


def generate_rh_interview_questions(
    offer_title: str,
    offer_description: str,
    candidate_name: str = None,
    cv_content: str = None,
    num_questions: int = 10
) -> Dict:
    """
    Génère des questions d'entretien RH spécifiques.
    Focus: Communication, motivation, expérience, culture d'entreprise, disponibilité.
    """
    candidate_info = ""
    if candidate_name and cv_content:
        candidate_info = f"""

INFORMATIONS SUR LE CANDIDAT:
Nom: {candidate_name}
CV: {cv_content[:1000]}

Adapte les questions en fonction du profil du candidat pour évaluer sa motivation, son expérience professionnelle et son adéquation culturelle.
"""
    
    prompt = f"""Tu es un expert RH spécialisé dans les ENTRETIENS RH (première étape du recrutement).

OFFRE D'EMPLOI:
Titre: {offer_title}
Description: {offer_description}
{candidate_info}

Génère exactement {num_questions} questions pour un ENTRETIEN RH qui évalue:
1. COMMUNICATION: Capacité à s'exprimer clairement, écoute active
2. MOTIVATION: Pourquoi ce poste? Pourquoi notre entreprise?
3. EXPÉRIENCE PROFESSIONNELLE: Parcours, réalisations, transitions de carrière
4. SOFT SKILLS: Travail en équipe, gestion du stress, adaptabilité
5. CULTURE D'ENTREPRISE: Valeurs, style de travail, attentes
6. DISPONIBILITÉ: Date de démarrage, contraintes éventuelles

IMPORTANT: Les questions RH doivent être ouvertes, bienveillantes et permettre au candidat de se présenter.
Évite les questions trop techniques - l'entretien technique viendra après.

Retourne UNIQUEMENT un JSON valide (sans texte avant ou après) avec cette structure:
{{
  "questions": [
    {{
      "id": 1,
      "category": "Communication" | "Motivation" | "Expérience" | "Soft Skills" | "Culture d'entreprise" | "Disponibilité",
      "question": "Question principale",
      "follow_up": "Question de relance si la réponse est floue",
      "evaluation_tips": "Ce qu'il faut observer dans la réponse"
    }}
  ],
  "interview_structure": "Suggestion d'organisation de l'entretien RH",
  "key_points": ["Point clé 1 à évaluer", "Point clé 2 à évaluer"]
}}

Catégories à utiliser : Communication, Motivation, Expérience, Soft Skills, Culture d'entreprise, Disponibilité
"""
    
    try:
        groq_client = get_groq_client()
        
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un expert RH spécialisé dans les entretiens de première évaluation. Tu crées des questions bienveillantes, ouvertes et permettant d'évaluer la motivation et l'adéquation culturelle."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=3072,
        )
        
        response_text = chat_completion.choices[0].message.content
        
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                result = json.loads(json_text)
            else:
                result = {
                    "questions": [],
                    "raw_response": response_text
                }
        except json.JSONDecodeError:
            result = {
                "questions": [],
                "raw_response": response_text,
                "error": "Could not parse JSON response"
            }
        
        result["model"] = "llama-3.3-70b-versatile"
        result["provider"] = "Groq (Free)"
        result["offer_title"] = offer_title
        result["interview_type"] = "RH"
        
        return result
        
    except Exception as e:
        return {
            "error": f"Erreur lors de la génération des questions RH: {str(e)}",
            "questions": [],
            "interview_type": "RH",
            "note": "Vérifiez que GROQ_API_KEY est définie. Obtenez une clé gratuite sur https://console.groq.com/keys"
        }


def generate_technical_interview_questions(
    offer_title: str,
    offer_description: str,
    candidate_name: str = None,
    cv_content: str = None,
    num_questions: int = 10
) -> Dict:
    """
    Génère des questions d'entretien TECHNIQUE spécifiques.
    Focus: Compétences techniques, résolution de problèmes, projets concrets.
    """
    candidate_info = ""
    if candidate_name and cv_content:
        candidate_info = f"""

INFORMATIONS SUR LE CANDIDAT:
Nom: {candidate_name}
CV: {cv_content[:1000]}

Adapte les questions techniques en fonction des compétences mentionnées dans le CV pour évaluer la profondeur et l'application pratique.
"""
    
    prompt = f"""Tu es un expert technique spécialisé dans l'évaluation des COMPÉTENCES TECHNIQUES.

OFFRE D'EMPLOI:
Titre: {offer_title}
Description: {offer_description}
{candidate_info}

Génère exactement {num_questions} questions pour un ENTRETIEN TECHNIQUE qui évalue:
1. COMPÉTENCES TECHNIQUES: Langages, frameworks, outils mentionnés dans l'offre
2. RÉSOLUTION DE PROBLÈMES: Approche méthodologique, pensée analytique
3. EXPÉRIENCE PRATIQUE: Projets réalisés, défis techniques rencontrés
4. BEST PRACTICES: Qualité du code, tests, documentation, sécurité
5. VEILLE TECHNOLOGIQUE: Connaissance des évolutions du domaine
6. COLLABORATION TECHNIQUE: Code review, pair programming, partage de connaissance

IMPORTANT: Les questions doivent être concrètes et pratiques. Privilégie les questions sur des situations réelles.
Demande des exemples de code ou de résolution de problèmes spécifiques.

Retourne UNIQUEMENT un JSON valide (sans texte avant ou après) avec cette structure:
{{
  "questions": [
    {{
      "id": 1,
      "category": "Compétences techniques" | "Résolution de problèmes" | "Expérience pratique" | "Best practices" | "Veille technologique" | "Collaboration",
      "question": "Question principale",
      "follow_up": "Question d'approfondissement technique",
      "evaluation_tips": "Éléments techniques à rechercher dans la réponse",
      "expected_concepts": ["Concept 1", "Concept 2"]
    }}
  ],
  "interview_structure": "Suggestion d'organisation de l'entretien technique",
  "key_technical_areas": ["Domaine technique 1", "Domaine technique 2"]
}}

Catégories à utiliser : Compétences techniques, Résolution de problèmes, Expérience pratique, Best practices, Veille technologique, Collaboration
"""
    
    try:
        groq_client = get_groq_client()
        
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un expert technique spécialisé dans l'évaluation des compétences techniques. Tu crées des questions concrètes et pratiques qui permettent d'évaluer le niveau réel des candidats."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=3072,
        )
        
        response_text = chat_completion.choices[0].message.content
        
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                result = json.loads(json_text)
            else:
                result = {
                    "questions": [],
                    "raw_response": response_text
                }
        except json.JSONDecodeError:
            result = {
                "questions": [],
                "raw_response": response_text,
                "error": "Could not parse JSON response"
            }
        
        result["model"] = "llama-3.3-70b-versatile"
        result["provider"] = "Groq (Free)"
        result["offer_title"] = offer_title
        result["interview_type"] = "Technique"
        
        return result
        
    except Exception as e:
        return {
            "error": f"Erreur lors de la génération des questions techniques: {str(e)}",
            "questions": [],
            "interview_type": "Technique",
            "note": "Vérifiez que GROQ_API_KEY est définie. Obtenez une clé gratuite sur https://console.groq.com/keys"
        }


def generate_manager_interview_questions(
    offer_title: str,
    offer_description: str,
    candidate_name: str = None,
    cv_content: str = None,
    num_questions: int = 8
) -> Dict:
    """
    Génère des questions d'entretien MANAGER spécifiques.
    Focus: Vision globale, leadership, fit stratégique, décision finale.
    """
    candidate_info = ""
    if candidate_name and cv_content:
        candidate_info = f"""

INFORMATIONS SUR LE CANDIDAT:
Nom: {candidate_name}
CV: {cv_content[:1000]}

Le candidat a déjà passé les entretiens RH et technique avec succès. Évalue maintenant son adéquation stratégique et son potentiel d'évolution.
"""
    
    prompt = f"""Tu es un manager expérimenté qui conduit l'ENTRETIEN FINAL de validation.

OFFRE D'EMPLOI:
Titre: {offer_title}
Description: {offer_description}
{candidate_info}

Génère exactement {num_questions} questions pour un ENTRETIEN MANAGER qui évalue:
1. VISION GLOBALE: Compréhension des enjeux business et stratégiques
2. FIT AVEC L'ÉQUIPE: Capacité à s'intégrer et contribuer à la dynamique d'équipe
3. LEADERSHIP & AUTONOMIE: Initiative, prise de décision, responsabilité
4. AMBITIONS & ÉVOLUTION: Objectifs de carrière, potentiel de croissance
5. VALEURS & ENGAGEMENT: Alignement avec la mission de l'entreprise
6. QUESTIONS DU CANDIDAT: Ses interrogations sur le poste/l'entreprise

IMPORTANT: Cet entretien valide la décision d'embauche. Les questions doivent être ouvertes et stratégiques.
Focus sur la vision long-terme et l'adéquation globale plutôt que sur les détails techniques ou RH déjà évalués.

Retourne UNIQUEMENT un JSON valide (sans texte avant ou après) avec cette structure:
{{
  "questions": [
    {{
      "id": 1,
      "category": "Vision globale" | "Fit équipe" | "Leadership" | "Ambitions" | "Valeurs" | "Questions candidat",
      "question": "Question principale",
      "follow_up": "Question d'approfondissement",
      "evaluation_tips": "Signaux positifs ou négatifs à observer",
      "decision_criteria": "Impact de cette question sur la décision finale"
    }}
  ],
  "interview_structure": "Suggestion d'organisation de l'entretien manager",
  "decision_framework": ["Critère de décision 1", "Critère de décision 2"],
  "red_flags": ["Signal d'alerte 1 à surveiller", "Signal d'alerte 2"]
}}

Catégories à utiliser : Vision globale, Fit équipe, Leadership, Ambitions, Valeurs, Questions candidat
"""
    
    try:
        groq_client = get_groq_client()
        
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un manager expérimenté spécialisé dans l'évaluation stratégique des candidats. Tu crées des questions qui permettent de valider l'adéquation globale et le potentiel long-terme."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=3072,
        )
        
        response_text = chat_completion.choices[0].message.content
        
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                result = json.loads(json_text)
            else:
                result = {
                    "questions": [],
                    "raw_response": response_text
                }
        except json.JSONDecodeError:
            result = {
                "questions": [],
                "raw_response": response_text,
                "error": "Could not parse JSON response"
            }
        
        result["model"] = "llama-3.3-70b-versatile"
        result["provider"] = "Groq (Free)"
        result["offer_title"] = offer_title
        result["interview_type"] = "Manager"
        
        return result
        
    except Exception as e:
        return {
            "error": f"Erreur lors de la génération des questions manager: {str(e)}",
            "questions": [],
            "interview_type": "Manager",
            "note": "Vérifiez que GROQ_API_KEY est définie. Obtenez une clé gratuite sur https://console.groq.com/keys"
        }
