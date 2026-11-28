---
name: paper-retrieval
description: Use when the user asks to find or download the PDF of a specific named academic paper by title, author, or DOI, or to download a batch of papers for a review. Triggers on "download paper X", "find/get the PDF of Y", "fetch this paper", "get the full text of Z", "use my library access", "read this paywalled paper", or upgrading an ABSTRACT-ONLY reference to FULL-PDF. Skip for general literature exploration (paper-search), citation-metadata verification (citation-checker), planning a whole literature review (literature-review), or citation-rich research briefs (research-27).
---

# Paper Retrieval

## Overview

Get the actual paper, prove it is the right one, and leave the user's browser and screen as you found them. Reuse
legitimate institutional access: an anonymous HTTP failure is not evidence that the library lacks access, and a
script's "saved" is not evidence that a file exists. "Downloaded", "readable online" and "read" are separate states;
record which one each paper is in.

**Whose library:** the user's own. These skills are shared, and their library values (LibKey 83,
`libproxy.berkeley.edu`, CalNet) are the author's, UC Berkeley's. Before any library step, find the user's institution
and take its row from `references/libraries.md` (Berkeley, Northwestern, and how to look up any other).

## Quick reference

| Situation | Route |
|---|---|
| Already on disk (project folders, Zotero, an earlier review) | Tier 0: match by identity, not by "newest PDF" |
| Open access | OpenAlex `best_oa_location` / Semantic Scholar `openAccessPdf` / OSF / Frontiers / PLOS; check the bytes |
| Paywalled, user signed in to the library in Chrome | **Library in the browser** (below; procedure in `references/library-download.md`) |
| Only need to read it, not keep it | proxied article page + `get_page_text` (no download) |
| PMC paper | scripts get a reCAPTCHA from PMC and 403 from Europe PMC's PDF render: Europe PMC `fullTextXML` for the open-access subset (text only), or the library route |
| Lending-only book on the Internet Archive | full-text *search inside* from a Chrome tab (below); you can't download it |
| Many papers for a review | `literature-review` skill: `acquire.py oa` first, then ONE downloader with `references/library-download.md` |
| Sign-in form, Duo, terms page, bot check | stop; tell the user exactly what one action unblocks it |

Never use Sci-Hub, Library Genesis or other unauthorized mirrors.

## Decision tree

A valid PDF has PDF magic bytes, opens in a parser, and matches the requested title, authors and version. Size and a
200 status prove nothing (PMC answers 200 with a CAPTCHA page).

**Tier 0 — local copy.** Search the project's reference folders, earlier reviews' `papers/` and Zotero. Identify by
bibliographic identity: title near the top of page 1, first author, year or DOI on pages 1–2. A paper that *cites*
the target also contains its title words; don't file it.

**Tier 1 — open access by API (no email anywhere).**
```bash
curl -s "https://api.openalex.org/works/doi:<DOI>?select=open_access,best_oa_location,locations,ids"
curl -s "https://api.semanticscholar.org/graph/v1/paper/DOI:<DOI>?fields=openAccessPdf"
uv run --directory ~/paper-search-mcp paper-search search "<title>" -n 3 -s arxiv,semantic,crossref,openalex,europepmc,biorxiv
```
(The last line needs the `paper-search` CLI, a clone of github.com/openags/paper-search-mcp; skip it if there is none.)
Never send the user's email or name to any service (no Unpaywall `email=`, no CrossRef `mailto=`); OpenAlex carries
Unpaywall's open-access data without one. Don't stop on "closed": continue to author sites and repositories. An OA
licence doesn't mean a script can pass the publisher's bot protection (Wiley OA → Cloudflare 403).

**Tier 2 — the library in the browser** (section below). Default for paywalled papers when the user is signed in.

**Tier 3 — web search for a legal copy.** `"<Full Title>" filetype:pdf`; author + year + filetype:pdf. Look for
university repositories, escholarship, OSF, PsyArXiv, figshare, `sites.google.com`, Squarespace-hosted lab sites,
course pages.

**Tier 4 — the author's site.** `/publications`, `/cv`, `/papers`. Springer/Nature SharedIt view-only links count as
publisher-sanctioned full text.

**Tier 5 — chapters and preprints.** Handbook chapters often have an OSF/PsyArXiv preprint (`https://osf.io/<id>/download`);
say it is the preprint (wording and pages may differ).

