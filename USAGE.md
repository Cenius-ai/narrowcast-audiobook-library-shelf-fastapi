# Using Narrowcast

A walkthrough of the flows that ship in this build, using the seeded household (Marlowe House).

## 1. Sign in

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

## 2. Dashboard

`/dashboard` greets you with the household name, then:

- **Household snapshot** — audiobooks on the shelf, chapters in progress, chapters finished, and
  saved listening time, all counted from your own progress rows.
- **Continue listening** — the most recent unfinished chapters with a progress bar and a
  **Resume** button that opens the chapter at your saved position.
- **Series momentum** — one bar per series, “x of y chapters · n% complete”.
- **Household collections** — the three most recent collections with item counts.
- Quick links to **Browse library** and **Add audiobook**.

A brand-new household sees inviting empty states instead, each with an add action.

## 3. Library

`/library` lists the shelf: cover colour block, title, author, narrator, series badge, chapter
count, total length and your progress bar. The sticky filter bar searches titles, authors,
narrators and series names, and the series dropdown narrows the shelf (it re-submits on change).
Each row has **Start/Resume** (opens the first unfinished chapter) and **Open**.

A search with no matches shows “No matches on this shelf” with a clear-filters link and an add
link; an empty household shows “The shelf is empty” instead.

## 4. Add or edit an audiobook

`/audiobooks/new` (also the **Add audiobook** button in the top bar) has metadata on the left —
title, author, narrator, series, book number, cover colour, description — and chapter rows on the
right. **Add chapter row** appends a row, **Remove** deletes one (the last row is cleared instead),
and each row takes a chapter title plus a length in minutes.

Saving validates server-side: a blank title, author or narrator shows an inline message at the
field and keeps everything you typed. On success you land on the new audiobook's detail page.

`/audiobooks/{id}/edit` opens the same form prefilled. Editing chapter rows in place preserves
existing listening progress; the delete panel at the bottom asks for confirmation and removes the
audiobook, its chapters, every listener's progress and its collection entries.

## 5. Audiobook detail

`/audiobooks/{id}` shows the metadata panel, your progress, the series bar (when the book belongs
to a series available on the shelf) and the ordered chapter list. Each chapter row shows the
duration, your saved position, a status badge (Not started / Resume at mm:ss / Completed) and a
Start/Resume/Review button.

## 6. Save a listening position

`/chapters/{id}` is the focused progress screen: chapter title, audiobook, narrator, chapter length,
a large slider, an exact-seconds field and a live “mm:ss of mm:ss” readout.

- **Save position** stores the position for you alone and reloads the page showing it.
- **Mark complete** flags the chapter finished and keeps your position (the badge becomes
  Completed and the button becomes **Reopen chapter**).
- Dragging past the end saves it as complete.
- A negative, non-numeric or over-long position is rejected with an inline message and the stored
  value is left untouched.
- Previous/next links move through the book without going back to the detail page.

Progress is per listener: sign in as `jules@cenius.ai` / `jules` and the same chapter shows
Jules's own state, not Mara's.

## 7. Series progress

Every series bar is computed from chapter completion: “5 of 15 chapters · 33% complete”. It appears
on the dashboard, in the library's “Series on this shelf” panel and on the audiobook detail page,
and updates as soon as a chapter is completed or reopened.

## 8. Collections

`/collections` lists the household's shared collections and holds the create form (name +
description). Everything a household member adds is visible to every listener in that household.

`/collections/{id}` shows the collection's audiobooks with each book's progress, a **Remove**
button per book, an **Add an audiobook** select for shelf books not yet in the collection (adding a
duplicate reports it instead of crashing), and a **Delete collection** button that asks for
confirmation and leaves the audiobooks on the shelf.

## 9. Signing out

**Log out** in the top bar clears the session server-side and returns you to `/login`; visiting any
household page afterwards redirects back to the login page with the page you asked for preserved.
