"""Utility to send decision emails to candidates via SMTP."""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


def send_application_confirmation_email(
    to: str,
    candidate_name: str,
    offer_title: str,
) -> bool:
    """Send a confirmation email when a candidate submits an application.

    Returns True on success, False on failure (never raises).
    """
    if not to:
        logger.warning("No email address provided – skipping confirmation email.")
        return False
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping confirmation email.")
        return False

    subject = "Confirmation de réception de votre candidature"
    body = f"""
    <html><body style="font-family: Arial, sans-serif; color: #222; line-height:1.6;">
        <p>Bonjour <strong>{candidate_name}</strong>,</p>
        <p>Nous avons bien reçu votre candidature pour le poste de
        <strong>{offer_title}</strong>.</p>
        <p>Notre équipe RH va étudier votre dossier avec attention.
        Nous vous contacterons prochainement pour vous rappeler et vous communiquer
        la suite donnée à votre candidature.</p>
        <p>Nous vous remercions de l'intérêt que vous portez à notre entreprise et
        vous souhaitons bonne continuation.</p>
        <br>
        <p>Cordialement,<br><strong>L'équipe RH</strong></p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("Confirmation email sent to %s (offer=%s)", to, offer_title)
        return True
    except Exception as exc:  # pragma: no cover
        logger.error("Failed to send confirmation email to %s: %s", to, exc)
        return False


def send_decision_email(
    to: str,
    candidate_name: str,
    status: str,  # "accepte" | "refuse"
    interview_date: Optional[datetime] = None,
) -> bool:
    """Send a status-decision email to a candidate.

    Returns True on success, False on failure (never raises).
    """
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping email.")
        return False

    subject, body = _build_message(candidate_name, status, interview_date)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("Decision email sent to %s (status=%s)", to, status)
        return True
    except Exception as exc:  # pragma: no cover
        logger.error("Failed to send email to %s: %s", to, exc)
        return False


def _build_message(
    candidate_name: str,
    status: str,
    interview_date: Optional[datetime],
) -> tuple:
    """Return (subject, html_body) for the given status."""
    if status == "accepte":
        subject = "Votre candidature a été retenue"
        interview_info = ""
        if interview_date:
            formatted = interview_date.strftime("%d/%m/%Y à %H:%M")
            interview_info = f"""
            <p>Nous avons le plaisir de vous informer que votre entretien est prévu le
            <strong>{formatted}</strong>.</p>
            <p>Nous vous contacterons prochainement pour vous préciser les modalités.</p>
            """
        else:
            interview_info = "<p>Nous vous contacterons prochainement pour convenir d'un entretien.</p>"

        body = f"""
        <html><body style="font-family: Arial, sans-serif; color: #222;">
            <p>Bonjour <strong>{candidate_name}</strong>,</p>
            <p>Nous avons bien examiné votre dossier de candidature et sommes heureux de vous informer
            que votre profil a été <strong style="color:#16a34a;">retenu</strong>.</p>
            {interview_info}
            <p>Cordialement,<br>L'équipe RH</p>
        </body></html>
        """
    else:  # refuse
        subject = "Suivi de votre candidature"
        body = f"""
        <html><body style="font-family: Arial, sans-serif; color: #222;">
            <p>Bonjour <strong>{candidate_name}</strong>,</p>
            <p>Nous vous remercions d'avoir postulé et de l'intérêt que vous portez à notre entreprise.</p>
            <p>Après examen attentif de votre candidature, nous avons le regret de vous informer
            qu'elle n'a pas été <strong style="color:#dc2626;">retenue</strong> pour ce poste.</p>
            <p>Nous vous souhaitons bonne continuation dans vos recherches.</p>
            <p>Cordialement,<br>L'équipe RH</p>
        </body></html>
        """

    return subject, body


def send_evaluation_rh_email(
    to: str,
    candidate_name: str,
    offer_title: str,
    interview_date: Optional[datetime] = None,
) -> bool:
    """Send an email for RH evaluation phase.

    Returns True on success, False on failure (never raises).
    """
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping email.")
        return False

    subject = "Invitation à l'entretien RH"
    
    interview_info = ""
    if interview_date:
        formatted = interview_date.strftime("%d/%m/%Y à %H:%M")
        interview_info = f"""
        <p>Votre entretien RH est programmé le <strong>{formatted}</strong>.</p>
        <p>Un membre de notre équipe RH vous contactera pour confirmer les détails et les modalités de l'entretien.</p>
        """
    else:
        interview_info = """
        <p>Un membre de notre équipe RH vous contactera prochainement pour convenir d'un rendez-vous.</p>
        """

    body = f"""
    <html><body style="font-family: Arial, sans-serif; color: #222; line-height:1.6;">
        <p>Bonjour <strong>{candidate_name}</strong>,</p>
        <p>Nous sommes heureux de vous informer que votre candidature pour le poste de 
        <strong>{offer_title}</strong> a retenu notre attention.</p>
        <p>Nous souhaitons vous rencontrer pour un <strong style="color:#16a34a;">entretien RH</strong> 
        afin de mieux connaître votre parcours, vos motivations et discuter des conditions du poste.</p>
        {interview_info}
        <p><strong>Objectifs de l'entretien :</strong></p>
        <ul>
            <li>Présentation de l'entreprise et du poste</li>
            <li>Discussion sur votre parcours professionnel</li>
            <li>Évaluation de vos motivations et disponibilités</li>
            <li>Conditions de travail et rémunération</li>
        </ul>
        <p>Nous vous remercions de votre intérêt et attendons avec impatience notre échange.</p>
        <p>Cordialement,<br><strong>L'équipe RH</strong></p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("RH evaluation email sent to %s", to)
        return True
    except Exception as exc:
        logger.error("Failed to send RH evaluation email to %s: %s", to, exc)
        return False


