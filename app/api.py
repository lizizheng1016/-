from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Query, UploadFile

from src.models import SUPPORTED_ARCHES
from src.predict import SUPPORTED_TTA, predict_image


app = FastAPI(title="FER2013 Five-Class Expression API")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/predict")
async def predict(
    file: UploadFile = File(...),
    checkpoint: str = Query(..., description="Path to best_model.pt"),
    arch: str | None = Query(default=None, description=f"One of: {', '.join(SUPPORTED_ARCHES)}"),
    tta: str = Query(default="none", description=f"One of: {', '.join(SUPPORTED_TTA)}"),
) -> dict:
    suffix = Path(file.filename or "image.png").suffix or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        return predict_image(tmp_path, checkpoint, arch, tta=tta)
    finally:
        Path(tmp_path).unlink(missing_ok=True)
