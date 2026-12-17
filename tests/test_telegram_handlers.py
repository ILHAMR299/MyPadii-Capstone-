import asyncio
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import sys
import threading
import time
import types
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from PIL import Image


def _install_telegram_type_stubs_if_needed() -> None:
    """Allow handler unit tests in environments without PTB installed."""
    try:
        import telegram  # noqa: F401
        return
    except ImportError:
        pass

    telegram = types.ModuleType("telegram")
    telegram.Update = object
    error_module = types.ModuleType("telegram.error")

    class TelegramError(Exception):
        pass

    error_module.TelegramError = TelegramError
    telegram.error = error_module
    ext_module = types.ModuleType("telegram.ext")
    ext_module.ContextTypes = SimpleNamespace(DEFAULT_TYPE=object)
    sys.modules["telegram"] = telegram
    sys.modules["telegram.error"] = error_module
    sys.modules["telegram.ext"] = ext_module


_install_telegram_type_stubs_if_needed()

from bot.handlers import (  # noqa: E402
    consultation_command,
    _clean_markdown,
    _split_telegram_text,
    photo_handler,
    start_command,
    text_handler,
)
from services.prediction_service import Prediction  # noqa: E402


def png_bytes() -> bytes:
    image = Image.new("RGB", (32, 32), color=(40, 150, 40))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    image.close()
    return buffer.getvalue()


class TelegramHandlerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.png = png_bytes()
        self.analysis_storage_patch = patch("bot.handlers.save_telegram_analysis")
        self.analysis_storage_patch.start()
        self.addCleanup(self.analysis_storage_patch.stop)

    def tearDown(self) -> None:
        self.executor.shutdown(wait=True, cancel_futures=True)

    def make_context(self, image_data: bytes):
        downloaded_paths = []

        async def download_to_drive(*, custom_path):
            path = Path(custom_path)
            path.write_bytes(image_data)
            downloaded_paths.append(path)

        telegram_file = SimpleNamespace(
            download_to_drive=AsyncMock(side_effect=download_to_drive)
        )
        context = SimpleNamespace(
            bot=SimpleNamespace(get_file=AsyncMock(return_value=telegram_file)),
            application=SimpleNamespace(
                bot_data={"prediction_executor": self.executor}
            ),
        )
        return context, downloaded_paths

    def make_photo_update(self, photos):
        status = SimpleNamespace(edit_text=AsyncMock())
        message = SimpleNamespace(
            photo=photos,
            reply_text=AsyncMock(return_value=status),
        )
        return SimpleNamespace(effective_message=message), message, status

    async def test_start_sends_indonesian_welcome(self) -> None:
        message = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(effective_message=message)
        await start_command(update, SimpleNamespace())
        message.reply_text.assert_awaited_once()
        response = message.reply_text.await_args.args[0]
        self.assertIn("Selamat datang di MyPadi", response)
        self.assertNotRegex(response.lower(), r"gemini|ollama|qwen")

    async def test_consultation_activation_hides_provider_names(self) -> None:
        message = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(effective_message=message)
        context = SimpleNamespace(user_data={})
        await consultation_command(update, context)
        response = message.reply_text.await_args.args[0]
        self.assertIn("Mode konsultasi aktif", response)
        self.assertNotRegex(response.lower(), r"gemini|ollama|qwen")

    async def test_consultation_formatter_removes_raw_html_and_markdown(self) -> None:
        formatted = _clean_markdown(
            "\\<b>Pengembang MyPadi</b>\n\n**Ilham** menggunakan AI."
        )
        self.assertEqual(formatted, "Pengembang MyPadi\n\nIlham menggunakan AI.")

    async def test_long_consultation_is_split_into_telegram_safe_messages(self) -> None:
        chunks = _split_telegram_text("kalimat edukatif " * 500)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 4000 for chunk in chunks))

    async def test_consultation_mode_routes_text_to_ollama(self) -> None:
        status = SimpleNamespace(edit_text=AsyncMock())
        message = SimpleNamespace(
            text="Daun padi menguning, apa yang perlu saya periksa?",
            reply_text=AsyncMock(return_value=status),
        )
        user = SimpleNamespace(id=4521)
        update = SimpleNamespace(effective_message=message, effective_user=user)
        context = SimpleNamespace(
            user_data={},
            application=SimpleNamespace(
                bot_data={"prediction_executor": self.executor}
            ),
        )
        await consultation_command(update, context)
        with (
            patch("bot.handlers.save_conversation_message"),
            patch(
                "bot.handlers.get_recent_conversation_messages",
                return_value=[{"role": "user", "content": message.text}],
            ),
            patch(
                "bot.handlers.generate_consultation_response",
                new=AsyncMock(return_value="Periksa pola menguning pada daun."),
            ) as generate,
        ):
            await text_handler(update, context)
        generate.assert_awaited_once()
        self.assertEqual(
            status.edit_text.await_args.args[0],
            "Periksa pola menguning pada daun.",
        )

    async def test_out_of_scope_question_is_rejected_before_ollama(self) -> None:
        message = SimpleNamespace(
            text=(
                "Prabowo Subianto adalah Presiden Republik Indonesia saat ini "
                "dan berfokus pada pembangunan infrastruktur nasional."
            ),
            reply_text=AsyncMock(),
        )
        update = SimpleNamespace(
            effective_message=message,
            effective_user=SimpleNamespace(id=5521),
        )
        context = SimpleNamespace(
            user_data={"consultation_mode": True},
            application=SimpleNamespace(
                bot_data={"prediction_executor": self.executor}
            ),
        )
        with patch(
            "bot.handlers.generate_consultation_response", new=AsyncMock()
        ) as generate, patch(
            "bot.handlers.get_recent_conversation_messages", return_value=[]
        ):
            await text_handler(update, context)
        generate.assert_not_awaited()
        response = message.reply_text.await_args.args[0]
        self.assertIn("MyPadi fokus", response)
        self.assertNotRegex(response.lower(), r"prabowo|presiden|infrastruktur")

    async def test_valid_photo_uses_largest_variant_and_returns_prediction(self) -> None:
        context, downloaded_paths = self.make_context(self.png)
        photos = [
            SimpleNamespace(width=90, height=90, file_size=100, file_id="small"),
            SimpleNamespace(width=900, height=900, file_size=200, file_id="large"),
        ]
        update, message, status = self.make_photo_update(photos)
        with (
            patch("bot.handlers.predict_image", return_value=Prediction("Healthy", 0.75)),
            patch(
                "bot.handlers.generate_prediction_answer",
                return_value="Penjelasan AI.",
            ),
        ):
            await photo_handler(update, context)

        context.bot.get_file.assert_awaited_once_with("large")
        self.assertIn("Healthy", status.edit_text.await_args.args[0])
        self.assertIn("75.00%", status.edit_text.await_args.args[0])
        self.assertIn("Penjelasan AI.", status.edit_text.await_args.args[0])
        self.assertEqual(len(downloaded_paths), 1)
        self.assertFalse(downloaded_paths[0].exists())

    async def test_invalid_image_is_rejected_and_temp_file_removed(self) -> None:
        context, downloaded_paths = self.make_context(b"not an image")
        photo = SimpleNamespace(width=400, height=400, file_size=13, file_id="bad")
        update, _message, status = self.make_photo_update([photo])

        await photo_handler(update, context)

        self.assertIn("bukan gambar yang valid", status.edit_text.await_args.args[0])
        self.assertEqual(len(downloaded_paths), 1)
        self.assertFalse(downloaded_paths[0].exists())

    async def test_unexpected_gemini_error_still_returns_cv_prediction(self) -> None:
        context, _paths = self.make_context(self.png)
        photo = SimpleNamespace(width=32, height=32, file_size=len(self.png), file_id="p")
        update, _message, status = self.make_photo_update([photo])
        with (
            patch("bot.handlers.predict_image", return_value=Prediction("Brown Spot", 0.83)),
            patch(
                "bot.handlers.generate_prediction_answer",
                side_effect=RuntimeError("simulated 504"),
            ),
            patch(
                "bot.handlers.fallback_prediction_answer",
                return_value="Fallback tersedia.",
            ),
        ):
            await photo_handler(update, context)

        final_text = status.edit_text.await_args.args[0]
        self.assertIn("Brown Spot", final_text)
        self.assertIn("83.00%", final_text)
        self.assertIn("Fallback tersedia.", final_text)

    async def test_simultaneous_photos_get_unique_temp_files(self) -> None:
        active = 0
        peak_active = 0
        counter_lock = threading.Lock()

        def predict(_path):
            nonlocal active, peak_active
            with counter_lock:
                active += 1
                peak_active = max(peak_active, active)
            time.sleep(0.05)
            with counter_lock:
                active -= 1
            return Prediction("Healthy", 0.75)

        with (
            patch("bot.handlers.predict_image", side_effect=predict),
            patch("bot.handlers.generate_prediction_answer", return_value="OK"),
        ):
            first_context, first_paths = self.make_context(self.png)
            second_context, second_paths = self.make_context(self.png)
            photo = SimpleNamespace(
                width=32, height=32, file_size=len(self.png), file_id="p"
            )
            first_update, _, first_status = self.make_photo_update([photo])
            second_update, _, second_status = self.make_photo_update([photo])
            await asyncio.gather(
                photo_handler(first_update, first_context),
                photo_handler(second_update, second_context),
            )

        self.assertEqual(len(first_paths + second_paths), 2)
        self.assertNotEqual(first_paths[0], second_paths[0])
        self.assertIn("Healthy", first_status.edit_text.await_args.args[0])
        self.assertIn("Healthy", second_status.edit_text.await_args.args[0])
        self.assertEqual(peak_active, 2)
        self.assertFalse(first_paths[0].exists())
        self.assertFalse(second_paths[0].exists())


if __name__ == "__main__":
    unittest.main()
