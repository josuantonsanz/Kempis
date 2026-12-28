"""Hashing SHA-256 de archivos, calculado en streaming."""

from __future__ import annotations

from pathlib import Path

CHUNK_SIZE = 1024 * 1024  # 1 MiB


def sha256_file(path: Path, chunk_size: int = CHUNK_SIZE) -> str:
    """Devuelve el SHA-256 en hexadecimal minúsculas del archivo `path`."""
    import hashlib

    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    """SHA-256 de una cadena UTF-8 (útil para prompts/esquemas)."""
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()
