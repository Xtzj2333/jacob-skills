"""Shared helpers for the literature-review scripts: find the review folder, load its config.

A review folder (ROOT) looks like:
    ROOT/records/papers.json      merged paper list (merge_candidates.py writes it)
    ROOT/records/config.json      optional: {"topics": {...}, "local_dirs": [...], "scope": [...]}
    ROOT/papers/<topic>/          filed PDFs
    ROOT/fulltext/<KEY>.txt       extracted text, pages separated by form feeds
    ROOT/reading/<KEY>.json       one reading record per paper
    ROOT/synthesis/*.md           synthesis sections citing [@Key, p. 7]

ROOT is taken from `--root PATH` (anywhere on the command line), else $LITREVIEW_ROOT, else the current
directory or the nearest parent that has records/papers.json or records/candidates/.
"""
import json
import os
import sys
from pathlib import Path


def maybe_help(argv, doc):
    """Print the calling script's usage for -h/--help (before any folder lookup) and exit."""
    if any(a in ("-h", "--help") for a in argv):
        print(doc)
        sys.exit(0)


def pop_root(argv):
    """Remove `--root PATH` from argv (in place) and return the resolved review folder."""
    root = None
    if "--root" in argv:
        i = argv.index("--root")
        if i + 1 >= len(argv):
            sys.exit("--root needs a path")
        root = argv[i + 1]
        del argv[i:i + 2]
    root = root or os.environ.get("LITREVIEW_ROOT")
    if root:
        p = Path(root).expanduser().resolve()
        if not p.is_dir():
            sys.exit(f"review folder not found: {p}")
        return p
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if (d / "records" / "papers.json").exists() or (d / "records" / "candidates").is_dir():
            return d
        if d == Path.home():
            break
    sys.exit("no review folder: pass --root PATH (the folder that holds records/), or set LITREVIEW_ROOT")


def config(root):
    f = root / "records" / "config.json"
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{f}: bad JSON ({e})")
