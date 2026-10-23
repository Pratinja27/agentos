import json
import logging
import re
import time

import httpx

from ..config import settings

log = logging.getLogger("agentos.llm")

RETRY_STATUS = {429, 500, 502, 503, 504}  # temporary errors worth retrying
MAX_ATTEMPTS = 3


def llm_mode() -> str:
    return "gemini" if settings.gemini_api_key else "demo"


def complete_json(prompt: str, fallback: dict) -> dict:
    if not settings.gemini_api_key:
        return fallback
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt + "\nReturn only valid JSON."}]}],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        },
    }
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            # Key goes in a header, not the URL, so it never appears in logs or error text.
            response = httpx.post(
                url,
                headers={"x-goog-api-key": settings.gemini_api_key},
                json=payload,
                timeout=40,
            )
            if response.status_code in RETRY_STATUS and attempt < MAX_ATTEMPTS:
                log.warning(
                    "Gemini returned %s (attempt %s/%s), retrying...",
                    response.status_code, attempt, MAX_ATTEMPTS,
                )
                time.sleep(2 * attempt)
                continue
            response.raise_for_status()
            break
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        match = re.search(r"\{[\s\S]*\}", text)
        return json.loads(match.group(0)) if match else fallback
    except Exception as exc:
        log.warning("Gemini call failed (%s): %s - using demo fallback", settings.gemini_model, exc)
        return fallback