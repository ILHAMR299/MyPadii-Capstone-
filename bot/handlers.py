"""Telegram handlers for MyPadi photo analysis."""

import asyncio
import html
import logging
import os
import re
import tempfile
from functools import partial
from pathlib import Path
from datetime import timezone
from zoneinfo import ZoneInfo

from PIL import Image, UnidentifiedImageError
from telegram import Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

from config import MAX_IMAGE_SIZE_BYTES
from services.analysis_storage import save_telegram_analysis
from services.analysis_storage import get_telegram_analysis_history
from services.conversation_storage import (
    get_recent_conversation_messages,
    reset_conversation,
    save_conversation_message,
)
from services.gemini_prediction_service import (
    fallback_prediction_answer,
    generate_prediction_answer,
)
from services.prediction_service import RiceGateRejectedError, Prediction, predict_image
from services.topic_scope import is_in_scope
from services.ollama_service import (
    OllamaError,
    OllamaModelUnavailableError,
    generate_consultation_response,
)
from config import OLLAMA_CONTEXT_MESSAGES


logger = logging.getLogger(__name__)
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_PIXELS = 25_000_000


class InvalidPhotoError(ValueError):
    """Raised when an uploaded photo is not a supported, safe image."""


def validate_photo(path: str | Path) -> None:
    """Validate downloaded image size, format, and dimensions before inference."""
    image_path = Path(path)
    if image_path.stat().st_size > MAX_IMAGE_SIZE_BYTES:
        raise InvalidPhotoError("Ukuran foto melebihi batas yang diizinkan.")

    try:
        with Image.open(image_path) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise InvalidPhotoError(
                    "Format foto tidak didukung. Kirim JPG, PNG, atau WEBP."
                )
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise InvalidPhotoError(
                    "Resolusi foto terlalu besar. Kirim foto dengan resolusi lebih rendah."
                )
            image.verify()
    except InvalidPhotoError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise InvalidPhotoError(
            "File yang dikirim bukan gambar yang valid. Coba kirim ulang foto daun padi."
        ) from exc


def _format_prediction(prediction: Prediction, explanation: str) -> str:
    explanation = _clean_markdown(explanation)
    explanation = re.sub(
        r"(?im)^\s*(?:confidence|tingkat keyakinan)\s*:?.*(?:\n|$)",
        "",
        explanation,
    )
    explanation = re.sub(r"(?im)^\s*Prediksi\s*:\s*.*(?:\n|$)", "", explanation)
    explanation = re.sub(
        r"(?im)^\s*🌾?\s*HASIL ANALISIS MyPadi AI\s*(?:\n|$)",
        "",
        explanation,
    ).strip()
    confidence_line = f"Confidence: {prediction.confidence * 100:.2f}%"
    if not explanation:
        return f"Nama penyakit: {prediction.label}\n{confidence_line}"
    return f"Nama penyakit: {prediction.label}\n{confidence_line}\n\n{explanation}"



