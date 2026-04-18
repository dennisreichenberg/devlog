# devlog

[![PyPI version](https://img.shields.io/pypi/v/devlog)](https://pypi.org/project/devlog/)
[![CI](https://github.com/dennisreichenberg/devlog/actions/workflows/ci.yml/badge.svg)](https://github.com/dennisreichenberg/devlog/actions/workflows/ci.yml)
[![Python versions](https://img.shields.io/pypi/pyversions/devlog)](https://pypi.org/project/devlog/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Log your daily work in seconds. Let a local LLM write your weekly summaries, standups, and PR descriptions.

```
$ devlog add "Implemented JWT refresh token rotation" -t auth
Logged [auth]: Implemented JWT refresh token rotation
2026-04-18

$ devlog add "Fixed the login redirect bug #423" -t bugfix
$ devlog add "Wrote tests for the auth middleware"

$ devlog summary today

╭─ Standup Update ──────────────────────────────────────────────────╮
│ **What I did today**                                              │
│ - Implemented JWT refresh token rotation for the auth module      │
│ - Fixed login redirect bug #423                                   │
│ - Added tests for auth middleware                                 │
│                                                                   │
│ **What I plan to do next**                                        │
│ - Review open PRs, start on the password reset flow              │
│                                                                   │
│ **Blockers**                                                      │
│ - None                                                            │
╰───────────────────────────────────────────────────────────────────╯
```

## Features

- **Fast logging** — `devlog add "..."` in under a second
- **Tag support** — filter and organize by `--tag bugfix`, `--tag feature`, etc.
- **AI standup** — `devlog summary today` → standup note via local LLM
- **AI weekly summary** — `devlog summary week` → Markdown week recap
- **AI PR descriptions** — `devlog pr` → GitHub PR body from your notes
- **Streak tracking** — `devlog stats` shows your logging streak
- **Local-first** — Ollama, no cloud, data at `~/.local/share/devlog/`

## Requirements

- Python ≥ 3.10
- [Ollama](https://ollama.com) running locally
- A model pulled: `ollama pull mistral`

## Installation

```bash
pip install devlog
```

## Usage

### Log your work

```bash
devlog add "Refactored database connection pooling"
devlog add "Fixed timeout bug in the payment service" -t bugfix -t payments
devlog add "Code review for Alice's PR #89"
```

### See today's log

```bash
devlog today
```

### See recent entries

```bash
devlog log          # last 7 days
devlog log -d 14    # last 14 days
devlog log -t auth  # filter by tag
```

### Generate a standup

```bash
devlog summary today
devlog summary today --copy   # copy to clipboard
```

### Generate a weekly summary

```bash
devlog summary week
devlog summary week --model llama3
```

### Generate a PR description

```bash
devlog pr
devlog pr --days 3   # only include last 3 days
devlog pr --copy     # copy to clipboard
```

### Statistics

```bash
devlog stats
```

Output:
```
devlog stats

  Total entries:  47
  Active days:    12
  Current streak: 5 days

  Tags
  ─────────────
  bugfix     12
  feature     9
  auth        6
```

## Options

| Command | Option | Default | Description |
|---------|--------|---------|-------------|
| `add` | `--tag / -t` | | Tag(s), repeatable |
| `log` | `--days / -d` | `7` | Days to show |
| `log` | `--tag / -t` | | Filter by tag |
| `summary` | period | `week` | `week` or `today` |
| `summary` | `--model / -m` | `mistral` | Ollama model |
| `summary` | `--copy` | | Copy to clipboard |
| `pr` | `--days / -d` | `7` | Days to include |
| `pr` | `--model / -m` | `mistral` | Ollama model |
| `pr` | `--copy` | | Copy to clipboard |
| All AI cmds | `--host` | `http://localhost:11434` | Ollama URL |

## Data

Entries are stored as JSONL at `~/.local/share/devlog/entries.jsonl`. Plain text, easy to backup, grep, or pipe into other tools.

## License

MIT — see [LICENSE](LICENSE)
