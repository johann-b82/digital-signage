from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Media, Playlist, PlaylistItem
from ..schemas import PlaylistCreate, PlaylistOut, PlaylistUpdate

router = APIRouter(prefix="/api/playlists", tags=["playlists"])


@router.get("", response_model=list[PlaylistOut])
def list_playlists(db: Session = Depends(get_db)):
    return db.query(Playlist).order_by(Playlist.name).all()


@router.post("", response_model=PlaylistOut, status_code=status.HTTP_201_CREATED)
def create_playlist(payload: PlaylistCreate, db: Session = Depends(get_db)):
    p = Playlist(name=payload.name)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.get("/{playlist_id}", response_model=PlaylistOut)
def get_playlist(playlist_id: int, db: Session = Depends(get_db)):
    p = db.get(Playlist, playlist_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return p


@router.put("/{playlist_id}", response_model=PlaylistOut)
def update_playlist(playlist_id: int, payload: PlaylistUpdate, db: Session = Depends(get_db)):
    p = db.get(Playlist, playlist_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    if payload.name is not None:
        p.name = payload.name
    if payload.items is not None:
        # Replace items wholesale — simpler than diffing for M1.
        for old in list(p.items):
            db.delete(old)
        for pos, item in enumerate(payload.items):
            if not db.get(Media, item.media_id):
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, f"media_id {item.media_id} not found"
                )
            db.add(
                PlaylistItem(
                    playlist_id=p.id,
                    media_id=item.media_id,
                    position=pos,
                    duration_s=item.duration_s,
                )
            )
    db.commit()
    db.refresh(p)
    return p


@router.delete("/{playlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_playlist(playlist_id: int, db: Session = Depends(get_db)):
    p = db.get(Playlist, playlist_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    db.delete(p)
    db.commit()
