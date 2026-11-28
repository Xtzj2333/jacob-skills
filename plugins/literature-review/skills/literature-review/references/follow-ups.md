# Follow-ups: double-check (C), integration (D), gap searches, library top-ups

These come after a review has been delivered. Work in a subfolder of the review's work folder (`double-check/`,
`integration/`) with its own README, and keep pre-change copies of everything you edit
(`records/verify/pre-fix copies/<pass name>/`).

## C. Paper-centric double-check

Trigger: "double-check the review against the raw papers (not AI summaries)", "check the other agent's review",
"is the review right?".

1. **Flip the unit to the paper.** One packet per paper (`packets/<id>.json`): PDF and text paths for each review's
   copy, every sentence of each review that cites it (with site ids), the reading record, and the other review's own
   check rows. Build packets by script; ids for papers only the other review used get a prefix (e.g. `CX_`).
2. **Batches**: 6–10 papers per checker (`batches.json`); papers that many sentences cite first, then the rest. For
   the long tail, mix papers flagged by any screen with a random draw, then finish the remainder — don't stop at the
   sample.
3. Brief: `briefs/paper-check.md`. Checkers read the paper before the claims and write `paper_facts` independently.
4. Collect results by script into `audit/` (summary counts, findings per review, card findings, disagreements,
   omissions). Run `check_quotes.py` on the results. Keep the headline counts a true partition (holds up / corrected /
   not checkable) and report "passages changed" separately; the two overlap.
5. Apply: turn each review's findings into one results file per section in the verifier format
   (`records/verify/results_<SITES>_dc.jsonl`: `id`, `text`, `verdict`, `per_key`, `problem`, `fix`), then apply
   agents (`briefs/apply-fixes.md`) with logs. Write corrections into the
   reading records themselves (keep the original fields; add `corrected_fields` and `correction_note`), not only
   under them: "corrections listed beside the summary" is not an end state.
6. Two independent critiques of the *reasoning* (not the citations), e.g. one per main question, are worth their
   cost: they changed the working hypothesis and the study design in the run that introduced them.

Lessons from the run that introduced this (244 papers, two reviews):
- A mechanical quote-and-number screen of summaries is close to worthless: its flags were extraction artefacts; the
  real errors were table misreads it cannot see.
- The errors that matter come from numbers taken from extracted text (dropped minus signs, rotated tables, footnote
  markers fused onto statistics, `.docx` footnotes missing), and from abstracts that the paper's own figure
  contradicts. Make checkers open page images for every table and figure.
- Summary bullets and table cells drift from the detailed paragraph: check the top matter as its own site set.
- A line-by-line site extractor misses citations wrapped across lines (`cite_sites.py` joins paragraphs).

## D. Integration

Trigger: "integrate the reviews", "combine with my notes", "one page instead of three".

1. Organise by the user's own document (their notes, line by line), not by either review's structure.
2. Reconcile reasoning with the critiques and the double-check; log every change (before, after, which verdict).
   Facts, citations and grades don't change in this step unless a verdict says so.
3. **Check every newly written cited sentence** with the same verifier brief (second sites list, `--suffix _v2`).
   Freshly written synthesis is no better than a first draft: 36 of 96 new sentences needed a fix in the run that
   introduced this rule, worst for sentences built on unverified search notes.
4. Sentences built around a verbatim, script-matched quotation still fail about a third of the time (45 of 119): the
   quotation is cut just before its qualifier, the words around it are wrong (design word, whose view it is, which
   language a gloss belongs to), or the page is the PDF page where the paper has printed pages.
5. Uncited topic sentences and short-answer bullets are checked by nobody: re-read each against the verified entries
   yourself.
6. **Corpus-wide inventory** questions ("where has X actually been measured?", "how often does the word appear?"):
   script hits across `fulltext/` → one reader per paper records each occurrence → a second reader checks each entry.
   Group by printed loadings or correlations only, not by ratings that merely moved together.
7. Old pages get a banner pointing to the new one; note in the README that rebuilding an old page from its script
   drops the banner.

## Gap searches

When the user's document has leads outside the scope just reviewed (another tab, a margin comment), run a small gap
search with the search-track brief, file open-access papers, read them with the reading brief, and fold them into
the same registries (`papers.json`, `reading/`), so later checks and pages see one corpus.

## Library top-ups

Papers that needed a library sign-in which had expired: keep one merged queue (`library/queue.json`) with key, DOI,
why it matters and which section waits on it. When the user signs in, file them with `acquire.py add`, read them
with the reading brief, and re-run the verify step only on the sentences that cite them (filter the sites list by
key).
