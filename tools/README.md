# tools/

`md2pdf.py` turns a Markdown document into a report PDF with the same layout as the LaTeX reports.
It prints with the installed Chrome or Edge and runs offline.

```sh
pip install -r tools/requirements.txt
python tools/md2pdf.py docs/markdown/design-document.md
python tools/md2pdf.py docs/markdown/final-report.md
```

Output goes to `work/`. Use `-o` to choose another path.

The column widths of each table and the two-column split of the SQL appendix are listed at the
top of the script. Add a new table's header row to `TABLES` if its default widths look wrong.
`fonts/` holds the Latin Modern fonts.
