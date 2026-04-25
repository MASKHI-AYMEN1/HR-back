from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from typing import Optional
from datetime import datetime, date
from datetime import timedelta
import uuid
import os
import io
import re
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from sqlalchemy.orm import Session
from .. import schemas, models
from ..database import get_db
from app.mappers.candidature_mapper import candidature_to_dto, attachment_to_dto
from app.services import auth_service
from app.utils.cv_parser import parse_cv
from app.utils.email_service import send_decision_email

router = APIRouter(
    prefix="/api/v1/candidatures",
    tags=["candidatures"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png",
    "image/jpeg",
}
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

DIAGNOSTIC_DEFAULT_CRITERIA = ["offer", "profile", "skills", "formation", "experience"]


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9\s]", " ", (text or "").lower())).strip()


def _to_tokens(text: str) -> set[str]:
    normalized = _normalize_text(text)
    return {token for token in normalized.split(" ") if len(token) > 2}


def _score_text_match(reference: str, candidate: str) -> float:
    ref_tokens = _to_tokens(reference)
    cand_tokens = _to_tokens(candidate)
    if not ref_tokens or not cand_tokens:
        return 0.0
    overlap = len(ref_tokens.intersection(cand_tokens))
    return round((overlap / len(ref_tokens)) * 100, 2)


def _parse_offer_contracts(raw_value) -> list[str]:
    if raw_value is None:
        return []
    if isinstance(raw_value, list):
        return [str(v) for v in raw_value if v]
    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not stripped:
            return []
        if stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(v) for v in parsed if v]
            except Exception:
                pass
        return [stripped]
    return [str(raw_value)]


def _build_offer_reference_text(offer) -> str:
    contracts = " ".join(_parse_offer_contracts(getattr(offer, "type_contrat", None)))
    return " ".join(
        [
            offer.title or "",
            offer.description or "",
            offer.experience_domain or "",
            offer.niveau or "",
            contracts,
        ]
    )


def _compute_diagnostic_scores(
    criteria: list[str],
    offer_reference_text: str,
    sections: dict[str, str],
) -> tuple[dict[str, float], dict[str, str], dict[str, float]]:
    profile_text = sections.get("profile", "")
    skills_text = sections.get("skills", "")
    formation_text = sections.get("education", "")
    experience_text = sections.get("experiences", "")
    languages_text = sections.get("languages", "")
    certifications_text = sections.get("certifications", "")
    projects_text = sections.get("projects", "")
    full_cv_text = " ".join(
        [
            profile_text,
            skills_text,
            formation_text,
            experience_text,
            languages_text,
            certifications_text,
            projects_text,
        ]
    )

    criterion_score_map = {
        "offer": _score_text_match(offer_reference_text, full_cv_text),
        "profile": _score_text_match(offer_reference_text, profile_text),
        "skills": _score_text_match(offer_reference_text, skills_text),
        "formation": _score_text_match(offer_reference_text, formation_text),
        "education": _score_text_match(offer_reference_text, formation_text),
        "experience": _score_text_match(offer_reference_text, experience_text),
        "experiences": _score_text_match(offer_reference_text, experience_text),
        "languages": _score_text_match(offer_reference_text, languages_text),
        "certifications": _score_text_match(offer_reference_text, certifications_text),
        "projects": _score_text_match(offer_reference_text, projects_text),
    }

    criterion_content_map = {
        "offer": full_cv_text,
        "profile": profile_text,
        "skills": skills_text,
        "formation": formation_text,
        "education": formation_text,
        "experience": experience_text,
        "experiences": experience_text,
        "languages": languages_text,
        "certifications": certifications_text,
        "projects": projects_text,
    }

    selected = criteria or DIAGNOSTIC_DEFAULT_CRITERIA
    selected_scores = [criterion_score_map.get(criterion, 0.0) for criterion in selected]
    total_score = round(sum(selected_scores) / max(len(selected_scores), 1), 2)

    score_summary = {
        "score_offer": criterion_score_map.get("offer", 0.0),
        "score_profile": criterion_score_map.get("profile", 0.0),
        "score_skills": criterion_score_map.get("skills", 0.0),
        "score_formation": criterion_score_map.get("formation", criterion_score_map.get("education", 0.0)),
        "score_experience": criterion_score_map.get("experience", criterion_score_map.get("experiences", 0.0)),
        "score_languages": criterion_score_map.get("languages", 0.0),
        "score_certifications": criterion_score_map.get("certifications", 0.0),
        "total_score": total_score,
    }

    return score_summary, criterion_content_map, criterion_score_map


