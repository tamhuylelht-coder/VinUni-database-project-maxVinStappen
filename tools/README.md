# tools/

`md2pdf.py` turns a Markdown document into a report PDF with the same layout as the LaTeX reports.
It prints with the installed Chrome or Edge and runs offline.

```sh
pip install -r tools/requirements.txt
python tools/md2pdf.py
python tools/md2pdf.py docs/markdown/design-document.md
```

Without an argument it builds the full final report. Use `-o` to choose another output path.

| Source | Output |
| --- | --- |
| `docs/markdown/final-report.md` | `docs/report/RLMS-final-report.pdf` |
| `docs/markdown/design-document.md` | `docs/design-document/RLMS-design-document.pdf` |

The column widths of each table and the two-column split of the SQL appendix are listed at the
top of the script. Add a new table's header row to `TABLES` if its default widths look wrong.
`fonts/` holds the Latin Modern fonts.
