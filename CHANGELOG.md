# Changelog

## 2027-01-01 — `chrome-tab` 0.7.0: your tab groups come first

**TL;DR:**

```
claude plugin marketplace update jacob-skills
claude plugin update chrome-tab@jacob-skills
chrome-tab helper install
```

Then start a new session. The last line matters if you use the helper extension: it reloads the extension by itself, and without it the new rules don't apply.

Refreshing a page with `--group X` used to move its tab into X. If that was the only tab in a group you had made, Chrome deleted the group. Now:

1. A page that is open in a tab group is reloaded there and stays, whatever group or window Claude names.
2. A new page joins the group of a related one: another version of the same file, or a page from the same set (a subfolder of its own inside a reports folder).
3. Everything else is placed by topic, as before.

Ask for a page to be moved and Claude uses `--regroup`. `chrome-tab list --tabs` shows the pages in each group, so Claude can find the group you already have for a topic. The tool can't tell who made a group, so it treats every group as yours.

## 2026-12-31 — `show-manuscript-changes` (new)

**TL;DR:**

```
claude plugin marketplace update jacob-skills
claude plugin install show-manuscript-changes@jacob-skills
python3 -m pip install pymupdf
```

Then start a new session. Word files also need LibreOffice.

When Claude proposes, explains or makes specific edits to a manuscript, it now shows each one on the typeset page: the old passage with the changed words in red, the new one in yellow, the exact From → To wording, and the reason. It works on a copy until you approve the edit. The skill fires by itself; you can also ask "show me what you want to change". `chrome-tab` and `decision-forms-html` are used if you have them, and are not required.

## 2026-12-26 — `decision-forms-html` 0.3.0: copied responses name their page

**TL;DR:** `claude plugin marketplace update jacob-skills`, then `claude plugin update decision-forms-html@jacob-skills`, then start a new session.

**Copy all** used to start with a bare `# My responses`, so a paste into a new chat (or Codex, or Slack) didn't say which page it answered. `form-pattern.js` now fills in the page's title, full path, load time and copy time. **Download JSON** carries the same details under `page`, and its filename includes the page's name.

- If the file was saved after **Page loaded**, the answers are to an earlier version of the page.
- On a hosted page the path is the URL without its query or hash.
- Pages already built keep the old heading until they are rebuilt. Anything that looks for a line that is exactly `# My responses` should match the start of the line instead.

## 2026-11-27 — Literature bundle: `literature-review` (new), `paper-retrieval` and `paper-search` rewritten, `citation-deepening` updated

**TL;DR:**

```
claude plugin marketplace update jacob-skills
claude plugin install literature-review@jacob-skills
claude plugin install paper-retrieval@jacob-skills
claude plugin install paper-search@jacob-skills
claude plugin update citation-deepening@jacob-skills
```

(`update` instead of `install` for any you already have.) Then start a new session.

### Note for Tony's Claude Code and Codex: use Tony's library, not Jacob's

These skills download paywalled papers through **the user's own** university library, signed in in their Chrome.
Every worked example in them is Jacob's: **UC Berkeley** (LibKey library 83, proxy `libproxy.berkeley.edu`, CalNet
sign-in). Tony is presumably at **Northwestern**, so his sessions use Northwestern's library and never Berkeley's.
`paper-retrieval/references/libraries.md` has a Northwestern row:

- LibKey library **72**
- proxy **`turing.library.northwestern.edu`** (hyphenated hosts such as `doi-org.turing.library.northwestern.edu`, or
  the `https://turing.library.northwestern.edu/login?url=` prefix), NetID sign-in

The values were checked on 27 Nov 2026 against LibKey's library list and the proxy's own EZproxy reply, but no real
download has been made with them yet. Confirm the institution with Tony once, check the first paper, and then save
it in his memory or CLAUDE.md (e.g. "My library: Northwestern, LibKey 72, proxy turing.library.northwestern.edu") so
later sessions don't ask. `paper-retrieval/references/berkeley-notes.md` is Berkeley's experience only: which
journals it doesn't license, and APA journals going through ProQuest. Northwestern starts its own notes file.

Codex: if Codex installed these plugins from this marketplace, update them there and it reads the same files. If
it reads skills from `~/.agents/skills`, copy the three skill folders there.

### What they do

- **`literature-review`** is the entry point for a whole literature review or reading guide on the user's own
  project: "is there literature on my idea", "actually download the papers and read them", "double-check the review
  against the raw papers". It covers four shapes of work (reading guide, full-text review, paper-by-paper
  double-check, integrating reviews), the agent briefs that worked, and nine scripts. The scripts file each PDF and
  check it's the right paper, check references against CrossRef, list every citation site, and check that quotes
  appear verbatim.
