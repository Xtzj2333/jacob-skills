#!/usr/bin/env python3
"""Show manuscript changes on the typeset page.

  diff   compare two builds of a document; mark and crop every changed passage
         show_changes.py diff OLD.pdf NEW.pdf --out DIR
  mark   mark passages in one PDF (to explain a problem before proposing a fix)
         show_changes.py mark DOC.pdf --out DIR --at "12|2.10 @ Calm|red|Should be 3.90" ...

Both write PNG crops, marked full-length PDFs (page numbers stay true), changes.json,
and figures.html: the crops embedded in <figure> blocks, one <div class="pair"> per picture pair.
A .docx, .doc, .odt or .rtf is converted with LibreOffice first. Needs PyMuPDF
(python3 -m pip install pymupdf). The input files are never modified.
"""
import argparse, base64, difflib, html, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

try:
    import fitz
except ImportError:
    sys.exit("PyMuPDF is missing. Install it with: python3 -m pip install pymupdf")

COLORS = {"red": (1, .72, .68), "yellow": (1, .9, .25), "green": (.72, .93, .72), "blue": (.62, .82, 1)}
INK = {"red": (.75, .1, .05), "yellow": (.45, .33, 0), "green": (.1, .4, .1), "blue": (.1, .25, .6)}
HYPHENS = "-\u2010\u2011\u00ad"


def as_pdf(path, tmp):
    path = Path(path).expanduser().resolve()
    if not path.exists():
        sys.exit(f"not found: {path}")
    if path.suffix.lower() == ".pdf":
        return path
    exe = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if not Path(exe).exists():
        sys.exit(f"{path.name}: LibreOffice is needed to convert it. Or export it to PDF and pass the PDF.")
    out = Path(tempfile.mkdtemp(dir=tmp))
    subprocess.run([exe, f"-env:UserInstallation=file://{out}/profile", "--headless", "--convert-to", "pdf",
                    "--outdir", str(out), str(path)], check=True, capture_output=True, timeout=180)
    return out / (path.stem + ".pdf")


def lines_of(page):
    """Words grouped into lines: [(rect, [(rect, text), ...]), ...] in reading order."""
    got = {}
    for x0, y0, x1, y1, text, block, line, _ in page.get_text("words", sort=False):
        got.setdefault((block, line), []).append((fitz.Rect(x0, y0, x1, y1), text))
    out = []
    for ws in got.values():
        box = fitz.Rect(ws[0][0])
        for r, _ in ws:
            box |= r
        out.append((box, ws))
    return out


def running_lines(doc):
    """Keys of running heads, feet and page numbers: same text (digits ignored) at the same height on many pages."""
    seen = {}
    for page in doc:
        for box, ws in lines_of(page):
            if box.y1 < page.rect.height * .12 or box.y0 > page.rect.height * .9:
                key = (round(box.y0 / 4), re.sub(r"\d+", "#", " ".join(t for _, t in ws)))
                seen.setdefault(key, set()).add(page.number)
    need = 2 if len(doc) < 6 else max(3, len(doc) * .2)
    return {k for k, pages in seen.items() if len(pages) >= need}


def tokens(doc, clip=None):
    """[(text, page number, [rects], broken)]. A word hyphenated across two lines is one token."""
    skip, out = running_lines(doc), []
    for page in doc:
        for box, ws in lines_of(page):
            if (round(box.y0 / 4), re.sub(r"\d+", "#", " ".join(t for _, t in ws))) in skip:
                continue
            if clip and not box.intersects(fitz.Rect(clip[0], clip[1], page.rect.width - clip[2], page.rect.height - clip[3])):
                continue
            for k, (r, t) in enumerate(ws):
                if k == 0 and out and out[-1][1] == page.number and len(out[-1][0]) > 1 and out[-1][0][-1] in HYPHENS and t[:1].islower():
                    p = out[-1]
                    out[-1] = (p[0][:-1] + t, p[1], p[2] + [r], True)
                else:
                    out.append((t, page.number, [r], False))
    return out


def join_rects(rects):
    """One rectangle per line of text."""
    out = []
    for r in rects:
        if out and abs(out[-1].y0 - r.y0) < 3 and r.x0 >= out[-1].x0 - 1:
            out[-1] |= r
        else:
            out.append(fitz.Rect(r))
    return out


