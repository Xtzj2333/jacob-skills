#!/usr/bin/env python3
"""File a literature review's papers as PDFs, check each one is the right paper, extract its text.

    python3 -I acquire.py [--root R] local [--all]        reuse PDFs already on disk (config "local_dirs")
    python3 -I acquire.py [--root R] oa [--all]           open-access copies (agent oa_url, OpenAlex, Semantic Scholar,
                                                          PLOS, OSF, Frontiers; PMC papers: use `epmc`) — no email sent,
                                                          hosts known to wall scripts skipped
    python3 -I acquire.py [--root R] status [--all]       what is still missing (core + supporting unless --all)
    python3 -I acquire.py [--root R] queue [--all] [--retry]   missing papers as JSON lines, for the library pass
                                                          (skips not_entitled/not_online/book/needs_terms/bot_check
                                                          unless --retry, e.g. in a later session)
    python3 -I acquire.py [--root R] coverage             per priority: listed / filed / read / PROBLEM; unread filed keys
    python3 -I acquire.py [--root R] add KEY PDF [source]            file one PDF (identity-checked)
    python3 -I acquire.py [--root R] add-checked KEY PDF [source]    identity via DOI printed on p.1-2 (non-Latin titles)
    python3 -I acquire.py [--root R] add-manual KEY PDF SOURCE REASON   last resort; you read page 1 yourself
    python3 -I acquire.py [--root R] add-scan KEY PDF OCR.txt [source]  image-only scan + its OCR text
    python3 -I acquire.py [--root R] add-doc KEY DOC [source]        a preprint that exists only as .docx/.odt/.html
    python3 -I acquire.py [--root R] add-text KEY TXT [source]       full text without a PDF (e.g. Europe PMC XML, HTML)
    python3 -I acquire.py [--root R] epmc KEY [PMCID]                fetch Europe PMC fullTextXML -> add-text
    python3 -I acquire.py ocr PDF OUT.txt [--lang eng]               OCR an image-only PDF (pdftoppm 300 dpi + tesseract)
    python3 -I acquire.py [--root R] note KEY STATUS TEXT            why a paper can't be filed
           STATUS: not_entitled | not_online | book | bot_check | needs_login | needs_terms | failed
    python3 -I acquire.py [--root R] page KEY N                      print page N of fulltext/KEY.txt
    python3 -I acquire.py wait-file PATH [SECONDS]                   wait for a browser download to land (no shell sleep)
    python3 -I acquire.py dl-new SINCE_EPOCH                         new files in ~/Downloads since then, with source host
    python3 -I acquire.py [--root R] verify                          re-run the identity check on every filed PDF;
                                                                     failures move to records/rejected/
    python3 -I acquire.py [--root R] verify-strict                   list filed PDFs whose title/year is not near the top
                                                                     of page 1 (catches papers that merely CITE the target)
    python3 -I acquire.py [--root R] unfile KEY [KEY ...]            remove wrongly filed PDFs (file, text, manifest entry)
    python3 -I acquire.py [--root R] reconcile | rename

Identity check before filing: real PDF (%PDF- magic), most of the title's content words in the first pages, the first
author's surname present, a short title present as a phrase, repository cover sheets looked past; refused: supplements
and appendices, correction/erratum/retraction notices, publisher cover sheets without the article, and PDFs much
shorter than the article's page range (papers.json `page`, filled by check_refs.py --write). Author manuscripts,
accepted manuscripts and preprints are filed but labelled (`version` in the manifest). A file added from
records/staging/ is removed from there once filed. Config `"flat": true` files PDFs directly in the review folder. Text is extracted in reading order (pdftotext without -layout: -layout interleaves two-column
pages). Manifest: records/library.json; reasons for missing papers: records/library_notes.json.
Lineage: refreshingness cold-exposure review (Oct 2026) -> bodily-origin review -> appraisal-sensations review (Nov 2026).
"""
import concurrent.futures as cf
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litroot import config, pop_root  # noqa: E402

ARGV = sys.argv[1:]
if not ARGV or ARGV[0] in ("-h", "--help", "help"):
    sys.exit(__doc__)
_NEEDS_ROOT = ARGV[0] not in ("ocr", "wait-file", "dl-new")
ROOT = pop_root(ARGV) if _NEEDS_ROOT else None
CFG = config(ROOT) if ROOT else {}
if ROOT:
    LIBRARY = ROOT / "papers"
    TEXT = ROOT / "fulltext"
    MANIFEST = ROOT / "records" / "library.json"
    NOTES = ROOT / "records" / "library_notes.json"
    LOCAL_INDEX = ROOT / "records" / "local_pdf_index.json"
    PAPERS_FILE = ROOT / "records" / "papers.json"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
STOP = set("a an the of in and or for to on with by at from as is are was were be into during after before vs versus its their".split())
SKIP_QUEUE = {"not_entitled", "not_online", "book", "needs_terms", "bot_check"}   # `queue --retry` includes them
SCOPE = tuple(CFG.get("scope") or ("core", "supporting"))


def papers():
    if not PAPERS_FILE.exists():
        sys.exit(f"{PAPERS_FILE} not found: run merge_candidates.py first")
    return json.loads(PAPERS_FILE.read_text(encoding="utf-8"))


def in_scope(p, all_=False):
    if p.get("priority") == "dropped":
        return False
    return all_ or p.get("priority") in SCOPE


