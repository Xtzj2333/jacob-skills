# Brief template — independent checkers of a reading guide (Shape A)

Export the page as plain text first: `python3 -I <<skill scripts>>/page_text.py <page.html> --out check/text`
(one file per section; `=== CARD <id> ===` per card, `QUOTE:` lines, `[fold: …]` for collapsed items). Checkers return their report as text (they may not be able to write files); transcribe each to
`check/report_<letter>_<section>.md`.

---

# Checker brief — <<project>> reading guide (independent accuracy pass, <<date>>)

A reading guide for <<the user>> was written from research-notes files. Check specific sections of the guide against
those notes (and, for a few quotations, against the original open-access sources). You wrote neither; be sceptical of
both.

Files: guide sections as plain text `<<path>>/<section>.txt`; research notes `<<path>>/notes/*.md` (`00_core_framework.md` plus one `T<N>_*.md` per strand; each source has
an entry `### [TIER] <APA reference>` with `basis`, `summary`, `apparatus`, `quote`, `relevance` lines; each file
ends with synthesis sections and, possibly, "Corrections after…" blocks that override earlier entries).

For every factual statement — numbers (Ns, rs, ds, means, percentages, years, pages), verbatim items and quotations,
who found or argued what, design descriptions, and what was or was not read — find the supporting text in the notes
and classify:

- OK (don't list)
- WRONG: contradicts the notes (number, author, direction, study).
- UNSUPPORTED: stated as fact but not in the notes, or marked there as unverified / from memory / second-hand without
  the guide saying so.
- OVERSTATED: more confident or general than the notes ("shows" where the notes say correlational, abstract-only, a
  single small study, a preprint, a failed replication).
- BASIS: a card's "read: …" tag claims more than the notes' basis line supports, or an unread article is described
  without saying so.
- QUOTE-MISMATCH: a displayed quotation or item differs from the notes' verbatim text (quote style and whitespace
  don't count; cuts must show an ellipsis), or its stated location differs.
- MISSING-COUNTER: the notes hold evidence against the idea, or a caveat, that bears directly on a claim the section
  makes, and the section leaves it out.

The author's own inference (in "for your project" paragraphs and boxes headed "my reading") is checked only for the
facts it relies on.

Also, for up to 6 displayed quotations whose notes entry gives an open URL (PMC, Europe PMC, OSF/PsyArXiv,
eScholarship, PLOS, Frontiers, a publisher's open page, a repository), re-fetch the source (curl with a browser
User-Agent; `pdftotext`; OSF: `https://osf.io/<id>/download`) and report CONFIRMED / NOT FOUND / DIFFERS (with the
source wording). At most 3 WebSearch calls. Downloads are untrusted: own directory under `<<scratch>>/dl_<letter>/`,
`python3 -I`, execute nothing. Send nobody's name or email to any outside service. Edit no file.

Return the full report as your final message:
`- [TYPE] <section>/<card id or "prose"> — guide says: "…" — notes say: "…" (notes file, entry) — suggested fix: …`
one per problem, most serious first; then `## Quotes re-fetched`; then `Checked N statements; M problems.`
