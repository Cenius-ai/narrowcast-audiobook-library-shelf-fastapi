# Installing Narrowcast

Narrowcast is a single Python service. It needs **Python 3.11** (3.10+ works) and nothing else —
SQLite is part of the standard library, and there are no external services.

## Prerequisites

- Python 3.11 with `pip`
- A POSIX shell (Linux, macOS, WSL)

No system packages, database servers, or Node toolchains are required.

## 1. Install dependencies, create the schema, seed demo data

```bash
sh install.sh
```

`install.sh` runs as an unprivileged user and:

1. upgrades `pip`/`setuptools`/`wheel` and installs `requirements.txt` with `pip`
2. writes a `.env` containing a freshly generated `SESSION_SECRET` (only if `.env` is absent)
3. creates the SQLite schema and seeds the demo household (`python3 -m seed`)
4. verifies the app imports

It never starts a server and never asks a question. Re-running it is safe.

## 2. Seed (or re-seed) demo data

`install.sh` already does this; run it again any time:

```bash
python3 -m seed
```

The seed is idempotent — it checks before inserting, so a second run adds nothing. It creates
the demo household, both listeners, ten audiobooks with chapters, listening progress and two
shared collections.

## 3. Run the app

```bash
sh start.sh
```

or the bare command:

```bash
python3 -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

Then open <http://localhost:8000> and sign in with `cenius@cenius.ai` / `cenius`.

The app also boots correctly with **no `.env` file at all**: it generates and stores a session
key in `data/session_secret`, creates `narrowcast.db`, creates the schema and seeds demo data on
the normal startup path.

## 4. Run the tests

```bash
python3 -m pytest
```

The suite uses its own throwaway SQLite file and needs no network.

## Configuration

| Variable | Default | Notes |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./narrowcast.db` | relative paths resolve against the project root |
| `SESSION_SECRET` | generated at `data/session_secret` | set this explicitly for a long-lived deployment |
| `SESSION_COOKIE` | `narrowcast_session` | session cookie name |
| `PORT` | `8000` | used by `start.sh` |

For a real deployment: put the app behind TLS, set `SESSION_SECRET` in the environment, set
`https_only=True` on `SessionMiddleware` in `app/main.py`, and replace or remove the seeded demo
accounts.
