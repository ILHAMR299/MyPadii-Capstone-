"""Sarox Plangton 2.0 — plant health inference with ONNX Runtime (CPU only, no PyTorch).

load_model() → load_image() → preprocess_image() → predict() → format_prediction()
predict_image(source)            one photo  → crop, organ, condition, calibrated confidence, conformal set, status
assess_plant([src1, src2, ...])  several photos of ONE plant (leaf, stem, fruit, ...) → combined plant-level view

The model reports which TRAINED class a photo resembles. It never gives treatment or pesticide advice.
"""
from __future__ import annotations

import io
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

MODEL_DIR = Path(__file__).resolve().parent
MAX_IMAGE_PIXELS = 40_000_000
MAX_ASPECT_RATIO = 20.0   # the shorter side is resized to 256, so a 1×100000 strip would need a multi-GB resize
_BILINEAR = getattr(Image, "Resampling", Image).BILINEAR
ImageSource = Union[str, os.PathLike, bytes, bytearray, Image.Image]
UNCERTAIN_MESSAGE = "Sarox Plangton could not confidently identify this photo."
UNKNOWN_MESSAGE = "This photo does not look like any plant part the model was trained on."


class InvalidImageError(ValueError):
    """The input could not be decoded as an image (map to HTTP 400 in an API)."""


@dataclass
class SaroxModel:
    session: ort.InferenceSession
    input_name: str
    classes: List[Dict[str, Any]]
    resize_size: int
    crop_size: int
    mean: np.ndarray
    std: np.ndarray
    temperature: float
    abstain_threshold: float
    energy_threshold: float
    conformal_threshold: float
    top_k: int
    version: str
    crops: List[str]
    organs: List[str]


def load_model(model_dir: Union[str, os.PathLike] = MODEL_DIR, onnx_file: Optional[str] = None,
               num_threads: Optional[int] = None) -> SaroxModel:
    model_dir = Path(model_dir)
    cfg = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
    opts = ort.SessionOptions()
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    if num_threads:
        opts.intra_op_num_threads = int(num_threads)
    path = model_dir / (onnx_file or cfg["onnx"]["file"])
    session = ort.InferenceSession(str(path), sess_options=opts, providers=["CPUExecutionProvider"])
    pre, cal = cfg["preprocessing"], cfg["calibration"]
    classes = cfg["classes"]
    return SaroxModel(session=session, input_name=session.get_inputs()[0].name, classes=classes,
                      resize_size=int(pre["resize_size"]), crop_size=int(pre["crop_size"]),
                      mean=np.asarray(pre["mean"], dtype=np.float32), std=np.asarray(pre["std"], dtype=np.float32),
                      temperature=float(cal["temperature"]),
                      abstain_threshold=float(os.environ.get("SAROX_ABSTAIN_THRESHOLD", cal["abstain_threshold"])),
                      energy_threshold=float(cal["energy_threshold"]),
                      conformal_threshold=float(cal["conformal_prob_threshold"]), top_k=int(cfg.get("top_k", 3)),
                      version=str(cfg.get("model_version", "unknown")),
                      crops=sorted({c["crop"] for c in classes}), organs=list(cfg["organs"]))


def to_rgb(img: Image.Image) -> Image.Image:
    """EXIF orientation + RGB (transparent pixels → white). Identical to the training notebook."""
    try:
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(bg, rgba).convert("RGB")
    return img.convert("RGB")


def _check_size(width: int, height: int) -> None:
    if width < 1 or height < 1:
        raise InvalidImageError("Could not read the image. It has no pixels.")
    if width * height > MAX_IMAGE_PIXELS:
        raise InvalidImageError(f"Image is too large ({width}x{height} pixels).")
    if max(width, height) > MAX_ASPECT_RATIO * min(width, height):
        raise InvalidImageError(f"The image is too narrow or too wide ({width}x{height} pixels).")


