# Whose library: the user's own, never the author's

These skills are shared. Jacob wrote them at UC Berkeley, so every worked example in them (LibKey 83,
`libproxy.berkeley.edu`, CalNet, `berkeley-notes.md`) is **Berkeley's**. Each user goes through **their own**
institution's library, signed in in their own Chrome: another institution's proxy only asks for a sign-in the user
doesn't have, and its licences aren't theirs to use.

**Before the first library step,** work out the user's institution from what you already have: their CLAUDE.md or
memory, the email domain they work under, an earlier session. If nothing says, ask once: "Which university library
are you signed in to in Chrome?" Take that institution's row below. A row's "(name, presumably)" is a hint to offer, not
an answer. Once the user has confirmed, remember it: a memory note, or a line in their CLAUDE.md if they agree to it,
so later sessions don't ask again.

| Institution | LibKey library id | Proxy (EZproxy) | Sign-in | Status |
|---|---|---|---|---|
| UC Berkeley (Jacob) | 83 | `libproxy.berkeley.edu`; publisher hosts hyphenated: `doi-org.libproxy.berkeley.edu`, `www-sciencedirect-com.libproxy.berkeley.edu` | CalNet ID + Duo ("UC Berkeley CalNet Login" button) | Used in real runs, Oct–Nov 2026 (over 100 papers in one session). Quirks and unlicensed journals: `berkeley-notes.md` |
| Northwestern University (Tony, presumably) | 72 | `turing.library.northwestern.edu`; the hyphenated form (`doi-org.turing.library.northwestern.edu`) and `https://turing.library.northwestern.edu/login?url=<URL>` both answer as EZproxy | NetID, through Northwestern's single sign-on (the proxy redirects via `sesame1.library.northwestern.edu`; a NetID password page means the user must sign in) | Not yet used for a download. Values checked 27 Nov 2026: id from LibKey's library list, proxy from Northwestern's EndNote guide plus an EZproxy reply. After the first real paper, update this row and start a `northwestern-notes.md` like `berkeley-notes.md` |

Jacob's UChicago access closed on 2026-07-26: never use its old proxy or ILL.

## Another institution

- **LibKey id:** LibKey's public library list, `curl -s https://api.thirdiron.com/v2/libraries`. Find the library's
  `attributes.name`; the `id` is the number for `libkey.io/libraries/<id>/<DOI>`. A library that isn't listed: skip
  the LibKey route and go by the proxied DOI.
- **Proxy host:** the library's "off-campus access" or EndNote/Zotero page gives an EZproxy prefix
  (`https://<host>/login?url=`). Check it with `curl -sI "https://<host>/login?url=https://doi.org/<DOI>"`: a 302 from
  `Server: EZproxy` confirms it. Libraries with no proxy (OpenAthens or Shibboleth only) work through LibKey and the
  publisher's "access through your institution" button, still signed in by the user.
- Add a row here (in your copy or by a pull request) and tell the user which values you used.

## Proxied DOI, two forms

- Hyphenated host: `https://doi-org.<proxy host>/<DOI>`. It works on both proxies above.
- Login prefix: `https://<proxy host>/login?url=https://doi.org/<DOI>`. It works on any EZproxy.

After the redirect, publisher pages sit on hyphenated hosts under the proxy (`www-sciencedirect-com.<proxy host>`).
A bare publisher host (`www.sciencedirect.com`) means the proxy was bypassed.
