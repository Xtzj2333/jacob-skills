#!/usr/bin/env python3
"""List every citation site in the synthesis text, for the claim-against-paper check.

    python3 -I cite_sites.py [--root R] [--dir synthesis] [--suffix _v2] [--force]

A site = one sentence, list item or table row containing one or more [@Key] / [@Key, p. 7] / [@A; @B, Table 2]
citations. Hard-wrapped paragraphs are joined first, so a citation wrapped onto the next line is not missed.
Writes records/verify/sites_<file stem><suffix>.jsonl, one record per site:
  {"id": "<stem>:<line>:<n>", "file", "line", "text", "keys", "locators": {key: "p. 7"}, "unknown_keys",
   "unread_keys", "has_number"}
`unread_keys` = cited keys with no fulltext/<KEY>.txt (nothing to check against: checkers give ABSTRACT-ONLY);
`no_record_keys` = cited keys with no reading/<KEY>.json (the synthesis may cite those only as abstract-level).
Ids carry the suffix (`<stem><suffix>:<line>:<n>`), so a second list never reuses the first list's ids.

Refuses to overwrite an existing sites file: checkers work from site ids, and regenerating the list while they
run shifts the ids. For text added later, write a second list with --suffix (e.g. _v2); --force only when no
checker is using the old list.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litroot import maybe_help, pop_root  # noqa: E402

CITE = re.compile(r"\[(@[^\[\]]+?)\]")
UNIT_START = re.compile(r"^\s*(\||#{1,6}\s|[-*+]\s|\d+[.)]\s|>)")


def opt(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


def units(text):
    """Yield (line_no, unit_text): paragraphs joined across hard wraps; table rows, headings and list items
    start new units; then sentences within each unit."""
    cur, start = [], 0
    blocks = []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            if cur:
                blocks.append((start, " ".join(cur)))
            cur = []
            continue
        if line.lstrip().startswith("|"):
            if cur:
                blocks.append((start, " ".join(cur)))
            blocks.append((i, line))
            cur = []
            continue
        if UNIT_START.match(line) and cur:
            blocks.append((start, " ".join(cur)))
            cur = []
        if not cur:
            start = i
        cur.append(line.strip())
    if cur:
        blocks.append((start, " ".join(cur)))
    for ln, b in blocks:
        if b.lstrip().startswith("|"):
            yield ln, b
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z*“\"(\[])", b):
            if s.strip():
                yield ln, s


def main():
    argv = sys.argv[1:]
    maybe_help(argv, __doc__)
    root = pop_root(argv)
    sdir = root / opt(argv, "--dir", "synthesis")
    suffix = opt(argv, "--suffix", "")
    force = "--force" in argv
    outd = root / "records" / "verify"
    outd.mkdir(parents=True, exist_ok=True)
    pfile = root / "records" / "papers.json"
    plist = json.loads(pfile.read_text(encoding="utf-8")) if pfile.exists() else []
    known = {p["key"] for p in plist}
    read = {f.stem for f in (root / "reading").glob("*.json")}
    texts = {f.stem for f in (root / "fulltext").glob("*.txt")}
    total = 0
    files = sorted(sdir.glob("*.md"))
    if not files:
        sys.exit(f"no .md files in {sdir}")
    for f in files:
        out = outd / f"sites_{f.stem}{suffix}.jsonl"
        if out.exists() and not force:
            print(f"SKIP {out.name} exists (checkers may be using its ids): use --suffix _v2 for new text, or --force")
            continue
        recs = []
        for ln, u in units(f.read_text(encoding="utf-8")):
            cs = CITE.findall(u)
            if not cs:
                continue
            keys, locs = [], {}
            for c in cs:
                for chunk in c.split(";"):
                    m = re.match(r"\s*@([A-Za-z0-9_]+)\s*(?:,\s*(.*))?$", chunk.strip())
                    if m:
                        keys.append(m.group(1))
                        if m.group(2):
                            locs[m.group(1)] = m.group(2).strip()
            recs.append({"id": f"{f.stem}{suffix}:{ln}:{len(recs)}", "file": f.name, "line": ln, "text": u.strip(),
                         "keys": keys, "locators": locs,
                         "unknown_keys": [k for k in keys if known and k not in known],
                         "unread_keys": [k for k in keys if k not in texts],
                         "no_record_keys": [k for k in keys if k not in read],
                         "has_number": bool(re.search(r"\d", CITE.sub("", u)))})
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
        unk = sorted({k for r in recs for k in r["unknown_keys"]})
        unread = sorted({k for r in recs for k in r["unread_keys"]})
        print(f"{f.name}: {len(recs)} sites -> {out.name}; unknown keys {unk}; cited-but-unread {len(unread)}")
        total += len(recs)
    print("total sites", total)


if __name__ == "__main__":
    main()