def load_image(source: ImageSource) -> Image.Image:
    try:
        if isinstance(source, Image.Image):
            _check_size(source.width, source.height)
            return to_rgb(source)
        stream = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else source
        with Image.open(stream) as img:
            _check_size(img.width, img.height)
            img.load()
            return to_rgb(img)
    except InvalidImageError:
        raise
    except Exception as exc:
        raise InvalidImageError(f"Could not read the image ({type(exc).__name__}).") from exc


def preprocess_image(image: Image.Image, model: SaroxModel) -> np.ndarray:
    """Shorter side → resize_size (bilinear) → centre crop → [0,1] → normalise → float32 NCHW."""
    w, h = image.size
    if w <= h:
        nw, nh = model.resize_size, int(model.resize_size * h / w)
    else:
        nw, nh = int(model.resize_size * w / h), model.resize_size
    if (nw, nh) != (w, h):
        image = image.resize((nw, nh), resample=_BILINEAR)
    c = model.crop_size
    top, left = int(round((nh - c) / 2.0)), int(round((nw - c) / 2.0))
    arr = np.asarray(image.crop((left, top, left + c, top + c)), dtype=np.float32) / np.float32(255.0)
    arr = (arr - model.mean) / model.std
    return np.ascontiguousarray(arr.transpose(2, 0, 1)[np.newaxis], dtype=np.float32)


def predict(model: SaroxModel, batch: np.ndarray) -> np.ndarray:
    return model.session.run(None, {model.input_name: batch})[0]


def _softmax(z: np.ndarray, t: float) -> np.ndarray:
    z = np.asarray(z, dtype=np.float64) / t
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


def _energy(z: np.ndarray, t: float) -> float:
    z = np.asarray(z, dtype=np.float64) / t
    m = z.max()
    return float(-t * (m + np.log(np.exp(z - m).sum())))


def _marginal(p: np.ndarray, model: SaroxModel, key: str, names: Sequence[str]) -> Dict[str, float]:
    out = {n: 0.0 for n in names}
    for c, pk in zip(model.classes, p):
        out[c[key]] += float(pk)
    return out


def format_prediction(logits: np.ndarray, model: SaroxModel) -> Dict[str, Any]:
    p = _softmax(logits, model.temperature)
    energy = _energy(logits, model.temperature)
    order = np.argsort(-p)
    best = int(order[0])
    top = [{"class": model.classes[i]["id"], "display_name": model.classes[i]["display_name"],
            "confidence": round(float(p[i]), 4)} for i in order[: model.top_k]]
    conformal = [{"class": model.classes[i]["id"], "display_name": model.classes[i]["display_name"],
                  "confidence": round(float(p[i]), 4)} for i in order
                 if p[i] >= model.conformal_threshold and model.classes[i].get("trained", True)][:10]
    crop_p = _marginal(p, model, "crop", model.crops)
    organ_p = _marginal(p, model, "organ", model.organs)
    healthy = float(sum(pk for c, pk in zip(model.classes, p) if c["is_healthy"]))
    result: Dict[str, Any] = {
        "top_predictions": top, "possible_conditions_95": conformal, "energy": round(energy, 3),
        "crop_probabilities": {k: round(v, 4) for k, v in sorted(crop_p.items(), key=lambda kv: -kv[1])[:5]},
        "organ_probabilities": {k: round(v, 4) for k, v in sorted(organ_p.items(), key=lambda kv: -kv[1])},
        "healthy_probability": round(healthy, 4), "confidence": round(float(p[best]), 4),
    }
    if energy > model.energy_threshold:
        result.update(status="unknown", predicted_class=None, message=UNKNOWN_MESSAGE)
    elif p[best] < model.abstain_threshold:
        result.update(status="uncertain", predicted_class=None, message=UNCERTAIN_MESSAGE)
    else:
        info = model.classes[best]
        result.update(status="success", predicted_class=info["id"], display_name=info["display_name"],
                      crop=info["crop"], organ=info["organ"], condition=info["condition"],
                      is_healthy=info["is_healthy"], low_trust_reason=info.get("low_trust_reason"))
    return result


