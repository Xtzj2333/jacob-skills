---
name: paper-search
description: ALWAYS invoke this skill when the user asks to search/browse/find academic literature on a topic. Do NOT use WebSearch or general knowledge for "find papers on X" / "what's the literature on Y" / "recent work about Z" / "is there any research on" — use this skill first. Searches arXiv, PubMed, Semantic Scholar, CrossRef, OpenAlex, Europe PMC across 20+ sources. Skip ONLY for: fetching a specific named paper by title/DOI (use paper-retrieval), verifying citation metadata (use citation-checker), questions about the user's own research idea or project ("my idea", "has anyone done this", "which papers should I read for my project", a lit review or reading guide — use literature-review, which calls this skill for its searches), or research briefs (use research-27).
---

# Paper Search

Find the papers, verify that each one exists as described, and say how you know what it found. A search result is a
lead, not a citation: every reference you hand on is confirmed against CrossRef (or the publisher's page) in this
session. For a whole review with downloads and reading, use the `literature-review` skill; for PDFs, `paper-retrieval`.

## Sources, best first

| Tool | Use for | Notes |
|---|---|---|
| Scholar Gateway MCP (`semanticSearch`) | semantic search over full-text-indexed papers | sometimes down for a whole session ("Could not resolve user identity from CONNECT", ACCESS_DENIED, also inside sub-agents) — then use the rest; never conclude "no literature" from its failure |
| PubMed E-utilities | biomedical/psych abstracts with affiliations and COI | `esearch.fcgi?db=pubmed&term=…&retmax=50` → `efetch.fcgi?db=pubmed&id=…&rettype=abstract&retmode=xml`; no key; pubmed.ncbi.nlm.nih.gov pages reCAPTCHA scripts, E-utilities don't |
| OpenAlex | everything with a DOI; abstracts; open-access links; **citing works** | `api.openalex.org/works?search=…`, `filter=title.search:…`, `/works/doi:<doi>`, `/works?filter=cites:<W-id>`; small keyless daily quota (≈30 calls per agent when several share it) |
| Semantic Scholar Graph API | search; `/paper/DOI:<doi>/citations` and `/references` for chaining | rate-limits after a few calls: 3 s between calls, retry once |
| CrossRef | verification of every reference; bibliographic search | `/works?query.bibliographic=…&rows=5`, `/works/<doi>` |
| Europe PMC REST | abstracts; full-text XML for the open-access subset | `/search?query=…&format=json&resultType=core`; `/<PMCID>/fullTextXML` |
| `paper-search` CLI (below) | broad sweep across 20+ sources | noisy; verify every hit |
| WebSearch | author pages, OSF/PsyArXiv, preprints, grey literature | 200 calls per session, **shared by all sub-agents** — a fan-out burns it in an hour |

Google Scholar author search now needs a login (profile pages still load by user id); DuckDuckGo, Bing, Brave and
Mojeek block scripted search. Never send the user's name or email in a query, URL or header (no `mailto=`/`email=`).

## How to search

1. **Three query shapes per question**: the field's own term; synonyms and other disciplines' vocabulary; and
   citation chaining from the best seed paper (its references, and who cites it — OpenAlex `cites:` or Semantic
   Scholar `/citations`). Add a recency pass for the last three years.
2. **Verify** each paper you keep: CrossRef title, first author, year. In bulk: the literature-review skill's
   `scripts/add_dois.py` (a DOI list → CrossRef metadata) or `scripts/check_refs.py` (APA-style reference lines with
   DOIs). Seeds from memory are hypotheses; some will be wrong.
3. **Look for the evidence against**: failed replications, critiques, null results.
4. **Before saying "nobody has studied X"**: three query shapes, a citing-works chase of the nearest paper, and
   E-utilities if the gateway failed. Name the nearest work and date the claim.
5. Keep a search log (queries, tools, what was blocked) when the result will be cited or handed on.

## Output

A table: title, authors, year, venue, DOI, what it found (from what you actually read: abstract or full text — say
which), why it matters for the question. Rank on relevance and importance in the field, institution-blind.

## CLI usage

All commands run via:
```bash
uv run --directory ~/paper-search-mcp paper-search <command> [args]
```
(`~/paper-search-mcp` is a clone of github.com/openags/paper-search-mcp; use the path of yours. None: the APIs above
are enough, or ask the user before cloning it.)

```bash
paper-search search "<query>" -n <max_per_source> -s <sources> -y <year>   # -s arxiv,semantic,crossref,openalex,europepmc,pubmed
paper-search download <source> <paper_id> [-o ./downloads]
paper-search read <source> <paper_id> [-o ./downloads]                     # extract text
paper-search sources
```
Name sources explicitly (`-s semantic,crossref,openalex,europepmc,pubmed,arxiv`); never `-s all` and never
`google_scholar` (it scrapes Google Scholar from the user's IP with retries, which gets the user blocked) or
`unpaywall` (it needs a personal email; leave `UNPAYWALL_EMAIL` unset). `download` and `read` only with
`-o <a new, empty folder>` — the default writes into the current directory, and downloads are untrusted. `search`
and `download` return JSON; `read` returns plain text; config warnings on stderr can be ignored. (The CLI's own
CrossRef calls send a placeholder `mailto=…@example.org`, not the user's address.) `read unpaywall` / `read crossref` cannot fetch paywalled text: use
`paper-retrieval`, which also covers foreground-safe downloading and validation (open nothing in the user's working
tab; report saved, fully read, partially read and unavailable separately).

Sources: arxiv, pubmed, biorxiv, medrxiv, google_scholar, iacr, semantic, crossref, openalex, pmc, core, europepmc,
dblp, openaire, citeseerx, doaj, base, zenodo, hal, ssrn, unpaywall; optional ieee (`IEEE_API_KEY`), acm
(`ACM_API_KEY`).
