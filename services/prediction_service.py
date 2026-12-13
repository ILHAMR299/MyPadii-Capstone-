"""Reusable EfficientNet rice-leaf image prediction service."""

import threading
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
import timm
import torch


MODEL_ID = "hf-hub:Huyt/rice-leaf-disease-efficientnet-b0"
RICE_GATE_THRESHOLD = 0.35
RICE_GATE_REJECTION_MESSAGE = (
    "Objek tidak dapat dikenali sebagai padi atau gambar kurang jelas. "
    "Kirim foto daun padi yang fokus dan terlihat jelas."
)

_MODEL = None
_TRANSFORM = None
_MODEL_LOCK = threading.Lock()
_INFERENCE_LOCK = threading.Lock()


class RiceGateRejectedError(ValueError):
    """Raised when the disease classifier is not confident enough to accept an image."""


@dataclass(frozen=True)
class Prediction:
    label: str
    confidence: float


def _get_model_and_transform():
    """Load the pretrained model once, safely across worker threads."""
    global _MODEL, _TRANSFORM

    if _MODEL is None or _TRANSFORM is None:
        with _MODEL_LOCK:
            if _MODEL is None or _TRANSFORM is None:
                model = timm.create_model(MODEL_ID, pretrained=True)
                model.eval()
                transform = timm.data.create_transform(
                    **timm.data.resolve_data_config({}, model=model)
                )
                _MODEL = model
                _TRANSFORM = transform

    return _MODEL, _TRANSFORM


def predict_image(image_path: str | Path) -> Prediction:
    """Classify a rice-leaf image with the pretrained disease model."""
    model, transform = _get_model_and_transform()
    with Image.open(image_path) as source:
        image = source.convert("RGB")

    try:
        input_tensor = transform(image).unsqueeze(0)
        with _INFERENCE_LOCK, torch.inference_mode():
            probabilities = torch.softmax(model(input_tensor), dim=1)[0]
            predicted_index = int(probabilities.argmax())
            label = model.pretrained_cfg["label_names"][predicted_index]
            confidence = float(probabilities[predicted_index])
            if confidence < RICE_GATE_THRESHOLD:
                raise RiceGateRejectedError(RICE_GATE_REJECTION_MESSAGE)
    finally:
        image.close()

    return Prediction(label=label, confidence=confidence)