_DEFAULT: Optional[SaroxModel] = None


def get_model() -> SaroxModel:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = load_model()
    return _DEFAULT


def _predict_with_logits(source: ImageSource, model: SaroxModel) -> Dict[str, Any]:
    t0 = time.perf_counter()
    logits = predict(model, preprocess_image(load_image(source), model))[0]
    result = format_prediction(logits, model)
    result["model_version"] = model.version
    result["inference_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
    result["_logits"] = logits.tolist()
    return result


def predict_image(source: ImageSource, model: Optional[SaroxModel] = None) -> Dict[str, Any]:
    """One photo (path, bytes or PIL image) → JSON-serialisable dict."""
    result = _predict_with_logits(source, model or get_model())
    result.pop("_logits")
    return result


def assess_plant(sources: Sequence[ImageSource], model: Optional[SaroxModel] = None) -> Dict[str, Any]:
    """Combine several photos of ONE plant (different organs).
    Crop: product of experts P(c|x1..n) ∝ Π_i P(c|x_i) over photos that passed the unknown-image gate.
    Agreement A = Σ_c Π_i P(c|x_i) (1 = all photos agree on the crop, ≈0 = they look like different crops).
    Conditions: noisy-OR P(d present) = 1 − Π_i (1 − P(d | x_i, crop)). Healthy plant: Π_i P(healthy | x_i, crop)."""
    model = model or get_model()
    per_photo = [_predict_with_logits(s, model) for s in sources]
    logits = [np.asarray(r.pop("_logits")) for r in per_photo]   # internal only: never part of the response
    usable = [i for i, r in enumerate(per_photo) if r["status"] != "unknown"]
    if not usable:
        return {"status": "unknown", "message": UNKNOWN_MESSAGE, "photos": per_photo}
    probs = [_softmax(logits[i], model.temperature) for i in usable]
    crop_m = np.array([[_marginal(p, model, "crop", model.crops)[c] for c in model.crops] for p in probs])
    log_prod = np.log(np.clip(crop_m, 1e-12, 1)).sum(0)
    agreement = float(np.exp(log_prod).sum())
    fused = np.exp(log_prod - log_prod.max())
    fused /= fused.sum()
    crop = model.crops[int(fused.argmax())]
    present: Dict[str, float] = {}
    healthy_all = 1.0
    for p in probs:
        in_crop = np.array([c["crop"] == crop for c in model.classes])
        mass = float(p[in_crop].sum())
        if mass <= 1e-9:
            continue
        cond = p * in_crop / mass
        healthy_all *= float(sum(cond[i] for i, c in enumerate(model.classes) if c["is_healthy"]))
        for i, c in enumerate(model.classes):
            if in_crop[i] and not c["is_healthy"]:
                key = f"{c['crop']}|{c['condition']}"
                present[key] = 1.0 - (1.0 - present.get(key, 0.0)) * (1.0 - float(cond[i]))
    findings = sorted(present.items(), key=lambda kv: -kv[1])[:5]
    return {"status": "success" if agreement >= 0.1 else "inconsistent",
            "message": None if agreement >= 0.1 else "These photos seem to show different crops; check they are of one plant.",
            "crop": crop, "crop_confidence": round(float(fused.max()), 4), "photo_agreement": round(agreement, 4),
            "plant_healthy_probability": round(healthy_all, 4),
            "possible_problems": [{"condition": k, "probability": round(v, 4)} for k, v in findings if v >= 0.05],
            "photos_used": len(usable), "photos_rejected_as_unknown": len(per_photo) - len(usable), "photos": per_photo}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python inference.py photo1.jpg [photo2.jpg ...]")
    out = predict_image(sys.argv[1]) if len(sys.argv) == 2 else assess_plant(sys.argv[1:])
    print(json.dumps(out, indent=2))
