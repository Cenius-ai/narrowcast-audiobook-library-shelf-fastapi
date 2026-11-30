# Narrowcast Audiobook Library Shelf — FastAPI book music player app reference implementation

**Narrowcast Audiobook Library Shelf** is a free, open-source book music player app written in FastAPI. Narrowcast Audiobook Library Shelf is a clean, minimal, open-source, server-rendered web app for a household of listeners. Every Narrowcast Audiobook Library Shelf file — code, design, seeded demo data — ships in this repository under the Apache-2.0 license. Self-host it, or [remix Narrowcast Audiobook Library Shelf on cenius.ai](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi) to get a custom build with full rebrand rights.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-FastAPI-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![Narrowcast Audiobook Library Shelf — book music player app](.github/media/poster.png)

![Narrowcast Audiobook Library Shelf demo — book music player app built with FastAPI](.github/media/hero_flagship.gif)

▶ **[See it in action](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi)** — full demo on the project page · [MP4](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="Narrowcast Audiobook Library Shelf music player app screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="Narrowcast Audiobook Library Shelf music player app screenshot 2"/> <img src=".github/media/shot-3.png" width="32%" alt="Narrowcast Audiobook Library Shelf music player app screenshot 3"/>

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Architecture

Open the repo and you'll find a complete FastAPI application (76 files). Top-level layout: `app/`, `data/`, `tests/`. `install.sh` takes care of packages and initial data in a single pass; nothing else is required before launching. Installation walkthrough: [`INSTALL.md`](INSTALL.md).

## Features

- Email/password authentication
- Household library browse and search
- Audiobook detail with narrator, series, and chapter list
- Audiobook create/edit/delete with chapters
- Resume listening position per chapter
- Series progress bars
- Household collections shared between listeners
- Dashboard

## Usage guide

A walkthrough of the flows that ship in this build, using the seeded household (Marlowe House).

### 1. Sign in

Open `/`. Signed out, you land on `/login`. The card shows the demo credential
(`Demo: cenius@cenius.ai / cenius`) and the email field is prefilled with it; the **Show/Hide**
button toggles the password, and **Fill demo login** fills both fields.

Sign in with `cenius@cenius.ai` / `cenius`.

- A wrong password shows one message — “That email or password is not correct.” — that never
  reveals whether the email exists.
- Leaving the email blank shows an inline “Email is required.” beside the field.
- Eight failures for the same email within five minutes returns “Too many attempts”.

New household? `/signup` asks for your name, an optional household name, an email and a password
of at least 8 characters. A new, empty household is created and you are signed in.

### 2. Dashboard

`/dashboard` greets you with the household name, then:

- **Household snapshot** — audiobooks on the shelf, chapters in progress, chapters finished, and
  saved listening time, all counted from your own progress rows.
- **Continue listening** — the most recent unfinished chapters with a progress bar and a
  **Resume** button that opens the chapter at your saved position.
- **Series momentum** — one bar per series, “x of y chapters · n% complete”.
- **Household collections** — the three most recent collections with item counts.
- Quick links to **Browse library** and **Add audiobook**.

A brand-new household sees inviting empty states instead, each with an add action.

### 3. Library

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### How do I get Narrowcast Audiobook Library Shelf running locally?

`git clone` + `./install.sh` gets you a running instance — the install script provisions dependencies and demo data. Full steps live in [`INSTALL.md`](INSTALL.md); nothing external is needed to try it.

### How do I customise Narrowcast Audiobook Library Shelf's branding?

Absolutely. [Open it on cenius.ai](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi) and remix it there — platform modifications come with full rebrand and relicense rights over your derivative, so the result is entirely yours.

### What license does Narrowcast Audiobook Library Shelf use?

The code is under the Apache-2.0 license, which allows commercial use without restriction. You can build, sell, and deploy it freely. Full text: [LICENSE](LICENSE).

### How is Narrowcast Audiobook Library Shelf built technically?

FastAPI. The full source in this repository is exactly what the app runs. Highlights include household collections shared between listeners.

### Can non-developers customise Narrowcast Audiobook Library Shelf?

Non-developers can use [cenius.ai](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi) to make changes. Describe your goal in everyday language and the platform delivers an updated, ready-to-run project — zero coding on your part.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix Narrowcast Audiobook Library Shelf on the marketplace](https://cenius.ai/marketplace/p/narrowcast-audiobook-library-shelf?ref=gh&utm_campaign=narrowcast-audiobook-library-shelf-fastapi) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