- **`paper-retrieval`** gets one paper or a batch. It tries open access by API first (OpenAlex, Semantic Scholar;
  no email is sent anywhere), then the library in your signed-in Chrome. Saves are real-click and verified on disk,
  and every PDF gets an identity check.
- **`paper-search`** finds and verifies papers, with fallbacks when Scholar Gateway is down.
- **`citation-deepening`** now gets Wiley, Elsevier, APA and other paywalled papers through the library instead of
  marking them abstract-only, and finds every place a numbered reference is cited (ranges and lists included).

### Ground rules the skills enforce

It never types a password or approves Duo; a sign-in page is handed to you. Chrome browses as you, so it stops using
a publisher at the first bot check and fetches one paper at a time, ≥ 20 s apart (Elsevier ≥ 120 s, last). No
email address goes to Unpaywall, CrossRef or anyone else.

### Needs on your Mac

Python 3; `pdftotext`, `pdfinfo` and `pdftoppm` (`brew install poppler`); `tesseract` only for scanned PDFs;
Claude-in-Chrome for library downloads. Optional: the `paper-search` command-line tool, from a clone of
github.com/openags/paper-search-mcp at `~/paper-search-mcp`.

## 2026-11-17 — `claude-env-sync` 0.8.2: Cowork skills are found again after Desktop moved them

**TL;DR:** `claude plugin update claude-env-sync@jacob-skills`. Only matters if you use Cowork (Claude Desktop) skills; nothing to redo otherwise.

**What was wrong.** Claude Desktop (~mid-November 2026) stopped extracting the skills you uploaded to your claude.ai
account into `local-agent-mode-sessions/skills-plugin/…/skills/`. It now syncs them as *account plugins* under
`local-agent-mode-sessions/<account>/<org>/rpm/plugin_<id>/skills/<name>/`, listed in `rpm/manifest.json` under the
pseudo-marketplace "My Uploads". 0.8.1 only looked in the old folder, so the first publish after Desktop's migration
dropped every user-authored Cowork skill from `skills_cowork` — which read as "no longer in Cowork" when nothing had
changed (Jacob's 2026-11-17 snapshot lost `calendar-search`, `jacob-todos`, `oishi-lab-meeting`, `sl` this way).

**What it is now.** Both the publisher and the comparer read both locations: the old one first (Anthropic's built-ins
still live there), then the "My Uploads" account plugins. Marketplace plugins the account installed (they also sit in
`rpm/`, with a real marketplace name) are left out, as before. Snapshot format `0.8.2`; no new fields.

## 2026-09-30 — `chrome-tab` 0.6.0: pages find the project's window

**TL;DR:** `claude plugin update chrome-tab@jacob-skills`. No helper reinstall: the extension didn't change.

**What was wrong.** With no matching tab group, a page went to the home window even when a window named for the
project was open (a window "FE" for a folder "Free Expression"). Claude-in-Chrome's browsing tabs did the same:
a session that hadn't opened a page yet had its browsing group carried out of that window into the home window.

**What it is now.** Before the home window, chrome-tab looks for an open window named for a folder the file or
session sits in: its exact name, or its initials in capitals ("FE" ⇔ "Free Expression"). Initials also count
when matching tab groups.

**Shorter skill.** SKILL.md is cut by about 70% (it loads in full every time the skill fires); the history and
implementation detail moved to `DEVELOPMENT.md`.

## 2026-09-20 — `chrome-tab` 0.5.0: a page never takes over a window's tab strip

**TL;DR:** `claude plugin update chrome-tab@jacob-skills`, then — if you run the helper extension —
`chrome-tab helper install`, which copies the new files in and asks the extension to reload itself (no click).
Nothing else changes.

**What was wrong.** The rule "nothing you're looking at changes" only ever protected the Chrome window that was
in front. Any other case counted as "away", and the page was left *selected* in its target window so it would be
showing when you next went there. If you were working in a different Chrome window — the common case, since
pages land in whichever window holds their tab group — the tab strip you came back to had changed under you.

**What it is now.** Which tab a window shows is yours. A page is added in the background, inside its tab group,
and waits there, whatever app or window you are in. `--select` shows it in its window, `--activate` does that
*and* brings Chrome forward; those are the only ways a page comes to the front. `--no-select` is the default now
(still accepted, hidden from `--help`).

**Measured, not assumed.** In a throwaway Chrome with the real extension: `tabs.create({active:false})`,
`tabs.group()` making a brand-new group, `tabGroups.update()` and `tabGroups.move()` into another window all
leave every window showing the tab it showed — only an explicit `tabs.update({active:true})` moves you. So
grouping was never the culprit, and neither was the Claude-in-Chrome mover hook. The extension now reports the
window's shown tab before and after each open, so `open` prints "(in the background — 'X' still shows the tab it
did)"; if it ever changes without `--select` you get a ⚠ line and a `tab-switch` entry in
`~/.claude/chrome-tab-focus.log`. A 0.5.0 command talking to a 0.4.x extension still selects, and says so with
the one-line fix.

