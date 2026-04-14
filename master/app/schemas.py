from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MediaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    sha256: str
    mime: str
    size: int
    duration_s: float | None
    uploaded_at: datetime


class PlaylistItemIn(BaseModel):
    media_id: int
    duration_s: float = 10.0


class PlaylistItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    media_id: int
    position: int
    duration_s: float


class PlaylistCreate(BaseModel):
    name: str


class PlaylistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    updated_at: datetime
    items: list[PlaylistItemOut] = []


class PlaylistUpdate(BaseModel):
    name: str | None = None
    items: list[PlaylistItemIn] | None = None


class DeviceCreate(BaseModel):
    name: str


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    pairing_code: str | None
    last_seen: datetime | None
    assigned_playlist_id: int | None
    is_master: bool
    notes: str


class DeviceAssign(BaseModel):
    playlist_id: int | None


class DevicePair(BaseModel):
    pairing_code: str


class DevicePairResult(BaseModel):
    device_id: int
    token: str


class HeartbeatIn(BaseModel):
    current_media_id: int | None = None


class SyncMediaRef(BaseModel):
    id: int
    sha256: str
    mime: str
    size: int
    url: str


class SyncManifest(BaseModel):
    etag: str
    playlist_id: int | None
    items: list[PlaylistItemOut]
    media: list[SyncMediaRef]
