# Library download procedure (the user's Chrome + their library)

The one place the download mechanics live. Follow it when you download yourself; when a review has many papers,
paste it into the launch prompt of **one** downloader agent (fill the `<<…>>`). The rules behind it are in
`paper-retrieval/SKILL.md` ("Library in the browser"); this file must not contradict them.

---

# Brief: download paywalled papers through the user's Chrome and library

The user (<<name, institution>>) asked for these papers to be downloaded ("<<their words>>"), and <<said to work in
the Chrome window "<<window name>>", where they are signed in to the <<library>>>>. **This launch prompt is their
authorization to use the library for these papers.** Your job is downloading only. Quality and the user's browser
identity matter more than speed. Open-access copies were already fetched by script; you do the rest.

ROOT = `<<the review folder>>` · SCRIPTS = `<<literature-review skill>>/scripts` · RUN = `<<4 random letters, new for
this run, e.g. kqvz>>` · LIBKEY and PROXY = `<<the USER's library, from paper-retrieval/references/libraries.md
(Berkeley 83 + libproxy.berkeley.edu; Northwestern 72 + turing.library.northwestern.edu). Never another
institution's.>>`

## Inputs and records

- Your queue: the file named in your launch prompt (JSON lines: key, doi, title, authors, year, venue, priority), from
  `acquire.py queue`. Your file name for every save: `rlit_RUN_<KEY>.pdf` — unique to this run, so it can't collide
  with another agent's or an earlier run's file.
- A paper that can't be had: `python3 -I SCRIPTS/acquire.py --root "ROOT" note <KEY> <status> "<what you saw>"`, status
  `not_entitled` | `not_online` | `book` | `bot_check` | `needs_login` | `needs_terms` | `failed`.
- One JSON line per paper to `ROOT/records/download_log.jsonl`:
  `{"key": ..., "result": "filed|not_entitled|...", "route": ..., "note": ...}`.

## Before the first paper

1. Load the Chrome tools in one ToolSearch call: `select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__tabs_close_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__find,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__get_page_text`.
   `tabs_context_mcp` first; work only in this session's tab group: one anchor tab, one working tab. Never close the
   group's last tab while working; close both at the very end. Never touch tabs outside the group, and never work
   around a tool's refusal to move or focus a tab.
2. Check Chrome won't open a Save dialog for each file (read-only; the profile folder may differ from Default):
   `python3 -I -c "import json,pathlib;p=pathlib.Path.home()/'Library/Application Support/Google/Chrome/Default/Preferences';print(json.loads(p.read_text()).get('download',{}).get('prompt_for_download'))"`.
   `True` → stop and ask the user (each save would steal focus); don't change the setting yourself.

## Rules while working (non-negotiable)

- **Credentials and permissions are the user's.** Never type or submit a credential, create an account, approve an
  MFA/Duo prompt, accept terms, allow "multiple downloads", or answer the extension's site-permission prompt. The
  proxy's "Login Options" page may be passed by clicking the institution's single-sign-on button ONCE (it passes
  through on the user's live session); a password form after that → STOP the batch: "library sign-in expired".
- **Challenges end the site.** After every navigation, check the page (title and first text) for "Just a moment",
  "Checking your browser", "Verify you are human", "captcha", "Access denied", a `challenges.cloudflare.com` frame, or
  an empty body. Any of these: don't click, don't wait it out, don't retry; stop using that publisher for the rest of
  the session and log `bot_check` (`queue` leaves such papers out until a later session runs `queue --retry`). A page about excessive downloads or suspended access: stop the whole batch.
- `javascript_tool` output is blocked if it contains `=` or query strings, and cut at ~1,000 characters: return only
  short JSON (status, size, host, path without query). Never return a URL; navigate from inside the page instead.
- **Pace**: one paper at a time; ≥ 20 s between papers, ≥ 120 s between two Elsevier papers, Elsevier last. Measure
  the gap (note `date +%s` at each save). Filing the previous paper usually fills it; otherwise use the `computer`
  tool's `wait` (≤ 10 s per call) or a background shell `sleep` (Bash with `run_in_background`, which notifies you
  when it ends). A foreground shell `sleep` is blocked here.
- Cookie banners: ignore, or pick the most privacy-preserving option. Never trigger alert/confirm/prompt dialogs.
- Never move or delete a file in ~/Downloads that you didn't create.

## Saving one paper

1. `T0=$(date +%s)`; check `ls ~/Downloads/rlit_RUN_<KEY>* 2>/dev/null` prints nothing (if it does, it is yours from
   this run: use `rlit_RUN_<KEY>_2.pdf`).
2. Reach the PDF (Routes, below). In the page whose origin serves the PDF, run (same-origin fetch; fill PDF_URL and
   the file name):

```js
const r = await fetch(PDF_URL, {credentials:'include'}); const b = await r.arrayBuffer();
const head = new TextDecoder().decode(new Uint8Array(b).slice(0,5));
window.__pdf = (r.status===200 && head==='%PDF-') ? URL.createObjectURL(new Blob([b],{type:'application/pdf'})) : null;
if (window.__pdf) { let btn=document.getElementById('__savebtn'); if(btn) btn.remove(); btn=document.createElement('button'); btn.id='__savebtn';
  btn.textContent='SAVE PDF'; btn.style.cssText='position:fixed;left:0;top:0;width:300px;height:120px;z-index:999999;background:#c00;color:#fff;font-size:20px';
  btn.onclick=()=>{const a=document.createElement('a'); a.href=window.__pdf; a.download='rlit_RUN_<KEY>.pdf'; document.body.appendChild(a); a.click(); a.remove(); btn.textContent='CLICKED';};
  document.body.appendChild(btn); }
JSON.stringify({status:r.status, size:b.byteLength, head, button: !!window.__pdf})
```

