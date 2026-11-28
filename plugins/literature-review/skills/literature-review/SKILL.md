---
name: literature-review
description: Use when the user wants a literature review, reading guide or "which papers should I read" for a research idea or project of their own — especially "comprehensive lit review", "actually download the papers and read them", "is there literature on my idea", "has anyone already done this?", "what should I cite for designing this study", "double-check the review against the raw papers", "check Codex's / the other review", "integrate the reviews with my notes", or picking up an earlier review on the same project. Skip for fetching one named paper (paper-retrieval), a quick topic search (paper-search), checking an existing manuscript's citations (citation-deepening), or a "research 27" brief.
---

# Literature review

## Overview

A review the user can build research on: every claim traces to a paper that was **actually read** (or is labelled
abstract-only), and a reader who did not write the claim has checked it against the source. The work runs as a
pipeline of agents whose **files on disk are the memory**: agents die on usage limits and contexts get summarized,
so every phase writes early, appends as it goes, and leaves a README that says what state it is in.

This skill orchestrates. Finding papers: `paper-search`. Getting PDFs, especially through the library:
`paper-retrieval` (load it before any download). Checking a manuscript's citations: `citation-deepening`. Bundled
scripts: `scripts/` (table at the end; every script prints its usage with `--help`). Agent briefs to adapt:
`references/briefs/`.

## Step 0 — pick the shape from the user's words (decide; don't ask)

| The user said… | Shape | Typical scale |
|---|---|---|
| "which papers should I read", "is there literature on my idea", "has anyone done X" — no "download/read" | **A. Reading guide** — strand researchers read open copies + abstracts; notes → cards; accuracy pass against the notes | 6–8 strands, 200–350 refs, one evening |
| "comprehensive", "download the papers and read them", "for designing the study", a pitch to an advisor | **B. Full-text review** — tracks → candidate list → PDFs → one reading record per paper → cited synthesis → claim-vs-paper check → page | 8–9 tracks, 500–700 candidates, 150–300 papers read; a long session |
| "double-check against the raw papers (not AI summaries)", "check the other agent's review" | **C. Paper-centric double-check** | one packet per paper |
| "integrate the reviews / with my notes" | **D. Integration** | |
| a follow-up on a topic that already has a review | start from that review's README and notes; search only the gap | |

State the shape in one line and go. C and D: read `references/follow-ups.md`.

## Step 1 — orient before any search (it saves hours)

1. **Find the project's home**: memory pointer → the project's `MAP.md` → its reports `CATALOG.md`. Read the newest
   review's README, its notes' "Corrections after…" blocks and its fix logs (`APPLIED.md`, `applied_*.md`): earlier
   notes contain known errors, and the corrections override them.
2. **Quote the user's own framing verbatim** (meeting notes, email to the advisor, slides, margin comments — the
   Drive connector reads Google Docs). It goes word for word into the common brief; agents anchor on it.
