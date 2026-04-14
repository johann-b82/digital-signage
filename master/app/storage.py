import hashlib
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO

from .config import settings


def media_path(sha256: str) -> Path:
    # Shard by first 2 chars to avoid huge single dirs on big libraries.
    return settings.media_dir / sha256[:2] / sha256


def save_stream(stream: BinaryIO) -> tuple[str, int]:
    """Stream upload to a temp file, computing sha256 on the fly.

    Returns (sha256, size). Atomically moves into place under media_dir.
    """
    h = hashlib.sha256()
    size = 0
    with NamedTemporaryFile(dir=settings.media_dir, delete=False) as tmp:
        while chunk := stream.read(1024 * 1024):
            tmp.write(chunk)
            h.update(chunk)
            size += len(chunk)
        tmp_path = Path(tmp.name)

    digest = h.hexdigest()
    dest = media_path(digest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        tmp_path.unlink()
    else:
        shutil.move(str(tmp_path), dest)
    return digest, size


def delete_media_file(sha256: str) -> None:
    p = media_path(sha256)
    if p.exists():
        p.unlink()
