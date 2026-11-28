#!/usr/bin/env python3
"""Check that every "verbatim" quote an agent recorded really is in the paper's extracted text.

    python3 -I check_quotes.py [--root R] [FILES...]

Default FILES: records/verify/results_*.jsonl and reading/*.json (relative patterns resolve against the review folder).
Understands four shapes:
  * verifier results  {"id": ..., "per_key": {"Key": {"quote": "...", "page": "..."}}}
  * reading records   {"key": "Key", "quotes": [{"text": "...", "where": "..."}]}
  * anything with     {"key": "Key", "quote": "..."}   (JSON or JSON lines)
  * paper-check (shape C) results: quotes nested in review_sites / other_review_sites / disagreements / omissions /
    card.issues, keyed by "key" or the packet id; text from fulltext/<KEY>.txt or the packet's listed .txt files
Exits 2 with a warning when it finds no quotes at all (a silent all-zero "pass" means the wrong input).
A quote passes if, after normalization (case, whitespace, line-break hyphens, curly quotes and dashes, ligatures,
soft hyphens), it is a substring of fulltext/<KEY>.txt; quotes with an ellipsis are checked piece by piece; CJK and
two-column text get a second try with all whitespace removed. Near misses (>= 85% of 6-word shingles found) are
listed for a human look. Quotes starting "[image]" were read from a page image and are listed, not failed.

Passing proves the words exist, not that the claim around them is right: a verbatim quote cut just before its
qualifying clause still passes. Checkers must read the sentences before and after.
Writes records/verify/quote_check.json.
"""
import glob
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litroot import maybe_help, pop_root  # noqa: E402


# Publisher/aggregator stamps that extraction drops into the running text (and so into the middle of quotes)
STAMPS = re.compile(r"(?im)^.*(downloaded (?:by|from) .{0,120}(?:at|on) .{0,40}$|this document is copyrighted by the "
                    r"american psychological association.*$|this article is intended solely for the personal use.*$|"
                    r"reproduced with permission of the copyright owner.*$|further reproduction prohibited.*$|"
                    r"for personal use only\.?$|terms and conditions of use.*$)")


def norm(t):
    t = STAMPS.sub(" ", t or "")
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("­", "")
    t = re.sub(r"-\s*\n\s*", "", t)
    t = t.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "−": "-", "\f": " "}))
    return re.sub(r"\s+", " ", t).strip().lower()


def shingles(t, n=6):
    w = t.split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def records(path):
    txt = Path(path).read_text(encoding="utf-8")
    try:
        obj = json.loads(txt)
        yield from (obj if isinstance(obj, list) else [obj])
        return
    except json.JSONDecodeError:
        pass
    for line in txt.splitlines():
        if line.strip():
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


NESTED = ("review_sites", "other_review_sites", "claude_sites", "codex_sites", "disagreements", "omissions")


def quotes_in(r, path):
    """yield (key, quote, label)"""
    if not isinstance(r, dict):
        return
    for key, v in (r.get("per_key") or {}).items():
        if isinstance(v, dict) and v.get("quote"):
            yield key, v["quote"], r.get("id", "")
    key = r.get("key") or (Path(path).stem if Path(path).parent.name == "reading" else None)
    for q in r.get("quotes") or []:
        if isinstance(q, dict) and q.get("text") and key:
            yield key, q["text"], f"{key} reading record"
    if r.get("quote") and key:
        yield key, r["quote"], r.get("id", key)
    # paper-check (shape C) results: one line per paper, quotes nested in lists; key = "key" or the packet id
    pkey = r.get("key") or r.get("id")
    if pkey and any(r.get(n) for n in NESTED + ("card",)):
        for n in NESTED:
            for item in r.get(n) or []:
                if isinstance(item, dict) and item.get("quote"):
                    yield pkey, item["quote"], f"{r.get('id', pkey)} {n} {item.get('id', '')}".strip()
        for item in (r.get("card") or {}).get("issues") or []:
            if isinstance(item, dict) and item.get("quote"):
                yield pkey, item["quote"], f"{r.get('id', pkey)} card"


def text_paths(root, key, src):
    """fulltext/<KEY>.txt, else the .txt paths listed in a shape C packet (packets/<id>.json beside results/)."""
    p = root / "fulltext" / f"{key}.txt"
    if p.exists():
        return [p]
    for pk in (Path(src).resolve().parent.parent / "packets" / f"{key}.json", root / "double-check" / "packets" / f"{key}.json"):
        if pk.exists():
            try:
                d = json.loads(pk.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return []
            out = []
            for v in d.values():
                if isinstance(v, str) and v.endswith(".txt"):
                    q = Path(v) if Path(v).is_absolute() else (root / v)
                    if q.exists():
                        out.append(q)
            return out
    return []


def main():
    argv = sys.argv[1:]
    maybe_help(argv, __doc__)
    root = pop_root(argv)
    files = []
    for a in argv or ["records/verify/results_*.jsonl", "reading/*.json"]:
        pat = a if Path(a).is_absolute() or glob.glob(a) else str(root / a)     # relative patterns: cwd, else ROOT
        files += sorted(glob.glob(pat)) if any(ch in pat for ch in "*?[") else [pat]
    if not files:
        sys.exit("no input files matched (give paths relative to the review folder or absolute)")
    cache, res = {}, {"pass": [], "near": [], "fail": [], "image": [], "no_text": []}
    for f in files:
        for r in records(f):
            for key, q, label in quotes_in(r, f):
                rec = {"file": Path(f).name, "id": label, "key": key, "quote": q[:200]}
                if q.strip().startswith("[image]"):
                    res["image"].append(rec)
                    continue
                tps = text_paths(root, key, f)
                if not tps:
                    res["no_text"].append(rec)
                    continue
                if key not in cache:
                    t = " \n ".join(norm(tp.read_text(encoding="utf-8", errors="ignore")) for tp in tps)
                    cache[key] = (t, re.sub(r"\s+", "", t))
                text, dense = cache[key]
                pieces = [norm(p) for p in re.split(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*", q) if len(norm(p)) > 3]
                ok = all(p.strip(" .\"'") in text or re.sub(r"\s+", "", p.strip(" .\"'")) in dense for p in pieces)
                if ok:
                    res["pass"].append(rec)
                    continue
                qs = shingles(norm(q))
                rec["shingle_hit"] = round(sum(1 for s in qs if s in text) / max(1, len(qs)), 2)
                (res["near"] if rec["shingle_hit"] >= 0.85 else res["fail"]).append(rec)
    out = root / "records" / "verify"
    out.mkdir(parents=True, exist_ok=True)
    (out / "quote_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: len(v) for k, v in res.items()}, f"from {len(files)} files")
    if not sum(len(v) for v in res.values()):
        print("WARNING: no quotes found at all: wrong files, or a results format this script doesn't know")
        sys.exit(2)
    for r in res["fail"][:60]:
        print("FAIL", r["id"], r["key"], r.get("shingle_hit"), "|", r["quote"][:120])
    for r in res["near"][:20]:
        print("NEAR", r["id"], r["key"], r.get("shingle_hit"), "|", r["quote"][:120])


if __name__ == "__main__":
    main()