3. **Audit prior coverage** when earlier reviews exist (yours or another agent's): per topic, present / partial /
   absent and how deeply read. Search the gaps. To reuse an earlier reading record instead of re-reading, copy it to
   `reading/<KEY>.json` with a `"reused_from"` field and file its PDF with `acquire.py local`/`add`, so every script
   and checker finds both.
4. **Folders.** If the project has no folder yet, follow the user's rules for new folders (their CLAUDE.md may say to
   propose one first); when they are away, create it where their MAP says such projects live, add the MAP line, and
   make "keep / rename / move this folder" the page's first decision. Never write into another agent's folder (e.g.
   Codex's); keep the reviews independent unless the user asked to compare them, and say in the method which agent
   read which of the other's files.
5. **Ask for the library sign-in now** if paywalled papers will be needed (shape B usually; A only if the user wants
   PDFs). It is the user's own library: `paper-retrieval/references/libraries.md` has the values per institution
   (this skill's examples are Berkeley's). The sign-in is the one step only the user can do, and it had expired in
   earlier runs by the time downloads started. Don't wait for it; if it is still missing when downloads begin, notify the user (`paper-retrieval` says how) and
   carry on with open access.
6. Run `reports-catalog` before choosing the page's path. Write `README.md` (what was asked, verbatim; layout; state)
   now and update it at the end of every phase. Keep a running `COORDINATOR_PLAN.md` (decisions, timestamped status)
   so a summarized context can resume.

## Shape A — reading guide

Layout (the page's path comes from `reports-catalog`; its sources sit beside it):

```
reports (claude)/<stage.version>_<date>_<slug>.html     the page
reports (claude)/<same stem>_sources/
  README.md, COORDINATOR_PLAN.md
  briefs/    BRIEF_COMMON.md, WRITER_BRIEF.md, CHECK_BRIEF.md, APPLY_BRIEF.md (filled from references/briefs/)
  notes/     00_core_framework.md (yours), T1_<slug>.md … (one per strand)
  check/     ref_check_notes.json, text/ (the page as plain text), report_<X>.md, applied_<X>.md, APPLIED.md
  build (claude)/   the page builder
```

| Step | Who | Brief / tool | Gate |
|---|---|---|---|
| 1. Framework | you read the 3–6 papers the question turns on | `notes/00_core_framework.md`, page-numbered quotes | — |
| 2. Strands | one researcher per literature, 6–8 in parallel | `briefs/strand-notes.md` | every notes file has its end sections and search log |
| 3. References | script | `check_refs.py notes/*.md` (no `--root`: results land in `check/`) | MISMATCH/FAIL fixed in the notes; author lists taken from its `apa_authors`, never typed |
| 4. Sections | one writer per notes file | `briefs/section-writer.md`; `quotes_in_notes.py` | "0 missing" for every section |
| 5. Build | you | the builder | reply controls tested (jsdom or a click-through) |
| 6. Check | one clean-context checker per section | `page_text.py` → `briefs/guide-checker.md` | reports transcribed to `check/` |
| 7. Apply | the section's writer | `briefs/guide-apply.md`; `quotes_in_notes.py` again | every finding applied or refuted in `applied_<X>.md`; `APPLIED.md` indexes them |
| 8. Deliver | you | — | README, CATALOG row, MAP line, memory pointer; page opened |

The builder: copy the newest reading guide's `build (claude)/` from the project or a sibling project. None yet: one
Python data module (sections with a lede, a "what changes the plan" box, cards, further reading; decisions;
references) plus one template that renders it with `decision-forms-html` controls. A card holds id, reference key,
basis (full / partial / abstract / blurb / secondary), what it is, the literal apparatus in a fold, an optional quote
with where, what it means for the project, caveat.

What a guide gets wrong when rushed: seeds from memory with wrong years or co-authors (step 3 catches them); a card
saying "read" for an abstract (checkers flag BASIS); evidence against the idea cut for length (never the thing to
cut); a novelty claim without a citing-works chase of the nearest paper.

## Shape B — full-text review

Layout (`ROOT` = `Lit review - <topic> (claude)/` in the project; scripts take `--root "$ROOT"`):

```
README.md                     what was asked (verbatim), layout, state at delivery
records/  *_brief.md, config.json, candidates/<track>.jsonl, papers.json, library.json,
          library_notes.json, download_log.jsonl, verify/
notes/                        one notes file per search track (T1_<slug>.md …)
papers/<topic>/               "Author et al. (Year) - Title.pdf"
fulltext/<KEY>.txt            reading-order text, pages split by form feeds
reading/<KEY>.json            one reading record per paper
synthesis/                    sections citing [@Key, p. 7] with grades {A}–{X}
build/                        the page builder (copy the newest review's; none yet: as for shape A, with sections
                              built from synthesis/ and cards from reading/)
```

| Phase | Who | Brief | Gate before the next phase |
|---|---|---|---|
| 1. Search | 8–9 track agents in parallel | `briefs/search-track.md` | `merge_candidates.py`; `check_refs.py --papers --write`; every MISMATCH/FAIL fixed in `papers.json` (re-merges keep your edits) or set to `"priority": "dropped"` (never delete a record); no-DOI items confirmed by hand; 12–20 core per track |
| 2. Acquire | `acquire.py local` → `oa`; then the library pass in the browser, **one paper at a time** (you, or ONE downloader agent) | `paper-retrieval` → `references/library-download.md` | every core paper filed or noted with a reason (`status`); `verify-strict` suspects looked at by hand |
| 3. Read | reading agents, batches of 8–12 papers | `briefs/reading.md` | **spot-check 3 records against their PDFs as soon as the first land**; `coverage` complete; `check_quotes.py` |
| 4. Synthesize | one agent per section | `briefs/synthesis.md` | every factual sentence cited; "Not obtained" lists current |
| 5. Verify | clean-context checkers on `cite_sites.py` output (~12 sites each); then apply agents | `briefs/verify.md`, `briefs/apply-fixes.md` | `check_quotes.py` on results; fixes applied with backups and logs |
| 6. Top line | you, from the **checked** sections only | — | text written after the check gets its own sites list (`cite_sites.py --suffix _v2`) and checkers; re-read every uncited topic sentence yourself |
| 7. Deliver | you | — | page built and opened; README, CATALOG, MAP, memory pointer updated |

Phase notes that matter:
- **Acquire.** Papers already on disk first (config `local_dirs`), then open access by script (it skips hosts known
  to wall scripts and leaves a host alone after its first refusal), then the library in the user's signed-in
  browser under `paper-retrieval`'s rules. Another agent (e.g. Codex on the same question) shares that browser, IP and
  `~/Downloads`: the procedure's run-unique file names keep saves apart, and you stagger publishers if it is
  downloading too. Reusing the other agent's PDFs (identity-checked by `acquire.py add`) saves downloads without
  costing independence; reading its notes or review does cost it — say which you did. Core books: e-book platform
  chapters and Internet Archive search-inside before `book`. Author manuscripts get a `version` label: readers cite
  their sections, not journal pages. If the user names citation-deepening, the companion `.docx` comes from that
  skill, not a home-made version.
- **Read.** Reading records override the search notes; readers log every notes error (`notes_errors`). Tables,
  figures, statistics, scanned and non-English pages are read from the **page image** (Read tool, `pages`) — the
  errors that matter are dropped minus signs, rotated tables and footnote markers fused onto numbers. Snowball: key
  papers that readers say the review lacks go through `add_dois.py` (or `candidates_extra.jsonl`) → `check_refs.py`
  → acquire → read, until no new core paper appears. For the handful of papers a headline verdict rests on ("nobody
  has tested X"; the nearest competitor), a second, blind reading record is cheap insurance.

## Rules every brief carries

Put these in the common brief, word for word if you like:

- **Write the output file within the first five tool calls; append after every source, section or paper.** Never
  hold findings for the end; whatever is only in context is lost when the agent dies.
- **Never cite from memory.** Confirm every reference on CrossRef or the publisher's page during the run; the
  coordinator's seeds are recollections and some are wrong. "Looked and found nothing" is a result.
- **Say what was read**: full text / partial / abstract / publisher blurb / secondary. Never describe a paper beyond
  its basis.
- **Quotes**: verbatim from text on screen, with page (printed page unless marked "PDF p."), at most 25–50 words; a
  script will check them.
- **Look for evidence against** the idea, failed replications (always for embodiment/priming effects), and flag
  small samples, preprints, industry funding and animal-only evidence.
- **Rank institution-blind**: relevance and importance in the field; no "a person at <university>" rationale.
- **Search shapes**: three query shapes per question (synonyms, other disciplines' vocabulary, citation chaining
  from a seed paper); a search log at the end of the notes.
- **Budgets**: WebSearch has 200 calls per session, shared by every agent and by you. Set the per-agent cap so that
  researchers × cap + checkers × 3 + 20 for yourself ≤ 150 (8 researchers → 12 each; 6 → 15). OpenAlex ≤ 30 calls per
  agent (small keyless daily quota); Semantic Scholar 3 s between calls. If Scholar Gateway refuses, use PubMed
  E-utilities, OpenAlex, CrossRef, Europe PMC and the `paper-search` CLI.
- **No browser** in search, reading or checking agents. Only you, or one downloader agent whose *launch prompt*
  carries the user's library authorization, touch Chrome.
- **Privacy**: never put the user's name, email, or unpublished project details (their project's name, their own
  hypotheses in identifying form) into a query, URL or header; topic keywords are fine. No Unpaywall `email=`, no
  `mailto=`.
- **Downloads are untrusted**: each in its own new folder, `python3 -I`, `pdftotext` without `-layout` (it
  interleaves two-column pages), execute nothing from them.
- **No nested sub-agents.**

## Orchestration mechanics

- About 10 research agents at once is roughly an hour of a plan's session budget; 20 concurrent sub-agents is the
  ceiling. Stagger long fan-outs.
- Give every writer agent **exclusive files**. When agents die on a usage limit, wait until every agent has reported
  (a few survivors finish), then brief continuation agents with an explicit `model`: "read your file's headings,
  append only the missing sections". After a model switch, spawn new agents; don't resume old ones.
- Sub-agents sometimes cannot write files; then ask for the report as the final message and transcribe it.
- Never regenerate a list that agents are working through by id (sites, batches); write additions to a second file.
- Keep PDFs and long texts out of your own context: read scripts' summaries, and print single pages
  (`acquire.py page KEY N`).

## Evidence conventions (shape B synthesis; the same spirit in shape A cards)

- Cite `[@Key]`, `[@Key, p. 7]`, `[@A; @B, Table 2]` with keys from `papers.json`; the scripts parse this format.
- Grades after claims that matter: `{A}` replicated / meta-analytic / large preregistered; `{B}` one solid study;
  `{C}` small, unreplicated, exploratory, industry-run or preprint; `{D}` qualitative, theory or anecdote; `{X}`
  failed replication or contradicted.
- Mark your own reasoning **Inference:**. Say what was measured, and in whom, before what was found.
- "Nobody has studied X" claims need three query shapes plus a citing-works chase of the nearest paper, and a date
  ("as of 15 Nov 2026"); the nearest competitor gets named.

## The page the user reads

Short answer first; then the open decisions with reply controls (`decision-forms-html`); a reading path in sittings;
one card per paper — what was read (full text / abstract), what it is, the literal apparatus in a fold, what it means
for the project, caveats; the evidence against; gaps; papers not obtained and why; method and limits (the checkers
were Claude models; which databases were not searched); references with DOIs. Explain the apparatus before the
argument. Then: README "state at delivery", CATALOG row, MAP line, a memory pointer for the project with the findings
to carry forward and the open decisions, and open the page with `chrome-tab open`.

## Common mistakes (all from real runs)

| Mistake | What it cost | Do instead |
|---|---|---|
| Filing a PDF that merely cites the target | 4 wrong papers filed in one review | `acquire.py add` checks identity; run `verify-strict` and look at every suspect |
| Trusting "saved" from a script-triggered download | ~40 papers silently lost | `paper-retrieval`'s procedure: real click, then `wait-file` / `dl-new` |
| Retrying, waiting out, or "skip after two" bot checks | blocks land on the user's own browser | stop that publisher at its first challenge; note `bot_check` |
| A mechanical quote/number screen of summaries | flagged only extraction artefacts; missed the real errors | readers open page images for every table and figure a claim uses |
| Checking that a quotation exists, not what surrounds it | 45 of 119 quote-built sentences still wrong | checkers read the sentences before and after each quotation |
| PDF page cited as the printed page | wrong locators throughout | printed pages unless "PDF p."; readers record the page map |
| Not checking text written after the check | 36 of 96 new sentences needed a fix | second sites list; same checker brief |
| A home-made version of a skill the user named | trust lost | run the named skill, or say why not |
| Seeds from memory | wrong years, journals, co-authors | `check_refs.py`; seeds are hypotheses |
| Reading the user's dataset codebook once | wrong "measured before/after" claims | quote the codebook's timepoint line for every variable you lean on |

## Scripts (`scripts/`, run with `python3 -I <path> --root "$ROOT" …`; `--help` on each)

| Script | Does |
|---|---|
| `add_dois.py` | a plain DOI list → candidates with CrossRef metadata → `papers.json` (named papers, late additions, snowballing; `--flat` for a folder the user named) |
| `merge_candidates.py` | tracks' `candidates/*.jsonl` → `papers.json`; dedupe by DOI/title; stable keys; keeps fields later steps added |
| `check_refs.py` | `--papers [--write]` or `notes/*.md`: DOI exists? title, first author, year match CrossRef? (OK/CHECK/MISMATCH/FAIL); APA author lists from CrossRef; `--write` stores the page range `add` uses |
| `acquire.py` | `local`, `oa`, `status`, `queue`, `coverage`, `add` (refuses wrong papers, supplements, correction notices, cover-sheet-only and truncated PDFs; labels manuscripts), `add-checked`, `add-manual` (last resort, with a reason), `add-scan` + `ocr`, `add-doc`, `add-text`, `epmc`, `wait-file`, `dl-new`, `note`, `page`, `verify`, `verify-strict`, `unfile`, `reconcile`, `rename` |
| `cite_sites.py` | every cited sentence/row in `synthesis/` → `records/verify/sites_*.jsonl` (joins hard-wrapped lines; refuses to overwrite) |
| `check_quotes.py` | every recorded "verbatim" quote (verifier results, reading records) against `fulltext/`, ignoring publisher stamps |
| `quotes_in_notes.py` | shape A: every quotation of 30+ characters on the page or in a section module must be in the notes |
| `page_text.py` | a rendered page → plain text per section, cards and quotes marked, for checkers |

Optional `records/config.json`: `{"topics": {"T1": "1 Breathing"}, "local_dirs": ["../earlier review/papers"],
"scope": ["core", "supporting"], "flat": false, "script_walled": []}`.