def find_changes(a, b, gap):
    """Changed spans as (i1, i2, j1, j2), with spans closer than `gap` unchanged words joined."""
    sm = difflib.SequenceMatcher(None, [t[0] for t in a], [t[0] for t in b], autojunk=False)
    flat = lambda ts: re.sub(r"[\s\-\u2010\u2011\u00ad]", "", "".join(t[0] for t in ts))
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if flat(a[i1:i2]) == flat(b[j1:j2]) and any(t[3] for t in a[i1:i2] + b[j1:j2]):
            continue                                    # only the line break moved
        if out and i1 - out[-1]["span"][1] <= gap and j1 - out[-1]["span"][3] <= gap:
            s = out[-1]["span"]
            out[-1]["span"] = (s[0], i2, s[2], j2)
            out[-1]["parts"].append((i1, i2, j1, j2))
        else:
            out.append({"span": (i1, i2, j1, j2), "parts": [(i1, i2, j1, j2)]})
    return out


def marks(toks, parts, side):
    """{page number: [rects]} for the changed words only."""
    out = {}
    for p in parts:
        lo, hi = (p[0], p[1]) if side == "old" else (p[2], p[3])
        run = {}                                         # join boxes within one changed run only,
        for _, page, rects, _ in toks[lo:hi]:            # so unchanged words between two runs stay unmarked
            run.setdefault(page, []).extend(rects)
        for page, rects in run.items():
            out.setdefault(page, []).extend(join_rects(rects))
    return out


def highlight(page, rects, color):
    for r in rects:
        a = page.add_highlight_annot(r)
        a.set_colors(stroke=COLORS[color])
        a.update()


def body_box(page):
    box = fitz.Rect()
    for r, _ in lines_of(page):
        box |= r
    return box if not box.is_empty else page.rect


def table_span(page, rects):
    """(top, bottom) of the ruled table that holds or adjoins (caption, note) any of the rects, if it fits in half a page; else None."""
    rules = {}
    for d in page.get_drawings():
        r = d["rect"]
        if r.height < 2 and r.width > 100:
            rules.setdefault((round(r.x0 / 4), round(r.x1 / 4)), []).append(r.y0)
    for ys in rules.values():
        if 0 < max(ys) - min(ys) < page.rect.height / 2 and any(min(ys) - 25 < r.y1 and r.y0 < max(ys) + 25 for r in rects):
            return min(ys), max(ys)
    return None


def crop(page, rects, context, dpi, dest, right=None):
    """Save the full text width around the rects, with `context` lines above and below (a small table: all of it)."""
    body, top, bottom = body_box(page), min(r.y0 for r in rects), max(r.y1 for r in rects)
    boxes = [b for b, ws in lines_of(page) if not (len(ws) == 1 and ws[0][1].isdigit()        # not the page number
             and (b.y1 < page.rect.height * .12 or b.y0 > page.rect.height * .85))]
    whole = table_span(page, rects) if context else None
    if whole:
        top, bottom = min(top, whole[0]), max(bottom, whole[1])
    n_up, n_down = (1, 2) if whole else (context, context)                                   # table: plus caption and note
    for b in sorted({(b.y0, b.y1) for b in boxes if b.y1 <= top + 2}, reverse=True):
        if n_up <= 0 or top - b[1] > 60:                                                # stop at a large blank area
            break
        n_up, top = n_up - (b[0] < top - 2), min(top, b[0])
    for b in sorted({(b.y0, b.y1) for b in boxes if b.y0 >= bottom - 2}):
        if n_down <= 0 or b[0] - bottom > 60:
            break
        n_down, bottom = n_down - (b[1] > bottom + 2), max(bottom, b[1])
    over = max([b.y1 for b in boxes if b.y1 <= top + 3], default=0)                          # don't slice the next line
    under = min([b.y0 for b in boxes if b.y0 >= bottom - 3], default=page.rect.height)
    clip = fitz.Rect(body.x0 - 12, min(top, max(top - 5, over)), (right or body.x1) + 12, max(bottom, min(bottom + 5, under)))
    page.get_pixmap(dpi=dpi, clip=clip & page.rect, annots=True).save(dest)


def near_enough(a, b, limit):
    """True if both sit on one and the same page, at most `limit` points apart."""
    if len(a) != 1 or a.keys() != b.keys():
        return False
    ra, rb = next(iter(a.values())), next(iter(b.values()))
    return max(min(r.y0 for r in rb) - max(r.y1 for r in ra), min(r.y0 for r in ra) - max(r.y1 for r in rb)) <= limit


def figure(png, caption, cls):
    data = base64.b64encode(Path(png).read_bytes()).decode()
    return (f'<figure class="{cls}"><figcaption>{html.escape(caption)}</figcaption>'
            f'<img alt="{html.escape(caption)}" style="max-width:100%" src="data:image/png;base64,{data}"></figure>')


def text(ts):
    return " ".join(t[0] for t in ts)


