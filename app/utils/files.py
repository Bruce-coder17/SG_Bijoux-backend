"""Utilidades para guardar archivos subidos por los clientes."""

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

PAYMENT_PROOFS_DIR = Path("uploads/payment_proofs")
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "application/pdf": ".pdf",
}
MAX_PROOF_BYTES = 5 * 1024 * 1024


async def save_payment_proof(file: UploadFile) -> str:
    """Valida tipo y tamaño del soporte y lo guarda con un nombre aleatorio."""
    extension = ALLOWED_CONTENT_TYPES.get(file.content_type or "")
    if extension is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se permiten archivos JPG, PNG o PDF.",
        )

    content = await file.read(MAX_PROOF_BYTES + 1)
    if len(content) > MAX_PROOF_BYTES:
        raise HTTPException(
            status_code=413,
            detail="El archivo supera el máximo de 5 MB.",
        )

    PAYMENT_PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    destination = PAYMENT_PROOFS_DIR / f"{uuid.uuid4().hex}{extension}"
    destination.write_bytes(content)
    return str(destination)