def _clean_markdown(text: str) -> str:
    """Turn common Markdown output into readable plain text for Telegram."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = html.unescape(text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</p\s*>|<p(?:\s+[^>]*)?>", "\n\n", text)
    # Qwen may follow the prompt's HTML example literally. Strip formatting tags
    # so users see readable text instead of raw markup in Telegram.
    text = re.sub(
        r"(?i)</?(?:b|i|code|strong|em|pre|u|s|blockquote)\b[^>]*>",
        "",
        text,
    )
    # Remove Markdown link destinations while keeping the displayed label.
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Headings and quote prefixes are structural decoration, not answer content.
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s{0,3}>\s?", "", text)
    # Convert Markdown list markers to the requested simple bullet.
    text = re.sub(r"(?m)^\s*[-+*]\s+", "• ", text)
    # Strip remaining formatting delimiters and escaping backslashes.
    text = re.sub(r"\*{1,2}|_{1,2}|~~|`{1,3}", "", text)
    text = text.replace("\\", "")
    text = re.sub(r"(?m)^\s*[-*_]{3,}\s*$", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def start_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if update.effective_message:
        user = getattr(update, "effective_user", None)
        if user:
            context.user_data["consultation_mode"] = False
            try:
                executor = context.application.bot_data.get("prediction_executor")
                if executor:
                    await asyncio.get_running_loop().run_in_executor(
                        executor, reset_conversation, user.id
                    )
            except Exception:
                logger.exception("Could not reset Telegram conversation")
        await update.effective_message.reply_text(
            "🌾 Selamat datang di MyPadi!\n\n"
            "Pilih perintah berikut:\n"
            "/deteksi — analisis foto daun padi\n"
            "/konsultasi — tanya tentang budidaya dan kesehatan padi\n"
            "/riwayat — lihat 5 analisis terakhir Anda"
        )


async def detect_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["consultation_mode"] = False
    if update.effective_message:
        await update.effective_message.reply_text(
            "Mode deteksi aktif. Kirim foto daun padi yang jelas untuk dianalisis."
        )


async def consultation_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["consultation_mode"] = True
    if update.effective_message:
        await update.effective_message.reply_text(
            "Mode konsultasi aktif. Tanyakan tentang budidaya atau kesehatan padi. "
            "Ketik /start untuk mengakhiri sesi."
        )


def _split_telegram_text(text: str, limit: int = 4000) -> list[str]:
    chunks = []
    while len(text) > limit:
        split_at = text.rfind("\n", 0, limit)
        if split_at < limit // 2:
            split_at = limit
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()
    if text:
        chunks.append(text)
    return chunks


async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["consultation_mode"] = False
    message = update.effective_message
    user = getattr(update, "effective_user", None)
    if message is None:
        return
    if user is None:
        await message.reply_text("ID pengguna Telegram tidak tersedia.")
        return
    try:
        executor = context.application.bot_data["prediction_executor"]
        rows = await asyncio.get_running_loop().run_in_executor(
            executor, partial(get_telegram_analysis_history, user.id, limit=5)
        )
    except Exception:
        logger.exception("Telegram history lookup failed")
        await message.reply_text("Riwayat belum dapat diakses. Coba lagi nanti.")
        return
    if not rows:
        await message.reply_text("Belum ada hasil analisis tersimpan untuk akun Anda.")
        return
    lines = ["📋 Lima analisis terakhir Anda:"]
    for index, row in enumerate(rows, start=1):
        timestamp = row.get("created_at")
        if timestamp:
            local_timestamp = timestamp.replace(tzinfo=timezone.utc).astimezone(
                ZoneInfo("Asia/Jakarta")
            )
            date_text = local_timestamp.strftime("%d-%m-%Y %H:%M WIB")
        else:
            date_text = "Waktu tidak tersedia"
        confidence = row.get("confidence_score")
        confidence_text = f" ({float(confidence) * 100:.1f}%)" if confidence is not None else ""
        status = row.get("status") or "completed"
        lines.append(f"\n{index}. {row.get('disease_label', 'Hasil tidak diketahui')}{confidence_text}\n{date_text} · {status}")
        report = (row.get("report_text") or "").strip()
        if report:
            lines.append(report[:500])
    for chunk in _split_telegram_text("\n".join(lines)):
        await message.reply_text(chunk)


async def photo_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    if message is None or not message.photo:
        return

    largest_photo = max(
        message.photo,
        key=lambda photo: (photo.width * photo.height, photo.file_size or 0),
    )
    if largest_photo.file_size and largest_photo.file_size > MAX_IMAGE_SIZE_BYTES:
        await message.reply_text(
            f"Ukuran foto maksimal {MAX_IMAGE_SIZE_BYTES // (1024 * 1024)} MB. "
            "Silakan kirim foto yang lebih kecil."
        )
        return

    status_message = await message.reply_text(
        "🔍 Sedang menganalisis gambar daun padi. Mohon tunggu..."
    )
    temp_fd, temp_path = tempfile.mkstemp(prefix="mypadi_", suffix=".image")
    os.close(temp_fd)

    try:
        try:
            telegram_file = await context.bot.get_file(largest_photo.file_id)
            await telegram_file.download_to_drive(custom_path=temp_path)
        except (TelegramError, OSError, RuntimeError) as exc:
            logger.warning(
                "Telegram photo download failed: error_type=%s",
                type(exc).__name__,
            )
            await status_message.edit_text(
                "Maaf, foto tidak berhasil diunduh dari Telegram. Silakan coba kirim ulang."
            )
            return

        try:
            validate_photo(temp_path)
        except InvalidPhotoError as exc:
            await status_message.edit_text(str(exc))
            return

        loop = asyncio.get_running_loop()
        executor = context.application.bot_data["prediction_executor"]
        try:
            prediction = await loop.run_in_executor(
                executor, predict_image, temp_path
            )
        except RiceGateRejectedError as exc:
            await status_message.edit_text(str(exc))
            return
        except Exception as exc:
            logger.error(
                "Computer vision inference failed: error_type=%s",
                type(exc).__name__,
            )
            await status_message.edit_text(
                "Foto berhasil diterima, tetapi analisis gambar gagal. "
                "Pastikan daun terlihat jelas lalu coba kirim foto lain."
            )
            return

        try:
            explanation = await loop.run_in_executor(
                executor,
                partial(
                    generate_prediction_answer,
                    prediction.label,
                    prediction.confidence,
                ),
            )
        except Exception as exc:
            # A post-prediction LLM failure must not discard the CV result.
            logger.error(
                "Gemini service raised unexpectedly: error_type=%s",
                type(exc).__name__,
            )
            explanation = fallback_prediction_answer(
                prediction.label,
                prediction.confidence,
                "Penjelasan AI sementara tidak tersedia.",
            )

        formatted_result = _format_prediction(prediction, explanation)
        telegram_user = getattr(update, "effective_user", None)
        telegram_chat = getattr(update, "effective_chat", None)
        saved_to_history = True
        try:
            await loop.run_in_executor(
                executor,
                partial(
                    save_telegram_analysis,
                    telegram_chat_id=telegram_chat.id if telegram_chat else None,
                    telegram_user_id=telegram_user.id if telegram_user else None,
                    telegram_username=telegram_user.username if telegram_user else None,
                    telegram_first_name=telegram_user.first_name if telegram_user else None,
                    disease_label=prediction.label,
                    report_text=formatted_result,
                    confidence_score=prediction.confidence,
                    status="completed",
                ),
            )
        except Exception:
            saved_to_history = False
            logger.exception("Telegram analysis could not be saved to MySQL")

        if not saved_to_history:
            formatted_result += (
                "\n\n⚠️ Hasil analisis ini belum tersimpan di riwayat web. "
                "Silakan hubungi admin."
            )
        await status_message.edit_text(formatted_result)
    finally:
        Path(temp_path).unlink(missing_ok=True)


async def text_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    user = getattr(update, "effective_user", None)
    if message is None:
        return
    if not context.user_data.get("consultation_mode"):
        await message.reply_text(
            "Pilih /deteksi untuk analisis foto atau /konsultasi untuk bertanya kepada AI."
        )
        return
    if user is None:
        await message.reply_text("ID pengguna Telegram tidak tersedia.")
        return
    executor = context.application.bot_data["prediction_executor"]
    loop = asyncio.get_running_loop()
    try:
        prior_conversation = await loop.run_in_executor(
            executor,
            partial(
                get_recent_conversation_messages,
                user.id,
                limit=OLLAMA_CONTEXT_MESSAGES,
            ),
        )
    except Exception:
        logger.exception("Could not load conversation context for scope check")
        prior_conversation = []

    if not is_in_scope(message.text or "", context_messages=prior_conversation):
        await message.reply_text(
            "Maaf ya, MyPadi fokus membantu soal padi dan budidayanya. "
            "Saya bisa bantu tentang penyakit, hama, pemupukan, pengairan, "
            "pertumbuhan padi, atau penggunaan fitur MyPadi."
        )
        return

    status = await message.reply_text("💬 Menyiapkan jawaban konsultasi...")
    locks = context.application.bot_data.setdefault("consultation_locks", {})
    lock = locks.setdefault(user.id, asyncio.Lock())
    try:
        async with lock:
            await loop.run_in_executor(
                executor,
                partial(save_conversation_message, user.id, "user", message.text),
            )
            conversation = await loop.run_in_executor(
                executor,
                partial(get_recent_conversation_messages, user.id, limit=OLLAMA_CONTEXT_MESSAGES),
            )
            answer = await generate_consultation_response(conversation)
            answer = _clean_markdown(answer)
            await loop.run_in_executor(
                executor,
                partial(save_conversation_message, user.id, "assistant", answer),
            )
    except OllamaModelUnavailableError as exc:
        logger.warning("Consultation model unavailable: %s", type(exc).__name__)
        answer = "Layanan konsultasi sementara tidak tersedia. Silakan coba lagi nanti."
    except OllamaError as exc:
        logger.warning("Consultation request failed: %s", type(exc).__name__)
        answer = "Jawaban konsultasi belum tersedia. Silakan coba lagi sebentar."
    except Exception:
        logger.exception("Consultation handling failed")
        answer = "Konsultasi sementara tidak dapat diproses. Silakan coba lagi nanti."
    chunks = _split_telegram_text(answer)
    await status.edit_text(chunks[0] if chunks else "Jawaban kosong.")
    for chunk in chunks[1:]:
        await message.reply_text(chunk)


async def unsupported_file_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if update.effective_message:
        await update.effective_message.reply_text(
            "Saat ini MyPadi menerima foto daun padi yang dikirim sebagai foto. "
            "Silakan kirim JPG, PNG, atau WEBP melalui tombol foto."
        )


async def error_handler(
    update: object, context: ContextTypes.DEFAULT_TYPE
) -> None:
    update_id = getattr(update, "update_id", None)
    error = context.error
    logger.error(
        "Unhandled Telegram update error: update_id=%s error_type=%s",
        update_id,
        type(error).__name__ if error else "unknown",
    )
