#!/usr/bin/env python3
"""Start (or extend) a review folder from a plain list of DOIs, with metadata taken from CrossRef, not typed.

    python3 -I add_dois.py --root R [--priority core] [--track T0] DOI [DOI ...]
    python3 -I add_dois.py --root R --file dois.txt          # one DOI per line; '#' comments allowed
    python3 -I add_dois.py --root R --flat DOI ...            # a few named papers for a folder the user named: PDFs go
                                                             # straight into R (no papers/<topic>/), text in R/fulltext/

Writes one candidate line per DOI to records/candidates/<track>.jsonl (key = FirstAuthorSurnameYear, title, authors,
year, venue, page range, type, verified_crossref) and then runs the same merge as merge_candidates.py, so
records/papers.json is ready for acquire.py. Use it for a handful of named papers, or for papers a reader or the user
adds later. DOIs CrossRef doesn't know (DataCite/OSF, books) are reported and skipped: add those by hand.
No email or personal detail is sent.
"""
import json
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litroot import maybe_help, pop_root  # noqa: E402

UA = "lit-review-add-dois/1.0 (local script)"
TYPES = {"journal-article": "empirical", "book-chapter": "chapter", "book": "book", "posted-content": "preprint",
         "dissertation": "thesis", "dataset": "dataset", "proceedings-article": "empirical"}


def opt(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


def crossref(doi):
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/()<>;:")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)["message"]
    except urllib.error.HTTPError as e:
        return {"_error": f"HTTP {e.code}"}
    except Exception as e:  # noqa: BLE001
        return {"_error": str(e)}


def ascii_key(s):
    return re.sub(r"[^A-Za-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode())


def main():
    argv = sys.argv[1:]
    maybe_help(argv, __doc__)
    priority = opt(argv, "--priority", "core")
    track = opt(argv, "--track", "T0")
    listfile = opt(argv, "--file")
    flat = "--flat" in argv
    argv = [a for a in argv if a != "--flat"]
    rest = [a for i, a in enumerate(argv) if a != "--root" and (i == 0 or argv[i - 1] != "--root")]
    if not rest and not listfile:
        sys.exit(__doc__)
    root = pop_root_or_make(argv)
    if flat:
        cfgf = root / "records" / "config.json"
        cfg = json.loads(cfgf.read_text(encoding="utf-8")) if cfgf.exists() else {}
        cfg["flat"] = True
        cfgf.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    dois = [a for a in argv if not a.startswith("--")]
    if listfile:
        dois += [ln.split("#")[0].strip() for ln in Path(listfile).read_text(encoding="utf-8").splitlines()]
    dois = [re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d.strip(), flags=re.I).rstrip(".,;") for d in dois if d.strip()]
    if not dois:
        sys.exit(__doc__)
    cand = root / "records" / "candidates"
    cand.mkdir(parents=True, exist_ok=True)
    out = cand / f"{track}.jsonl"
    have = set()
    if out.exists():
        for ln in out.read_text(encoding="utf-8").splitlines():
            try:
                have.add((json.loads(ln).get("doi") or "").lower())
            except json.JSONDecodeError:
                pass
    added = 0
    with out.open("a", encoding="utf-8") as fh:
        for d in dois:
            if d.lower() in have:
                print("already listed:", d)
                continue
            m = crossref(d)
            if "_error" in m:
                print(f"SKIP {d}: CrossRef {m['_error']} (add by hand if it is real)")
                continue
            people = m.get("author") or m.get("editor") or []
            fam = [(a.get("family") or a.get("name") or "").strip() for a in people]
            authors = "; ".join(f"{a.get('family') or a.get('name') or ''}, {a.get('given') or ''}".strip(", ")
                                for a in people)
            year = None
            for k in ("published-print", "issued", "published-online", "published"):
                dp = (m.get(k) or {}).get("date-parts") or [[None]]
                if dp and dp[0] and dp[0][0]:
                    year = dp[0][0]
                    break
            rec = {"key": ascii_key(fam[0] if fam else "Anon") + str(year or "nd"), "doi": d.lower(),
                   "title": " ".join((m.get("title") or [""])[0].split()), "authors": authors, "year": year,
                   "venue": (m.get("container-title") or [""])[0] if m.get("container-title") else m.get("publisher"),
                   "page": m.get("page"), "type": TYPES.get(m.get("type"), m.get("type")), "priority": priority,
                   "track": track, "why": "added by DOI", "oa_url": None, "verified_crossref": True,
                   "crossref_status": "OK", "prior": None}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            added += 1
            print(f"added {rec['key']}: {rec['title'][:80]}")
    print(f"{added} added to {out.relative_to(root)}; merging…", flush=True)
    subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "merge_candidates.py"), "--root", str(root)],
                   check=False)


def pop_root_or_make(argv):
    """Like pop_root, but `--root` may name a folder that does not exist yet (it is created)."""
    if "--root" in argv:
        i = argv.index("--root")
        p = Path(argv[i + 1]).expanduser().resolve()
        del argv[i:i + 2]
        (p / "records").mkdir(parents=True, exist_ok=True)
        return p
    return pop_root(argv)


if __name__ == "__main__":
    main()
