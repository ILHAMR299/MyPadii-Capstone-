import unittest
from unittest.mock import AsyncMock, patch

from services import ollama_service
from services.topic_scope import is_in_scope


class _Response:
    status_code = 200

    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class _AsyncClient:
    def __init__(self, *, timeout=None):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None


class OllamaServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_scope_gate_rejects_current_political_question(self):
        query = (
            "Prabowo Subianto adalah Presiden Republik Indonesia saat ini "
            "dan berfokus pada pembangunan infrastruktur nasional."
        )
        self.assertFalse(is_in_scope(query))
        self.assertFalse(is_in_scope("Prabowo itu makhluk apa?"))
        self.assertFalse(is_in_scope("Siapa itu Prabowo?"))

    def test_scope_gate_allows_rice_questions_and_greetings(self):
        self.assertTrue(is_in_scope("Kenapa daun padi menguning?"))
        self.assertTrue(is_in_scope("Halo"))
        self.assertFalse(is_in_scope("Belum"))
        rice_context = [{"role": "user", "content": "Daun padi saya menguning."}]
        self.assertTrue(is_in_scope("Belum", context_messages=rice_context))
        self.assertTrue(
            is_in_scope("Bagaimana mengatasinya?", context_messages=rice_context)
        )

    def test_system_prompt_separates_detection_scope_and_general_consultation(self):
        self.assertIn("empat kelas target", ollama_service.SYSTEM_PROMPT)
        self.assertIn("Pertanyaan umum", ollama_service.SYSTEM_PROMPT)
        self.assertNotIn("Leaf Scald", ollama_service.SYSTEM_PROMPT)

    def test_system_prompt_avoids_unrequested_current_political_claims(self):
        self.assertIn("jabatan seseorang", ollama_service.SYSTEM_PROMPT)
        self.assertIn("tidak melakukan pencarian web langsung", ollama_service.SYSTEM_PROMPT)

    def test_system_prompt_politely_rejects_out_of_scope_questions(self):
        self.assertIn("BATAS TOPIK", ollama_service.SYSTEM_PROMPT)
        self.assertIn("jangan menjawab substansi topik tersebut", ollama_service.SYSTEM_PROMPT)
        self.assertIn("satu atau dua kalimat", ollama_service.SYSTEM_PROMPT)

    async def test_lists_installed_models(self):
        client = _AsyncClient()
        client.get = AsyncMock(return_value=_Response({"models": [{"name": "qwen3.5:2b"}]}))
        with patch("services.ollama_service.httpx.AsyncClient", return_value=client):
            models = await ollama_service.list_ollama_models()
        self.assertEqual(models, ["qwen3.5:2b"])

    async def test_consultation_sends_chat_and_returns_answer(self):
        client = _AsyncClient()
        client.post = AsyncMock(
            return_value=_Response({"message": {"content": "Periksa bagian daun yang menguning."}})
        )
        with patch("services.ollama_service.httpx.AsyncClient", return_value=client):
            answer = await ollama_service.generate_consultation_response(
                [{"role": "user", "content": "Daun padi saya menguning, apa yang dicek?"}]
            )
        self.assertEqual(answer, "Periksa bagian daun yang menguning.")
        request = client.post.await_args
        self.assertTrue(request.args[0].endswith("/api/chat"))
        self.assertEqual(request.kwargs["json"]["stream"], False)
        self.assertIs(request.kwargs["json"]["think"], False)
        self.assertEqual(request.kwargs["json"]["options"]["num_predict"], -1)
        self.assertEqual(request.kwargs["json"]["options"]["num_ctx"], 8192)

    async def test_empty_conversation_is_rejected(self):
        with self.assertRaises(ValueError):
            await ollama_service.generate_consultation_response([])


if __name__ == "__main__":
    unittest.main()
