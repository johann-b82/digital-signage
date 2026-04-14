import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from ..auth import device_from_token
from ..db import get_db
from ..models import Device, Media, Playlist
from ..schemas import SyncManifest, SyncMediaRef, PlaylistItemOut
from ..storage import media_path

router = APIRouter(prefix="/api/sync", tags=["sync"])


def _manifest_etag(playlist: Playlist | None) -> str:
    if playlist is None:
        return "empty"
    parts = [str(playlist.id), playlist.updated_at.isoformat()]
    for it in playlist.items:
        parts.append(f"{it.id}:{it.position}:{it.media_id}:{it.duration_s}")
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


@router.get("/manifest", response_model=SyncManifest)
def manifest(
    request: Request,
    since: str | None = None,
    device: Device = Depends(device_from_token),
    db: Session = Depends(get_db),
):
    pl = device.assigned_playlist
    etag = _manifest_etag(pl)
    if since == etag:
        raise HTTPException(status.HTTP_304_NOT_MODIFIED)

    items = pl.items if pl else []
    base = str(request.base_url).rstrip("/")
    media_refs = []
    seen = set()
    for it in items:
        if it.media_id in seen:
            continue
        seen.add(it.media_id)
        m = it.media
        media_refs.append(
            SyncMediaRef(
                id=m.id,
                sha256=m.sha256,
                mime=m.mime,
                size=m.size,
                url=f"{base}/api/sync/media/{m.sha256}",
            )
        )

    return SyncManifest(
        etag=etag,
        playlist_id=pl.id if pl else None,
        items=[PlaylistItemOut.model_validate(it) for it in items],
        media=media_refs,
    )


@router.get("/media/{sha256}")
def download_media(
    sha256: str,
    device: Device = Depends(device_from_token),
    db: Session = Depends(get_db),
):
    m = db.query(Media).filter(Media.sha256 == sha256).first()
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    p = media_path(sha256)
    if not p.exists():
        raise HTTPException(status.HTTP_410_GONE, "File missing on server")
    return FileResponse(p, media_type=m.mime, filename=m.filename)
