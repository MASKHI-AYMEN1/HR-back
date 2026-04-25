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
