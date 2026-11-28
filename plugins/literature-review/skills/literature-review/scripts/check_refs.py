#!/usr/bin/env python3
"""Check references against CrossRef: does each DOI exist, and do its title, first author and year match what the
agent wrote? Catches invented DOIs, DOIs pasted onto the wrong paper, and misremembered years or authors.

    python3 -I check_refs.py [--root R] --papers [--write]   check records/papers.json (the merged candidate list);
                                                             --write stores crossref_status/_issues, sets
                                                             verified_crossref, and fills `page` (the page range)
    python3 -I check_refs.py [--root R] NOTES.md [...]       check every reference line with a DOI in markdown notes
                                                             (APA-style line: "Author, A., & B, C. (2019). Title. ...")

Status per reference: OK | CHECK (minor: year off by one, subtitle, author present but not first) |
MISMATCH (title, first author or year disagree: treat the reference as wrong until fixed) | FAIL (DOI not at CrossRef).
Results: records/ref_check_papers.json or ref_check_notes.json (without a review folder: <notes folder>/../check/),
each with `apa_authors` built from CrossRef so author lists are never typed from memory; CrossRef answers are cached
beside them (re-runs are offline).
No email or personal detail is sent (plain User-Agent, no mailto). Lineage: the reading-guide harvest.py (Nov 2026).
References without a DOI (books, chapters, theses) come back "no-doi": confirm those by hand on the publisher's page,
WorldCat or Open Library (ISBN), and record how in the notes' `verified` line.
"""
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "lit-review-reference-check/1.0 (local script)"
DOI_RE = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*|\b)(10\.\d{4,9}/[^\s\"<>|]+)", re.I)
STOP = {"the", "a", "an", "of", "and", "in", "on", "to", "for", "is", "are", "with", "by", "from", "as", "at"}


def find_root(argv):
    root = None
    if "--root" in argv:
        i = argv.index("--root")
        root = argv[i + 1]
        del argv[i:i + 2]
    root = root or os.environ.get("LITREVIEW_ROOT")
    if root:
        return Path(root).expanduser().resolve()
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if (d / "records" / "papers.json").exists() or (d / "records" / "candidates").is_dir():
            return d
        if d == Path.home():
            break
    return None


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c))


def norm(s):
    return re.sub(r"[^a-z0-9 ]+", " ", fold(html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).lower())


def toks(s):
    return {t for t in norm(s).split() if t not in STOP and len(t) > 1}


def title_sim(a, b):
    A, B = toks(a), toks(b)
    if not A or not B:
        return 0.0
    jac = len(A & B) / len(A | B)
    small, big = (A, B) if len(A) <= len(B) else (B, A)
    return max(jac, 0.95 * len(small & big) / len(small))


def crossref(doi, cache):
    if doi in cache and (not cache[doi].get("ok") or "people" in cache[doi]):
        return cache[doi]
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/()<>;:")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    out = {"ok": False, "error": "fetch failed"}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                m = json.load(r)["message"]
            ys = sorted({(m.get(k) or {}).get("date-parts", [[None]])[0][0]
                         for k in ("published-print", "issued", "published-online", "published")} - {None})
            out = {"ok": True, "title": (m.get("title") or [""])[0],
                   "subtitle": (m.get("subtitle") or [""])[0] if m.get("subtitle") else "",
                   "container": (m.get("container-title") or [""])[0] if m.get("container-title") else "",
                   "years": ys,
                   "families": [a.get("family") or a.get("name") or "" for a in (m.get("author") or m.get("editor") or [])],
                   "people": [{"family": a.get("family") or a.get("name") or "", "given": a.get("given") or ""}
                              for a in (m.get("author") or m.get("editor") or [])],
                   "edited": not m.get("author") and bool(m.get("editor")),
                   "type": m.get("type"), "page": m.get("page"), "cited_by": m.get("is-referenced-by-count")}
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                out = {"ok": False, "error": "404: DOI not registered at CrossRef (DataCite/OSF DOIs also 404 here)"}
                break
            time.sleep(2 + 2 * attempt)
        except Exception as e:  # noqa: BLE001
            out = {"ok": False, "error": f"fetch failed: {e}"}
            time.sleep(2 + 2 * attempt)
    if out.get("ok") or "404" in out.get("error", ""):
        cache[doi] = out
    time.sleep(0.15)
    return out


def judge(title, first_family, year, cr):
    if not cr.get("ok"):
        return "FAIL", [cr.get("error", "?")]
    issues, hard = [], False
    full = cr["title"] + (" " + cr["subtitle"] if cr.get("subtitle") else "")
    if title:
        s = max(title_sim(title, cr["title"]), title_sim(title, full))
        if s < 0.55:
            hard = True
            issues.append(f"title: given {title[:80]!r} vs CrossRef {full[:80]!r} ({s:.2f})")
    fams = [f for f in cr["families"] if f]
    if first_family and fams:
        f0, c0 = norm(first_family).strip(), norm(fams[0]).strip()
        if not (f0 == c0 or f0 in c0 or c0 in f0):
            present = any(f0 == norm(x).strip() for x in fams)
            issues.append(f"first author: given {first_family!r} vs CrossRef {fams[0]!r}"
                          + (" (present, not first)" if present else ""))
            hard = hard or not present
    if year and cr["years"] and int(year) not in cr["years"]:
        near = any(abs(int(year) - y) <= 1 for y in cr["years"])
        issues.append(f"year: given {year} vs CrossRef {cr['years']}")
        hard = hard or not near
    return ("MISMATCH" if hard else "CHECK" if issues else "OK"), issues