**Tier 6 — hand off.** Report the exact obstacle (sign-in, coverage, bot challenge, terms page, failed download) with
the title/DOI and a verified link. ILL or an author request only with the user's go-ahead.

## Library in the browser

The mechanics (routes, JavaScript, the save steps, filing) live in one place:
**`references/library-download.md`** — follow it whether you download yourself or brief one downloader agent. This
section holds the rules that decide *whether* and *how carefully*.

- **It is the user's identity.** Claude-in-Chrome is the user's real Chrome (read `claude-in-chrome`, or
  `anthropic-skills:chrome-browser` in the desktop app, first): every request carries their IP and cookies, and a bot
  block lands on **them**. Through the proxy, publishers see the *library's* address: bulk or systematic downloading
  can get the proxy, or the user's library account, suspended. Fetch only papers that will be read, one at a time,
  ≥ 20 s apart (Elsevier ≥ 120 s between Elsevier papers, and last).
- **Challenges end the site.** A page titled or reading "Just a moment", "Checking your browser", "Verify you are
  human", any CAPTCHA or Cloudflare challenge frame, an "access denied" page, or a blank page means a challenge has
  fired: stop using that site for the session, record `bot_check`, tell the user, and never interact with or retry
  around it. A page about excessive downloads or suspended access: stop all library work.
- **Sign-in is the user's.** The library session must be checked each run. One click on the proxy's single-sign-on
  button (Berkeley: "UC Berkeley CalNet Login") may pass through on a live session; a password form or an MFA prompt
  (Duo) means it expired. Never type
  credentials, approve MFA, create accounts or accept terms. Tell the user in chat, add a desktop notification
  (`agent-notifications`, if installed) if they may be away (an unattended or scheduled run uses the channel the user set up for
  blocking asks), and carry on with open-access work meanwhile. Extension site-permission prompts and Chrome's "allow
  multiple downloads" question are the user's clicks too.
- **Saves are verified, never assumed.** Chrome saves only the first *script-triggered* download per tab; later ones
  fail **silently** while the script reports success (~40 files lost once). Every save is a real click on an injected
  button — made only after the fetch returned a PDF — and every file is confirmed on disk, quarantined in its own new
  folder, identity-checked and filed by script. Downloads you didn't start are never moved or deleted: another agent
  (Codex runs these same skills) or the user may be saving through the same browser.
- **Tabs and focus.** This session's tab group only: one anchor + one working tab while working, both closed at the
  end; never the user's tabs; never work around a tool's refusal to move or focus a tab. The real click did not raise
  the window in the Nov 2026 runs. Before a batch, check Chrome isn't set to "Ask where to save each file" (it would
  turn each save into a focus-stealing dialog; the procedure has the read-only check) — if it is, ask the user.
- **Delegating.** One downloader agent at a time, with the user's library authorization in its *launch prompt* (an
  authorization sent later by message was refused). Search and reading agents never touch the browser.
- **Not entitled / known quirks:** per library, as found: `references/berkeley-notes.md` for Berkeley. Its routes
  (e.g. APA journals through ProQuest) are Berkeley findings; another library starts its own notes file.

## Reading without downloading

When the user needs the content, not a file: open the proxied article page (Berkeley:
`https://journals-sagepub-com.libproxy.berkeley.edu/doi/full/<doi>`; any EZproxy:
`https://<proxy host>/login?url=https://journals.sagepub.com/doi/full/<doi>`) and read with `get_page_text` (up to ~50,000 characters; for the rest, remove the
sections already read from the DOM with `javascript_tool`, then call it again). `javascript_tool` returns only ~1,000
characters and blocks output containing `=` or query strings: use it for short sanitized extracts, or write long text
into the page body and read it with `get_page_text`. Saving a PDF is a download and needs the user's yes when they only
asked to read.

SAGE (journals.sagepub.com) returns Cloudflare 403 to curl and WebFetch; read it through Chrome. Supplement questions
need three sources before "none": the PDF text, the publisher's supplement page, and CrossRef `relation` plus the
publisher's file host (SAGE → figshare).

## Books