async def _save_file(upload: UploadFile, label: str) -> tuple[str, str]:
    """Save an UploadFile to disk and return (file_url, file_name)."""
    if upload.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"{label}: type de fichier '{upload.content_type}' non autorisé.",
        )
    contents = await upload.read()
    if len(contents) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=400, detail=f"{label}: fichier trop volumineux (max 10 Mo).")
    ext = os.path.splitext(upload.filename or "file")[1] or ".bin"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, unique_name)
    with open(dest, "wb") as f:
        f.write(contents)
    return f"/uploads/{unique_name}", upload.filename or unique_name


# CRUD for candidatures
@router.post("/", response_model=schemas.CandidatureResponse)
async def create_candidature(
    offer_id: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    phone: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    date_naissance: Optional[str] = Form(None),
    cv: Optional[UploadFile] = File(None),
    cover_letter: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    new = models.offer.Candidature(
        offer_id=offer_id,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        email=email,
        date_naissance=datetime.strptime(date_naissance, "%Y-%m-%d").date() if date_naissance else None,
    )
    db.add(new)
    db.flush()  # get new.id before committing

    # Save CV attachment
    if cv and cv.filename:
        file_url, file_name = await _save_file(cv, "CV")
        db.add(models.offer.Attachment(
            candidature_id=new.id,
            file_name=file_name,
            file_url=file_url,
            file_type="cv",
        ))

    # Save cover letter attachment
    if cover_letter and cover_letter.filename:
        file_url, file_name = await _save_file(cover_letter, "Lettre de motivation")
        db.add(models.offer.Attachment(
            candidature_id=new.id,
            file_name=file_name,
            file_url=file_url,
            file_type="lettre_motivation",
        ))

    db.commit()
    db.refresh(new)
    return schemas.CandidatureResponse(data=candidature_to_dto(new))


@router.get(
    "/diagnostic/offers",
    response_model=schemas.DiagnosticOffersResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_list_offers(db: Session = Depends(get_db)):
    offers = (
        db.query(models.offer.Offer)
        .filter(models.offer.Offer.is_deleted == False)
        .order_by(models.offer.Offer.date_creation.desc())
        .all()
    )
    return schemas.DiagnosticOffersResponse(
        data=[schemas.DiagnosticOfferItem(id=o.id, title=o.title) for o in offers]
    )


@router.get(
    "/diagnostic/offers/{offer_id}/candidatures",
    response_model=schemas.DiagnosticCandidaturesResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_list_candidatures_for_offer(offer_id: str, db: Session = Depends(get_db)):
    items = (
        db.query(models.offer.Candidature)
        .filter(
            models.offer.Candidature.offer_id == offer_id,
            models.offer.Candidature.is_deleted == False,
        )
        .order_by(models.offer.Candidature.created_at.desc())
        .all()
    )
    return schemas.DiagnosticCandidaturesResponse(
        data=[
            schemas.DiagnosticCandidatureItem(
                id=c.id,
                full_name=f"{c.first_name} {c.last_name}".strip(),
                email=c.email,
                status=c.status.value if c.status else "en_cours",
                created_at=c.created_at,
            )
            for c in items
        ]
    )


@router.get(
    "/calendar/interviews",
    response_model=schemas.InterviewCalendarResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_interview_calendar_events(db: Session = Depends(get_db)):
    from app.models.offer import CandidatureStatusEnum

    items = (
        db.query(models.offer.Candidature, models.offer.Offer)
        .join(models.offer.Offer, models.offer.Offer.id == models.offer.Candidature.offer_id)
        .filter(
            models.offer.Candidature.is_deleted == False,
            models.offer.Offer.is_deleted == False,
            models.offer.Candidature.status.in_([CandidatureStatusEnum.accepter, CandidatureStatusEnum.entretien]),
            models.offer.Candidature.interview_date.isnot(None),
        )
        .order_by(models.offer.Candidature.interview_date.asc())
        .all()
    )

    events = []
    for cand, offer in items:
        start = cand.interview_date
        end = start + timedelta(hours=1)
        events.append(
            schemas.InterviewCalendarEvent(
                id=cand.id,
                candidature_id=cand.id,
                offer_id=offer.id,
                offer_title=offer.title,
                candidate_name=f"{cand.first_name} {cand.last_name}".strip(),
                candidate_email=cand.email,
                start=start,
                end=end,
                status=cand.status.value if cand.status else "accepte",
            )
        )

    return schemas.InterviewCalendarResponse(data=events)


@router.get(
    "/me",
    response_model=schemas.MyCandidaturesResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_my_candidatures(
    current_user: models.user.User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(models.offer.Candidature, models.offer.Offer)
        .join(models.offer.Offer, models.offer.Offer.id == models.offer.Candidature.offer_id)
        .filter(
            models.offer.Candidature.is_deleted == False,
            models.offer.Offer.is_deleted == False,
            models.offer.Candidature.email == current_user.email,
        )
        .order_by(models.offer.Candidature.created_at.desc())
        .all()
    )

    return schemas.MyCandidaturesResponse(
        data=[
            schemas.MyCandidatureItem(
                id=c.id,
                offer_id=o.id,
                offer_title=o.title,
                status=c.status.value if c.status else "en_cours",
                interview_date=c.interview_date,
                created_at=c.created_at,
            )
            for c, o in items
        ]
    )


@router.post(
    "/diagnostic/compare",
    response_model=schemas.DiagnosticCompareResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_compare_candidatures(body: schemas.DiagnosticCompareRequest, db: Session = Depends(get_db)):
    offer = (
        db.query(models.offer.Offer)
        .filter(
            models.offer.Offer.id == body.offer_id,
            models.offer.Offer.is_deleted == False,
        )
        .first()
    )
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    if not body.candidature_ids:
        raise HTTPException(status_code=422, detail="At least one candidature must be selected")

    candidatures = (
        db.query(models.offer.Candidature)
        .filter(
            models.offer.Candidature.id.in_(body.candidature_ids),
            models.offer.Candidature.offer_id == body.offer_id,
            models.offer.Candidature.is_deleted == False,
        )
        .all()
    )

    if not candidatures:
        raise HTTPException(status_code=404, detail="No matching candidatures found")

    attachments = (
        db.query(models.offer.Attachment)
        .filter(
            models.offer.Attachment.candidature_id.in_([c.id for c in candidatures]),
            models.offer.Attachment.file_type == "cv",
            models.offer.Attachment.is_deleted == False,
        )
        .order_by(models.offer.Attachment.uploaded_at.desc())
        .all()
    )

    cv_map: dict[str, str] = {}
    for att in attachments:
        if att.candidature_id not in cv_map:
            cv_map[att.candidature_id] = att.file_url

    offer_reference_text = _build_offer_reference_text(offer)
    criteria = body.criteria or DIAGNOSTIC_DEFAULT_CRITERIA

    results = []
    for c in candidatures:
        sections = {}
        file_url = cv_map.get(c.id)
        if file_url:
            filepath = os.path.join(UPLOAD_DIR, os.path.basename(file_url))
            if os.path.exists(filepath):
                sections = parse_cv(filepath)

        scores, criterion_content_map, criterion_score_map = _compute_diagnostic_scores(criteria, offer_reference_text, sections)

        criteria_details = []
        for criterion in criteria:
            criteria_details.append(
                {
                    "key": criterion,
                    "score": round(criterion_score_map.get(criterion, 0.0), 2),
                    "content": criterion_content_map.get(criterion, "") or "",
                }
            )

        results.append(
            schemas.DiagnosticCompareRow(
                candidature_id=c.id,
                full_name=f"{c.first_name} {c.last_name}".strip(),
                email=c.email,
                score_offer=scores["score_offer"],
                score_profile=scores["score_profile"],
                score_skills=scores["score_skills"],
                score_formation=scores["score_formation"],
                score_experience=scores["score_experience"],
                score_languages=scores["score_languages"],
                score_certifications=scores["score_certifications"],
                total_score=scores["total_score"],
                criteria_details=criteria_details,
            )
        )

    results.sort(key=lambda item: item.total_score, reverse=True)

    return schemas.DiagnosticCompareResponse(
        offer_id=offer.id,
        offer_title=offer.title,
        criteria=criteria,
        results=results,
    )

@router.get("/export", dependencies=[Depends(auth_service.get_current_user)])
def export_candidatures_excel(offer_id: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(models.offer.Candidature).filter(models.offer.Candidature.is_deleted == False)
    if offer_id:
        query = query.filter(models.offer.Candidature.offer_id == offer_id)
    items = query.order_by(models.offer.Candidature.created_at.desc()).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Candidatures"

    # Header style
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1B4F72", end_color="1B4F72", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center")

    headers = ["Prénom", "Nom", "Email", "Téléphone", "Date de naissance", "Date de candidature"]
    col_widths = [18, 18, 30, 18, 18, 22]

    for col_idx, (header, width) in enumerate(zip(headers, col_widths), start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width

    ws.row_dimensions[1].height = 20

    # Data rows
    for row_idx, c in enumerate(items, start=2):
        ws.cell(row=row_idx, column=1, value=c.first_name)
        ws.cell(row=row_idx, column=2, value=c.last_name)
        ws.cell(row=row_idx, column=3, value=c.email or "")
        ws.cell(row=row_idx, column=4, value=c.phone or "")
        ws.cell(row=row_idx, column=5, value=c.date_naissance.strftime("%Y-%m-%d") if c.date_naissance else "")
        ws.cell(row=row_idx, column=6, value=c.created_at.strftime("%Y-%m-%d %H:%M") if c.created_at else "")

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)

    filename = f"candidatures_{offer_id or 'all'}.xlsx"
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@router.get("/export-cv-details", dependencies=[Depends(auth_service.get_current_user)])
def export_cv_details_excel(offer_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Export one row per candidature with parsed CV sections as columns."""
    query = (
        db.query(models.offer.Candidature)
        .filter(models.offer.Candidature.is_deleted == False)
    )
    if offer_id:
        query = query.filter(models.offer.Candidature.offer_id == offer_id)
    items = query.order_by(models.offer.Candidature.created_at.desc()).all()

    # Build attachment map: candidature_id -> cv file_url
    cand_ids = [c.id for c in items]
    cv_attachments = (
        db.query(models.offer.Attachment)
        .filter(
            models.offer.Attachment.candidature_id.in_(cand_ids),
            models.offer.Attachment.file_type == "cv",
            models.offer.Attachment.is_deleted == False,
        )
        .all()
    )
    cv_map = {a.candidature_id: a.file_url for a in cv_attachments}

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CV Details"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1A5276", end_color="1A5276", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell_align = Alignment(vertical="top", wrap_text=True)

    headers = [
        "Pr\u00e9nom", "Nom", "Email", "T\u00e9l\u00e9phone",
        "Profil", "Comp\u00e9tences", "Projets",
        "Formation", "Exp\u00e9riences", "Certifications", "Langues",
    ]
    col_widths = [16, 16, 28, 16, 40, 40, 40, 40, 40, 35, 25]

    for col_idx, (header, width) in enumerate(zip(headers, col_widths), start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width
    ws.row_dimensions[1].height = 25

    for row_idx, c in enumerate(items, start=2):
        file_url = cv_map.get(c.id, "")
        sections: dict = {}
        if file_url:
            filepath = os.path.join(UPLOAD_DIR, os.path.basename(file_url))
            if os.path.exists(filepath):
                sections = parse_cv(filepath)

        row_data = [
            c.first_name,
            c.last_name,
            c.email or "",
            c.phone or "",
            sections.get("profile", ""),
            sections.get("skills", ""),
            sections.get("projects", ""),
            sections.get("education", ""),
            sections.get("experiences", ""),
            sections.get("certifications", ""),
            sections.get("languages", ""),
        ]
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = cell_align
        ws.row_dimensions[row_idx].height = 80

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)

    filename_out = f"cv_details_{offer_id or 'all'}.xlsx"
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename_out}"'},
    )


@router.patch(
    "/{candidature_id}/status",
    response_model=schemas.CandidatureResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_candidature_status(
    candidature_id: str,
    body: schemas.CandidatureStatusUpdate,
    db: Session = Depends(get_db),
):
    """Update candidature status (en_cours / accepte / refuse) with optional email notification."""
    cand = (
        db.query(models.offer.Candidature)
        .filter(
            models.offer.Candidature.id == candidature_id,
            models.offer.Candidature.is_deleted == False,
        )
        .first()
    )
    if not cand:
        raise HTTPException(status_code=404, detail="Candidature not found")

    allowed = {"en_cours", "accepte", "refuse"}
    if body.status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Status must be one of {allowed}",
        )

    from app.models.offer import CandidatureStatusEnum
    cand.status = CandidatureStatusEnum(body.status)
    cand.interview_date = body.interview_date

    db.add(cand)
    db.commit()
    db.refresh(cand)

    # Send email notification if requested
    if body.send_email and cand.email and body.status in {"accepte", "refuse"}:
        candidate_name = f"{cand.first_name} {cand.last_name}"
        send_decision_email(
            to=cand.email,
            candidate_name=candidate_name,
            status=body.status,
            interview_date=body.interview_date,
        )

    return schemas.CandidatureResponse(data=candidature_to_dto(cand))


@router.get("/{candidature_id}", response_model=schemas.CandidatureResponse)
def read_candidature(candidature_id: str, db: Session = Depends(get_db)):
    cand = (
        db.query(models.offer.Candidature)
        .filter(models.offer.Candidature.id == candidature_id, models.offer.Candidature.is_deleted == False)
        .first()
    )
    if not cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    return schemas.CandidatureResponse(data=candidature_to_dto(cand))

@router.put("/{candidature_id}", response_model=schemas.CandidatureResponse, dependencies=[Depends(auth_service.get_current_user)])
def update_candidature(candidature_id: str, c: schemas.CandidatureCreate, db: Session = Depends(get_db)):
    cand = (
        db.query(models.offer.Candidature)
        .filter(models.offer.Candidature.id == candidature_id, models.offer.Candidature.is_deleted == False)
        .first()
    )
    if not cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    cand.offer_id = c.offer_id
    cand.first_name = c.first_name
    cand.last_name = c.last_name
    cand.phone = c.phone
    cand.email = c.email
    cand.date_naissance = c.date_naissance if c.date_naissance else cand.date_naissance
    db.add(cand)
    db.commit()
    db.refresh(cand)
    return schemas.CandidatureResponse(data=candidature_to_dto(cand))

@router.delete("/{candidature_id}", response_model=schemas.CandidatureResponse, dependencies=[Depends(auth_service.get_current_user)])
def delete_candidature(candidature_id: str, db: Session = Depends(get_db)):
    cand = (
        db.query(models.offer.Candidature)
        .filter(models.offer.Candidature.id == candidature_id, models.offer.Candidature.is_deleted == False)
        .first()
    )
    if not cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    cand.is_deleted = True
    cand.date_deleted = datetime.utcnow()
    try:
        current = auth_service.get_current_user()
        cand.deleted_by = current.id
    except Exception:
        pass
    db.add(cand)
    db.commit()
    db.refresh(cand)
    return schemas.CandidatureResponse(data=candidature_to_dto(cand))


@router.get("/", response_model=schemas.CandidaturesPageResponse, dependencies=[Depends(auth_service.get_current_user)])
def list_candidatures(
    offer_id: Optional[str] = None,
    search: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
):
    query = db.query(models.offer.Candidature).filter(models.offer.Candidature.is_deleted == False)

    if offer_id:
        query = query.filter(models.offer.Candidature.offer_id == offer_id)

    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            models.offer.Candidature.first_name.ilike(like)
            | models.offer.Candidature.last_name.ilike(like)
        )

    if status:
        from app.models.offer import CandidatureStatusEnum
        try:
            query = query.filter(models.offer.Candidature.status == CandidatureStatusEnum(status))
        except ValueError:
            pass

    if date_from:
        try:
            df = datetime.strptime(date_from, "%Y-%m-%d")
            query = query.filter(models.offer.Candidature.created_at >= df)
        except ValueError:
            pass

    if date_to:
        try:
            dt = datetime.strptime(date_to, "%Y-%m-%d")
            # include the whole day
            from datetime import timedelta
            query = query.filter(models.offer.Candidature.created_at < dt + timedelta(days=1))
        except ValueError:
            pass

    total = query.count()
    total_pages = max(1, -(-total // page_size))  # ceiling division
    items = (
        query
        .order_by(models.offer.Candidature.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return schemas.CandidaturesPageResponse(
        data=[candidature_to_dto(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )

# attachments
@router.post("/{candidature_id}/attachments", response_model=schemas.AttachmentResponse)
def create_attachment(candidature_id: str, a: schemas.AttachmentCreate, db: Session = Depends(get_db)):
    # ensure candidature exists
    cand = db.query(models.offer.Candidature).filter(models.offer.Candidature.id == candidature_id, models.offer.Candidature.is_deleted == False).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    new = models.offer.Attachment(
        candidature_id=candidature_id,
        file_name=a.file_name,
        file_url=a.file_url,
        file_type=a.file_type,
    )
    db.add(new)
    db.commit()
    db.refresh(new)
    return schemas.AttachmentResponse(data=attachment_to_dto(new))

@router.get("/{candidature_id}/attachments", response_model=schemas.AttachmentsListResponse)
def list_attachments(candidature_id: str, db: Session = Depends(get_db)):
    items = (
        db.query(models.offer.Attachment)
        .filter(models.offer.Attachment.candidature_id == candidature_id, models.offer.Attachment.is_deleted == False)
        .all()
    )
    return schemas.AttachmentsListResponse(data=[attachment_to_dto(i) for i in items])

@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: str, db: Session = Depends(get_db)):
    att = (
        db.query(models.offer.Attachment)
        .filter(models.offer.Attachment.id == attachment_id, models.offer.Attachment.is_deleted == False)
        .first()
    )
    if not att:
        raise HTTPException(status_code=404, detail="Attachment not found")
    file_path = os.path.join(UPLOAD_DIR, os.path.basename(att.file_url))
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(
        path=file_path,
        filename=att.file_name,
        media_type="application/octet-stream",
    )


@router.delete("/attachments/{attachment_id}", response_model=schemas.AttachmentResponse, dependencies=[Depends(auth_service.get_current_user)])
def delete_attachment(attachment_id: str, db: Session = Depends(get_db)):
    att = (
        db.query(models.offer.Attachment)
        .filter(models.offer.Attachment.id == attachment_id, models.offer.Attachment.is_deleted == False)
        .first()
    )
    if not att:
        raise HTTPException(status_code=404, detail="Attachment not found")
    att.is_deleted = True
    att.date_deleted = datetime.utcnow()
    try:
        current = auth_service.get_current_user()
        att.deleted_by = current.id
    except Exception:
        pass
    db.add(att)
    db.commit()
    db.refresh(att)
    return schemas.AttachmentResponse(data=attachment_to_dto(att))
