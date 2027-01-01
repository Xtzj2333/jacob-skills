# What each skill does

Nine collaborator-facing skills, grouped by purpose:

- **Citations** — `research-27` (produce), `citation-deepening` (verify content), `source-quality-check` (rate quality)
- **Manuscript revision loop** — `commented-edit-roundtrip` (bridges margin comments and TODOs), `revision-queue` (state machine + audit log), `show-manuscript-changes` (before-and-after pictures of each edit on the typeset page; fires by itself, documented in its own SKILL.md)
- **Push utility** — `tony-github-push`
- **Project navigation** — `project-map` (creates and maintains `MAP.md` orientation files at project roots)
- **Reading what Claude renders** — `chrome-tab` (opens a page in the right Chrome window and tab group without stealing focus; macOS + Chrome only, and the one skill here that needs a post-install step)
- **Cowork-only personal-life utility** — `calendar-search` (Google Calendar lookup; Jacob-personalized — install on Cowork, not Claude Code)

> **Plus one utility skill** — `project-filename` — called by `revision-queue`, `commented-edit-roundtrip`, and `citation-deepening` to produce per-project filenames in the `<role> [<project>].<ext>` convention. You won't trigger it directly; the other skills invoke it. Documented in its own SKILL.md if you want the details.

> **Plus two Jacob-internal plugins** in the marketplace but not described here, because collaborators have no use for them:
> - `sync-cowork-skill` — publishes Cowork-side skill edits back to this marketplace.
> - `claude-env-sync` — publishes a redacted Claude-environment snapshot and diffs against a published one. Used to keep Jacob's two Macs in sync; useless to anyone with one Claude install.

---

## At a glance

| # | Skill | Trigger | What you get | Default scope |
| --- | --- | --- | --- | --- |
| 1 | research-27 | "research 27 <topic>" / `/research-27` | Citation-rich brief in chat | (no cap) |
| 2 | citation-deepening | "deepen citations" / "fact-check citations" | `.docx` auditing claim-vs-source per ref | 8–12 cites per pass |
| 3 | source-quality-check | "rate the references" / "are these top-tier" | `.docx` rating each ref's tier / peer-review / recency / author | 8–12 cites per pass |
| 4 | commented-edit-roundtrip | "process my comments" / "drain the inbox" | Margin comments → TODOs (with audit trail) | one manuscript at a time |
| 5 | revision-queue | "create a TODO" / "process these" / "close TODO N" | `todos [<shorthand>].md` + `completed_actions_log [<shorthand>].md` | per project |
| 6 | tony-github-push | "tony github push" / `/tony-github-push` | Push of configured dir to configured branch | one configured dir |
| 7 | calendar-search | "is X on my calendar" / "do I have a Y" / "when is my Z" | Located event with calendar name + source-zone time | every calendar in your account |
| 8 | project-map | "set up a MAP" / "create a project map" / "orient me to this folder" | `MAP.md` at the folder root — folder structure, source/draft flags, provenance | one MAP per folder root |
| 9 | chrome-tab | fires when Claude opens HTML for you; "wrong Chrome window" / "stop jumping my screen" | Page placed in its tab group in the right window, no focus steal, never a new window | one tab group per project/topic (helper extension, optional) |

---

## A typical end-to-end flow

Not every project uses every skill. A common sequence:

1. **Draft** a manuscript section — `research-27` for the literature-review parts.
2. **Review** — leave margin comments on the manuscript `.docx`.
3. **Process** comments into TODOs — `commented-edit-roundtrip`.
4. **Track** decisions across sessions — `revision-queue`.
5. **Audit** before submission — `citation-deepening` (claim-vs-source) + `source-quality-check` (reference quality).
6. **Push** the final manuscript — `tony-github-push` (only on solo-write branches; otherwise plain `git push`).

---

## 1. research-27 — citation-rich literature-review brief

**Trigger.** Say exactly "research 27 <topic>" or run `/research-27`.

**Anti-triggers.** Bare "research", "do a literature review on X", "find papers about Y". Those are reserved for plain English usage and must NOT auto-fire this heavyweight skill. Also skip for quick factual lookups, code questions, casual conversation.

