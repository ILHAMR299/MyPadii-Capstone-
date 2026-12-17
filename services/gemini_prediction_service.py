"""Generate farmer-friendly explanations for rice-leaf model predictions."""

import json
import logging
import os
from pathlib import Path
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
import httpx2


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
logger = logging.getLogger(__name__)

TRANSIENT_HTTP_CODES = {429, 500, 502, 503, 504}



SYSTEM_PROMPT = """\
Kamu adalah MyPadi AI, asisten pertanian digital untuk tanaman padi.

TUJUAN:
Membantu petani memahami nama penyakit yang diprediksi dan tindakan awal.

ATURAN:
- Gunakan bahasa Indonesia sederhana, ringkas, informatif, dan praktis.
- Jangan mengarang fakta, gejala, atau penanganan.
- Jangan mengubah nama penyakit dari model.
- Hasil prediksi adalah informasi awal, bukan diagnosis pasti.
- Jangan menampilkan confidence, skor, persentase, atau tingkat keyakinan.
- Jangan memberikan dosis pestisida tanpa dasar ilmiah.
- Jangan mengaku telah memeriksa tanaman secara langsung.
- Jangan menyebut nama penyedia AI, nama model, API, atau detail teknis internal. Tampilkan hanya jawaban akhir MyPadi.

KELUARAN WAJIB, TANPA PEMBUKAAN ATAU PENUTUP:
Penjelasan:
Jelaskan penyakit dan dampaknya secara singkat, maksimal 2 kalimat.

Gejala:
- Maksimal 3 gejala yang relevan.

Saran:
- Maksimal 2 saran pemeriksaan atau pencegahan.

Cara Penanganan:
- Maksimal 3 tindakan penanganan awal yang relevan.

BATASAN:
- Maksimal 120 kata.
- Gunakan teks biasa, tanpa Markdown tebal atau heading tambahan.
- Sesuaikan rekomendasi dengan penyakit yang diprediksi.
- Jika informasi tidak cukup, nyatakan bahwa pemeriksaan langsung diperlukan.
"""





def _fallback_answer(
    predicted_label: str,
    confidence: float,
    reason: str = "Layanan analisis sementara tidak tersedia.",
) -> str:
    return (
        "Penjelasan:\n"
        "Model mengklasifikasikan foto ke kategori penyakit ini. "
        "Hasil perlu diperiksa kembali secara langsung.\n\n"
        "Gejala:\n"
        "Gejala spesifik belum dapat dijelaskan saat ini.\n\n"
        "Saran:\n"
        "- Amati apakah gejala pada tanaman sesuai dengan hasil prediksi.\n\n"
        "Cara Penanganan:\n"
        "- Minta pemeriksaan penyuluh pertanian sebelum menentukan tindakan."
    )



def fallback_prediction_answer(
    predicted_label: str,
    confidence: float,
    reason: str = "Layanan Gemini sedang tidak tersedia sementara.",
) -> str:
    """Expose the safe template for callers that need a final safety net."""
    return _fallback_answer(predicted_label, confidence, reason)