**Because a page never comes forward, say where it landed.** The skill now tells Claude to name the window and
the group ("it's in *miscellaneous*, group *Proseminar*") when it tells you a page is ready.

Also in this release: `DEVELOPMENT.md` (file map, how a page gets placed, the hook's decision path, state on
disk, how to test without touching your own Chrome, release steps, and the Chrome facts that each took a day to
learn) ships with the plugin for the first time.

## 2026-09-17 — `chrome-tab` 0.4.0: no more window per topic; tab groups, a real tab move and a quiet open path via an optional helper extension; Claude-in-Chrome tabs placed beside the session's pages

**TL;DR for anyone on the plugin:** `claude plugin update chrome-tab@jacob-skills`. Nothing else is required: without the helper you get 0.2.0's behaviour (below) and everything still works over AppleScript. The helper and the hook are opt-in, each one command plus, for the extension, one click in `chrome://extensions`.

### 0.2.0 — a `--window` name that matches no open window no longer makes a window

Sessions pass `--window "<topic>"`, and for a topic no window had, chrome-tab created a brand-new window. On one Mac that was 76 windows in five weeks. Now such a page goes to the **home window** (default "Claude sessions"; `chrome-tab home NAME` changes it) and the output says so. Only `--new-window` (now requires `--window NAME`) or a missing home window makes a window. Re-opening a page reuses its tab even after an in-page link added a `#fragment`.

### 0.3.0 — the helper extension (optional)

Chrome's AppleScript has no tab groups, its `move` closes a tab and opens a blank one, and every URL it sets asks macOS to raise Chrome. A small MV3 extension (`helper/extension`, permissions: tabs, tabGroups, nativeMessaging, alarms) plus a native-messaging host (`helper/chrome_tab_host.py`, a Unix socket only your user can open) does those jobs through the extension API instead. Setup, once:

```
chrome-tab helper install     # copies the files to ~/.claude/chrome-tab-helper and registers the host with Chrome
# then in Chrome: chrome://extensions → Developer mode → Load unpacked → ~/.claude/chrome-tab-helper/extension
chrome-tab helper status      # running? which version? round trip?
```

With it running: `--group NAME` puts a page in a tab group (created and coloured if missing), `chrome-tab where <tab-id>` and `chrome-tab move <tab-id> --window NAME` work, `list` shows each window's groups, and pages are added in the background by the extension so nothing asks macOS to bring Chrome forward. Window names are read from the Chrome that runs the helper by process id, so a headless copy of Chrome launched by another job can't answer in its place. `chrome-tab helper uninstall` removes it.

### 0.4.0 — every page lands in its matching tab group

With the helper running, the tool picks the group itself, so nothing depends on a session remembering a rule: the topic is `--group`, else the `--window` name given on this call, else the group this session used before, else the file's project folder (`<project>/reports (claude)/…`), else the current folder. It is matched loosely against the groups in every window (same words ignoring case and punctuation, or each word of the shorter name starting a word of the longer one: "mail archive" → "Mail archive", "Furniture" → "Furnitures"; short names like "FE" only match exactly). A match wins wherever it lives; otherwise a new group in the home window. The output names the group and, when it made a new one, lists the others in that window; re-running with `--group` moves the page. Claude-in-Chrome's own groups ("Claude", "✅Claude") are never matched or added to.

### Claude-in-Chrome tabs beside the session's pages (optional hook)

The Claude-in-Chrome extension creates each session's tab group in whichever window had focus last. `scripts/install-cic-hook.py` (you run it; it edits `settings.json` with a backup, `--remove` undoes it) adds a PostToolUse hook on `tabs_context_mcp`, `navigate` and `browser_batch`. When one reports a brand-new one-tab session group, the hook has the helper move the whole group right after the group this session's pages went to, else into the home window. It moves only that group, once, never an active tab, never creating a window; if the target window isn't open it moves nothing and the session is told. Verified live: about 2 s, nothing raised, the session keeps working. Decisions go to `~/.claude/chrome-tab-helper/hook.log`.

### Tests