**Input.** A topic in plain English. Optionally, a scope hint ("introductory overview" vs. "current state of the art").

**Output.** A markdown brief in chat:

- Inline citations on every major claim
- Synthesis explicitly labeled where a sentence is your own inference, not directly cited
- APA reference list at the end with working URLs
- A per-loop **errata block** showing what verification caught (errors corrected, refinements added, gaps closed, citation-checker findings triaged, fabrications detected — should always be 0)

**How it works.** Two-loop minimum, never one-shot:

- **Loop 1** — orientation web pass (map who's talking about the topic) → academic search via Scholar Gateway + paper-search MCP in parallel → tier-disciplined sourcing → first-draft brief.
- **Loop 2** — verification with four sub-passes: source-text fetch-verify, citation-checker triage, source-tier audit, gap detection.
- **Loops 3+** continue if Loop 2 surfaced material errors, until **convergence** (a full pass with zero corrections) or a hard ceiling of 25 loops. Convergence usually happens by Loop 2 or 3.

**When to use.** Drafting a manuscript section. Pre-meeting briefings. Unfamiliar-topic introductions. Anywhere you need credibly-sourced research output.

**When NOT to use.** Quick factual lookups. Code questions. Casual conversation. Anything Google can answer in one query.

**Why it's useful.** Default Claude responses on research topics confidently fabricate citations or paraphrase from training data without grounding. The verify-and-loop pattern surfaces fabrications in the same session, so the brief is something you can actually cite. Quality > speed by design.

---

## 2. citation-deepening — verify what each cited paper actually says

**Trigger phrases.** "deepen the citations", "fact-check citations", "for every citation make a more detailed citation", "build the citation backup", "verify what each cited paper actually says".

**Anti-trigger.** "find papers about X" — that's forward-looking literature search, use `research-27` instead.

**Input.** A manuscript with existing citations. PDFs of cited papers if you have them; otherwise the skill auto-acquires from arXiv / JOSS / PMC where available, and honestly labels paywalled refs as ABSTRACT-ONLY.

**Output.** A Word-readable `.docx`. One section per cite, containing:

- The manuscript's verbatim claim and which line(s) it appears on
- Source confidence — `FULL-PDF` / `ABSTRACT-ONLY` / `THIRD-PARTY-METADATA` / `NONE`
- Verbatim quotes from the source (typically 2–4 per cite, with section / page #)
- Verdict — supports / partial / citation-metadata-error / contradicts
- Recommended action

**Default scope: 8–12 citations per pass.** Quality drops sharply past that. Run multiple passes for a 40+ ref bibliography.

**Built-in safety check.** A separate-context Claude validation agent runs after the draft to verify every quote attributed to a `FULL-PDF` source actually appears in that PDF. Catches hallucinated quotes the main author missed. **Non-negotiable** — never skipped.

**Surfaces problems as TODOs.** Citation-metadata errors and claim-source mismatches go into `todos [<shorthand>].md` (using `revision-queue` conventions). Never auto-edits the manuscript or bibliography — substantive changes need your sign-off.

**When to use.** Late-stage manuscript review. Pre-submission. Reviewer-response prep ("a reviewer is asking what cite [7] actually says"). After heavy AI-assisted drafting.

**Why it's useful.** Catches "the AI fabricated this citation" or "the cited paper says the opposite of our claim" before reviewers do. Backward-looking audit of an artifact you already have.

---

## 3. source-quality-check — rate the references already cited

**Trigger phrases.** "rate the references", "check the quality of citations", "are these papers any good", "are we citing master's theses or top journals", "is this the right kind of source for this claim".

**Anti-triggers.** "find papers" (forward-looking — use `research-27`). "Verify what this paper says" (use `citation-deepening`). Bibliography formatting (separate format pass).

**Input.** A manuscript with existing bibliography.

**Output.** A Word-readable `.docx`. For each cite, four assessment columns plus a composite signal:

- **Venue tier** — `A*` (Nature, Science, PNAS, top discipline journals, top conferences) → `A` → `B` → `C` → `Preprint` → `Tech-report` → `Software-paper` → `Book/Chapter` → `Thesis`
- **Peer-review status** — peer-reviewed / conference-reviewed / editor-screened / preprint-only / self-published
- **Recency-sensitivity** — judged against the field (AI/ML stales in 2–3 years; foundational math is timeless)
- **Author credibility** — established researcher with prior subfield productivity, or one-off / unknown
- **Composite signal** — strong / acceptable / acceptable-with-caveat / marginal / weak

**Default scope: 8–12 cites per pass.** Pairs naturally with `citation-deepening` on the same range — the two `.docx` files are designed to be read side-by-side.

**Discipline rule: no fabricated impact factors or h-indices.** If you don't know the precise number, qualitative phrasing only ("widely regarded as a top philosophy journal", not "*Noûs* IF 3.847").

**When to use.** When a reviewer flags weak citations. When you suspect over-citing of preprints / grey literature. Pre-submission spot-check.

**When NOT to use.** Verifying claim-vs-source content (use `citation-deepening`). Citation formatting. Papers you authored yourself.

**Why it's useful.** Catches "you cited a master's thesis where there are top-journal alternatives" or "this preprint is being cited as if peer-reviewed" before a reviewer does.

---

## 4. commented-edit-roundtrip — bridge between Word margin comments and structured TODOs

Two modes. Pick by your collaboration shape.

### Mode A — Perpetual inbox (recommended for ongoing collaboration)

**The setup.** A second `.docx` lives at `revisions/[inbox] <manuscript-basename>.docx`. You keep this open in Word indefinitely and add margin comments whenever you have feedback. The **canonical** manuscript stays untouched until you explicitly ask Claude to "promote" the inbox state to canonical.

**The flow.**

- You leave margin comments on the inbox `.docx`.
- Claude `process_inbox.py` extracts new comments → TODOs (filed via `revision-queue`); marks each processed comment with a `[RECEIVED yyyy-mm-dd]` prefix in place so you can see what's been picked up.
- Claude `apply_edit_to_inbox.py` applies edits to the inbox `.md` source. Comments displaced by an edit are **archived** (anchor text + surrounding paragraph + the displacing edit + log entry ID) so nothing is silently overwritten.
- When you say "promote", Claude `promote_inbox_to_canonical.py` overwrites canonical from the inbox state, with snapshots of both pre-promotion versions saved.

**Inbox file path never changes.** You stay in the same Word window forever. Concurrency rule: scripts refuse to write while you have the inbox open in Word — close briefly, run the operation, reopen.

### Mode B — Round-trip rewrite (one-shot)

**The setup.** You hand Claude a `.docx` for revision. Claude returns two files: the rewrite, plus `commented_<original>.docx` with margin annotations of every change (anchor / before / after / why / category / output page).

**The flow.** A four-step procedure: read your existing comments → maintain a JSONL change log per edit → inject margin annotations onto a copy of the original → run a verifier that checks every diff has a corresponding log entry.

### Trigger phrases (either mode)

"process my comments", "drain the inbox", "round-trip these edits", "pick these up".

### When to use

- **Mode A** — ongoing manuscript collaboration where you're commenting weekly across many sessions.
- **Mode B** — a single one-shot rewrite pass on a snapshot.

### Why it's useful

Reading a manuscript and reading a code-style diff are different cognitive modes. This skill keeps you in editor-headspace (margin comments) while structured task-tracking happens behind the scenes. Pairs naturally with `revision-queue`.

---

## 5. revision-queue — multi-round revision state machine

**Default: two coordinated files** in your project's revisions folder.

| File | Role |
| --- | --- |
| `todos [<shorthand>].md` | Currently-open items. One section per TODO: artifact (screenshot/quote/diff) → issue → options → Claude's recommendation. |
| `completed_actions_log [<shorthand>].md` | Append-only chronological audit. One entry per resolved item, tagged `[TYPE: ACTION]` (code/text edit) or `[TYPE: TODO]` (resolved without edit — e.g., declined, prior-fix). |

`<shorthand>` is a short, memorable per-project tag (e.g., `boom`). It's resolved by the new `project-filename` skill — Claude picks it on first use of a project (or reads it from any existing `* [*].*` files) and reuses it after that. No env-var configuration needed. (This replaces the older `${USER_NAME}_*` convention as of 2026-05-10 — see [CHANGELOG.md](./CHANGELOG.md).)

**Optional 3rd file** `actions [<shorthand>].md` for asynchronous handoffs only — when one session approves and a *different* session executes (e.g., overnight loops). For interactive sessions where Claude approves and applies in the same flow, **skip this layer entirely**.

### Decisions come via .docx margin comments, not by editing the markdown

The user comments on the `todos [<shorthand>].docx` (regenerated from the `.md` by pandoc). Claude reads the comments via `commented-edit-roundtrip`'s `read_docx_comments.py`, filters by `(author, date)`, and acts. The `.md` is never the surface where the user records decisions.

### Lifecycle of a TODO

1. Claude appends a TODO to the todos file and regenerates the `.docx`.
2. You open the `.docx` in Word and leave a margin comment with your decision.
3. Claude reads the comment, applies the edit (or files a `[TYPE: TODO]` resolution if no code change is needed), appends a log entry, removes the row from the todos file.
4. Verifier (`verify_state.py`) confirms invariants: no duplicate TODO IDs, log in chronological order, every cross-link resolves, `.docx` mirrors are fresh.

### Useful organizational features

- **"Later" section** for deferred items — promote/demote via "punt" / "defer" / "active priority" without changing the TODO ID.
- **Sub-items** — a single TODO body can carry numbered sub-items that resolve incrementally; the parent stays open until all sub-items close.
- **Dated corrections** — when a TODO body needs updating across sessions, append `**Correction (yyyy-mm-dd):** ...` rather than silently rewriting. Preserves audit trail.

### Trigger phrases

"create a TODO for this", "open a revision queue", "process these", "fold this in", "close TODO 11", "demote 7 to Later".

### When to use

Long-running revision projects: manuscripts going through reviewer rounds, codebases under iterative refactor, anything where you'd otherwise drift into a single mixed `todo.md` across many sessions.

### Why it's useful

Keeps "open" / "approved" / "done" cleanly separated with a permanent dated audit trail. Pairs with `commented-edit-roundtrip` (which produces the TODOs from your margin comments).

---

## 6. tony-github-push — one-command push of a configured manuscript subdirectory

**The push contract — three rules, exact:**

1. **Only the configured `${MANUSCRIPT_DIR}` is pushed.** Sibling folders, top-level files (`MAP.md`, etc.), and anything outside that directory are NOT touched. All git commands run from inside `${MANUSCRIPT_DIR}`.
2. **Push target is the configured `${MANUSCRIPT_BRANCH}` only.** Never `main`, never any other branch.
3. **On non-fast-forward conflict, force-push.** Your local working tree is treated as authoritative for `${MANUSCRIPT_BRANCH}`.

**Configuration** (in your `~/.claude/CLAUDE.md`, see Part 3 of the setup doc):

- `MANUSCRIPT_DIR` — local subdirectory to push
- `MANUSCRIPT_REMOTE` — your manuscript repo URL
- `MANUSCRIPT_BRANCH` — branch you alone push to

**Scope discipline (intentional).** Claude does **not** auto-edit, regenerate, rename, or "clean up" anything. If you only edited the `.docx`, only the `.docx` change is committed. Push exactly what you produced, nothing else.

**Standard workflow.** `cd "${MANUSCRIPT_DIR}"` → `git status` + `git diff --stat` shown to you → `git checkout "${MANUSCRIPT_BRANCH}"` (create if missing) → `git add -A` → `git commit -m "<short factual description>"` → `git push -u origin "${MANUSCRIPT_BRANCH}"` → on rejection, `git push --force origin "${MANUSCRIPT_BRANCH}"`. You see the commit message and file list one more time before push.

**Trigger phrases.** "tony github push", "push to tony", "tony and github push them", `/tony-github-push`.

**Anti-trigger.** Generic "git push", "push the manuscript", "commit and push" — those defer to normal git workflow with explicit confirmation, no force-push behavior.

### Important caveat — only safe on solo-write branches

The force-push behavior is destructive on shared branches. **Configure this skill only for a branch you alone push to.** If others push to your `MANUSCRIPT_BRANCH`, force-pushing will silently overwrite their commits. In that case either:

- Switch `MANUSCRIPT_BRANCH` to a personal branch (e.g., `tony-edits`) that only you push to, OR
- Don't use this skill — fall back to plain `git push` so non-fast-forward errors surface and you handle them manually.

### Naming note

The skill is named "tony-github-push" for historical reasons (it was originally Jacob's skill for pushing to Tony's GitHub). The destination is fully configurable — set YOUR repo and YOUR branch via Part 3 of the setup doc, and "tony github push" pushes to *your* manuscript, not Jacob's.

### Why it's useful

One command for a routine push, with the right `cd` / branch / staging done for you. The narrow scope (one configured directory only) is a safety property — the skill physically cannot push your entire workspace by accident.

---

## 7. calendar-search — multi-calendar Google Calendar lookup (Cowork-only)

**Install scope.** Cowork only. Jacob does **not** install this on Claude Code — he doesn't want "what's on my calendar tomorrow" firing in coding sessions. If you also keep coding and personal-life surfaces separated, follow the same convention.

**Trigger phrases.** "is X on my calendar", "do I have a Y", "when is my Z", "find my W", "search my calendar", "check my cal", "what time is".

**Anti-trigger.** General to-do operations — those go to a separate to-do skill.

**Input.** A natural-language question about an event. Optionally a date hint.

**Output.** The located event with:

- Which calendar it's on (so you learn where to look next time)
- Date and time in the **event's source timezone** (the `timeZone` field — never silently converted)
- Location, description, recurrence if relevant
- A list of near-misses if no exact match was found

**Key rules the skill enforces.**

- **Never use the `fullText` query parameter.** It silently misses CJK titles and only searches one calendar. Filter in code on `summary` / `description` / `location`.
- **Always `list_calendars()` first and iterate every calendar.** Most events live outside the default primary.
- **Bilingual keyword expansion before scanning.** When you ask in English ("cactus"), also search the Chinese form (`仙人掌`); and vice versa.
- **Chunked date windows for noisy calendars** (the ones holding hundreds of recurring entries). Default to 14-day chunks rather than betting on the recovery path.
- **Preserve the event's source timezone** in the report. If an event is stored in `Asia/Tokyo`, that's the actual time at the venue — don't silently convert to local.

**Built-in personalization.** The skill ships with Jacob's calendar list (Events, Meeting, Classes, Office Hours, Tasks, Optional, Really Important Tasks, Potentials Lab, SONA Schedule, FE 3, RAs Schedule, Holidays) and a keyword-to-calendar association table that lets it triage which calendar to look at first.

**For Tony / non-Jacob users.** Replace the **Calendar reference** table near the bottom of the SKILL.md (the one starting with "Always re-fetch via `list_calendars`...") with your own calendar names. The keyword-to-calendar association table just above it is also Jacob-specific — replace those associations with what holds what in your calendar. Everything else (the universal rules above) carries over unchanged.

**When to use.** Any time you're asking about an event you believe exists somewhere on your calendar. Especially when you have many calendars, bilingual titles, or recurring habits that overflow normal queries.

**When NOT to use.** Creating new events (separate skill). Generic to-do operations. Anything not actually on a calendar (Gmail / Notes / phone reminders).

**Why it's useful.** The naive "default calendar + `fullText`" query silently fails on CJK titles and on events that don't live in the default calendar. This skill encodes the working recipe: iterate every calendar, expand keywords across languages, chunk where needed, preserve timezones. Catches what the default lookup misses.

---

## 8. project-map — `MAP.md` orientation files at folder roots

**Trigger phrases.** "set up a MAP", "create a project map", "make a MAP.md", "orient me to this folder". Also fires automatically when starting work in a new project directory without an existing `MAP.md`, or when an existing one is clearly stale (files moved / renamed / added since last update).

**Anti-trigger.** Generic "list files" / "show the directory" / `ls` — those don't need a written MAP.

**Input.** Any folder you want oriented. For a fresh MAP, the skill walks the directory. For an update, it diffs against the existing `MAP.md`.

**Output.** A `MAP.md` file at the folder root containing:

- One-line orientation — what this directory is, who's it for, current state
- Folder tree of immediate children with one-line descriptions
- Source / draft flags (`(source)`, `(claude)`, canonical)
- Provenance section for non-obvious files (especially convention-mandated names like `CLAUDE.md`, `HANDOFF.md`, `MAP.md` itself)
- Git/share status for collaborative projects (local-only vs. pushable vs. shared)

**Location encodes scope.** Always `MAP.md` at the folder root. Subfolders MAY have their own `MAP.md` only when complex enough to warrant separate orientation (same pattern as `README.md`).

**Legacy migration.** Older projects may have `INDEX.md` (the legacy name). The skill renames it to `MAP.md`, updates text references in nearby `CLAUDE.md` / `HANDOFF.md` / `README.md` / SKILL.md files, and commits the rename as a discrete commit so history stays clean. Files like `SCRIPTS_INDEX.md`, `PROJECT_INDEX.md` are different concepts and are left alone.

**When to use.** Starting a new project. Inheriting an unfamiliar codebase. After a significant reorg when the prior MAP no longer matches. Anywhere a future Claude session would benefit from a 60-second orientation.

**When NOT to use.** Quick `ls`-style questions. Anywhere a `README.md` is already authoritative and current. Folders that won't be touched again.

**Why it's useful.** Future Claude sessions (and humans) can orient to a project in one read instead of reverse-engineering structure from filenames. Particularly load-bearing in research projects where the working tree has mixed source / draft / archive material that's not obvious from filenames alone.

---

## 9. chrome-tab — open a page in the right Chrome window and tab group, without stealing focus

**Platform.** macOS + Google Chrome only. It drives Chrome's AppleScript interface; it exits with a clear message anywhere else.

**Extra install step — once.** Unlike every other skill here, this one ships an executable. After `/plugin install chrome-tab@jacob-skills`, start a new session: the plugin's SessionStart check puts a launcher at `~/.local/bin/chrome-tab` by itself and prints anything `chrome-tab doctor` finds. Or do it by hand (the `sort -V` picks the newest cached copy when two versions are present):

```
sh "$(ls ~/.claude/plugins/cache/*/chrome-tab/*/skills/chrome-tab/scripts/install.sh | sort -V | tail -1)"
chrome-tab doctor
chrome-tab list
```

The launcher runs whichever copy Claude Code has installed, so `claude plugin update chrome-tab@jacob-skills` is all a later update needs (before 0.1.3 the PATH entry was a symlink into the versioned cache directory and went stale on every update). **PyObjC** makes the focus guard fast; `doctor` prints the exact `pip install` line for your python if it is missing.

**The problem it solves.** `open report.html` has three faults: macOS hands the file to whichever Chrome window was used *last* (so a report lands in an unrelated window), it pulls Chrome in front of whatever you were doing, and the tab carries no marker of which session opened it. `open -g` does **not** fix the focus steal — Chrome activates itself regardless (measured, not assumed).

**Trigger phrases.** Fires whenever Claude is about to open an HTML file or URL in Chrome for you, and on "which Chrome window is X in", "pages keep opening in the wrong window", "stop jumping my screen".

**Usage.**

```
chrome-tab open report.html                    # the matching tab group, wherever it is; else a new one
chrome-tab open report.html --group "mail archive"  # name the topic when the file's folder isn't it
chrome-tab list                                # windows by name, with their tab groups
chrome-tab list --tabs --window "educ"         # ...and the pages in each group, for one window
chrome-tab open report.html --window "educ"    # a window you keep or named (rare)
chrome-tab open report.html --activate         # ...and bring Chrome forward, showing the page
chrome-tab open report.html --select           # ...and show it in its window, Chrome left where it is
chrome-tab name "#3" "mail archive"            # label an unnamed window
chrome-tab home                                # show the home window; `home NAME` sets it
```

**Windows are addressed by name.** Chrome exposes the label you set by right-clicking the tab strip → "Name window…" as a read/write `given name` property. So Claude can ask "the `educ` window or the `LLM and Culture` one?" instead of quoting `940044950`, and can label an unnamed window for you.

**Never a new window you didn't ask for (0.2.0).** A `--window` name that matches no open window goes to the home window (default "Claude sessions"; `chrome-tab home NAME` changes it), not to a brand-new window. Only `--new-window` makes one.

**Tab groups, via the optional helper extension (0.3.0–0.4.0).** AppleScript has no tab groups, so the plugin ships a small extension plus a native-messaging host. Once: `chrome-tab helper install`, then in Chrome `chrome://extensions` → Developer mode → Load unpacked → `~/.claude/chrome-tab-helper/extension`; check with `chrome-tab helper status`. With it running, your own grouping comes first (0.7.0): a page that is open in a tab group stays there, and another version of it, or another page of the same set, joins that group; `--regroup` moves a page when you ask. Every other page lands in its matching tab group: the topic is `--group`, else the `--window` name, else the session's earlier group, else the file's project folder; it is matched loosely against the groups in every window ("mail archive" → "Mail archive"), a match wins wherever it lives, otherwise a new group is made in the window named for the project folder (its exact name or initials, "FE" for "Free Expression"; 0.6.0), else in the home window. The extension also adds tabs in the background (nothing asks macOS to raise Chrome), reads window names from the Chrome that runs it by process id, and makes `chrome-tab where` / `chrome-tab move` possible. Without it, everything works as before, windows only.

**Claude-in-Chrome tabs beside the session's pages (optional hook).** `scripts/install-cic-hook.py` (you run it) adds a PostToolUse hook that moves a brand-new Claude-in-Chrome session group right after the group this session's pages went to, else into the window named for the session's project folder, else into the home window. Needs the helper.

**A page never takes over a window's tab strip (0.5.0).** Which tab a window shows is yours: a page is added in the background, in its tab group, and waits there, whatever app or window you're in. `--select` shows it in its window and `--activate` also brings Chrome forward — the only two ways a page comes to the front. Before 0.5.0 the rule protected only the window in front, so a page opened while you were in another Chrome window was left selected there. The extension reports the shown tab before and after each open, so the command prints "(in the background — 'X' still shows the tab it did)" as a measurement, and flags it as a bug if it ever changed. Because nothing comes forward, Claude is told to name the window and group when it says a page is ready.

**Re-opening a file that's already open** reloads that tab in place instead of piling up duplicates, without bringing it forward — unless you're reading it right now (Chrome frontmost + that window on top + that tab active), in which case the new render opens beside your copy and your view is left alone.

**Optional guard hook.** `scripts/install-hook.py` adds a `PreToolUse`/`Bash` hook that refuses `open <file>.html` and names the replacement, so the habit can't survive a session that never read this skill. It short-circuits in shell (~3.6 ms) unless the command contains "open" at all, and ignores `open -a`/`-b`, folders, PDFs, `openssl`, and `chrome-tab open` itself. `--remove` undoes it; it backs up `settings.json` first. **It registers your own machine's path** — don't copy Jacob's hook entry out of a snapshot.

**When to use.** Any setup where Claude renders HTML for you to read (see the render-before-review convention) and you keep more than one Chrome window open.

**Why it's useful.** Reports stop landing in random windows, and Claude stops yanking your screen mid-task.

---

*Maintained by Jacob. Suggestions welcome via [GitHub issues](https://github.com/Xtzj2333/jacob-skills/issues) or PRs from a fork — please don't push directly to this repo. See [COLLABORATOR_SETUP.md](./COLLABORATOR_SETUP.md) for install + configuration.*
