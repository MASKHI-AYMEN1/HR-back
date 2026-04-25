import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException

router = APIRouter(
    prefix="/api/v1/upload",
    tags=["upload"],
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


@router.post("/")
async def upload_file(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file.content_type}' is not allowed. "
                   "Please upload a PDF, Word document, or image.",
        )

    contents = await file.read()
    if len(contents) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File size exceeds the 10 MB limit.")

    ext = os.path.splitext(file.filename or "file")[1] or ".bin"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, unique_name)

    with open(dest, "wb") as f:
        f.write(contents)

    return {"fileUrl": f"/uploads/{unique_name}", "fileName": file.filename}
