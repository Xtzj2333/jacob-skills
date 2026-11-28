# UC Berkeley Library: what was found in practice (Oct–Nov 2026)

Dated observations from real download runs. **Berkeley only**: another library's licences and routes differ (see
`libraries.md`). Re-check before relying on them; entitlements change every year.

## Not entitled (record as `not_entitled`, not as failures)

Found during the Oct 2026 cold-exposure review: OUP JCEM before the 2000s and Acta Endocrinologica; the Diabetes
journal (not on the proxy at all); LWW JSCR and Current Sports Medicine Reports (DOIs now resolve to Ovid); BMJ
Military Health; BMJ Case Reports; Clinical and Experimental Rheumatology; IJSNEM; J Physiol 1992 back issues.

## Routes that worked

- LibKey library id **83**; proxy host **libproxy.berkeley.edu** (hyphenated publisher hosts, e.g.
  `journals-sagepub-com.libproxy.berkeley.edu`, `link-springer-com.libproxy.berkeley.edu`).
- APA journals: LibKey → ProQuest (PsycNET hangs through the proxy). Wiley `/doi/pdfdirect/`, SAGE, T&F, Springer,
  OUP (silverchair), LWW via Ovid: LibKey. Elsevier: proxied DOI, ≥ 120 s apart (a robot check came after ~9 PDFs in
  9 minutes; LibKey's hand-off to the non-proxied sciencedirect.com hit Cloudflare).
- Cochrane: `/pdf/CDSR/<id>/<id>.pdf`. JSTOR: a one-time terms page only the user can accept.
- PubMed Central blocks Chrome (403, reCAPTCHA) after ~30 rapid page loads, for hours; scripts get a reCAPTCHA page at
  once. Europe PMC's PDF render answers 403 to scripts; its `fullTextXML` works for the open-access subset.
- Volume handled without trouble: ~100 papers in one session (14 Nov), 117 through the proxy on 23 Nov, one paper at a
  time.
