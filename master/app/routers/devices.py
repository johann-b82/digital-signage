from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import (
    device_from_token,
    generate_pairing_code,
    generate_token,
    hash_token,
)
from ..db import get_db
from ..models import Device, Playlist
from ..schemas import (
    DeviceAssign,
    DeviceCreate,
    DeviceOut,
    DevicePair,
    DevicePairResult,
    HeartbeatIn,
)

router = APIRouter(prefix="/api/devices", tags=["devices"])


@router.get("", response_model=list[DeviceOut])
def list_devices(db: Session = Depends(get_db)):
    return db.query(Device).order_by(Device.created_at).all()


@router.post("", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate, db: Session = Depends(get_db)):
    """Admin creates a device slot and gets a pairing code to enter on the slave."""
    d = Device(
        name=payload.name,
        token_hash="",  # set at pair time
        pairing_code=generate_pairing_code(),
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return d


@router.post("/pair", response_model=DevicePairResult)
def pair_device(payload: DevicePair, db: Session = Depends(get_db)):
    """Called by a slave with its pairing code to obtain a long-lived token."""
    d = db.query(Device).filter(Device.pairing_code == payload.pairing_code).first()
    if not d:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown pairing code")
    if d.token_hash:
        raise HTTPException(status.HTTP_409_CONFLICT, "Device already paired")
    token = generate_token()
    d.token_hash = hash_token(token)
    d.pairing_code = None
    db.commit()
    return DevicePairResult(device_id=d.id, token=token)


@router.post("/{device_id}/assign", response_model=DeviceOut)
def assign_playlist(device_id: int, payload: DeviceAssign, db: Session = Depends(get_db)):
    d = db.get(Device, device_id)
    if not d:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    if payload.playlist_id is not None and not db.get(Playlist, payload.playlist_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown playlist_id")
    d.assigned_playlist_id = payload.playlist_id
    db.commit()
    db.refresh(d)
    return d


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(device_id: int, db: Session = Depends(get_db)):
    d = db.get(Device, device_id)
    if not d:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    db.delete(d)
    db.commit()


@router.post("/heartbeat")
def heartbeat(
    payload: HeartbeatIn,
    device: Device = Depends(device_from_token),
    db: Session = Depends(get_db),
):
    device.last_seen = datetime.utcnow()
    db.commit()
    return {"ok": True}