def apa_authors(cr):
    """APA 7 author list built from CrossRef's records, so names are never typed from memory."""
    names = []
    for a in cr.get("people") or []:
        fam, giv = a["family"].strip(), a["given"].replace(".", ". ").strip()
        if not fam:
            continue
        ini = " ".join("-".join(x[0].upper() + "." for x in part.split("-") if x) for part in giv.split() if part)
        names.append(f"{fam}, {ini}" if ini else fam)
    if not names:
        return ""
    out = (names[0] if len(names) == 1 else f"{names[0]}, & {names[1]}" if len(names) == 2
           else ", ".join(names[:19]) + ", … " + names[-1] if len(names) > 20
           else ", ".join(names[:-1]) + ", & " + names[-1])
    return out + (" (Eds.)" if cr.get("edited") and len(names) > 1 else " (Ed.)" if cr.get("edited") else "")


def parse_line(line):
    """APA-ish reference line -> (first_family, year, title_guess)."""
    s = re.sub(r"^\s*(#+\s*)?(\[[^\]]*\]\s*)?([-*+]\s+)?", "", line)
    s = DOI_RE.sub("", re.sub(r"https?://\S+", "", s)).replace("*", "").strip()
    m = re.search(r"\((\d{4})[a-z]?(?:[;,/–-][^)]*)?\)\.?", s)
    year = int(m.group(1)) if m else None
    lead, tail = (s[:m.start()], s[m.end():]) if m else (s, "")
    first = re.split(r",| \(| &", lead.strip())[0].strip()
    title = re.split(r"\.\s+(?=[A-Z])|\?\s+|\.\s+In\s", tail.strip())[0] if tail else ""
    return first, year, title


def first_family_from_authors(a):
    a = (a or "").strip()
    if not a:
        return ""
    first = a.split(";")[0].strip()
    return first.split(",")[0].strip() if "," in first else first.split()[-1]


def main():
    argv = sys.argv[1:]
    root = find_root(argv)
    write = "--write" in argv
    argv = [a for a in argv if a != "--write"]
    files0 = [a for a in argv if not a.startswith("--")]
    if root:
        outdir = root / "records"
    elif files0:                          # notes mode without a review folder: write beside the notes folder
        outdir = Path(files0[0]).expanduser().resolve().parent.parent / "check"
    else:
        outdir = Path.cwd()
    cache_f = outdir / "crossref_cache.json"
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
    results = []
    if "--papers" in argv:
        if not root:
            sys.exit("--papers needs a review folder (--root R)")
        pf = root / "records" / "papers.json"
        plist = json.loads(pf.read_text(encoding="utf-8"))
        for p in plist:
            doi = (p.get("doi") or "").strip()
            if not doi:
                results.append({"key": p["key"], "status": "no-doi", "issues": []})
                continue
            cr = crossref(doi.lower(), cache)
            st, iss = judge(p.get("title"), first_family_from_authors(p.get("authors")), p.get("year"), cr)
            results.append({"key": p["key"], "doi": doi, "status": st, "issues": iss, "apa_authors": apa_authors(cr)})
            if write:
                p["crossref_status"], p["crossref_issues"] = st, iss
                p["verified_crossref"] = st in ("OK", "CHECK")
                if st in ("OK", "CHECK") and cr.get("page") and not p.get("page"):
                    p["page"] = cr["page"]          # acquire.py uses it to refuse cover-sheet-only/truncated PDFs
        if write:
            pf.write_text(json.dumps(plist, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        files = [a for a in argv if not a.startswith("--")]
        if not files:
            sys.exit(__doc__)
        for f in files:
            for i, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
                m = DOI_RE.search(line)
                if not m or not re.search(r"\(\d{4}", line):
                    continue
                doi = m.group(1).rstrip(".,;)]*").lower()
                first, year, title = parse_line(line)
                cr = crossref(doi, cache)
                st, iss = judge(title, first, year, cr)
                results.append({"file": Path(f).name, "line": i, "doi": doi, "status": st, "issues": iss,
                                "apa_authors": apa_authors(cr), "ref": line.strip()[:160]})
    cache_f.parent.mkdir(parents=True, exist_ok=True)
    cache_f.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    name = "ref_check_papers.json" if "--papers" in argv else "ref_check_notes.json"
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / name).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"results: {outdir / name} (each entry carries apa_authors built from CrossRef)")
    from collections import Counter
    print(dict(Counter(r["status"] for r in results)))
    for r in results:
        if r["status"] in ("MISMATCH", "FAIL", "CHECK"):
            where = r.get("key") or f"{r.get('file')}:{r.get('line')}"
            print(f"{r['status']:8s} {where} {r.get('doi', '')} | {'; '.join(r['issues'])}")


if __name__ == "__main__":
    main()
