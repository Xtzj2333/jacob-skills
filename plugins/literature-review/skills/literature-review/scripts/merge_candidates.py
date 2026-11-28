#!/usr/bin/env python3
"""Merge the search tracks' candidate lists into one paper list: records/papers.json.

    python3 -I merge_candidates.py [--root R]

Reads records/candidates/*.jsonl (one file per track, one JSON object per line) and records/candidates_extra.jsonl.
Dedupes by DOI (case-insensitive), else by normalized title. A new paper named by several tracks keeps every track
(`tracks`, `whys`) and the highest priority; its home track (`track`, used for the topic folder) is the first track
that rated it highest. **papers.json is the authority for papers already in it**: re-merging never re-keys, drops or
overwrites them — fix a DOI, title or priority there and it stays fixed; candidates only add tracks and fill empty
fields. To drop a paper, set its "priority" to "dropped" (never delete the record: it would come back from its
candidate file). New papers whose natural key is taken get a/b/c suffixes.

Candidate line (fields the scripts use; others are kept):
  {"key": "Rozin1986", "doi": "10....", "title": "...", "authors": "Rozin, P.; Millman, L.; Nemeroff, C.",
   "year": 1986, "venue": "...", "type": "empirical|review|meta-analysis|theory|book|chapter|thesis|preprint|dataset",
   "priority": "core|supporting|background", "track": "T1", "why": "...", "oa_url": null, "pmid": null,
   "pmcid": null, "verified_crossref": true, "prior": null}
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litroot import maybe_help, pop_root  # noqa: E402

RANK = {"core": 0, "supporting": 1, "background": 2, "dropped": 9}


def norm_title(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return " ".join(re.findall(r"[a-z0-9]+", t))


def load_lines(path):
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as e:
            print(f"WARN {path.name}:{i} bad JSON ({e})", file=sys.stderr)
    return out


def main():
    argv = sys.argv[1:]
    maybe_help(argv, __doc__)
    root = pop_root(argv)
    cand = root / "records" / "candidates"
    out_f = root / "records" / "papers.json"
    old = json.loads(out_f.read_text(encoding="utf-8")) if out_f.exists() else []
    old_by_doi = {(p.get("doi") or "").lower(): p for p in old if p.get("doi")}
    old_by_title = {norm_title(p.get("title")): p for p in old if p.get("title")}
    old_by_key = {p["key"]: p for p in old}
    files = sorted(cand.glob("*.jsonl")) if cand.is_dir() else []
    extra = root / "records" / "candidates_extra.jsonl"
    if extra.exists():
        files.append(extra)
    if not files and not old:
        sys.exit(f"no candidate files in {cand}")
    rows = []
    for f in files:
        for r in load_lines(f):
            r.setdefault("track", f.stem)
            rows.append(r)

    # 1. group candidate rows by paper (DOI, else normalized title)
    merged = {}
    for r in rows:
        doi = (r.get("doi") or "").strip().lower()
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi) or None
        r["doi"] = doi
        k = doi or norm_title(r.get("title"))
        if not k:
            continue
        pr = r.get("priority") or "background"
        if k not in merged:
            m = dict(r)
            m["priority"] = pr
            m["tracks"] = [str(r.get("track"))]
            m["whys"] = [f"[{r.get('track')}] {r.get('why', '')}"]
            merged[k] = m
            continue
        m = merged[k]
        t = str(r.get("track"))
        if t not in m["tracks"]:
            m["tracks"].append(t)
            m["whys"].append(f"[{t}] {r.get('why', '')}")
        if RANK.get(pr, 3) < RANK.get(m.get("priority"), 3):
            m["priority"] = pr
            m["track"] = t
        for f_ in ("oa_url", "pmid", "pmcid", "abstract", "authors", "venue", "page"):
            if not m.get(f_) and r.get(f_):
                m[f_] = r[f_]

    # 2. papers.json is the authority for papers it already holds: its fields (corrected DOIs, check_refs results,
    #    priority "dropped", prior links) win; candidates only add tracks/whys and fill empty fields. A candidate whose
    #    DOI was corrected in papers.json is matched by title, so the wrong DOI never comes back as a new paper.
    out, used, matched = [], set(p["key"] for p in old), set()
    for k, m in merged.items():
        o_doi = old_by_doi.get(m["doi"]) if m.get("doi") else None
        o = old_by_title.get(norm_title(m.get("title"))) or o_doi     # same title wins over a (possibly wrong) DOI
        if o is not None:
            matched.add(o["key"])
            for t, w in zip(m["tracks"], m["whys"]):
                if t not in o.setdefault("tracks", []):
                    o["tracks"].append(t)
                    o.setdefault("whys", []).append(w)
            for f_, v in m.items():
                if f_ not in ("key", "tracks", "whys") and o.get(f_) in (None, "", []) and v not in (None, "", []):
                    o[f_] = v
            continue
        base = re.sub(r"[^A-Za-z0-9]", "",
                      unicodedata.normalize("NFKD", m.get("key") or "Anon").encode("ascii", "ignore").decode()) or "Anon"
        key, i = base, 0
        while key in used:                              # existing keys are reserved: new papers get a/b/c suffixes
            i += 1
            key = base + "abcdefghijklmnopqrstuvwxyz"[i] if i < 26 else f"{base}_{i}"
        used.add(key)
        m["key"] = key
        out.append(m)
    out = old + out                                   # nothing in papers.json is ever dropped or re-keyed
    out.sort(key=lambda p: (RANK.get(p.get("priority"), 3), str(p.get("track")), p["key"]))
    out_f.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    c = Counter((p.get("priority"), str(p.get("track"))) for p in out)
    new_n = len(out) - len(old)
    print(f"{len(rows)} rows from {len(files)} files -> {len(out)} papers ({new_n} new, {len(old)} already listed)")
    for (pr, t), n in sorted(c.items(), key=lambda x: (RANK.get(x[0][0], 3), x[0][1])):
        print(f"  {pr:11s} track {t}: {n}")
    only_json = [p["key"] for p in old if p["key"] not in matched]
    if only_json:
        print(f"{len(only_json)} papers are in papers.json but in no candidate file (kept): {only_json[:20]}")
    unver = [p["key"] for p in out if p.get("priority") == "core" and not p.get("verified_crossref")]
    if unver:
        print(f"core papers not verified on CrossRef ({len(unver)}): run check_refs.py --papers --write before downloading")


if __name__ == "__main__":
    main()