def cmd_diff(o, tmp):
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    old, new = fitz.open(as_pdf(o.old, tmp)), fitz.open(as_pdf(o.new, tmp))
    a, b = tokens(old, o.clip), tokens(new, o.clip)
    if not a or not b:
        sys.exit("no text found: a scanned PDF needs OCR first")
    found = find_changes(a, b, o.gap)
    gone = {re.sub(r"\W", "", text(a[c["span"][0]:c["span"][1]])) for c in found}
    came = {re.sub(r"\W", "", text(b[c["span"][2]:c["span"][3]])) for c in found}
    rows, figs = [], []
    for n, c in enumerate(found, 1):
        i1, i2, j1, j2 = c["span"]
        row = {"n": n, "old_text": text(a[i1:i2]), "new_text": text(b[j1:j2])}
        key = re.sub(r"\W", "", row["old_text"] or row["new_text"])
        if not (row["old_text"] and row["new_text"]) and key and key in gone and key in came:
            row["moved"] = True                          # same words deleted in one place, added in another
        for side, doc, toks, lo, hi, color in (("old", old, a, i1, i2, "red"), ("new", new, b, j1, j2, "yellow")):
            where = marks(toks, c["parts"], side)
            if not where and toks:                       # nothing on this side: show where it was or goes, unmarked
                near = toks[max(lo - 1, 0)]
                row[side + "_page"] = near[1] + 1
                spots = {near[1]: near[2]}
            else:
                row[side + "_page"] = min(where) + 1
                spots = where
                for p, rects in where.items():
                    highlight(doc[p], rects, color)
            row["_" + side] = spots
        rows.append(row)
    pics = []                                            # neighbouring changes share one picture
    for row in rows:
        spots = {side: row.pop("_" + side) for side in ("old", "new")}
        if pics and all(near_enough(pics[-1][side], spots[side], o.join) for side in spots):
            for side in spots:
                for p, rects in spots[side].items():
                    pics[-1][side].setdefault(p, []).extend(rects)
        else:
            pics.append(spots)
        row["picture"] = len(pics)
    empty = {(n, side): not any(r[side + "_text"] for r in rows if r["picture"] == n)       # nothing to mark on this side
             for n in range(1, len(pics) + 1) for side in ("old", "new")}
    images = []
    for n, pic in enumerate(pics[:o.max], 1):
        figs.append(f'<div class="pair" id="pic{n:02d}">')
        for side, doc, label in (("old", old, o.labels[0]), ("new", new, o.labels[1])):
            for p, rects in sorted(pic[side].items()):
                name = f"pic{n:02d}_{side}_p{p + 1}.png"
                crop(doc[p], rects, o.context, o.dpi, out / name)
                images.append({"picture": n, "side": side, "page": p + 1, "file": name})
                why = f" (nothing marked: words are only {'added' if side == 'old' else 'removed'})" if empty[n, side] else ""
                figs.append(figure(out / name, f"{label}, page {p + 1}{why}", side))
        figs.append("</div>")
    old.save(out / "marked_old.pdf", garbage=3, deflate=True)
    new.save(out / "marked_new.pdf", garbage=3, deflate=True)
    (out / "changes.json").write_text(json.dumps({"changes": rows, "images": images}, indent=1, ensure_ascii=False))
    (out / "figures.html").write_text("\n".join(figs) + "\n")
    print(f"{len(rows)} change(s) in {len(pics)} picture pair(s); {len(old)} -> {len(new)} pages; files in {out}")
    for r in rows:
        short = lambda s: s if len(s) < 160 else s[:100] + " ... " + s[-50:]
        print(f"[{r['n']}] picture {r['picture']}{' MOVED' if r.get('moved') else ''}  p.{r['old_page']} -> p.{r['new_page']}\n   - {short(r['old_text']) or '(nothing)'}\n   + {short(r['new_text']) or '(nothing)'}")
    if len(pics) > o.max:
        print(f"only the first {o.max} picture pairs were made (--max); every change is marked in the PDFs")