3. **Only if the result says `"button":true`**: `computer` → `left_click` at [100, 50] in that tab. Otherwise don't
   click anything (the click would land on the publisher's page as the user): try the next route or log the paper.
4. `python3 -I SCRIPTS/acquire.py wait-file ~/Downloads/rlit_RUN_<KEY>.pdf 30` — non-zero means nothing landed,
   whatever the page said. If a publisher link downloaded under its own name instead (Content-Disposition), find it
   with `python3 -I SCRIPTS/acquire.py dl-new $T0` (lists new files with the host they came from) — never retry
   blindly, or you get duplicates.
5. Quarantine and file: `mkdir -p "ROOT/records/staging/<KEY>" && mv ~/Downloads/rlit_RUN_<KEY>.pdf "ROOT/records/staging/<KEY>/"`
   (or the publisher-named file you found), then
   `python3 -I SCRIPTS/acquire.py --root "ROOT" add <KEY> "ROOT/records/staging/<KEY>/<file>" "<source note>"` —
   e.g. "library via LibKey → ProQuest (APA PsycArticles)". It refuses wrong papers, supplements, correction notices,
   cover-sheet-only and truncated PDFs, labels author manuscripts, and removes the staged copy once filed. Refused →
   move the file to `ROOT/records/rejected/` and log `failed` with the message. Right paper the check can't see
   (non-Latin title, glued superscripts): `add-checked`.

## Routes (in order; at most two attempts per route)

1. **LibKey** `https://libkey.io/libraries/LIBKEY/<DOI>` — first for every publisher except Elsevier. Wait ~3 s. Go to
   its "Download PDF" link from inside the page (it is `target=_blank`: don't click it):
   `const a=[...document.querySelectorAll('a')].find(e=>/download pdf/i.test(e.textContent)); if(a){setTimeout(()=>{location.href=a.href},100)}; JSON.stringify({found:!!a})`.
   `tabs_context_mcp` to see where the tab went, then check for a challenge. The landings below are what Berkeley's
   LibKey produced; another library's may hand off elsewhere (PsycNET, EBSCO, the publisher): treat an unfamiliar
   landing like a publisher article page (route 2, "find the PDF URL"), and note what worked in its notes file.
   - **ProQuest** (`proquest.com/docview/<id>/fulltextPDF` — the route for APA journals: JPSP, Emotion, JEP, Psych
     Review/Bulletin, American Psychologist; PsycNET itself hangs through the proxy). Wait 3–4 s, then:
     `const fr=[...document.querySelectorAll('iframe')].find(e=>(e.src||'').includes('viewer.html')); if(fr){const f=new URL(fr.src).searchParams.get('file'); setTimeout(()=>{location.href=new URL(f,location.href).href},100)}; JSON.stringify({viewer:!!fr})`.
     `viewer:true` → the tab becomes `media.proquest.com/…`: save with `PDF_URL = location.href`. `viewer:false` and
     the page shows full text in HTML → `get_page_text`, save it to `ROOT/records/staging/<KEY>/text.txt`, then
     `acquire.py add-text <KEY> <that file> "ProQuest HTML full text (no PDF)"`.
   - **A PDF in the viewer** (silverchair, a proxied `/content/pdf/….pdf`): save with `PDF_URL = location.href`.
   - **A publisher article page** on the proxy host: route 2, step "find the PDF URL".
   - **EBSCO viewer**: its Download button opens a dialog with a second Download button; use it only if it yields a
     fetchable PDF URL, else log `failed` "EBSCO viewer".
   - "Article Link" only, or "no access": try route 2 once; no full text there → `not_entitled`.
2. **Proxied DOI** `https://doi-org.PROXY/<DOI>` (or `https://PROXY/login?url=https://doi.org/<DOI>`, which any
   EZproxy accepts) — **first for Elsevier** (LibKey sometimes hands off to the
   non-proxied sciencedirect.com, which hit Cloudflare). Wait ~3 s; the host must end in PROXY. Landed on a bare
   publisher host (`www.sciencedirect.com`, `http://link.springer.com.libproxy…` with dots)? Rewrite to the hyphenated
   proxy host — `https://www-sciencedirect-com.PROXY/…`, `https://link-springer-com.PROXY/…` — once; if that fails,
   log `failed`. **Find the PDF URL on the loaded page**, in this order: `meta[name=citation_pdf_url]`; a PDF link on
   the page; then the publisher's documented pattern on the same host — Taylor & Francis and SAGE
   `/doi/pdf/<doi>?download=true`, Wiley `/doi/pdfdirect/<doi>`, Springer `/content/pdf/<doi>.pdf`, Cambridge the
   "Save PDF" link, Cochrane `/pdf/CDSR/<id>/<id>.pdf`. Never guess article slugs. ScienceDirect: its "View PDF"
   link is `target=_blank`, so go to it from inside the page —
   `const a=[...document.querySelectorAll('a')].find(e=>/view pdf/i.test(e.textContent)); if(a){setTimeout(()=>{location.href=a.href},100)}; JSON.stringify({found:!!a})`
   — wait for `pdf.sciencedirectassets.com`, check for a challenge, and save with `PDF_URL = location.href`. JSTOR
   shows a terms page: don't accept; log `needs_terms`.
3. **Books and chapters** with no PDF offered: if the catalogue record offers an e-book platform (ProQuest Ebook
   Central, EBSCO eBooks), read the needed chapter with `get_page_text` and file it with `add-text`; otherwise log
   `book`.

## Report back

Counts by result; the keys still missing and why; anything odd (wrong-paper PDFs, version labels, publisher blocks,
login prompts, permission prompts).
