#!/usr/bin/env python3
"""Reading guides (shape A): every quotation on the page must occur word for word in the research notes.

    python3 -I quotes_in_notes.py PAGE_OR_MODULE [...] --notes NOTES.md [NOTES.md ...] [--min 30] [--allow ALLOW.txt]

Finds every span in curly double quotes (“…”) of --min characters or more (default 30) in the given files — page
HTML, section modules, markdown — and looks for it in the notes, ignoring case, whitespace, quote style, markdown
asterisks and HTML tags/entities. An ellipsis (… or ...) splits a quotation into pieces checked separately.
Spans that are NOT quotations (your own example sentence, the user's words) go one per line in --allow, or in a
section module's NOT_QUOTES = [...] list; keep them rare. Exit status 1 if any quotation is missing (QUOTE-MISS lines show where), so writers loop until "0 missing".
Lineage: check_sec.py of the Nov 2026 reading guides.
"""
import ast
import html
import re
import sys
import unicodedata
from pathlib import Path


def norm(t):
    t = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>", " ", t or ""))     # tags only: "p < .05 … d > 0.3" is text
    t = unicodedata.normalize("NFKC", t).replace("­", "")
    t = t.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "‐": "-", "‑": "-",
                                   "−": "-", "*": ""}))
    t = re.sub(r"-\s*\n\s*", "", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def main():
    argv = sys.argv[1:]
    if "--root" in argv:                    # accepted for uniformity with the other scripts; paths are explicit here
        i = argv.index("--root")
        del argv[i:i + 2]
    if not argv or "-h" in argv or "--help" in argv or "--notes" not in argv:
        sys.exit(__doc__)
    i = argv.index("--notes")
    pages, rest = argv[:i], argv[i + 1:]
    mn, allow = 30, set()
    if "--min" in rest:
        j = rest.index("--min")
        mn = int(rest[j + 1])
        del rest[j:j + 2]
    if "--allow" in rest:
        j = rest.index("--allow")
        allow = {norm(x) for x in Path(rest[j + 1]).read_text(encoding="utf-8").splitlines() if x.strip()}
        del rest[j:j + 2]
    notes = " ".join(norm(Path(f).read_text(encoding="utf-8", errors="ignore")) for f in rest)
    checked = missing = 0
    for f in pages:
        text = Path(f).read_text(encoding="utf-8", errors="ignore")
        if f.endswith(".py"):                 # a section module may list its own non-quotations in NOT_QUOTES
            try:
                for node in ast.walk(ast.parse(text)):
                    if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "NOT_QUOTES" for t in node.targets):
                        allow |= {norm(x) for x in ast.literal_eval(node.value)}
            except (SyntaxError, ValueError):
                pass
        for m in re.finditer(r"“([^”]{%d,})”" % mn, text, flags=re.S):
            span = m.group(1)
            if norm(span) in allow:
                continue
            checked += 1
            pieces = [norm(x) for x in re.split(r"…|\.\.\.", span) if len(norm(x)) > 3]
            if all(p.strip(" .,;:'\"") in notes for p in pieces):
                continue
            missing += 1
            line = text.count("\n", 0, m.start()) + 1
            print(f"QUOTE-MISS {Path(f).name}:{line}: “{' '.join(span.split())[:140]}”")
    print(f"{checked} quotations checked; {missing} missing")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
