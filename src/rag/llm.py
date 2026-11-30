from __future__ import annotations


class GeminiLLM:
    """Gọi Google Gemini API để sinh câu trả lời grounded từ ngữ cảnh."""

    def __init__(self, api_key: str, model: str):
        self._model = model
        self._client = None
        if api_key:
            try:
                from google import genai
                from google.genai import types

                http_options = types.HttpOptions(
                    retry_options=types.HttpRetryOptions(
                        attempts=4,
                        initial_delay=1.0,
                        max_delay=10.0,
                        http_status_codes=[429, 500, 502, 503, 504],
                    )
                )
                self._client = genai.Client(api_key=api_key, http_options=http_options)
            except Exception:
                self._client = None

    @property
    def is_available(self) -> bool:
        return self._client is not None

    def generate(self, prompt: str, system: str | None = None) -> str:
        if not self._client:
            raise RuntimeError("Gemini client chưa được cấu hình API key.")

        from google.genai import types

        config = types.GenerateContentConfig(system_instruction=system) if system else None
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=config,
        )
        return (response.text or "").strip()