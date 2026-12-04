import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from google.genai import errors as genai_errors

from services import gemini_prediction_service as service


def api_error(code: int) -> genai_errors.APIError:
    status = {
        400: "INVALID_ARGUMENT",
        401: "UNAUTHENTICATED",
        403: "PERMISSION_DENIED",
        404: "NOT_FOUND",
        429: "RESOURCE_EXHAUSTED",
        504: "DEADLINE_EXCEEDED",
    }.get(code, "SERVER_ERROR")
    payload = {
        "error": {
            "code": code,
            "status": status,
            "message": f"simulated HTTP {code}",
        }
    }
    error_type = genai_errors.ServerError if code >= 500 else genai_errors.ClientError
    return error_type(code, payload)


class GeminiPredictionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.environment = patch.dict(
            os.environ,
            {
                "GEMINI_API_KEY": "unit-test-key",
                "GEMINI_MODEL": "gemini-test-primary",
            },
            clear=True,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

        self.client = MagicMock()
        self.client.__enter__.return_value = self.client
        self.client.models.generate_content.return_value = SimpleNamespace(
            text="Penjelasan dari Gemini."
        )
        self.client_patch = patch(
            "services.gemini_prediction_service.genai.Client",
            return_value=self.client,
        )
        self.client_factory = self.client_patch.start()
        self.addCleanup(self.client_patch.stop)

    @patch("services.gemini_prediction_service.time.sleep")
    def test_gemini_success_returns_generated_answer(self, _sleep: MagicMock) -> None:
        answer = service.generate_prediction_answer("Healthy", 0.7429)
        self.assertEqual(answer, "Penjelasan dari Gemini.")
        self.client_factory.assert_called_once()
        self.client.models.generate_content.assert_called_once()

    @patch("services.gemini_prediction_service.time.sleep")
    def test_http_504_uses_template_after_bounded_failover(
        self, mocked_sleep: MagicMock
    ) -> None:
        self.client.models.generate_content.side_effect = [
            api_error(504),
            api_error(504),
            api_error(504),
        ]
        answer = service.generate_prediction_answer("Healthy", 0.7429)
        self.assertIn("Healthy", answer)
        self.assertIn("confidence 74.29%", answer)
        self.assertIn("HTTP 504", answer)
        self.assertEqual(self.client.models.generate_content.call_count, 3)
        self.assertEqual(
            [call.args[0] for call in mocked_sleep.call_args_list], [1, 2]
        )

    @patch("services.gemini_prediction_service.time.sleep")
    def test_http_429_uses_template_and_reports_quota(
        self, _sleep: MagicMock
    ) -> None:
        self.client.models.generate_content.side_effect = [
            api_error(429),
            api_error(429),
            api_error(429),
        ]
        answer = service.generate_prediction_answer("Brown Spot", 0.83)
        self.assertIn("Brown Spot", answer)
        self.assertIn("Kuota atau batas request", answer)
        self.assertEqual(self.client.models.generate_content.call_count, 3)

    @patch("services.gemini_prediction_service.time.sleep")
    def test_http_503_is_reported_as_server_capacity_error(
        self, _sleep: MagicMock
    ) -> None:
        self.client.models.generate_content.side_effect = [
            api_error(503),
            api_error(503),
            api_error(503),
        ]
        answer = service.generate_prediction_answer("Healthy", 0.7429)
        self.assertIn("Server Gemini sedang sibuk", answer)
        self.assertNotIn("melewati batas waktu", answer)

    def test_empty_gemini_response_uses_template(self) -> None:
        self.client.models.generate_content.return_value = SimpleNamespace(text=" ")
        answer = service.generate_prediction_answer("Healthy", 0.7429)
        self.assertIn("Healthy", answer)
        self.assertIn("jawaban kosong", answer)

    def test_missing_api_key_uses_template_without_client_call(self) -> None:
        os.environ.pop("GEMINI_API_KEY")
        answer = service.generate_prediction_answer("Healthy", 0.7429)
        self.assertIn("API key Gemini belum dikonfigurasi", answer)
        self.client_factory.assert_not_called()

    @patch("services.gemini_prediction_service.time.sleep")
    def test_invalid_configured_model_fails_over_to_available_model(
        self, _sleep: MagicMock
    ) -> None:
        self.client.models.generate_content.side_effect = [
            api_error(404),
            SimpleNamespace(text="Jawaban dari model cadangan."),
        ]
        answer = service.generate_prediction_answer("Healthy", 0.7429)
        self.assertEqual(answer, "Jawaban dari model cadangan.")
        self.assertEqual(self.client.models.generate_content.call_count, 2)
        self.assertEqual(
            self.client.models.generate_content.call_args_list[1].kwargs["model"],
            "gemini-3.8-flash",
        )


if __name__ == "__main__":
    unittest.main()
