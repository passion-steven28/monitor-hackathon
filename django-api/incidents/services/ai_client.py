"""AI fix generation — supports Gemini (free tier) and DeepSeek."""

import json
import logging
import re
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

FIX_PROMPT = """You are a senior software engineer. A production error was detected.

Service: {service_name}

Error logs:
{log_context}

Analyze the error and respond with ONLY valid JSON (no markdown fences):
{{
  "explanation": "Brief explanation of root cause (2-3 sentences)",
  "fix_summary": "One-line summary of the fix",
  "file_path": "app.py",
  "file_content": "Brief code fix snippet as a string",
  "branch_name": "fix/incident-{incident_id}"
}}
Keep file_content short — just the key fix, not the entire file.
"""

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def generate_fix(
    service_name: str,
    log_lines: list[str],
    incident_id: int,
) -> dict:
    provider = settings.AI_PROVIDER.lower()
    log_context = "\n---\n".join(log_lines[:20])
    prompt = FIX_PROMPT.format(
        service_name=service_name,
        log_context=log_context,
        incident_id=incident_id,
    )

    if provider == "deepseek":
        raw = _call_deepseek(prompt)
    else:
        raw = _call_gemini(prompt)

    return _parse_fix_response(raw, incident_id)


def _gemini_models() -> list[str]:
    primary = settings.GEMINI_MODEL
    fallbacks = ["gemini-3-flash-preview", "gemini-flash-latest", "gemini-2.5-flash-lite"]
    models = [primary]
    for model in fallbacks:
        if model not in models:
            models.append(model)
    return models


def _call_gemini(prompt: str) -> str:
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set - get one free at https://aistudio.google.com/apikey")

    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048},
    }

    last_error: Exception | None = None

    for model in _gemini_models():
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(3):
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=90)
                if response.status_code in RETRYABLE_STATUS_CODES:
                    wait = 2 ** attempt
                    logger.warning(
                        "Gemini %s returned %s, retry %s/3 in %ss",
                        model,
                        response.status_code,
                        attempt + 1,
                        wait,
                    )
                    time.sleep(wait)
                    continue
                response.raise_for_status()
                data = response.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                logger.info("Gemini success with model %s", model)
                return text
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = exc
                logger.warning("Gemini %s network error: %s", model, exc)
                time.sleep(2 ** attempt)
            except requests.HTTPError as exc:
                last_error = exc
                if exc.response is not None and exc.response.status_code in RETRYABLE_STATUS_CODES:
                    time.sleep(2 ** attempt)
                    continue
                logger.warning("Gemini model %s failed: %s", model, exc)
                break
            except (KeyError, IndexError, ValueError) as exc:
                last_error = ValueError(f"Unexpected Gemini response from {model}")
                break

    raise last_error or RuntimeError("All Gemini models failed")


def _call_deepseek(prompt: str) -> str:
    api_key = settings.DEEPSEEK_API_KEY
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY not set - get one at https://platform.deepseek.com")

    url = "https://api.deepseek.com/chat/completions"
    payload = {
        "model": settings.DEEPSEEK_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    response = requests.post(url, json=payload, headers=headers, timeout=90)
    response.raise_for_status()
    data = response.json()

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise ValueError(f"Unexpected DeepSeek response: {data}") from exc


def _parse_fix_response(raw: str, incident_id: int) -> dict:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        result = {
            "explanation": raw[:500],
            "fix_summary": "AI returned non-JSON response",
            "file_path": "unknown",
            "file_content": "",
            "branch_name": f"fix/incident-{incident_id}",
        }

    result.setdefault("branch_name", f"fix/incident-{incident_id}")
    return result