- **Internet Archive lending-only books** can still be searched: get `server` and `dir` from
  `https://archive.org/metadata/<id>`, then from a Chrome tab on `archive.org/details/<id>` run
  `await (await fetch('https://<server>/fulltext/inside.php?item_id=<id>&doc=<id>&path=<dir>&q=<term>', {credentials:'include'})).json()`.
  Each hit gives a snippet and a scan leaf (printed page = leaf − offset). Strip snippets to plain text (the tool blocks
  query-string-like output). curl gets "Item not available". You cannot read or download the whole book: say so.
- Books and chapters with no PDF on LibKey or the publisher: try the library's e-book platforms (the catalogue
  record's "View online": ProQuest Ebook Central, EBSCO eBooks; read chapters with `get_page_text`, download only if
  the platform offers a chapter PDF), the author's preprint or an OSF copy, Google Books preview, and Internet Archive
  search-inside. If none works, record `book` and list it under "not obtained".

## Validation and reading audit

- Magic bytes, page count, `pdftotext` **without `-layout`** (reading order; `-layout` interleaves two-column pages),
  then title, authors, year/DOI near the top of page 1. Image-only scans: OCR (`pdftoppm -r 300` + `tesseract`), and
  check a page against the image before quoting.
- Reject: login/HTML wrappers saved as `.pdf`, repository cover sheets with nothing after them, supplements filed as
  the article, a different paper with an overlapping title, working-paper versions when the published one was asked
  for (or label them).
- Record per paper: source URL/route, saved path, version, status (`filed`, `text only`, `readable online`,
  `abstract only`, `not_entitled`, `bot_check`, `needs_login`, `needs_terms`, `book`), and whether it has been read.
- In a literature review, `acquire.py add` (literature-review skill) does the identity check and filing in one step.

## Minimize foreground interruptions

- Don't open downloaded PDFs, activate Chrome, or switch the user's active tab to show success. Validate locally;
  report a batch index.
- Publisher links often open foreground tabs and native Save dialogs take focus: navigate the existing working tab to
  the observed href instead of clicking. If a foreground step is unavoidable (a Save dialog), batch such steps, give a
  one-line heads-up, and click the dialog's explicit Save button (Return did not complete one).
- Inspect the browser and files after a timeout before retrying; repeated attempts open duplicate tabs and dialogs.

## Save conventions

- **A handful of named papers** is this skill's job. When readers or a review will use them, run the
  `literature-review` skill's `scripts/add_dois.py --root <folder> --flat <DOI …>` (metadata from CrossRef, no
  hand-written list), then `acquire.py oa` and `acquire.py add`: the PDFs land in the folder the user named as
  `Author et al. (Year) - Title.pdf`, with `fulltext/<KEY>.txt` and `records/` beside them, identity-checked.
  Find the scripts with `find ~/.claude/skills ~/.claude/plugins/cache -path '*literature-review/scripts/acquire.py' 2>/dev/null`
  (several: the newest). Not installed: name the files by hand as below, confirm each landed (`ls -l` on the
  expected name, never a "saved" message) and check identity yourself (title, first author, year on page 1).
- A project with its own reference folder and naming (e.g. `refs/pdfs/refNN_FirstauthorYYYY_Venue.pdf`): follow it.
- Otherwise `Author et al. (Year) - Title.pdf` with the `.txt` beside it.
- Extracted text: `pdftotext` default reading order. The generic `pdf` skill's `-layout` suggestion is for
  layout-faithful output, not for reading or quoting. Publisher stamps ("Downloaded by … at …", APA's copyright
  footer) land in the text; readers ignore them (`check_quotes.py` strips them).
- Record the printed-page offset when it isn't 0 (a cover sheet shifts it), so readers cite printed pages.

## Common mistakes

| Mistake | Instead |
|---|---|
| Believing a script's "saved" | real-click save, then `acquire.py wait-file` / `dl-new` |
| Sending the user's email to Unpaywall/CrossRef | OpenAlex / Semantic Scholar, no email |
| Retrying after a challenge, waiting one out, or allowing "two strikes" | stop that site at the first challenge |
| Calling a paper unavailable because curl failed | try the signed-in library route first |
| `pdftotext -layout` | default reading order |
| Filing by title-word overlap alone | title near the top of page 1 + first author + year/DOI |
| Typing into a library sign-in form (CalNet, NetID) "just once" | never; hand the sign-in to the user |
| Using Berkeley's LibKey 83 or `libproxy.berkeley.edu` for a user elsewhere | the user's own row in `references/libraries.md` |
| Telling a helper about library access after launch | put the authorization in its launch prompt |
