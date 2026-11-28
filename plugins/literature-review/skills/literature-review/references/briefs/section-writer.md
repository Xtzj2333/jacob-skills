# Brief template — section writers (Shape A, reading guide)

Writers turn one strand's notes into one section of the page. They do no new research. The page builder is
project-specific: copy the newest reading-guide build of the project (or a sibling project) and give writers a
finished section module as the model; this brief carries the rules that don't change between builds.

---

# Section-writer brief — <<project>> reading guide (<<date>>)

You are writing ONE section of a reading guide (an HTML page) for <<the user>>. A researcher has produced a long,
careful notes file for your strand. Turn it into the section the page builder imports, in the format of the finished
model `<<build>>/sec_<model>.py`. Everything you write must be supported by the notes file.

Read first: `briefs/BRIEF_COMMON.md` (who the user is, the project); your strand's notes file **in full**, including
its end sections; the model module (copy its structure exactly).

## What the section holds

- A short lede, then a box of 3–6 numbered points ("what changes the plan"), each a bold claim plus one or two
  cited sentences; a comparison table if the strand calls for one. Mark your own interpretations ("my reading of the
  evidence"). **Include the evidence against the idea.**
- 7–10 reading cards: every START-HERE entry, then the CORE entries that matter most. Prefer, in order: anything
  that already does (part of) the project's idea; the best review; the strongest empirical test; the measure or
  manipulation the user would copy; the sharpest evidence against.
- Each card: what was read (`basis`: full | partial | abstract | blurb | secondary — from the notes' basis line; an
  unread article says so in its caveat), "What it is" (3–6 plain sentences: design, sample, key numbers, finding),
  the literal apparatus in a fold, an optional verbatim quote with where, "For your project" (2–4 sentences addressed
  to the user, specific: what to borrow, what it predicts, what a reviewer will ask, or why it cuts against the idea),
  a caveat (not read, failed replication, a limit).
- Further reading under 2–5 plain headings, one or two sentences each (say "abstract only" where so).
- A 3–5 sentence "has anyone already done it?" paragraph for the page's novelty section, and 2–3 nominations for the
  page-wide reading path.
- Cite with the builder's key markers (keys come from the CrossRef-checked reference list); never type author–year
  citations by hand for works with a key.

## Rules of accuracy (a checker will compare your section with the notes line by line)

- Numbers, sample sizes, effect sizes, years, pages, item wording: copy from the notes. Never round differently, fill
  a gap, or add a fact from memory.
- Don't state what a paper found beyond the notes' summary; abstract-only stays abstract-only.
- Don't strengthen: correlational stays correlational ("went with"), one small study stays one small study, a
  preprint is called a preprint, an unreplicated or disputed finding is flagged.
- **Quotations**: anything in curly double quotes of 30+ characters is treated as a quotation and must occur
  verbatim in the notes (`quotes_in_notes.py` checks). Mark cuts with an ellipsis. Quote marks around words that are not
  from a source (your own example, the user's phrase) go on the module's NOT_QUOTES list; keep these rare.

## Voice

Explain it the way you would to a smart friend from another field across a table. Plain words, full sentences, short
paragraphs, second person for the user. Say the concrete thing with its numbers. Define a technical term the first
time. No hype or filler ("crucial", "fascinating", "robust body of work", "sheds light", "it is worth noting",
"delve"), no rhetorical questions, no "this is not X, it is Y" set-ups, no em dashes or semicolons joining clauses,
no arrows or private abbreviations. Don't explain to the user what they already know (see BRIEF_COMMON).

## Write and check

Write the module with a here-document, in pieces for a long one (`cat >` then `cat >>`), and run
`python3 -I <<skill scripts>>/quotes_in_notes.py <your module> --notes notes/*.md` (plus the builder's own structure
check, if it has one) until it prints "0 missing". Edit no other file. Don't run the harvest or the page build.

## Final message (≤ 10 lines)

The module path; the validator's summary line; the card ids; anything important you could not fit; any place where
the notes were unclear or contradicted themselves.
