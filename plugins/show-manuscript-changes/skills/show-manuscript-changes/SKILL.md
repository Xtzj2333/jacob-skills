---
name: show-manuscript-changes
description: Use when proposing, explaining or making specific edits to a manuscript or similar document (paper, supplement, thesis, grant, report; LaTeX, Word, Google Docs or PDF), such as a reworded sentence, a table cell, a footnote, a caption, a corrected number, or fixes for reviewer or co-author comments. Also when the user asks "what would you change?", "which sentence to what?", "show me the changes", "highlight what you edited" or "open the relevant part of the manuscript". Not for drafting new text from scratch, or for code.
---

# Show manuscript changes

People judge an edit on the page, not in the source. For every change, show the typeset passage as it is and as it would be, with the changed words marked, and open the real page beside it.

## What the reader gets

An HTML page, because chat cannot show pictures. Its first lines say what changes and whether the manuscript has been edited yet. Then, for each change:

1. **Where:** the table or section, and the page number.
2. **From → To:** the exact words.
3. **Two pictures** cut from the built pages: the old version (red) and the new one (yellow). A one-sentence change gets them too; retyped text is not a substitute.
4. **Why:** a sentence or two, with the evidence, and anything you could not verify.
5. **The decision**, with your recommendation, if the change is not approved yet.

Open that page in the browser. Also open the marked PDF at each page you discuss, one tab per page: `file:///full/path/marked_old.pdf#page=12` (`marked_new.pdf` if the change only adds words).

## If the change is not approved yet

1. **Edit a copy.** Copy the manuscript to a scratch folder and make the proposed edit there. The real file waits for approval.
2. **Build** the current version and the copy.
3. **Compare.** The script is in this skill's own folder, so give its full path:
   ```bash
   python3 <this skill's folder>/scripts/show_changes.py diff current.pdf proposed.pdf --out shots
   ```
   It takes PDF or Word files. It prints every change with its page, and writes the picture pairs, `marked_old.pdf`, `marked_new.pdf`, `changes.json`, and `figures.html` (the pictures embedded, one block per pair, ready to paste into your page).
4. **Check.** Look at every picture. The printed list must hold your intended wording changes and nothing else. Only text is compared, so describe a changed indent, font or figure in words.
5. **Write the page and open it.** Once a change is approved, continue below.

## If the change is approved

1. **Keep the old version:** save the current file and its PDF before you edit. Outside git there is no other copy.
2. **Edit** the real file and rebuild it.
3. **Compare** old and new with `--labels Before,After`. This proves that only the approved words changed.
4. **Show the result** on the page, without a decision. If the project keeps a change log, add the entry.

## If you are explaining a problem first

Mark the wrong passage and the passages it conflicts with:

```bash
python3 <this skill's folder>/scripts/show_changes.py mark paper.pdf --out shots \
  --at "12|2.10 @ Calm|red|Should be 3.90" \
  --at "13|items marked (R) are reverse-coded|yellow|The mean does not follow this"
```

The format is `PAGE|TEXT|COLOR|NOTE`. `TEXT @ ROW` picks the hit on that table row. Use red for wrong, yellow for the text it conflicts with, green for correct.

## Details

- **Other problems you notice:** list them separately and leave them unedited.
- **Many changes:** picture the ones that need a decision. List the rest in a table (page, from, to) and link the marked PDF.
- **Word:** change the text inside the existing runs, so the formatting stays. Tell the reader whether the edits are tracked changes. The script converts with LibreOffice, whose page breaks can differ from Word's; if the page numbers matter, use a PDF exported from Word.
- **Google Docs:** download both versions as PDF or `.docx`.
- **A long table's picture may lack its column headings.** Raise `--context` (lines shown above and below; 3 by default). Short tables are shown whole.
- **Where to save:** the page and the marked PDFs go together in the project's usual reports folder, so the links keep working. Builds stay in scratch.
- **Line numbers in the margin:** `--clip 60,0,0,0` ignores the left 60 points.
- **Moved text** shows as removed in one place and added in another. Say that it moved.
- **Unpublished text stays local.** Do not put the page or the pictures on a hosted site unless the user asks.
- **Setup:** `python3 -m pip install pymupdf`. Word files also need LibreOffice.
- **Related skills, if installed:** `chrome-tab` opens the pages (add `--no-reuse` for a second page of the same PDF), and `decision-forms-html` handles the decisions. Otherwise use `open` (macOS) or `xdg-open`, and ask in chat.