def send_evaluation_technique_email(
    to: str,
    candidate_name: str,
    offer_title: str,
    interview_date: Optional[datetime] = None,
) -> bool:
    """Send an email for technical evaluation phase.

    Returns True on success, False on failure (never raises).
    """
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping email.")
        return False

    subject = "Invitation à l'entretien technique"
    
    interview_info = ""
    if interview_date:
        formatted = interview_date.strftime("%d/%m/%Y à %H:%M")
        interview_info = f"""
        <p>Votre entretien technique est programmé le <strong>{formatted}</strong>.</p>
        <p>Vous recevrez prochainement un lien de visioconférence ou l'adresse de notre bureau.</p>
        """
    else:
        interview_info = """
        <p>Notre équipe technique vous contactera prochainement pour fixer une date d'entretien.</p>
        """

    body = f"""
    <html><body style="font-family: Arial, sans-serif; color: #222; line-height:1.6;">
        <p>Bonjour <strong>{candidate_name}</strong>,</p>
        <p>Félicitations ! Suite à votre entretien RH, nous souhaitons poursuivre le processus de recrutement 
        pour le poste de <strong>{offer_title}</strong>.</p>
        <p>La prochaine étape est un <strong style="color:#2563eb;">entretien technique</strong> avec notre équipe.</p>
        {interview_info}
        <p><strong>Objectifs de l'entretien :</strong></p>
        <ul>
            <li>Évaluation de vos compétences techniques</li>
            <li>Discussion sur vos expériences professionnelles</li>
            <li>Exercices pratiques ou études de cas (si applicable)</li>
            <li>Questions techniques liées au poste</li>
        </ul>
        <p><strong>Conseils de préparation :</strong></p>
        <ul>
            <li>Révisez les compétences mentionnées dans l'offre d'emploi</li>
            <li>Préparez des exemples concrets de vos réalisations</li>
            <li>Soyez prêt à expliquer votre approche de résolution de problèmes</li>
        </ul>
        <p>Nous vous souhaitons bonne chance pour cette prochaine étape !</p>
        <p>Cordialement,<br><strong>L'équipe recrutement</strong></p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("Technical evaluation email sent to %s", to)
        return True
    except Exception as exc:
        logger.error("Failed to send technical evaluation email to %s: %s", to, exc)
        return False


def send_evaluation_manager_email(
    to: str,
    candidate_name: str,
    offer_title: str,
    interview_date: Optional[datetime] = None,
) -> bool:
    """Send an email for manager evaluation phase.

    Returns True on success, False on failure (never raises).
    """
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping email.")
        return False

    subject = "Invitation à l'entretien avec le manager"
    
    interview_info = ""
    if interview_date:
        formatted = interview_date.strftime("%d/%m/%Y à %H:%M")
        interview_info = f"""
        <p>Votre entretien avec le manager est programmé le <strong>{formatted}</strong>.</p>
        <p>Vous recevrez les détails de connexion ou l'adresse du lieu de rendez-vous.</p>
        """
    else:
        interview_info = """
        <p>Le manager vous contactera prochainement pour fixer une date d'entretien.</p>
        """

    body = f"""
    <html><body style="font-family: Arial, sans-serif; color: #222; line-height:1.6;">
        <p>Bonjour <strong>{candidate_name}</strong>,</p>
        <p>Excellente nouvelle ! Vous avez franchi avec succès les étapes précédentes du processus de recrutement 
        pour le poste de <strong>{offer_title}</strong>.</p>
        <p>La dernière étape consiste en un <strong style="color:#7c3aed;">entretien avec le manager</strong> 
        qui sera votre futur responsable.</p>
        {interview_info}
        <p><strong>Objectifs de l'entretien :</strong></p>
        <ul>
            <li>Présentation détaillée de l'équipe et des projets</li>
            <li>Discussion sur votre intégration et vos missions</li>
            <li>Évaluation de l'adéquation culturelle (fit culturel)</li>
            <li>Vos questions sur le poste et l'environnement de travail</li>
        </ul>
        <p><strong>Points à préparer :</strong></p>
        <ul>
            <li>Vos questions sur le rôle et les responsabilités</li>
            <li>Votre vision et vos objectifs pour les premiers mois</li>
            <li>Vos attentes concernant le management et la collaboration</li>
        </ul>
        <p>C'est la dernière étape avant une éventuelle proposition ! Bonne chance !</p>
        <p>Cordialement,<br><strong>L'équipe recrutement</strong></p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("Manager evaluation email sent to %s", to)
        return True
    except Exception as exc:
        logger.error("Failed to send manager evaluation email to %s: %s", to, exc)
        return False


