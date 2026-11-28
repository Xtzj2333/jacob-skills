#!/usr/bin/env python3
"""Turn a rendered review page into plain text a checker can read line by line.

    python3 -I page_text.py PAGE.html [--out DIR]       # one .txt per <section id=…> (or the whole page) in DIR

Marks cards as `=== CARD <id> ===` (any element with class "card" and an id), quotations as `QUOTE:` lines (a
<blockquote> or element with class "quote"), collapsed <details> as `[fold: <summary>] …`, and table rows as cells
joined by " | ". Scripts, styles and form controls are dropped. Checkers get these files instead of the HTML, so they
check what the user reads, not the markup.
"""
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "br", "section", "article", "summary", "blockquote",
         "dt", "dd", "figcaption", "table", "ul", "ol"}
SKIP = {"script", "style", "button", "textarea", "input", "select", "noscript", "svg"}


class Flatten(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.sections, self.cur = [], 0, [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if tag in SKIP:
            self.skip += 1
            return
        if tag == "section" and a.get("id"):
            self.sections.append((a["id"], len(self.out)))
        if a.get("id") and "card" in cls:
            self.out.append(f"\n=== CARD {a['id']} ===\n")
        if tag == "blockquote" or "quote" in cls:
            self.out.append("\nQUOTE: ")
        if tag == "summary":
            self.out.append("\n[fold: ")
        if tag in ("td", "th"):
            self.out.append(" | ")
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "summary":
            self.out.append("] ")
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def clean(t):
    t = html.unescape(t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"


def main():
    argv = sys.argv[1:]
    if "--root" in argv:                    # accepted for uniformity with the other scripts; paths are explicit here
        i = argv.index("--root")
        del argv[i:i + 2]
    if not argv or "-h" in argv or "--help" in argv:
        sys.exit(__doc__)
    page = Path(argv[0])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else page.with_suffix("").parent / (page.stem + "_text")
    p = Flatten()
    p.feed(page.read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    if not p.sections:
        (out / "page.txt").write_text(clean("".join(p.out)), encoding="utf-8")
        print(f"1 file -> {out}/page.txt")
        return
    top = clean("".join(p.out[:p.sections[0][1]]))
    n = 0
    if top.strip():                          # the short answer and decisions usually sit above the first section
        (out / "00_top.txt").write_text(top, encoding="utf-8")
        n += 1
    bounds = p.sections + [(None, len(p.out))]
    for (sid, start), (_, end) in zip(bounds, bounds[1:]):
        (out / f"{sid}.txt").write_text(clean("".join(p.out[start:end])), encoding="utf-8")
        n += 1
    print(f"{n} files -> {out}/ (00_top.txt = everything above the first section)")


if __name__ == "__main__":
    main()
