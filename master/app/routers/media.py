import mimetypes

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Media
from ..schemas import MediaOut
from ..storage import delete_media_file, media_path, save_stream

router = APIRouter(prefix="/api/media", tags=["media"])

ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp", "video/mp4"}


@router.get("", response_model=list[MediaOut])
def list_media(db: Session = Depends(get_db)):
    return db.query(Media).order_by(Media.uploaded_at.desc()).all()


@router.post("", response_model=MediaOut, status_code=status.HTTP_201_CREATED)
def upload_media(file: UploadFile = File(...), db: Session = Depends(get_db)):
    mime = file.content_type or mimetypes.guess_type(file.filename or "")[0] or ""
    if mime not in ALLOWED_MIMES:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Unsupported type: {mime}. Allowed: {sorted(ALLOWED_MIMES)}",
        )

    digest, size = save_stream(file.file)

    existing = db.query(Media).filter(Media.sha256 == digest).first()
    if existing:
        return existing

    m = Media(
        filename=file.filename or "upload",
        sha256=digest,
        mime=mime,
        size=size,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("/{media_id}/raw")
def get_raw(media_id: int, db: Session = Depends(get_db)):
    m = db.get(Media, media_id)
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return FileResponse(media_path(m.sha256), media_type=m.mime, filename=m.filename)


@router.delete("/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(media_id: int, db: Session = Depends(get_db)):
    m = db.get(Media, media_id)
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    sha = m.sha256
    db.delete(m)
    db.commit()
    # Only unlink the file if no other rows reference it (unique sha256 here, safe).
    delete_media_file(sha)
