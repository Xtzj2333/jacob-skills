# Brief template — writers apply a checker's report (Shape A, reading guide)

Resume (or relaunch) each section writer with this; it owns its section module and its strand's notes file. Save as
`<sources>/briefs/APPLY_BRIEF.md`.

---

# Applying a checker's report to your section (<<date>>)

An independent checker compared your section, as rendered, with the notes and re-fetched several sources. Its report
is `check/report_<LETTER>_<section>.md`. Apply it to your module.

1. Read the report in full. For each problem, change your module so the problem is gone: the checker's suggested fix
   or a better one that fits the evidence. Leave a finding unapplied only if you can show from the notes or the source
   that the checker is mistaken, and say why.
2. **When the checker went to the source and the notes turn out to be wrong or incomplete, follow the source.** Then
   append the corrected fact or wording to the END of your strand's notes file under
   `## Corrections after the accuracy pass (<<date>>)` — one bullet per correction: which entry, what it said, what the
   source says, where the checker confirmed it (URL or file). Append with `cat >> "<notes file>" <<'EOF'`; edit no
   other part of the notes. This keeps the notes honest and lets the quotation validator find a corrected quote.
3. Also act on the report's minor and editorial items that concern your module's text. Problems in the reference list
   itself (author names, a stray note after a reference) are the coordinator's: name them in your final message.
4. Keep the length rules of the writer brief. A fix that adds a caveat can replace weaker text; evidence against the
   idea is never the thing to cut. Keep every card id unchanged.
5. Write `check/applied_<LETTER>.md`, one line per finding in the report's order:
   `- [TYPE] <card id or "prose"> — changed: <what>` or `- [TYPE] <card id or "prose"> — not changed: <why>`, then a
   line with the count applied.
6. Run `python3 -I <<skill scripts>>/quotes_in_notes.py <your module> --notes notes/*.md` until it prints "0 missing".
   Edit only your module, your notes file (append only) and your applied file.

Final message (≤ 8 lines): the validator's summary line; how many findings applied and not applied; anything for the
coordinator (reference-list problems; facts other sections also state that have now changed).
