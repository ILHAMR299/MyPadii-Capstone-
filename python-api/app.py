"""HTTP API for MyPadi image predictions."""

import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from services.prediction_service import RiceGateRejectedError, predict_image


app = FastAPI(title="MyPadi Prediction API", version="1.0.0")
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_MB = int(os.getenv("MAX_IMAGE_SIZE_MB", "10"))
MAX_IMAGE_BYTES = MAX_IMAGE_MB * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
async def predict(file: UploadFile = File(...)) -> dict[str, str | float]:
    suffix = Path(file.filename or "image").suffix[:10]
    temp_path: str | None = None
    size = 0
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
            temp_path = temp_file.name
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_IMAGE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Ukuran foto maksimal {MAX_IMAGE_MB} MB.",
                    )
                temp_file.write(chunk)

        try:
            with Image.open(temp_path) as image:
                if image.format not in ALLOWED_FORMATS:
                    raise HTTPException(
                        status_code=422,
                        detail="Format foto harus JPG, PNG, atau WEBP.",
                    )
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise HTTPException(
                        status_code=422,
                        detail="Resolusi foto terlalu besar.",
                    )
                image.verify()
        except HTTPException:
            raise
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise HTTPException(status_code=422, detail="File bukan gambar valid.") from exc

        try:
            result = predict_image(temp_path)
        except RiceGateRejectedError as exc:
            return {"status": "rejected", "message": str(exc)}
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="Model prediksi gagal memproses gambar.",
            ) from exc

        return {
            "status": "accepted",
            "label": result.label,
        }
    finally:
        await file.close()
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)
