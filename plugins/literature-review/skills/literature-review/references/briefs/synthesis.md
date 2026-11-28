# Brief template — synthesis-section agents (Shape B, phase 4)

Save as `ROOT/records/synthesis_brief.md`. The launch prompt gives the section's file name, its scope and the
structure of its body.

---

# Brief: write one synthesis section of the literature review

<<Project paragraph; the user's request in their words; what has been done (N notes files, N PDFs, a reading record
per paper).>> Your job is one section of the synthesis that the final page is built from. The user reads closely;
their advisor may read it later. Write for a smart psychologist who has not read these papers.

ROOT = `<<ROOT>>`

## Inputs (in order of authority)

1. `ROOT/reading/<KEY>.json` — full-text reading records. **They override the track notes** wherever they disagree
   (see each record's `notes_errors`). Use `key_results`, `procedure`, `measures`, `limitations`,
   `replication_status`, `evidence_weight`, `relevance`, `design_lessons`.
2. `ROOT/fulltext/<KEY>.txt` — check a number or a quote here when a record is unclear.
3. `ROOT/notes/T*_*.md` — search-phase notes (context; abstract-level papers not obtained; gaps).
4. `ROOT/records/papers.json` (metadata) and `ROOT/records/library.json` (which keys have PDFs). A paper without a
   reading record can be cited only as "abstract-level" or "not obtained".
5. Earlier project reports, for context only (don't repeat them; say "builds on"): <<paths>>.

List the reading files at the start AND again just before you finish (readers may still be adding records).

## Output

Markdown, to the file named in your launch prompt, in `ROOT/synthesis/`. Write the skeleton (headings) first, then
fill and save section by section.

### Citation format (scripts parse it — follow exactly)

- `[@Key]`, `[@Key, p. 7]`, `[@Key, Table 2]`; several: `[@KeyA; @KeyB, p. 3]`. Keys exactly as in papers.json.
  Every factual claim about a study carries a citation; numbers carry a locator where the reading record gives one.
  Printed page numbers unless you write "PDF p.".
- Evidence grade after a claim where it matters: `{A}` replicated / meta-analytic / large preregistered; `{B}` one
  solid study; `{C}` small, unreplicated, exploratory, industry-run or preprint; `{D}` qualitative, theory or
  anecdote; `{X}` failed replication or contradicted. Say why in a few words when the grade is surprising.
- Your own reasoning starts with **Inference:**.
- At most one short quote (≤ 25 words) per paper, in quotation marks, with a page.

### Style

Plain English, short paragraphs, concrete numbers. Say what was measured and in whom before what was found. No hype
words ("groundbreaking", "robust" unless meta-analytic). When the evidence is thin, say so plainly. Tables welcome.
Most useful, actionable material first.

## Every section contains

1. **Bottom line** (5–8 bullets), each graded and cited.
2. The body (structure in your launch prompt).
3. **What this means for <<the user's study / question>>** — concrete items, prompts, comparators or manipulations,
   each with its source paper.
4. **Gaps** — what nobody has measured.
5. **Corrections** — where the track notes or earlier reports were wrong, as found by readers (cite the reading record).
6. **Not obtained** — core papers in scope with no reading record (check library.json and records/library_notes.json
   for why).

## Report back

Path, word count, the 5 bottom-line bullets, and any conflict between reading records you could not resolve.
