# Brief template — search-track agents (Shape B, phase 1)

Adapt every `<<…>>`. Keep the rules sections as they are: each line exists because a run failed without it.
Save the filled brief as `ROOT/records/research_brief.md`; each agent's launch prompt names its track code (`T1`, `T2`, …:
the same codes as `topics` in `records/config.json`, which name the PDF folders), its questions, 3–8 seed papers (marked as unverified recollections) and its output paths.

---

# Shared brief for the research-track agents (<<date>>)

## Who and what

<<One paragraph: who the user is (career stage, field, advisor), what the project is, the working definitions in
their own documents, the hypotheses they have proposed. Name what they already know well, so agents don't explain
it back.>>

## The user's own framing (verbatim)

```
<<Paste the meeting notes / email / margin comments word for word. Mark the user's comments as theirs.>>
```

This review's focus, in the user's words: <<…>>. The user wants the papers actually downloaded and read, so your job
in this phase is to FIND and VET the right papers and say which must be read in full. Downloading and full reading
happen in the next phase.

## What earlier work already covered (do not redo; build on it, and correct it if you find it wrong)

<<Paths to earlier notes/reviews and what each covers; a list of papers already read (by Claude or another agent);
the files of DOIs already cited (e.g. records/prior_claude_dois.txt, records/prior_codex_refs.tsv).>>

A paper being in earlier notes does NOT exclude it from this review's core list if it is central to the new
questions: mark it `"prior": "claude-notes"` or `"prior": "<agent>-read"` (information for the coordinator, who decides
whether to reuse an earlier reading record). Spend your search effort on what is not
yet covered.

## Tools (and what is broken today)

- <<If Scholar Gateway refuses access: "Scholar Gateway MCP is down for this session. Don't use it.">>
- PubMed E-utilities: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=...&retmax=50`, then
  `efetch.fcgi?db=pubmed&id=...&rettype=abstract&retmode=xml`.
- OpenAlex: `https://api.openalex.org/works?search=...&per-page=25`, `filter=title.search:...`,
  `/works/doi:<doi>` (gives `open_access.oa_url` and `abstract_inverted_index`); citing works:
  `/works?filter=cites:<W-id>&per-page=200`. **≤ 30 calls per agent** (the keyless daily quota is shared).
- Semantic Scholar Graph API: `/graph/v1/paper/search?query=...&fields=title,year,authors,externalIds,venue,citationCount,openAccessPdf,abstract`;
  `/paper/DOI:<doi>/citations` and `/references` for citation chaining. It rate-limits: pause 3 s between calls,
  retry once, don't loop.
- CrossRef: `https://api.crossref.org/works?query.bibliographic=...&rows=5` and `/works/<doi>`.
- Europe PMC REST search; the paper-search CLI:
  `uv run --directory <<path to paper-search-mcp>> paper-search search "<query>" -n 5 -s semantic,crossref,openalex,europepmc,pubmed`.
- WebSearch: **at most <<cap from the skill's budget formula: 12 for 8 tracks, 15 for 6>> calls for your whole run**
  (a 200-call cap is shared by the whole session; when it is gone it is gone for everyone). WebFetch is fine for abstracts, author pages, OSF, PsyArXiv.
- Do **not** use the browser (Claude-in-Chrome) or any Gmail/Slack/Drive/Calendar tool; the main session handles
  library downloads. Do not download PDFs into the project in this phase; record any legitimate free full-text URL
  (author page, OSF, PsyArXiv, PMC, repository) in `oa_url`.
- Privacy: never put the user's name, email or any personal detail into a query, URL or header. No Unpaywall (it
  wants an email); no `mailto=` parameters.
- Never use Sci-Hub, LibGen or other unauthorized mirrors.
- Run any Python that reads downloaded/fetched content with `python3 -I`; keep scratch files in
  `<<job tmp>>/<your-track>/`. Spawn no sub-agents.

## Output (write early, append as you go: agents in earlier runs died mid-task on usage limits)

OUT = `<<ROOT>>`

1. **Notes** `OUT/notes/<TRACK>_<slug>.md` (TRACK = your track code from the launch prompt, e.g. `T3`). Within your first few tool calls write the title, your key questions and
   empty section headings; then fill each section as soon as it is done. Per key question: **Takeaway** (3–6
   sentences); **Key papers** (full APA reference with DOI; design, sample, what was measured, key result with
   numbers; how you know: `full text` / `abstract` / `metadata`; replication status where relevant); **What this
   means for the project** (label inferences as such); **Gaps**.
2. **Candidates** `OUT/records/candidates/<TRACK>.jsonl`, one JSON object per line, appended as you go:
   `{"key":"Rozin1986", "doi":"10....", "title":"...", "authors":"Rozin, P.; Millman, L.; Nemeroff, C.", "year":1986,
   "venue":"...", "type":"empirical|review|meta-analysis|theory|book|chapter|thesis|preprint|dataset",
   "priority":"core|supporting|background", "track":"<TRACK>", "why":"one sentence: what question it answers",
   "oa_url":null, "pmid":null, "pmcid":null, "verified_crossref":true, "prior":null}`
   - `core` = must be downloaded and read in full (aim for **12–20**: the papers that carry the argument or the study
     design, the strongest primary studies, key replications and failures, the best review). `supporting` = worth
     reading if obtainable (10–25). `background` = cite from the abstract.
   - Keys: FirstAuthorSurnameYear (+ a/b), ASCII letters and digits only.
   - `verified_crossref`: you checked the DOI on CrossRef and title, first author and year match. Books and chapters
     without DOIs: ISBN or publisher in `venue`, and `false`.
3. **Final message** (10–15 lines): main findings, the core keys, the biggest gap, any error you found in earlier
   notes.

## Standards

- Never invent a paper, number or quote. If you can't verify something, say so; "looked and found nothing" is a result.
- Judge evidence by design and venue: flag single small studies, embodiment/priming effects (check replication status
  explicitly), industry-funded studies, preprints and animal-only evidence. Look for work that cuts against the idea.
- Rank on relevance and importance in the field, institution-blind.
- Quote at most 25 words per source, in quotation marks.
- For each question use at least three query shapes (synonyms; other disciplines' vocabulary; a seed paper's citations
  and references). Look hard for the last three years' work. Record every query and what was blocked in a
  "Search log" at the end of your notes.
