"""Ollama-backed text generation for summaries and PR descriptions."""

import httpx

OLLAMA_DEFAULT_URL = "http://localhost:11434"
DEFAULT_MODEL = "mistral"

_WEEKLY_SUMMARY_SYSTEM = """\
You are a concise technical writer summarizing a developer's work log.
Given a list of daily notes, produce a clear weekly summary in Markdown.
Format:
## Week Summary

### What was accomplished
- bullet points

### Key decisions or learnings
- bullet points

### What's in progress
- bullet points

Be specific, professional, and concise. Use only information from the provided notes.\
"""

_PR_DESCRIPTION_SYSTEM = """\
You are a senior developer writing a GitHub Pull Request description.
Given a list of developer notes about recent work, produce a clear PR description in Markdown.
Format:
## Summary
One sentence describing what this PR does.

## Changes
- bullet points of concrete changes

## Testing
- how to test / what was tested

Keep it factual and specific. Use only the provided notes.\
"""

_STANDUP_SYSTEM = """\
You are a developer writing a short standup update.
Given today's work log, produce a standup note covering:
- What I did today
- What I plan to do next
- Any blockers

Keep it brief (3-5 bullet points total). Bullet format.\
"""


def _call_ollama(
    system: str,
    user_content: str,
    model: str = DEFAULT_MODEL,
    base_url: str = OLLAMA_DEFAULT_URL,
    timeout: float = 90.0,
) -> str:
    try:
        with httpx.Client(base_url=base_url, timeout=timeout) as client:
            response = client.post(
                "/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user_content},
                    ],
                    "stream": False,
                    "options": {"temperature": 0.3},
                },
            )
            response.raise_for_status()
            return response.json()["message"]["content"].strip()
    except httpx.ConnectError as e:
        raise ConnectionError(f"Cannot connect to Ollama at {base_url}. Is it running?") from e
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"Ollama error {e.response.status_code}: {e.response.text[:200]}") from e


def _format_entries(entries: list[dict]) -> str:
    lines = []
    for e in entries:
        tags = f" [{', '.join(e['tags'])}]" if e.get("tags") else ""
        lines.append(f"[{e['date']}]{tags} {e['text']}")
    return "\n".join(lines)


def generate_weekly_summary(
    entries: list[dict],
    model: str = DEFAULT_MODEL,
    base_url: str = OLLAMA_DEFAULT_URL,
) -> str:
    content = f"Developer notes for this week:\n\n{_format_entries(entries)}"
    return _call_ollama(_WEEKLY_SUMMARY_SYSTEM, content, model=model, base_url=base_url)


def generate_pr_description(
    entries: list[dict],
    model: str = DEFAULT_MODEL,
    base_url: str = OLLAMA_DEFAULT_URL,
) -> str:
    content = f"Developer notes for this PR:\n\n{_format_entries(entries)}"
    return _call_ollama(_PR_DESCRIPTION_SYSTEM, content, model=model, base_url=base_url)


def generate_standup(
    entries: list[dict],
    model: str = DEFAULT_MODEL,
    base_url: str = OLLAMA_DEFAULT_URL,
) -> str:
    content = f"Today's work log:\n\n{_format_entries(entries)}"
    return _call_ollama(_STANDUP_SYSTEM, content, model=model, base_url=base_url)