def send_hired_email(
    to: str,
    candidate_name: str,
    offer_title: str,
) -> bool:
    """Send a congratulations email for successful hiring.

    Returns True on success, False on failure (never raises).
    """
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping email.")
        return False

    subject = "🎉 Félicitations ! Bienvenue dans l'équipe"

    body = f"""
    <html><body style="font-family: Arial, sans-serif; color: #222; line-height:1.6;">
        <p>Bonjour <strong>{candidate_name}</strong>,</p>
        <p style="font-size: 18px; color: #16a34a;"><strong>🎉 Félicitations !</strong></p>
        <p>Nous sommes ravis de vous informer que vous avez été <strong style="color:#16a34a;">sélectionné(e)</strong> 
        pour rejoindre notre équipe au poste de <strong>{offer_title}</strong> !</p>
        <p>Votre parcours, vos compétences et votre motivation nous ont convaincus que vous êtes 
        la personne idéale pour ce poste.</p>
        <p><strong>Prochaines étapes :</strong></p>
        <ul>
            <li>Notre équipe RH vous contactera dans les prochains jours pour finaliser les détails contractuels</li>
            <li>Vous recevrez votre offre d'emploi formelle avec toutes les conditions</li>
            <li>Nous discuterons ensemble de votre date de début et de votre intégration</li>
        </ul>
        <p>Nous sommes impatients de vous accueillir et de travailler ensemble !</p>
        <p><strong>Bienvenue dans l'équipe !</strong> 🎊</p>
        <p>Cordialement,<br><strong>L'équipe RH</strong></p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("Hired email sent to %s", to)
        return True
    except Exception as exc:
        logger.error("Failed to send hired email to %s: %s", to, exc)
        return False


def send_rejection_email(
    to: str,
    candidate_name: str,
    offer_title: str,
    phase: str = "generale",  # "generale", "rh", "technique", "manager"
) -> bool:
    """Send a rejection email after a specific phase.

    Returns True on success, False on failure (never raises).
    """
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials not configured – skipping email.")
        return False

    subject = "Suivi de votre candidature"
    
    # Messages personnalisés selon la phase
    phase_messages = {
        "generale": "Après examen attentif de votre candidature,",
        "rh": "Suite à notre entretien RH,",
        "technique": "Suite à l'entretien technique,",
        "manager": "Suite à l'entretien avec le manager,"
    }
    
    phase_feedback = {
        "generale": """
        <p>Bien que votre profil présente des qualités intéressantes, nous avons reçu un grand nombre 
        de candidatures et devons faire des choix difficiles.</p>
        """,
        "rh": """
        <p>Bien que votre profil soit intéressant, nous avons décidé de poursuivre avec d'autres 
        candidats dont le profil correspond davantage à nos besoins actuels.</p>
        """,
        "technique": """
        <p>Après évaluation de vos compétences techniques et échange avec notre équipe, nous avons 
        décidé de poursuivre avec d'autres candidats.</p>
        """,
        "manager": """
        <p>Après notre dernier entretien, nous avons décidé de poursuivre avec un autre candidat 
        dont le profil correspond mieux à notre structure actuelle.</p>
        """
    }

    phase_msg = phase_messages.get(phase, phase_messages["generale"])
    feedback = phase_feedback.get(phase, phase_feedback["generale"])

    body = f"""
    <html><body style="font-family: Arial, sans-serif; color:#222; line-height:1.6;">
        <p>Bonjour <strong>{candidate_name}</strong>,</p>
        <p>Nous vous remercions sincèrement pour le temps que vous avez consacré au processus de recrutement 
        pour le poste de <strong>{offer_title}</strong>.</p>
        <p>{phase_msg} nous avons le regret de vous informer que votre candidature 
        n'a pas été <strong style="color:#dc2626;">retenue</strong> pour ce poste.</p>
        {feedback}
        <p>Cette décision ne remet pas en cause vos compétences ou votre expérience. 
        Le choix final repose sur de nombreux critères spécifiques à notre contexte actuel.</p>
        <p>Nous vous encourageons à postuler à nouveau pour d'autres opportunités qui pourraient 
        mieux correspondre à votre profil.</p>
        <p>Nous vous souhaitons plein succès dans vos recherches et votre parcours professionnel.</p>
        <p>Cordialement,<br><strong>L'équipe RH</strong></p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(body, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(msg["From"], [to], msg.as_string())
        logger.info("Rejection email sent to %s (phase=%s)", to, phase)
        return True
    except Exception as exc:
        logger.error("Failed to send rejection email to %s: %s", to, exc)
        return False