def cmd_mark(o, tmp):
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(as_pdf(o.doc, tmp))
    jobs, figs, wrong = [], [], []
    for spec in o.at:
        parts = (spec.split("|") + ["", "", ""])[:4]
        if not parts[0].strip().isdigit() or not 1 <= int(parts[0]) <= len(doc):
            sys.exit(f"bad --at (want PAGE|TEXT|COLOR|NOTE, page 1-{len(doc)}): {spec}")
        p, want, color, note = int(parts[0]) - 1, parts[1].split(), parts[2].strip() or "yellow", parts[3].strip()
        if color not in COLORS:
            sys.exit(f"color must be one of {', '.join(COLORS)}: {spec}")
        near = None
        if "@" in parts[1] and " @ " in parts[1]:        # "2.10 @ Calm": the hit on that row
            val, row = parts[1].split(" @ ", 1)
            want, hits = val.split(), doc[p].search_for(row)
            if not hits:
                wrong.append(f"page {p + 1}: row not found: {row}")
                continue
            near = hits[0]
        ws = [(fitz.Rect(w[:4]), w[4]) for w in doc[p].get_text("words", sort=False)]
        runs = [ws[i:i + len(want)] for i in range(len(ws) - len(want) + 1)]
        trim = lambda ts: " ".join(ts).strip(".,;:!?()[]\"'\u2018\u2019\u201c\u201d")
        spots = [s for s in runs if [t for _, t in s] == want] or [s for s in runs if trim(t for _, t in s) == trim(want)]
        if not spots:                                    # a superscript can be glued to the word: "intake" is "intakea"
            glued = lambda t, w, k: t == w or (len(t) - len(w) in (1, 2) and (k == 0 and t.endswith(w) or k == len(want) - 1 and t.startswith(w)))
            spots = [s for s in runs if all(glued(t, w, k) for k, ((_, t), w) in enumerate(zip(s, want)))]
        if near is not None:
            spots = [s for s in spots if abs((s[0][0].y0 + s[0][0].y1) / 2 - (near.y0 + near.y1) / 2) < 7]
        if len(spots) != 1:
            wrong.append(f"page {p + 1}: {len(spots)} matches for {' '.join(want)!r}. Copy the words exactly as on the page"
                         + (", or add ' @ ' and words from the same row." if spots else "."))
            continue
        jobs.append((p, join_rects([r for r, _ in spots[0]]), color, note))
    if wrong:
        sys.exit("\n".join(wrong))
    bodies = {j[0]: body_box(doc[j[0]]) for j in jobs}   # measured before any note is added
    floor = {}                                           # lowest note so far on each page, so notes never overlap
    for p, rects, color, note in sorted(jobs, key=lambda j: (j[0], j[1][0].y0)):
        highlight(doc[p], rects, color)
        if note:
            body = bodies[p]
            x0 = body.x1 + 6 if doc[p].rect.width - body.x1 > 50 else doc[p].rect.width - 62
            y0 = max(rects[0].y0 - 1, floor.get(p, 0))
            left = doc[p].insert_textbox(fitz.Rect(x0, y0, doc[p].rect.width - 3, y0 + 110), note,
                                         fontsize=7.5, fontname="helv", color=INK[color])
            if left < 0:
                sys.exit(f"note is too long for the margin; shorten it: {note}")
            floor[p] = y0 + 110 - left + 3
    for n, p in enumerate(sorted({j[0] for j in jobs}), 1):
        mine = [j for j in jobs if j[0] == p]
        name = f"mark{n:02d}_p{p + 1}.png"
        crop(doc[p], [r for j in mine for r in j[1]], o.context, o.dpi, out / name,
             right=doc[p].rect.width - 12 if any(j[3] for j in mine) else None)
        figs.append(figure(out / name, f"Page {p + 1}", "mark"))
        print(f"p.{p + 1}: {out / name}")
    doc.save(out / "marked.pdf", garbage=3, deflate=True)
    (out / "figures.html").write_text("\n".join(figs) + "\n")
    print(out / "marked.pdf")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("diff")
    d.add_argument("old"), d.add_argument("new")
    d.add_argument("--gap", type=int, default=6, help="join changes separated by at most this many unchanged words (6)")
    d.add_argument("--max", type=int, default=20, help="make at most this many picture pairs (20); every change is marked in the PDFs")
    d.add_argument("--join", type=float, default=110, help="changes on the same page within this many points share a picture (110)")
    d.add_argument("--labels", type=lambda s: (s.split(",") + ["Proposed"])[:2], default=["Now", "Proposed"], help="captions, e.g. Before,After (Now,Proposed)")
    d.add_argument("--clip", type=lambda s: [float(x) for x in s.split(",")], help="ignore margins LEFT,TOP,RIGHT,BOTTOM in points, e.g. line numbers")
    m = sub.add_parser("mark")
    m.add_argument("doc")
    m.add_argument("--at", action="append", required=True, metavar="PAGE|TEXT|COLOR|NOTE",
                   help='TEXT may be "2.10 @ Calm" to pick the hit on that row; COLOR red, yellow, green or blue')
    for s in (d, m):
        s.add_argument("--out", required=True), s.add_argument("--context", type=int, default=3, help="lines shown above and below (3)")
        s.add_argument("--dpi", type=int, default=150)
    o = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        (cmd_diff if o.cmd == "diff" else cmd_mark)(o, tmp)


if __name__ == "__main__":
    main()