`scripts/test-target.py` (placement, pure logic), `scripts/test-helper.py` and `scripts/test-cic-hook.py` (the real extension and host in a throwaway headless Chrome for Testing; set `CHROME_TAB_TEST_BROWSER`), `scripts/test-pickup.py` (0.1.3's launcher). Any browser launched for tests needs `--use-mock-keychain --password-store=basic`, or macOS shows a keychain password dialog.

## 2026-09-15 — `chrome-tab` 0.1.3: updates take effect by themselves; `chrome-tab doctor`; PyObjC no longer degrades silently

**TL;DR for anyone on the plugin:** `claude plugin update chrome-tab@jacob-skills`, then start a new session — nothing else. The plugin's new SessionStart check replaces the old version-pinned symlink in `~/.local/bin` with a launcher that always runs the installed copy, and prints whatever `chrome-tab doctor` finds (PyObjC missing, PATH). If you would rather not wait for a session start:

```
sh "$(ls ~/.claude/plugins/cache/*/chrome-tab/*/skills/chrome-tab/scripts/install.sh | sort -V | tail -1)"
```

### What was wrong

`install.sh` symlinked `~/.local/bin/chrome-tab` into the plugin cache's *versioned* directory (`…/chrome-tab/0.1.1/…`). An update creates a new directory beside it, so the symlink kept running the old copy while `/plugin update` reported success — Tony ran 0.1.1 for two weeks after 0.1.2 shipped (2026-09-15). The 2026-09-03 entry's re-run line also used a path shape (`cache/jacob-skills/*/plugins/chrome-tab/…`) that does not match the per-plugin cache layout (`cache/jacob-skills/chrome-tab/<version>/…`); the line above is the corrected one, and it picks the newest copy when two versions are cached (a bare glob hands `sh` the oldest).

PyObjC (`pyobjc-framework-Cocoa`) is what lets the focus guard poll every 3 ms and re-activate your app in-process. It ships with Anaconda's python, not with Apple's or Homebrew's. Without it the guard still works, on a 50 ms `lsappinfo` + `open -b` path where a jump can show for a frame or two — and nothing said so.

### What 0.1.3 does

- **Launcher instead of symlink** when installed from a plugin cache: it runs the copy in `installed_plugins.json` (then the highest non-orphaned cached version, then the copy it was installed from). A source checkout keeps its plain symlink, so edits there stay live.
- **`chrome-tab doctor [--quiet]`** — stale or missing PATH entry, another `chrome-tab` shadowing it, `~/.local/bin` on PATH, PyObjC for the python that actually runs the tool with the exact `pip install` line (`--break-system-packages` added when that python is externally managed, i.e. Homebrew's), macOS/Chrome. Exit 1 when anything is marked ✗. `install.sh` ends with it.
- A cached copy that is not the installed one **hands over to the installed one** and says so on stderr — the rescue for PATH entries made the old way.
- `open` prints one line whenever the guard ran without PyObjC.
- **SessionStart hook** (`scripts/session-check.sh`, registered by the plugin's `hooks/hooks.json`): fixes the PATH entry if it is missing or pinned into a cache directory, never touches a symlink that points at a source checkout, then prints `doctor --quiet`. Silent when there is nothing to say.
- `chrome-tab --version`.
- `scripts/test-pickup.py`: 11 tests against a throwaway `$HOME` (they never touch `~/.claude`).

## 2026-09-03 — `chrome-tab` 0.1.2: the blink is gone (re-run `install.sh`); `chat-substitute-html` 0.3.0 trimmed

**TL;DR for anyone on `chrome-tab` 0.1.0 or 0.1.1:** opening a page could pull Chrome in front of you and shove you back 100–400 ms later, *twice per page*. That was the tool's own design, not a Chrome bug, and 0.1.2 fixes it. Update and re-run the installer:

```
/plugin update jacob-skills
sh ~/.claude/plugins/cache/jacob-skills/*/plugins/chrome-tab/skills/chrome-tab/scripts/install.sh
```

### What was actually wrong

Setting a tab's URL over AppleScript **asks macOS to bring Chrome forward** — new window or existing one, and Chrome asks twice, the second time ~0.4 s later. Creating an empty tab and reloading do not. The tool cannot suppress the request; it can only undo it.

0.1.1 undid it *after the fact*: a 100 ms poll noticed Chrome in front, then `open -b` took another 100–300 ms to put you back. Two visible blinks per render, by design. 0.1.2 arms the guard **before** the navigation is sent — a thread polling the frontmost app every 3 ms, re-activating your app in-process via PyObjC, watching until 1.6 s past the call so the delayed second raise is caught too. `open -b` stays as the fallback if macOS ignores the polite request for 250 ms.

### The rule 0.1.2 enforces: nothing you are looking at changes

Not your app, not Chrome's window order, not the tab of a window you have in front, not whether a window is minimized. Concretely:

- A new tab opens **behind** the tab you're reading (tab selection never raises anything, so this is silent); if you're not looking at that window, the new tab is left selected so it's what you see when you come to it.
- Chrome's window order is restored, then re-checked after the 1.6 s watch.
- A minimized target window is **re-minimized** — adding a tab un-minimizes it (measured), which is where stray windows were coming from.
- Reloads skip the watch entirely (reloading never activates Chrome), so re-renders are quick again.
- Every run reports what happened: how many times Chrome came forward and for how long, plus `(focus left where it was)`. Those closing lines are measurements, not promises — anything else is a bug report. A `guard` line lands in `~/.claude/chrome-tab-focus.log` whenever Chrome came forward at all.

`--activate` remains the explicit opt-out when you *do* want to be taken to the page.

### A finding worth knowing if you ever measure focus on macOS

macOS (26.5) **declines activation requests from apps you aren't using while you're actively using the one in front**, and grants them once you've been idle a while. Measured 2026-08-20 (idle 200+ s): Chrome took the front on every navigation. Measured 2026-09-03 (keyboard touched 3–20 s earlier): Chrome never got it, and neither did an `open -b` from our own script.

Two consequences. The flash shows up when you're *reading or thinking*, not when you're typing — which is why it feels random. And any focus test that printed "measured clean" while a human was at the keyboard proved nothing. `scripts/focus-regression.py` (new in 0.1.2) is the harness that waits for a 4-minute idle window before it measures, and aborts the moment you touch anything.

### Requirements and the one limit left

The fast path needs **PyObjC** (`python3 -c "import AppKit"`). Without it the guard degrades to the old 50 ms / `open -b` behaviour rather than failing.

The limit: there is no way to load a page into a Chrome tab over AppleScript without making that activation request, so the tool still *undoes* the raise rather than preventing it. The only route with zero requests is a Chrome extension plus a native-messaging host; not built, and deliberately deferred until the guard's own log lines say how long the intervals actually are.

### Restore-focus hooks: recommended OFF

`scripts/install-focus-hook.py` installed an experimental `PreToolUse`/`Stop` pair that recorded where you were before Claude browsed and put you back afterwards. **Remove them** — `python3 .../scripts/install-focus-hook.py --remove`. They answered their question on 2026-08-20 (the Claude-in-Chrome extension never moves focus). Left installed, their only remaining effect was on *you*: they fired five times over a week, every one right after a `chrome-tab open`, restoring you out of the page you had just walked into Chrome to read. The `block-bare-open` guard hook is unaffected and stays.

### `chat-substitute-html` 0.3.0 — 494 → 325 body words

Every rule was traced to where it came from. Restored one sentence that had been dropped: *it is not a template — no mandated sections, banners, pills, or layout; write it the way you'd write the chat reply.* Dropped two mandates that Claude had added to rule 3 without approval (create the archive file empty in the same turn; pins are single-occupancy). Rule 4 compressed, rules 1/2/5 untouched. Behaviour is unchanged everywhere the behaviour was Jacob's — this is a de-accretion pass, not a redesign. Plugin description also replaced; the old one still advertised a shape the skill retired in July.

### `sync-cowork-skill` — no longer publishes `__pycache__`

A source skill whose scripts get imported at runtime leaves `scripts/__pycache__/*.pyc` behind, and the sync copied it into the published plugin, so machine-specific bytecode was shipping to collaborators. The skills repo already gitignored it; the sync path did not. Fixed.

## 2026-08-15 — HTML-reply skill cluster refreshed; new `chrome-tab` plugin; `decision-forms-html` gains comment boxes

**TL;DR:** Three things. (1) The four skills governing how Claude renders HTML replies were de-duplicated and republished, and all four now carry a `version` field for the first time — they had none, so `/plugin install` may previously have been a silent no-op (see the 2026-05-12 entry for that footgun). (2) The one *functional* change: `decision-forms-html`'s `references/form-pattern.js` gained the **archive-chip comment box** — if you installed before today, your pages have chips but no comment boxes at all. (3) **New plugin `chrome-tab`** (macOS + Chrome): opens rendered HTML in a *named* Chrome window without stealing focus. Related: Jacob's env snapshot now carries a `PreToolUse` hook that points into *his* filesystem — install the plugin and use its own installer rather than importing that path.

### Skill changes

| Plugin | v | What changed |
|---|---|---|
| `chat-substitute-html` | 0.2.0 | 756 → 560 words. Rule 3's 448-word paragraph became six scannable sub-points. Rule 1 no longer restates file placement (that's `reports-catalog`'s job) or the open-mechanism (that's the user's `CLAUDE.md`). Every rule preserved — nothing dropped, only relocated. |
| `decision-forms-html` | 0.2.0 | **`form-pattern.js` 231 → 287 lines: archive chips now have paired comment boxes** (`chipComment` — persists to localStorage, rides Copy-all as a `## Card comments` block, follows the PROCESSED auto-clear lifecycle). Description rewritten to name triggers rather than list features. |
| `reports-catalog` | 0.2.0 | Description trimmed of its procedure recital. Absorbed the "Claude-infrastructure work has no owning project" placement rule that `chat-substitute-html` had been duplicating. |
| `markdown-report-builder` | 0.2.0 | Description now opens with "Use when Jacob asks to…" instead of describing the pipeline (the body already does that). No behaviour change. |

The organising principle was **one home per fact**: three facts were each stated in three or four places, so each now lives in exactly one skill and the others cross-reference it.

### ⚠️ If you run `env-compare` against `jacob_main.json`: skip the hook

The snapshot now includes a hook in `settings.json`:

```json
"PreToolUse": [{ "matcher": "Bash",
  "hooks": [{ "type": "command",
    "command": "sh \"${HOME}/Claude/tools/chrome-tabs (claude)/hooks/block-bare-open.sh\"" }] }]
```

That script belongs to the `chrome-tab` tool. **If you haven't installed the new `chrome-tab` plugin (below), the path won't exist on your machine** and the hook exits **127** — a hook error, which does *not* block anything, but will surface as noise on every Bash call. Either install the plugin and let *its* installer register the hook at the right path, or decline this item when `env-compare` walks you through the diff. **Don't import the raw path** — it points into Jacob's `~/Claude/tools/`, not into your plugin cache.

What it does, for context: it refuses `open <file>.html` in Bash, because on macOS that hands the file to whichever Chrome window was used last and pulls Chrome in front of whatever you were doing. (`open -g` does not help — Chrome activates itself regardless; measured.) The replacement, `chrome-tab`, puts the tab in a *named* Chrome window without stealing focus.

### New plugin: `chrome-tab` v0.1.0 (macOS + Chrome only)

Opens an HTML file or URL in a **named** Chrome window without stealing focus. Solves three faults of bare `open` on macOS: the tab lands in whichever window was used last, Chrome yanks itself in front of whatever you were doing, and the tab carries no marker of which session opened it. `open -g` does not fix the focus steal — Chrome activates regardless.

```
/plugin install chrome-tab@jacob-skills
sh ~/.claude/plugins/cache/jacob-skills/*/plugins/chrome-tab/skills/chrome-tab/scripts/install.sh
chrome-tab list
```

`install.sh` symlinks the tool into `~/.local/bin` and tells you if that isn't on your PATH. Pass `--hook` to also install the guard hook — it resolves its own location, so it registers the correct path for *your* machine rather than Jacob's.

Two conventions the skill teaches Claude: **address Chrome windows by their given name** (the label from right-clicking the tab strip → "Name window…", which Chrome exposes as a read/write AppleScript property) rather than by opaque numeric ids; and **one reused window per project/topic**, because Chrome's coloured tab groups can't be scripted at all — they're an extension-only API that refuses `file://` URLs, so a named window is the only grouping available to local files.

Skip this plugin entirely if you're not on macOS; the tool exits with a clear error elsewhere.

Same caveat for the CLAUDE.md diff: Jacob's global §3 now says to open HTML with `chrome-tab` rather than `open`. That line is machine-specific — keep whatever works on yours.

### Pickup on the collaborator side

```
/plugin marketplace update jacob-skills
/plugin install chat-substitute-html@jacob-skills
/plugin install decision-forms-html@jacob-skills
/plugin install reports-catalog@jacob-skills
/plugin install markdown-report-builder@jacob-skills
```

Verify the comment-box fix actually landed — the one worth checking, since it's the only functional change:

```
grep -c chipComment ~/.claude/plugins/cache/jacob-skills/*/plugins/decision-forms-html/skills/decision-forms-html/references/form-pattern.js
```

Should print **4**. If it prints 0, the marketplace update didn't take: confirm your marketplace clone is current, then reinstall.

---

## 2026-05-22 — `jacob-todos` v0.2 (full system bundled, not just SKILL.md)

**TL;DR:** `jacob-todos` previously shipped trigger-only (just `SKILL.md`). v0.2 bundles the real machinery — scripts, instruction docs, sanitized JSON templates — under `skills/jacob-todos/system/`, with a first-time-setup section in `SKILL.md` that scaffolds `<workspace>/to do/` on demand. Calendar IDs are no longer hard-coded in `gcal_todo_instructions.md`; they live in `state_v3.json.calendar_config` so a new user fills them in once.

### `jacob-todos` v0.2

- **Bundled `system/` folder** beside `SKILL.md` with:
  - `state_v3.template.json`, `tasks_v3.template.json` — empty/example templates (no personal data).
  - `cowork_instructions.md`, `gcal_todo_instructions.md`, `MAP.md` — genericized; calendar-specific values moved into `state_v3.json.calendar_config`.
  - `scripts/build_check_in.js`, `build_per_task_recs.js`, `pickup_actions.js`, `parse_comments.py`, `task_verbs.js`, `package.json` — copied as-is (no hard-coded personal paths or IDs).
- **First-time setup section in `SKILL.md`.** Triggers on "set up the to-do system" / "install jacob-todos" / "scaffold the to-do system". Walks Claude through: create the workspace folder structure, copy templates into place, `npm install` inside `scripts/`, prompt the user to fill in `calendar_config`, run the first check-in.
- **Sanitization.** Live `tasks_v3.json` and `state_v3.json` are NOT shipped — replaced with 2-task and defaults-only templates respectively. Real calendar IDs, primary email, personal contact names, and project content are removed.
- **plugin.json now carries a `version` field** (was missing).

### Pickup on the collaborator side

- `/plugin marketplace update` then `/plugin install jacob-todos@jacob-skills` (or just `/plugin update jacob-todos`).
- After install: "set up the to-do system" in chat — Claude reads the new SKILL.md, scaffolds `<workspace>/to do/`, and prompts for `calendar_config` values.

---

## 2026-05-12 — `claude-env-sync` v0.4 (skill bodies + external CLIs) and manifest-version bump

**TL;DR:** `claude-env-sync` now captures (a) full SKILL.md + bundled-file content for personal skills under `~/.claude/skills/`, and (b) an external CLI inventory (`uv tool list` + `brew leaves`) so the diff flags binaries that MCP servers depend on. Also: the plugin manifest version is now bumped on every release (the v0.4 code shipped initially without a manifest bump, so `/plugin install` was a silent no-op — fixed in commit following `cf6c7bf`).

### `claude-env-sync` v0.4

- **Snapshot format 0.3 → 0.4.** Backward-compat preserved.
- **New capture: user skill bodies.** Full SKILL.md text + bundled text files for each `~/.claude/skills/<name>/`. Third-party skills (marker files like `LICENSE`, `pyproject.toml`, `package.json`) keep their SKILL.md but skip the bundle — install those upstream. Per-skill opt-out via `.envsync-skip-body`. Per-file 150 KB cap, per-bundle 500 KB cap.
- **New capture: external CLI inventory.** Best-effort `uv tool list` and `brew leaves`. Surfaces, on the import side, tools that exist on the source machine but not the receiving one, with the install command beside each.
- **New: version-skew warning.** The comparer now emits a clear warning (stderr + JSON field + HTML banner) when the snapshot was produced by a newer publisher than the local comparer. Prevents silent feature gaps.
- **Manifest version is now load-bearing.** `plugin.json` "version" is bumped on every release so `/plugin install <plugin>@jacob-skills` actually pulls fresh code. (Lesson from the v0.4 silent-no-op incident: Claude Code skips the upgrade when the manifest version is unchanged, even if the script files are newer.)

### How to upgrade on the import side

```
/plugin marketplace update jacob-skills
/plugin install claude-env-sync@jacob-skills
```

Verify with `head -3 ~/.claude/plugins/cache/jacob-skills/*/plugins/claude-env-sync/.claude-plugin/plugin.json` — should show `"version": "0.4.0"`. If still 0.3.0, the marketplace update didn't take; check that the marketplace clone is current.

---

## 2026-05-11 — `project-map` skill + `claude-env-sync` v0.3

**TL;DR:** New `project-map` skill produces and maintains `MAP.md` orientation files at folder roots (legacy `INDEX.md` name is migrated). `claude-env-sync` plugin bumped to v0.3 with stronger version-pinning of installed plugins and zero-false-positive self-compare.

### `project-map` (new plugin)

- Folder-orientation skill — creates `MAP.md` at a project root and updates it when files move/rename/add. Subfolder MAPs are optional, used only when the parent's MAP can't describe a subfolder in one paragraph.
- Migrates legacy `INDEX.md` files to `MAP.md`, including text references in nearby `CLAUDE.md` / `HANDOFF.md` / `README.md` / SKILL.md.
- Anti-triggers `ls`-style questions — only fires when a written orientation file is genuinely warranted.

### `claude-env-sync` v0.3

- **Snapshot format bumped 0.2 → 0.3.** Backward-compat preserved: v0.1 and v0.2 snapshots still load; missing fields are treated as empty.
- **New capture:** `~/.claude/plugins/installed_plugins.json`. Pins, for every installed plugin, the version + git commit SHA + install date. The diff now answers "are we on the same plugin versions?" directly — strictly more useful than per-file diffs of plugin caches.
- **Bug fix — asymmetric comparison.** The publisher applies redaction + `${HOME}` normalization before writing snapshots; the comparer previously read local files raw. Self-compare was producing false positives (MCP servers, central files showing as "different" by 10 chars — exactly one un-normalized home path). The comparer now mirrors the same transforms on local reads.
- **Bug fix — skill listing pollution.** Skill enumeration now requires `SKILL.md` at the top of each candidate directory. Drops `.git/` and bundle directories (e.g. `academic-research-skills`) that were polluting the user-skills list.
- **New capture:** central reference files under `~/Claude/` (currently `manuscript-rules.md`) — for lab-agnostic project rules `@`-imported by project-local `CLAUDE.md`.

### `SKILLS_OVERVIEW.md` updated

Reflects the new plugin count: 8 collaborator-facing skills (added `project-map`), 1 utility called by others (`project-filename`, unchanged), 2 Jacob-internal plugins (`sync-cowork-skill` + new `claude-env-sync`).

---

## 2026-05-10 — `USER_NAME` retired, replaced by `project-filename` skill

**TL;DR:** The three skills that produced per-user files (`revision-queue`, `commented-edit-roundtrip`, `citation-deepening`) no longer use a `USER_NAME` environment variable. A new skill, `project-filename`, defines a per-*project* naming convention instead.

### What changed

- **New plugin:** `project-filename` — a tiny shared skill that resolves filenames using the pattern `<role> [<project>].<ext>`, where `<role>` is the kind of file (`todos`, `actions`, `inbox`, `completed_actions_log`) and `<project>` is a short, memorable shorthand for the current project.
- **`revision-queue` scripts (`close_todo.py`, `verify_state.py`, `execute_action.py`, `regen_docx.sh`)** now accept filenames as explicit CLI arguments instead of constructing them from `$USER_NAME`.
- **`commented-edit-roundtrip` and `citation-deepening`** docs updated to point at the new convention. (Neither skill had script-level dependencies on `USER_NAME` — the references were documentation-only.)

### Why

- **DRY:** the naming convention was duplicated in three skills' `SKILL.md` sections. It's now in one place.
- **Per-project, not per-user:** the previous convention encoded *who* the files belong to (`jacob_todos.md`, `tony_todos.md`). The new convention encodes *which project* the files belong to (`todos [boom].md`), which is what actually matters when collaborators share a project.
- **No env-var coupling:** scripts no longer read environment variables. The naming decision lives in Claude's reasoning at call time; scripts stay agnostic.

### Migration (for collaborators)

If you have existing files from before this change, rename them once:

```
jacob_todos.md      →  todos [<your-shorthand>].md
jacob_actions.md    →  actions [<your-shorthand>].md
jacob_inbox.docx    →  inbox [<your-shorthand>].docx     (only if you used this — most projects don't)
completed_actions_log.md  →  completed_actions_log [<your-shorthand>].md
```

`<your-shorthand>` is a short, memorable tag for the project — e.g., `boom` for "Bottom Up Wellbeing." Claude will help you pick one when it first invokes the `project-filename` skill in a project; it can also read an existing shorthand from any `[<shorthand>]`-tagged file already in the project root.

After the rename, no further migration is needed. The `project-filename` skill detects the existing shorthand automatically on subsequent calls (it globs `* [*].*` in the project root before generating anything new).

### CLAUDE.md cleanup

If your global `~/.claude/CLAUDE.md` had a `USER_NAME=` line (per the old setup instructions), you can remove it — the variable is no longer read by any skill. The `manuscript-push` configuration block for `tony-github-push` is unaffected.

### Backwards compatibility

None. This is a clean break — scripts no longer accept the old form. The rationale is that running these scripts independently of Claude (e.g., from a plain terminal) is rare; in practice Claude invokes them with explicit filename arguments. If you do need to run them by hand, pass the filenames directly.

See `plugins/project-filename/skills/project-filename/SKILL.md` for the full resolution algorithm and design rationale.
