"""Optional public-corpus proof of concept. Never called by the local pipeline."""

import os
import re

import httpx


def search_public(service: str, index: str, query: str):
    if not all(re.fullmatch("[a-z0-9][a-z0-9-]{1,62}", v) for v in (service, index)):
        raise ValueError("Expected Azure names, not URLs")
    if not 1 <= len(query.strip()) <= 1000:
        raise ValueError("Invalid query")
    response = httpx.post(
        f"https://{service}.search.windows.net/indexes/{index}/docs/search",
        params={"api-version": "2024-07-01"},
        headers={"api-key": os.environ["AZURE_SEARCH_QUERY_KEY"]},
        json={"search": query, "select": "id,content", "top": 5},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["value"]