@contextlib.contextmanager
def lock():
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(str(MANIFEST) + ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(path, m):
    path.write_text(json.dumps(dict(sorted(m.items())), ensure_ascii=False, indent=1), encoding="utf-8")


def topic(p):
    topics = CFG.get("topics") or {}
    t = str(p.get("track") or "")
    for cand in (t, t[:2], t[:3]):
        if cand and cand in topics:
            return topics[cand]
    return re.sub(r"[/:]", "-", t) or "misc"


def first_surname(p):
    a = p.get("authors") or "Anon"
    first = re.split(r"[;,]", a)[0].strip()
    if "," in a.split(";")[0]:           # "Rozin, P." style
        first = a.split(";")[0].split(",")[0].strip()
    words = first.split()
    # strip a trailing initial ("Rozin P." / "Smith J.C.") but keep surname particles ("van de Ven")
    if len(words) > 1 and re.fullmatch(r"(?:[A-Z]\.?){1,3}(?:-[A-Z]\.?)?", words[-1]):
        words = words[:-1]
    return " ".join(words) or "Anon"


def filename(p):
    title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", p.get("title") or "")).strip().rstrip(".")
    title = title.replace(":", " -").replace("/", "-").replace("?", "").replace('"', "'")
    if len(title) > 110:
        title = title[:110].rsplit(" ", 1)[0] + "…"
    a = p.get("authors") or ""
    parts = [x.strip() for x in a.split(";") if x.strip()] if ";" in a else []
    n_auth = len(parts) if parts else (len([x for x in a.split(",") if x.strip()]) // 2 or 1)
    who = first_surname(p)
    if n_auth > 2:
        who += " et al."
    elif n_auth == 2 and parts:
        who += f" & {parts[1].split(',')[0].strip()}"
    return f"{who} ({p.get('year')}) - {title}.pdf"


def ascii_fold(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()


def title_words(p):
    t = ascii_fold((p.get("title") or "").lower())
    return [w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 2 and w not in STOP]


def flat(t):
    return re.sub(r"[^a-z0-9]+", " ", ascii_fold(re.sub(r"-\s*\n\s*", "", t or "").lower()))


def match(words, txt):
    f = f" {flat(txt)} "
    return sum(1 for w in words if f" {w} " in f) / max(1, len(words))


def pdf_text(path, first=1, last=3):
    return subprocess.run(["pdftotext", "-f", str(first), "-l", str(last), str(path), "-"],
                          capture_output=True, text=True, timeout=120).stdout


def pdf_pages(path):
    info = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, timeout=60).stdout
    m = re.search(r"Pages:\s+(\d+)", info)
    return int(m.group(1)) if m else 0


SUPPLEMENT = re.compile(r"^\W*(?:\d+\s*)?(supplementa(?:l|ry)\b|online supplement|appendix\b|supporting information\b)")
NOTICE = re.compile(r"\b(correction to|corrigendum|erratum|retraction(?: note)?|expression of concern|notice of retraction)\b")
COVER = re.compile(r"to cite this article|full terms (?:&|and) conditions|view related articles|published online:|"
                   r"this article was downloaded by|citing articles|view crossmark data")


def expected_pages(p):
    """Article length from a page range such as "297-314" or "1130–1136" (papers.json `page`, from CrossRef)."""
    m = re.match(r"\s*[A-Za-z]?(\d+)\s*[-–—]\s*[A-Za-z]?(\d+)\s*$", str(p.get("page") or ""))
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    if b < a and len(m.group(2)) < len(m.group(1)):          # "1130-6" style
        b = int(m.group(1)[:len(m.group(1)) - len(m.group(2))] + m.group(2))
    return b - a + 1 if 0 < b - a + 1 < 500 else None


def check_pdf(path, p, need=0.6):
    """(ok, pages, score, why). Real PDF whose first 3 pages hold >= need of the title's content words, plus the
    first author's surname; short titles must appear as a phrase; supplements refused; cover sheets looked past."""
    try:
        if Path(path).read_bytes()[:5] != b"%PDF-":
            return False, 0, 0.0, "not a PDF (login page, HTML wrapper or error page?)"
        pages = pdf_pages(path)
        txt = pdf_text(path)
    except Exception as e:  # noqa: BLE001
        return False, 0, 0.0, f"unreadable: {e}"
    if not txt.strip():
        return False, pages, 0.0, "no text layer (image-only scan?): OCR it, then add-scan"
    words = title_words(p)
    score = match(words, txt)
    ft = f" {flat(txt)} "
    sur = flat(first_surname(p)).strip()
    if sur and len(sur.split()[-1]) > 2 and f" {sur.split()[-1]} " not in ft:
        return False, pages, round(score, 2), f"first author '{first_surname(p)}' not in the first pages"
    if len(words) <= 5:
        phrase = " ".join(flat(p.get("title") or "").split()[:7])
        if phrase and phrase not in " ".join(ft.split()):
            return False, pages, round(score, 2), "short title not found as a phrase"
    page1 = txt.split("\f")[0]
    if SUPPLEMENT.search(flat(page1[:300]).strip() + " ") or SUPPLEMENT.search(page1[:200].lower()):
        return False, pages, round(score, 2), "looks like a supplement/appendix, not the article"
    title_flat = flat(p.get("title") or "")
    if NOTICE.search(flat(page1[:600])) and not NOTICE.search(title_flat):
        return False, pages, round(score, 2), "looks like a correction/erratum/retraction notice, not the article"
    exp = expected_pages(p)
    if exp and exp >= 3 and pages < max(2, round(0.75 * exp)):
        return False, pages, round(score, 2), f"{pages} pages but the article runs {exp} (cover sheet only or truncated?)"
    if pages <= 2 and COVER.search(page1.lower()) and (pages == 1 or len(pdf_text(path, 2, 2).split()) < 150):
        return False, pages, round(score, 2), "publisher cover sheet without the article"
    if pages > 2 and re.search(r"white rose|eprints|repository|this version is available|cover sheet|research online",
                               page1.lower()):
        rest = pdf_text(path, 2, 4)
        if match(words, rest) < 0.5:
            return False, pages, round(match(words, rest), 2), "repository cover sheet; title not on the next pages"
    ok = score >= need and pages >= 1
    if ok and pages <= 2 and not exp:
        return True, pages, round(score, 2), (f"WARNING only {pages} page(s) and no page range to compare (e-locator "
                                              "journal?): look at the last page before trusting it is complete")
    return ok, pages, round(score, 2), "" if ok else f"title match {score:.2f} < {need}"


import threading  # noqa: E402

_HOST_LOCK = threading.Lock()
_HOST_LAST = {}
_HOST_BLOCKED = set()
HOST_GAP = 4.0        # seconds between requests to the same host (scripts still carry the user's IP)
API_HOSTS = {"api.openalex.org", "api.semanticscholar.org", "api.crossref.org", "www.ebi.ac.uk"}
# Hosts that wall scripts (Cloudflare, CAPTCHA, 403) even for open-access PDFs: don't spend the user's IP on them;
# their papers go to the browser/library route instead. Extend in records/config.json "script_walled".
SCRIPT_WALLED = {"onlinelibrary.wiley.com", "journals.sagepub.com", "www.tandfonline.com", "www.sciencedirect.com",
                 "psycnet.apa.org", "pubs.acs.org", "www.ncbi.nlm.nih.gov", "pmc.ncbi.nlm.nih.gov", "europepmc.org",
                 "academic.oup.com", "www.researchgate.net", "www.jstor.org"}


class HostBlocked(Exception):
    pass


API_GAP = {"api.semanticscholar.org": 3.0, "api.openalex.org": 0.3, "api.crossref.org": 0.3, "www.ebi.ac.uk": 0.5}


def _pace(host):
    if host in API_HOSTS:
        while True:                       # keyless APIs rate-limit: space calls so papers don't silently fall through
            with _HOST_LOCK:
                wait = _HOST_LAST.get(host, 0) + API_GAP.get(host, 0.3) - time.time()
                if wait <= 0:
                    _HOST_LAST[host] = time.time()
                    return
            time.sleep(min(wait, 3.0))
    if host in SCRIPT_WALLED or host in set(CFG.get("script_walled") or []):
        raise HostBlocked(host)
    while True:
        with _HOST_LOCK:
            if host in _HOST_BLOCKED:
                raise HostBlocked(host)
            wait = _HOST_LAST.get(host, 0) + HOST_GAP - time.time()
            if wait <= 0:
                _HOST_LAST[host] = time.time()
                return
        time.sleep(min(wait, HOST_GAP))


def get(url, timeout=60, accept="application/pdf,*/*"):
    host = urllib.parse.urlparse(url).hostname or ""
    _pace(host)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and host not in API_HOSTS:
            with _HOST_LOCK:
                _HOST_BLOCKED.add(host)       # a refusal: leave this host alone for the rest of the run
        raise
    if host not in API_HOSTS and data[:5] != b"%PDF-" and re.search(rb"(?i)captcha|just a moment|are you a robot",
                                                                     data[:20000]):
        with _HOST_LOCK:
            _HOST_BLOCKED.add(host)
        raise HostBlocked(host)
    return data


API_FAILS = {}


def getjson(url, timeout=30):
    host = urllib.parse.urlparse(url).hostname or ""
    for attempt in range(2):
        try:
            return json.loads(get(url, timeout, "application/json"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 0:
                time.sleep(10)            # rate-limited: one patient retry, then give up
                continue
            if e.code != 404:
                API_FAILS[host] = API_FAILS.get(host, 0) + 1
            return {}
        except Exception:  # noqa: BLE001
            API_FAILS[host] = API_FAILS.get(host, 0) + 1
            return {}
    return {}


def extract_text(dest, key):
    TEXT.mkdir(parents=True, exist_ok=True)
    # reading order, not -layout: -layout interleaves two-column pages line by line
    subprocess.run(["pdftotext", str(dest), str(TEXT / f"{key}.txt")], capture_output=True, timeout=300)


VERSION_MARKS = [
    (re.compile(r"author manuscript|nih public access|nihms|europe pmc funders group"), "author manuscript (PMC)"),
    (re.compile(r"accepted manuscript|accepted version|author accepted|this is the accepted|postprint|post-print"),
     "accepted manuscript"),
    (re.compile(r"\bpreprint\b|not (?:yet )?peer[- ]reviewed|psyarxiv|osf preprints|biorxiv|medrxiv|arxiv"), "preprint"),
    (re.compile(r"working paper|discussion paper"), "working paper"),
    (re.compile(r"^\W*running head\s*:"), "author manuscript (manuscript format)"),
]


def detect_version(path):
    """Label non-final versions so readers don't cite manuscript pages as the journal's printed pages."""
    try:
        t = pdf_text(path, 1, 1).lower()[:2500]      # page 1 header area only: references on p. 2 mention preprints
    except Exception:  # noqa: BLE001
        return None
    for rx, label in VERSION_MARKS:
        if rx.search(t):
            return label
    return None


def pdf_folder(p):
    return ROOT if CFG.get("flat") else LIBRARY / topic(p)


def file_pdf(p, src, source, manifest, score=None, pages=None):
    folder = pdf_folder(p)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / filename(p)
    if Path(src).resolve() != dest.resolve():
        shutil.copyfile(src, dest)
    if score is None:
        _, pages, score, _ = check_pdf(dest, p)
    extract_text(dest, p["key"])
    version = detect_version(dest)
    manifest[p["key"]] = {"pdf": str(dest.relative_to(ROOT)), "topic": topic(p), "source": source,
                          "pages": pages, "title_match": score, "filed": time.strftime("%Y-%m-%d %H:%M")}
    if version:
        manifest[p["key"]]["version"] = version
        print(f"  NOTE {p['key']}: looks like this version: {version} (not the version of record): readers cite its sections or "
              "'manuscript p.', not journal pages; get the published PDF through the library if the review leans on it")
    staging = ROOT / "records" / "staging"
    try:
        if Path(src).resolve().is_relative_to(staging.resolve()):
            Path(src).unlink(missing_ok=True)          # our own quarantined copy: filed now, don't keep two
            if not any(Path(src).parent.iterdir()):
                Path(src).parent.rmdir()
    except OSError:
        pass
    return dest


# ------------------------------------------------------------------ local copies
def local_dirs():
    out = []
    for d in CFG.get("local_dirs") or []:
        p = Path(d).expanduser()
        out.append(p if p.is_absolute() else (ROOT / p).resolve())
    return [d for d in out if d.is_dir()]


def build_local_index():
    idx = load(LOCAL_INDEX)
    for d in local_dirs():
        for f in d.rglob("*.pdf"):
            k = str(f)
            if k in idx:
                continue
            try:
                if f.read_bytes()[:5] != b"%PDF-":
                    continue
                idx[k] = flat(pdf_text(f, 1, 2))[:6000]
            except Exception:  # noqa: BLE001
                continue
    save(LOCAL_INDEX, idx)
    return idx


def local_pass(all_=False):
    if not local_dirs():
        print('no local_dirs in records/config.json (e.g. {"local_dirs": ["../earlier review/papers"]})')
        return
    idx = build_local_index()
    with lock():
        manifest = load(MANIFEST)
        for p in papers():
            if p["key"] in manifest or not in_scope(p, all_):
                continue
            words = title_words(p)
            if len(words) < 3:
                continue
            best = max(((match(words, txt), f) for f, txt in idx.items() if not SUPPLEMENT.search(txt[:200])),
                       default=(0, None))
            if best[0] < 0.85:
                continue
            ok, pages, score, why = check_pdf(best[1], p, 0.85)
            # papers that CITE the target pass a loose check: require the year on page 1 and the title near its top
            p1 = pdf_text(best[1], 1, 1)
            if ok and (str(p.get("year")) not in p1 or match(words, p1[:2500]) < 0.7):
                print("LOCAL-SKIP (year/title not near the top of page 1; check by hand)", p["key"], "<-", Path(best[1]).name)
                continue
            if ok:
                file_pdf(p, best[1], f"local copy already on disk: {best[1]}", manifest, score, pages)
                print("LOCAL", p["key"], "<-", Path(best[1]).name)
        save(MANIFEST, manifest)


# ------------------------------------------------------------------ open access
PLOS = {"pone": "plosone", "pbio": "plosbiology", "pmed": "plosmedicine", "pcbi": "ploscompbiol",
        "pgen": "plosgenetics", "ppat": "plospathogens", "pntd": "plosntds"}


def oa_urls(p):
    urls = []
    if p.get("oa_url"):
        urls.append(p["oa_url"])
    w = {}
    if p.get("doi"):
        w = getjson("https://api.openalex.org/works/" + urllib.parse.quote("doi:" + p["doi"], safe=":/"))
    pmcid = p.get("pmcid") or ((w.get("ids") or {}).get("pmcid") or "").rsplit("/", 1)[-1] or None
    if pmcid:
        p["_pmcid"] = pmcid if pmcid.startswith("PMC") else "PMC" + pmcid   # PDF renders refuse scripts: see `epmc`
    best = (w.get("best_oa_location") or {}).get("pdf_url")
    if best:
        urls.append(best)
    for loc in w.get("locations") or []:
        if loc.get("pdf_url") and loc["pdf_url"] not in urls:
            urls.append(loc["pdf_url"])
    d = (p.get("doi") or "").lower()
    if d.startswith("10.1371/journal."):
        j = PLOS.get(d.split("/")[1].split(".")[1], "plosone")
        urls.insert(0, f"https://journals.plos.org/{j}/article/file?id={p['doi']}&type=printable")
    m = re.match(r"10\.31234/osf\.io/([a-z0-9]+)", d)
    if m:
        urls.append(f"https://osf.io/{m.group(1)}/download")
    if d.startswith("10.3389/"):
        urls.append(f"https://www.frontiersin.org/articles/{p['doi']}/pdf")
    if p.get("doi"):
        s2 = getjson("https://api.semanticscholar.org/graph/v1/paper/DOI:"
                     + urllib.parse.quote(p["doi"], safe="/") + "?fields=openAccessPdf")
        u = ((s2 or {}).get("openAccessPdf") or {}).get("url")
        if u and u not in urls:
            urls.append(u)
    return urls, (w.get("open_access") or {}).get("oa_status")


def try_oa(p):
    urls, status = oa_urls(p)
    for u in urls:
        try:
            data = get(u)
        except Exception:  # noqa: BLE001
            continue
        fd, name = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        tmp = Path(name)
        tmp.write_bytes(data)
        ok, pages, score, _ = check_pdf(tmp, p)
        if ok:
            return p, tmp, u, status, score, pages
        tmp.unlink(missing_ok=True)
    return p, None, None, status, None, None


def oa_pass(all_=False):
    manifest = load(MANIFEST)
    todo = [p for p in papers() if in_scope(p, all_) and p["key"] not in manifest and (p.get("doi") or p.get("oa_url"))]
    got = 0
    with cf.ThreadPoolExecutor(2) as ex:
        for p, tmp, url, status, score, pages in ex.map(try_oa, todo):
            if tmp:
                with lock():
                    manifest = load(MANIFEST)
                    file_pdf(p, tmp, f"open access: {url}", manifest, score, pages)
                    save(MANIFEST, manifest)
                tmp.unlink(missing_ok=True)
                got += 1
                print("OK  ", p["key"])
            else:
                hint = f" (PMC: try `epmc {p['key']}` for the text)" if p.get("_pmcid") else ""
                print("MISS", p["key"], status or "", hint)
    print(f"open access filed {got} of {len(todo)} tried")
    if _HOST_BLOCKED:
        print("hosts that refused or challenged the script (left alone for this run; use the browser/library route):",
              ", ".join(sorted(_HOST_BLOCKED)))
    if API_FAILS:
        print("API lookups that failed (quota or rate limit: those papers' MISS may be false; re-run `oa` later):",
              ", ".join(f"{h} ×{n}" for h, n in sorted(API_FAILS.items())))
    print("not tried by script (known to wall scripts; use the browser/library route):",
          ", ".join(sorted(SCRIPT_WALLED | set(CFG.get("script_walled") or []))))


# ------------------------------------------------------------------ status / queue
def missing(all_=False):
    manifest = load(MANIFEST)
    return [p for p in papers() if in_scope(p, all_) and p["key"] not in manifest], manifest, load(NOTES)


def status(all_=False):
    todo, manifest, notes = missing(all_)
    for p in todo:
        n = notes.get(p["key"], {})
        print(f"{str(p.get('priority'))[:4]:4s} {p['key']:24s} {p.get('doi') or '-':38s} "
              f"{str(p.get('venue'))[:38]:38s} {n.get('status', '')}")
    from collections import Counter
    c = Counter(notes.get(p["key"], {}).get("status", "untried") for p in todo)
    print(f"{len(manifest)} filed; {len(todo)} missing in scope {dict(c)}")


def coverage():
    """Per priority: in list / filed / reading record / problems; and filed papers still without a reading record."""
    manifest, ps = load(MANIFEST), papers()
    reads = {}
    for f in (ROOT / "reading").glob("*.json"):
        try:
            reads[f.stem] = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            reads[f.stem] = {"read_scope": "PROBLEM: unreadable JSON"}
    print(f"{'priority':11s} {'papers':>6s} {'filed':>6s} {'read':>6s} {'problem':>8s}")
    for pr in ("core", "supporting", "background"):
        sub = [p for p in ps if p.get("priority") == pr]
        filed = [p for p in sub if p["key"] in manifest]
        rd = [p for p in sub if p["key"] in reads]
        prob = [p for p in sub if str(reads.get(p["key"], {}).get("read_scope", "")).startswith("PROBLEM")]
        print(f"{pr:11s} {len(sub):6d} {len(filed):6d} {len(rd):6d} {len(prob):8d}")
    todo = [p["key"] for p in ps if p["key"] in manifest and p["key"] not in reads]
    print(f"filed but not yet read ({len(todo)}): {' '.join(todo[:80])}")
    probs = [k for k, r in reads.items() if str(r.get("read_scope", "")).startswith("PROBLEM")]
    if probs:
        print(f"reading records flagged PROBLEM: {' '.join(probs)}")


def queue(all_=False, retry=False):
    todo, _, notes = missing(all_)
    for p in todo:
        if notes.get(p["key"], {}).get("status") in SKIP_QUEUE and not retry:
            continue
        print(json.dumps({k: p.get(k) for k in ("key", "doi", "title", "authors", "year", "venue", "priority", "track",
                                                 "oa_url", "pmid", "pmcid")}, ensure_ascii=False))


# ------------------------------------------------------------------ add variants
def find(key):
    try:
        return next(x for x in papers() if x["key"] == key)
    except StopIteration:
        sys.exit(f"no paper with key {key} in records/papers.json")


def add(key, pdf, source="browser download through the library"):
    p = find(key)
    ok, pages, score, why = check_pdf(pdf, p)
    if not ok:
        sys.exit(f"{key}: {pdf} failed the identity check ({why}; {pages} pages). "
                 "Wrong paper? If it is right but the check can't see it (non-Latin title, glued superscripts), "
                 "use add-checked; image-only scans: ocr + add-scan.")
    with lock():
        manifest = load(MANIFEST)
        dest = file_pdf(p, pdf, source, manifest, score, pages)
        save(MANIFEST, manifest)
    print("filed", dest.relative_to(ROOT), f"({pages} pp, title match {score})")
    if why:
        print("  " + why)


def add_checked(key, pdf, source="download"):
    """Accept if the paper's DOI is printed on its first two pages, or the title words match >= 0.8 without the
    surname rule (Japanese/Chinese author names, superscript-glued surnames)."""
    p = find(key)
    if Path(pdf).read_bytes()[:5] != b"%PDF-":
        sys.exit(f"{key}: not a PDF")
    txt = pdf_text(pdf, 1, 2)
    doi_ok = bool(p.get("doi")) and p["doi"].lower() in txt.lower().replace(" ", "")
    score = match(title_words(p), pdf_text(pdf, 1, 3))
    if not (doi_ok or score >= 0.8):
        sys.exit(f"{key}: neither the DOI nor the title is visible (title match {score:.2f})")
    with lock():
        manifest = load(MANIFEST)
        how = "; identity: DOI printed on the PDF" if doi_ok else f"; identity: title match {score:.2f} (surname rule waived)"
        file_pdf(p, pdf, source + how, manifest)
        save(MANIFEST, manifest)
    print("filed (checked)", key, "doi" if doi_ok else f"title {score:.2f}")


def add_manual(key, pdf, source, reason):
    p = find(key)
    if Path(pdf).read_bytes()[:5] != b"%PDF-":
        sys.exit(f"{key}: not a PDF")
    if not reason.strip():
        sys.exit("add-manual needs a reason (what on page 1 confirmed the identity)")
    with lock():
        manifest = load(MANIFEST)
        file_pdf(p, pdf, f"{source}; identity confirmed manually: {reason}", manifest)
        save(MANIFEST, manifest)
    print("filed (manual)", key)


def add_scan(key, pdf, ocr_txt, source="library download; image-only scan"):
    p = find(key)
    if Path(pdf).read_bytes()[:5] != b"%PDF-":
        sys.exit(f"{key}: not a PDF")
    txt = Path(ocr_txt).read_text(encoding="utf-8")
    score = match(title_words(p), "\f".join(txt.split("\f")[:3]))
    if score < 0.6:
        sys.exit(f"{key}: OCR text does not show the title (match={score:.2f})")
    with lock():
        manifest = load(MANIFEST)
        folder = pdf_folder(p)
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / filename(p)
        shutil.copyfile(pdf, dest)
        TEXT.mkdir(parents=True, exist_ok=True)
        (TEXT / f"{key}.txt").write_text(txt, encoding="utf-8")
        manifest[key] = {"pdf": str(dest.relative_to(ROOT)), "topic": topic(p), "source": source + "; text is OCR", "ocr": True,
                         "pages": pdf_pages(dest), "title_match": round(score, 2), "filed": time.strftime("%Y-%m-%d %H:%M")}
        save(MANIFEST, manifest)
    print("filed (scan)", dest.relative_to(ROOT))


def add_doc(key, doc, source="open access"):
    """A preprint that exists only as .docx/.odt/.html: keep the file as is, text via macOS textutil."""
    p = find(key)
    out = subprocess.run(["textutil", "-convert", "txt", "-stdout", str(doc)], capture_output=True, text=True,
                         timeout=300).stdout
    score = match(title_words(p), out[:20000])
    sur = flat(first_surname(p)).strip().split()[-1]
    if score < 0.6 or f" {sur} " not in f" {flat(out[:20000])} ":
        sys.exit(f"{key}: document failed the identity check (title match={score:.2f})")
    with lock():
        manifest = load(MANIFEST)
        folder = pdf_folder(p)
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / (filename(p)[:-4] + Path(doc).suffix)
        shutil.copyfile(doc, dest)
        TEXT.mkdir(parents=True, exist_ok=True)
        (TEXT / f"{key}.txt").write_text(out, encoding="utf-8")
        manifest[key] = {"pdf": str(dest.relative_to(ROOT)), "topic": topic(p),
                         "source": source + "; not a PDF (author's document), text via textutil",
                         "pages": None, "title_match": round(score, 2), "filed": time.strftime("%Y-%m-%d %H:%M")}
        save(MANIFEST, manifest)
    print("filed (document)", dest.relative_to(ROOT))


def add_text(key, txt_path, source="full text without a PDF"):
    """Full text with no PDF (Europe PMC XML, publisher HTML read in the browser). Counts as readable, not downloaded."""
    p = find(key)
    txt = Path(txt_path).read_text(encoding="utf-8", errors="ignore")
    score = match(title_words(p), txt[:20000])
    if score < 0.6:
        sys.exit(f"{key}: text does not show the title (match={score:.2f})")
    with lock():
        manifest = load(MANIFEST)
        TEXT.mkdir(parents=True, exist_ok=True)
        (TEXT / f"{key}.txt").write_text(txt, encoding="utf-8")
        manifest[key] = {"pdf": None, "text_only": True, "topic": topic(p), "source": source,
                         "pages": None, "title_match": round(score, 2), "filed": time.strftime("%Y-%m-%d %H:%M")}
        save(MANIFEST, manifest)
    print("filed (text only)", key)


def epmc(key, pmcid=None):
    """Europe PMC open-access full text (when PMC/Europe PMC PDF renders are rate-limited): XML -> plain text.
    Sections become paragraphs; no page numbers exist, so readers cite sections, not pages."""
    import xml.etree.ElementTree as ET
    p = find(key)
    pmcid = pmcid or p.get("pmcid")
    if not pmcid and p.get("doi"):
        w = getjson("https://api.openalex.org/works/" + urllib.parse.quote("doi:" + p["doi"], safe=":/"))
        pmcid = ((w.get("ids") or {}).get("pmcid") or "").rsplit("/", 1)[-1] or None
    if not pmcid:
        sys.exit(f"{key}: no PMCID known")
    pmcid = pmcid if pmcid.startswith("PMC") else "PMC" + pmcid
    try:
        xml = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", 60, "application/xml")
    except Exception as e:  # noqa: BLE001
        sys.exit(f"{key}: Europe PMC fullTextXML failed ({e}); only the open-access subset has XML")
    root = ET.fromstring(xml)
    out = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("article-title", "title", "p", "caption", "td", "th", "abstract"):
            t = " ".join("".join(el.itertext()).split())
            if t and (not out or out[-1] != t):
                out.append(t)
    fd, name = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    tmp = Path(name)
    tmp.write_text("\n\n".join(out), encoding="utf-8")
    add_text(key, tmp, f"Europe PMC fullTextXML {pmcid} (text only; cite sections, not pages)")
    tmp.unlink(missing_ok=True)


def ocr(pdf, out_txt, lang="eng"):
    """Image-only scan -> text with form feeds between pages (pdftoppm 300 dpi + tesseract)."""
    work = Path(tempfile.mkdtemp(prefix="ocr_"))
    subprocess.run(["pdftoppm", "-r", "300", "-png", str(pdf), str(work / "pg")], check=True, timeout=1800)
    pages = []
    for img in sorted(work.glob("pg-*.png"), key=lambda f: int(re.findall(r"\d+", f.stem)[-1])):
        r = subprocess.run(["tesseract", str(img), "-", "-l", lang], capture_output=True, text=True, timeout=600)
        pages.append(r.stdout)
    Path(out_txt).write_text("\f".join(pages), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"OCR: {len(pages)} pages -> {out_txt} (check a page against the image before quoting from it)")


def dl_new(since, folder="~/Downloads"):
    """Files that appeared in ~/Downloads after `since` (epoch seconds, from `date +%s` taken just before you navigated
    or clicked), with where each came from (macOS kMDItemWhereFroms). For publisher links that download under their
    own filename (Content-Disposition: attachment): find YOUR file here, then move it to staging."""
    d = Path(folder).expanduser()
    found = 0
    for f in sorted(d.iterdir(), key=lambda x: x.stat().st_mtime):
        if f.name.startswith(".") or f.suffix == ".crdownload" or f.stat().st_mtime < float(since):
            continue
        found += 1
        src = subprocess.run(["mdls", "-raw", "-name", "kMDItemWhereFroms", str(f)], capture_output=True, text=True).stdout
        hosts = sorted({urllib.parse.urlparse(u).hostname or "" for u in re.findall(r'"(https?://[^"]+)"', src)})
        print(f"{time.strftime('%H:%M:%S', time.localtime(f.stat().st_mtime))}  {f.stat().st_size:>10}  {f.name}  "
              f"from: {', '.join(h for h in hosts if h) or 'unknown'}")
    if not found:
        print("no new files (still downloading? a .crdownload means yes)")


def wait_file(path, timeout=30):
    """Wait until a browser download has landed and stopped growing (Chrome writes .crdownload first)."""
    f, last, t0 = Path(path).expanduser(), -1, time.time()
    while time.time() - t0 < float(timeout):
        if f.exists() and not Path(str(f) + ".crdownload").exists():
            size = f.stat().st_size
            if size > 0 and size == last:
                print(f"landed: {f} ({size} bytes)")
                return
            last = size
        time.sleep(1)
    sys.exit(f"NOT LANDED after {timeout}s: {f} (the save did not happen; check the click, then the tab)")


def note(key, st, text):
    find(key)
    with lock():
        n = load(NOTES)
        n[key] = {"status": st, "note": text, "when": time.strftime("%Y-%m-%d %H:%M")}
        save(NOTES, n)
    print("noted", key, st)


def page(key, n):
    t = (TEXT / f"{key}.txt").read_text(encoding="utf-8", errors="ignore").split("\f")
    n = int(n)
    if not 1 <= n <= len(t):
        sys.exit(f"{key}: page {n} out of range (1..{len(t)})")
    print(t[n - 1])


# ------------------------------------------------------------------ maintenance
def reconcile():
    with lock():
        manifest = load(MANIFEST)
        listed = {v["pdf"] for v in manifest.values() if v.get("pdf")}
        by_name = {filename(p): p for p in papers()}
        n = 0
        for f in sorted(ROOT.glob("*.pdf") if CFG.get("flat") else LIBRARY.rglob("*.pdf")):
            rel = str(f.relative_to(ROOT))
            if rel in listed:
                continue
            p = by_name.get(f.name)
            if not p:
                print("not a review paper (left alone):", rel)
                continue
            _, pages, score, _ = check_pdf(f, p)
            manifest[p["key"]] = {"pdf": rel, "topic": f.parent.name, "source": "re-added by reconcile",
                                  "pages": pages, "title_match": score, "filed": time.strftime("%Y-%m-%d %H:%M")}
            extract_text(f, p["key"])
            print("re-added", p["key"])
            n += 1
        save(MANIFEST, manifest)
    print(f"reconciled: {n} re-added; {len(manifest)} in manifest")


def rename_all():
    by_key = {p["key"]: p for p in papers()}
    with lock():
        manifest = load(MANIFEST)
        for k, v in manifest.items():
            p = by_key.get(k)
            if not p or not v.get("pdf"):
                continue
            f = ROOT / v["pdf"]
            want = f.parent / (filename(p)[:-4] + f.suffix)
            if f.exists() and f.name != want.name:
                shutil.move(str(f), str(want))
                v["pdf"] = str(want.relative_to(ROOT))
                print("renamed", k, "->", want.name)
        save(MANIFEST, manifest)


def verify():
    rej = ROOT / "records" / "rejected"
    by_key = {p["key"]: p for p in papers()}
    with lock():
        manifest = load(MANIFEST)
        for k, v in list(manifest.items()):
            if (not v.get("pdf") or not v["pdf"].endswith(".pdf") or v.get("ocr") or "text is OCR" in v.get("source", "")
                    or "identity" in v.get("source", "")):
                continue   # text-only, documents, OCR'd scans and manually confirmed files are not re-judged
            f = ROOT / v["pdf"]
            p = by_key.get(k)
            ok, _, _, why = check_pdf(f, p) if (p and f.exists()) else (False, 0, 0, "missing")
            if not ok:
                rej.mkdir(parents=True, exist_ok=True)
                if f.exists():
                    shutil.move(str(f), str(rej / f"{k}__{f.name}"))
                (TEXT / f"{k}.txt").unlink(missing_ok=True)
                del manifest[k]
                print("REJECTED", k, "-", why, "<-", v.get("source"))
        save(MANIFEST, manifest)
    print(len(manifest), "filed after verify")


def verify_strict():
    """Title must be near the top of page 1 (or page 2 after a cover sheet) and the year or DOI on pages 1-2."""
    m = load(MANIFEST)
    P = {p["key"]: p for p in papers()}
    n = 0
    for k, v in m.items():
        p = P.get(k)
        if not p or not str(v.get("pdf") or "").endswith(".pdf"):
            continue
        path = ROOT / v["pdf"]
        t1, t2 = pdf_text(path, 1, 1)[:2500], pdf_text(path, 2, 2)[:2500]
        s = max(match(title_words(p), t1), match(title_words(p), t2))
        both = pdf_text(path, 1, 2)
        year_ok = str(p.get("year")) in both or (p.get("doi") and p["doi"].lower() in both.lower().replace(" ", ""))
        short = (v.get("pages") or 99) <= 2
        if s < 0.7 or not year_ok or short:
            n += 1
            print(f"{k}  title-near-top={s:.2f} year/doi={'yes' if year_ok else 'NO'}{'  ONLY ' + str(v.get('pages')) + ' PAGE(S)' if short else ''}"
                  f"\n   record: {p.get('title', '')[:90]}"
                  f"\n   page 1: {' '.join(t1.split())[:150]}\n")
    print(f"{n} suspects of {len(m)} filed (look at each; remove wrong ones with: unfile KEY)")


def unfile(keys):
    with lock():
        m = load(MANIFEST)
        for k in keys:
            v = m.pop(k, None)
            if not v:
                print("not filed:", k)
                continue
            if v.get("pdf"):
                (ROOT / v["pdf"]).unlink(missing_ok=True)
            (TEXT / f"{k}.txt").unlink(missing_ok=True)
            print("unfiled", k, v.get("pdf"))
        save(MANIFEST, m)


def main(a):
    if not a:
        sys.exit(__doc__)
    all_ = "--all" in a
    retry = "--retry" in a
    a = [x for x in a if x not in ("--all", "--retry")]
    cmd, rest = a[0], a[1:]
    simple = {"local": lambda: local_pass(all_), "oa": lambda: oa_pass(all_), "status": lambda: status(all_),
              "queue": lambda: queue(all_, retry), "coverage": coverage, "reconcile": reconcile, "rename": rename_all, "verify": verify,
              "verify-strict": verify_strict}
    if cmd in simple:
        return simple[cmd]()
    if cmd == "add" and len(rest) >= 2:
        return add(rest[0], rest[1], " ".join(rest[2:]) or "browser download through the library")
    if cmd == "add-checked" and len(rest) >= 2:
        return add_checked(rest[0], rest[1], " ".join(rest[2:]) or "download")
    if cmd == "add-manual" and len(rest) >= 4:
        return add_manual(rest[0], rest[1], rest[2], " ".join(rest[3:]))
    if cmd == "add-scan" and len(rest) >= 3:
        return add_scan(rest[0], rest[1], rest[2], " ".join(rest[3:]) or "library download; image-only scan")
    if cmd == "add-doc" and len(rest) >= 2:
        return add_doc(rest[0], rest[1], " ".join(rest[2:]) or "open access")
    if cmd == "add-text" and len(rest) >= 2:
        return add_text(rest[0], rest[1], " ".join(rest[2:]) or "full text without a PDF")
    if cmd == "epmc" and rest:
        return epmc(rest[0], rest[1] if len(rest) > 1 else None)
    if cmd == "ocr" and len(rest) >= 2:
        lang = rest[rest.index("--lang") + 1] if "--lang" in rest else "eng"
        return ocr(rest[0], rest[1], lang)
    if cmd == "note" and len(rest) >= 3:
        return note(rest[0], rest[1], " ".join(rest[2:]))
    if cmd == "dl-new" and rest:
        return dl_new(rest[0])
    if cmd == "wait-file" and rest:
        return wait_file(rest[0], rest[1] if len(rest) > 1 else 30)
    if cmd == "page" and len(rest) == 2:
        return page(rest[0], rest[1])
    if cmd == "unfile" and rest:
        return unfile(rest)
    sys.exit(__doc__)


if __name__ == "__main__":
    main(ARGV)