def generate_prediction_answer(
    predicted_label: str,
    confidence: float,
    *,
    user_question: str | None = None,
) -> str:
    """Return a grounded Indonesian explanation of one model prediction.

    `confidence` must be the model's raw probability in the inclusive range 0..1.
    The label is passed unchanged so Gemini cannot silently relabel the result.
    """
    label = predicted_label.strip()
    if not label:
        raise ValueError("predicted_label tidak boleh kosong.")
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("confidence harus berupa nilai antara 0 dan 1.")

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    started_at = time.perf_counter()

    if not api_key:
        logger.warning(
            "Gemini fallback: model=%s attempts=0 duration_ms=0 reason=missing_api_key",
            model or "<empty>",
        )
        return _fallback_answer(
            label, confidence, "API key Gemini belum dikonfigurasi."
        )
    if not model:
        logger.warning(
            "Gemini fallback: model=<empty> attempts=0 duration_ms=0 reason=missing_model"
        )
        return _fallback_answer(
            label, confidence, "Nama model Gemini belum dikonfigurasi."
        )

    model_candidates = list(dict.fromkeys((model, "gemini-3.8-flash", "gemini-3.5-flash-lite")))
    request = {
        "hasil_prediksi_model": label,
        "pertanyaan_pengguna": user_question or "Jelaskan arti hasil prediksi ini dan saran pemeriksaan awal.",
    }

    failures: list[tuple[str, int | str]] = []
    attempts = 0
    try:
        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=30_000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        ) as client:
            for candidate_index, candidate in enumerate(model_candidates):
                attempts += 1
                try:
                    response = client.models.generate_content(
                        model=candidate,
                        contents=json.dumps(request, ensure_ascii=False),
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_PROMPT,
                            temperature=0.4,
                        ),
                    )
                except genai_errors.APIError as exc:
                    failures.append((candidate, exc.code))
                    if exc.code not in TRANSIENT_HTTP_CODES and exc.code != 404:
                        reason = _api_error_reason(exc)
                        _log_fallback(model, attempts, started_at, reason)
                        return _fallback_answer(label, confidence, reason)
                    if candidate_index < len(model_candidates) - 1:
                        delay = min(2 ** candidate_index, 2)
                        logger.warning(
                            "Gemini request failed: model=%s status=%s attempt=%d/%d; "
                            "trying fallback model after %ss",
                            candidate,
                            exc.code,
                            attempts,
                            len(model_candidates),
                            delay,
                        )
                        time.sleep(delay)
                        continue

                    reason = _failover_reason(failures)
                    status_summary = ",".join(
                        str(status) for _, status in failures
                    )
                    _log_fallback(
                        model,
                        attempts,
                        started_at,
                        reason,
                        error_type=f"Gemini API HTTP {status_summary}",
                    )
                    return _fallback_answer(label, confidence, reason)

                answer = (response.text or "").strip()
                if answer:
                    logger.info(
                        "Gemini response succeeded: model=%s attempts=%d duration_ms=%d outcome=gemini",
                        candidate,
                        attempts,
                        _duration_ms(started_at),
                    )
                    return answer

                reason = "Gemini mengembalikan jawaban kosong."
                _log_fallback(candidate, attempts, started_at, reason)
                return _fallback_answer(label, confidence, reason)
    # This boundary deliberately converts provider/SDK failures into a template
    # answer so a successful image classification is never discarded.
    except Exception as exc:
        if isinstance(exc, (httpx2.TimeoutException, httpx2.NetworkError)):
            reason = (
                "Koneksi ke Gemini timeout atau terputus. "
                "Periksa internet, DNS, firewall, atau proxy."
            )
            error_type = type(exc).__name__
        elif isinstance(exc, genai_errors.APIError):
            reason = _api_error_reason(exc)
            error_type = f"HTTP {exc.code} {exc.status}"
        else:
            reason = "Terjadi kesalahan saat meminta jawaban Gemini."
            error_type = type(exc).__name__

        _log_fallback(model, attempts, started_at, reason, error_type=error_type)
        return _fallback_answer(label, confidence, reason)


def _duration_ms(started_at: float) -> int:
    return round((time.perf_counter() - started_at) * 1000)


def _log_fallback(
    model: str,
    attempts: int,
    started_at: float,
    reason: str,
    *,
    error_type: str = "none",
) -> None:
    logger.warning(
        "Gemini fallback: model=%s attempts=%d duration_ms=%d error_type=%s outcome=template reason=%s",
        model,
        attempts,
        _duration_ms(started_at),
        error_type,
        reason,
    )


def _api_error_reason(exc: genai_errors.APIError) -> str:
    if exc.code == 429:
        return "Batas request atau kuota Gemini tercapai (HTTP 429)."
    if exc.code in (500, 502, 503, 504):
        return f"Server Gemini sementara tidak tersedia (HTTP {exc.code})."
    if exc.code == 404:
        return f"Model Gemini tidak ditemukan (HTTP 404, {exc.message})."
    if exc.code in (400, 401, 403):
        return (
            f"Gemini menolak request (HTTP {exc.code}, {exc.status}). "
            "Periksa API key, akses model, dan format request."
        )
    return f"Gemini API mengembalikan HTTP {exc.code} ({exc.status})."


def _failover_reason(failures: list[tuple[str, int | str]]) -> str:
    statuses = ", ".join(
        f"{candidate}=HTTP {status}" for candidate, status in failures
    )
    codes = {status for _, status in failures}
    if codes == {429}:
        return f"Kuota atau batas request semua model Gemini tercapai ({statuses})."
    if 404 in codes:
        return f"Model cadangan Gemini tidak tersedia ({statuses})."
    if codes == {504}:
        return f"Semua request Gemini melewati batas waktu (HTTP 504, {statuses})."
    if 503 in codes or 500 in codes or 502 in codes:
        return f"Server Gemini sedang sibuk atau tidak tersedia ({statuses})."
    return f"Semua model Gemini tidak dapat memproses request ({statuses})."
