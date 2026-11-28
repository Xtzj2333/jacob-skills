# Brief template — apply the verifiers' corrections (Shape B, phase 5; Shape A uses `guide-apply.md`)

One apply agent per section file; it owns that file exclusively. Save as `ROOT/records/apply_fixes_brief.md`.

---

# Brief: apply the verifiers' corrections to one synthesis section

Independent verifiers checked every citation in a section against the cited papers. Inputs: the sites list your
launch prompt names (`ROOT/records/verify/sites_<SITES>.jsonl`) and its results,
`ROOT/records/verify/results_<SITES>_*.jsonl` — only those, not another pass's (one JSON per site: `id` =
"<sites stem>:<line>:<n>", `text` = the sentence as it stood, `verdict`, `per_key` with verbatim quotes and pages,
`problem`, `fix`). Apply every non-SUPPORTS correction, carefully and
minimally. ROOT = `<<ROOT>>`.

## Steps

1. Copy the section file to `ROOT/records/verify/pre-fix copies/<pass>/<file name>` first (`<pass>` = the sites
   stem, so a later pass never overwrites an earlier backup). Never edit without a backup.
2. For each PARTIAL, CONTRADICTS or NOT-IN-SOURCE result (and ABSTRACT-ONLY where the sentence claims more than an
   abstract can show): find the sentence by its `text` (the id's line number is only approximate after edits), read the verifier's
   `problem`, `fix` and quotes, and edit the sentence so it is correct. Use the verifier's fix when it fits the prose;
   otherwise make the smallest edit that makes the claim match the quoted passage. Keep the citation format and
   grades; fix locators; drop a key that doesn't support the claim (swap in another only if the verifier names it and
   it has a reading record).
3. When a correction changes a claim that also appears elsewhere in the file (bottom line, tables, "What this means",
   Corrections), fix those places too so the section doesn't contradict itself.
4. If a fix needs information you can't verify from the quotes, the reading record or the full text, soften the
   claim instead of guessing.
5. Update "Not obtained" against `ROOT/records/library.json` and `ROOT/reading/`.
6. Log every change to `ROOT/records/verify/applied_<SITES>.md`: id, verdict, old text (short), new text (short);
   also every result not applied, with the reason (only if you can show from the paper that the checker is wrong).

## Rules

- No new claims or citations beyond what a verifier's fix supplies. Evidence against the idea is never what gets cut.
- Don't touch other sections' files. Keep valid markdown (tables keep their column count).

## Report back

Counts applied / not applied, the 5 most consequential changes, and any place where the section's conclusions changed.
