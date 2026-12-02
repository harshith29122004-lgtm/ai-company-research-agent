"""External provider clients with explicit demo-mode fallbacks."""
from __future__ import annotations

import os
from typing import Any

import requests


class SearchProvider:
    """Fetch public web search snippets using the Serper API."""

    def __init__(self) -> None:
        self.api_key = os.getenv("SERPER_API_KEY", "").strip()
        self.limit = max(1, min(int(os.getenv("MAX_SEARCH_RESULTS", "5")), 10))

    def search(self, query: str) -> list[dict[str, str]]:
        if not self.api_key:
            return []
        response = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
            json={"q": query, "num": self.limit},
            timeout=getattr(self, "request_timeout", 20),
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        items = []
        for row in payload.get("organic", [])[: self.limit]:
            items.append({
                "title": str(row.get("title", "")),
                "snippet": str(row.get("snippet", "")),
                "url": str(row.get("link", "")),
            })
        return items


class LLMProvider:
    """OpenAI-compatible chat completion client (OpenRouter by default)."""

    def __init__(self) -> None:
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.model = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")

    def complete(self, prompt: str) -> str | None:
        if not self.api_key:
            return None
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/",
                "X-Title": "AI Company Research Agent",
            },
            json={
                "model": self.model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": "You are a careful company research analyst. Use only supplied evidence. Clearly mark unknowns; never invent facts. Return valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=getattr(self, "request_timeout", 60),
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
