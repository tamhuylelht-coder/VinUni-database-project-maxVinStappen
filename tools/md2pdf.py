"""Turn a project Markdown document into a report PDF with the LaTeX report layout.

    python tools/md2pdf.py                                   # the final report
    python tools/md2pdf.py docs/markdown/design-document.md  # another document

The layout copies the project's LaTeX `report` class setup: US Letter, 2.5 cm margins,
Latin Modern (Computer Modern), ruled chapter headings, captions under tables, a
two-column SQL appendix and a day-by-day schedule table.

Markdown conventions the script relies on:
- everything before the first "## " heading describes the cover page;
- "## " is a chapter, "### " a section, "#### " a subsection;
- a bold "Table x.y: ..." line comes before its table, "Figure x.y: ..." after its figure;
- a ```mermaid gantt block becomes the schedule table; a task tagged "crit" has no fixed
  date yet and is drawn as an outlined bar.
"""
import argparse
import datetime as dt
import html
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "tools" / "fonts"
SOURCE = ROOT / "docs" / "markdown" / "final-report.md"
# Folder of each PDF. Other documents are written next to their Markdown file.
FOLDERS = {"final-report": "docs/report", "design-document": "docs/design-document"}

# Column layout of each table, copied from the LaTeX sources and keyed by the header row.
# "l"/"c" = natural width, "X" = takes the remaining width, a length = fixed width.
TABLES = {
    ("Data", "Public", "Steward", "Team Manager", "Admin"): ("X l l l l", ""),
    ("Normal Form", "Details"): ("2.4cm 12.2cm", "boxed"),
    ("Table", "Candidate Keys", "Determined Columns", "3NF"): ("l 4.7cm X l", "footnote"),
    ("Category", "Statements Used", "Details"): ("2.6cm 4.1cm 7.7cm", "boxed"),
    ("Entity", "Primary Key", "Key Columns"): ("l 3cm X", ""),
    ("Child Table", "Foreign Key and Parent Table", "Cardinality"): ("l X l", ""),
    ("Constraint Type", "Count", "Details"): ("l c X", ""),
    ("Column", "Allowed Values"): ("l X", ""),
    ("View", "Purpose", "Sources", "Key Columns"): ("l X 2.9cm 3.9cm", "footnote"),
    ("Procedure", "Purpose", "Requirement"): ("l X l", ""),
    ("Trigger Group", "Tables", "Purpose"): ("3.6cm 3.6cm X", ""),
    ("Index", "Columns", "Supported Query"): ("l 7.6cm X", ""),
    ("Team Member", "Role", "Responsibilities"): ("3.9cm 3.5cm 7.5cm", "boxed"),
    ("Role", "First Page", "Protected Pages"): ("l l X", ""),
    ("Test Suite", "Covers", "Passed"): ("l X c", ""),
    ("Service", "Image", "Task"): ("l l X", ""),
    ("Test Function", "Purpose", "Expected", "Result"): ("5.4cm X 3.2cm c", "footnote"),
    ("Test Function", "Purpose", "Passed"): ("6.4cm X c", "footnote"),
    ("Script", "Purpose", "Result"): ("l X l", "footnote"),
}
# Appendix listings that start the right-hand column, and that start a new pair of columns.
RIGHT_COLUMN = {"team", "race_result", "audit_log", "driver_ban", "lap_part",
                "v_driver_standings", "v_driver_active_points", "v_avg_pit_stop_by_team"}
NEW_ROW = {"v_constructor_standings"}
# Sections that start a new page so that their tables and figures stay together.
NEW_PAGE = {"A.2", "A.4", "7.4"}


def font(name, file, weight="normal", style="normal"):
    return (f"@font-face {{ font-family: {name}; font-weight: {weight}; font-style: {style}; "
            f"src: url('{(FONTS / file).as_uri()}'); }}\n")


CSS = (
    font("lm", "lmroman10-regular.otf") + font("lm", "lmroman10-bold.otf", "bold")
    + font("lm", "lmroman10-italic.otf", style="italic")
    + font("lm", "lmroman10-bolditalic.otf", "bold", "italic")
    + font("lmhead", "lmroman12-bold.otf", "bold")
    + font("lmtt", "lmmono10-regular.otf") + font("lmtt", "lmmono10-italic.otf", style="italic")
    + """
@page { size: letter; margin: 2.5cm;
        @bottom-center { content: counter(page); font: 10.9pt lm; } }
@page full { size: letter; margin: 1.2cm 1cm;
             @bottom-center { content: counter(page); font: 10.9pt lm; } }
@page :first { @bottom-center { content: none; } }
body { font: 10.87pt/13.5pt lm, serif; margin: 0; text-rendering: geometricPrecision; }
.us { font-size: .65em; }
a { color: #00f; text-decoration: none; }
.cite { color: #00f; }
p { text-align: justify; hyphens: auto; margin: 6pt 0 0; orphans: 2; widows: 2; }
code, .tt { font-family: lmtt, monospace; font-size: 1em; }
ul, ol { margin: 8pt 0 0; padding-left: 27pt; }
li { text-align: justify; hyphens: auto; margin-top: 4.5pt; padding-left: 2pt; }
ul { list-style: none; }
ul > li { position: relative; }
ul > li::before { content: "\\25CF"; position: absolute; left: -11pt; font-size: 7pt; }

h2, h3, h4, h5 { font-family: lmhead, lm; break-after: avoid; }
h2 { break-before: page; display: flex; align-items: flex-end; gap: 1em; height: 90.7pt;
     font-size: 24.8pt; line-height: 1; padding-bottom: 15pt; margin: 0 0 39.8pt;
     border-bottom: .4pt solid #000; }
h3 { font-size: 14.3pt; line-height: 17pt; margin: 17pt 0 5pt; }
h4 { font-size: 12pt; line-height: 14pt; margin: 15pt 0 2pt; }
h5 { font-size: 10.9pt; margin: 15pt 0 1pt; font-family: lm; }
h3 > span, h4 > span { display: inline-block; min-width: 2.6em; padding-right: .5em; }

/* cover, spacing taken from the LaTeX title page */
.cover { text-align: center; padding-top: 0.4cm; }
.cover .huge { font-size: 17.2pt; line-height: 22pt; font-weight: bold; font-family: lmhead; }
.cover .big { font-size: 14.3pt; line-height: 18pt; font-weight: bold; font-family: lmhead; }
.cover .large { font-size: 12pt; line-height: 14pt; font-weight: bold; }
.cover .small { font-size: 10pt; }
.cover .team { width: 62%; margin: 0 auto; border-collapse: collapse; }
.cover .team td { padding: 0; text-align: left; }
.cover .team td + td { text-align: right; }
.cover img { width: 4.5cm; display: block; margin: 0 auto; }

/* contents */
.toc { break-before: page; }
.toc h2 { break-before: auto; }
.toc a { display: flex; color: #000; white-space: nowrap; }
.toc .num { display: inline-block; flex: none; }
.toc .dots { flex: 1; overflow: hidden; margin: 0 8pt 0 4pt; }
.toc .pg { flex: none; min-width: 1.6em; text-align: right; }
.toc .l2 { font-weight: bold; margin-top: 11pt; }
.toc .l2 .num { width: 1.5em; }
.toc .l2 .dots { visibility: hidden; }
.toc .l3 { padding-left: 1.5em; } .toc .l3 .num { width: 2.3em; }
.toc .l4 { padding-left: 3.8em; } .toc .l4 .num { width: 3.2em; }

/* tables: booktabs rules, caption underneath */
.table { break-inside: avoid; margin-top: 12pt; font-size: 10pt; line-height: 12pt; }
pre { break-inside: avoid; background: #f1f5fa; border: .8pt solid #7fa6d6; border-radius: 3pt; padding: 7pt 9pt;
      white-space: pre-wrap; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sql pre { background: none; border: 0; padding: 0; }
.appendix pre { font-size: 8pt; line-height: 9.4pt; break-inside: auto; box-decoration-break: clone;
                -webkit-box-decoration-break: clone; }
.appendix pre code { font-size: inherit; }
.appendix h4 { break-after: avoid; }
.appendix pre { widows: 6; orphans: 6; }
.appendix .table:has(tbody tr:nth-child(15)) { break-inside: auto; }
.appendix .table tr { break-inside: avoid; }
.appendix h4 > span { min-width: 0; padding-right: 0; }
.table.footnote { font-size: 9pt; line-height: 11pt; }
.table table { width: 100%; border-collapse: collapse; border-top: .9pt solid #000;
               border-bottom: .9pt solid #000; }
.table th, .table td { text-align: left; vertical-align: middle; padding: 1pt 6pt; }
.table thead th { border-bottom: .5pt solid #000; padding-bottom: 3pt; padding-top: 3pt; }
.table tbody tr:first-child td { padding-top: 3.5pt; }
.table .n { white-space: nowrap; }
.table .c { text-align: center; }
.table.boxed table { width: auto; margin: 0 auto; border: .4pt solid #000; }
.table.boxed th, .table.boxed td { border: .4pt solid #000; vertical-align: top; }
.table.boxed th, .table.boxed thead th, .table.boxed td, .table.boxed tbody tr:first-child td { padding-top: .5pt; padding-bottom: .5pt; }
p, li { word-spacing: -.5pt; }
.table.boxed ul { margin: 0; padding-left: 13pt; }
.table.boxed li { margin: 0; text-align: left; }
.caption { text-align: center; font-size: 10.9pt; line-height: 13.55pt; margin-top: 9pt;
           margin-bottom: 8pt; }

.math { text-align: center; font-style: italic; margin: 8pt 0 3pt; }

img.wb { display: block; max-width: 100%; border: .6pt solid #c3ccd8; break-inside: avoid; }
p:has(> img.wb) { text-indent: 0; margin: 4pt 0; break-inside: avoid; }
img.wb + img.wb, img.wb ~ img.wb { margin-top: 3pt; }
.wb-columns { columns: 2; column-gap: 14pt; }
.wb-columns > :first-child, .wb-columns > :first-child p { margin-top: 0; }
.wbfig { break-inside: avoid; max-width: 100%; margin-bottom: 7pt; }
.wbfig .caption { font-size: 9pt; line-height: 11pt; margin: 2pt 0 0; }
/* figures */
.erd-page { page: full; break-before: page; break-after: page; text-align: center; height: 250mm;
            display: flex; flex-direction: column; justify-content: center; }
.erd-page img { width: 19.5cm; margin: 0 auto; }
.figure { break-inside: avoid; text-align: center; margin-top: 12pt; }
.figure img { max-width: 100%; max-height: 190mm; }

/* schedule */
.gantt { width: 100%; border-collapse: collapse; font-size: 10pt; line-height: 18pt;
         border-top: .9pt solid #000; border-bottom: .9pt solid #000; }
.gantt td { padding: 0 6pt; white-space: nowrap; text-align: left; }
.gantt .mid td { border-top: .5pt solid #000; }
.gantt .track { position: relative; height: 18pt; margin: 0 auto; }
.gantt .day { display: inline-block; text-align: center; font-size: 8.5pt; }
.gantt .month { display: inline-block; text-align: center; font-weight: bold; font-size: 10pt; }
.gantt .bar { position: absolute; top: 5.5pt; height: 7pt; background: #000; }
.gantt .bar.open { top: 5pt; height: 6pt; background: #fff; border: .8pt solid #000; }
.gantt .stone { position: absolute; text-align: center; font-size: 14pt; }

/* SQL appendix */
.cols { display: flex; justify-content: space-between; align-items: flex-start;
        break-inside: avoid; margin-top: 4pt; }
.cols > div { width: 48.5%; }
.sql { break-inside: avoid; margin-bottom: 10pt; }
.sql b { display: block; font-size: 10pt; border-bottom: .4pt solid #000; padding-bottom: 1pt; }
.sql pre { font-family: lmtt, monospace; font-size: 8pt; line-height: 8.8pt; margin: 4pt 0 0;
           white-space: pre-wrap; }

.refs { list-style: none; padding-left: 0; counter-reset: ref; }
.refs li { text-align: left; counter-increment: ref; position: relative; padding-left: 19pt; margin-top: 8pt; }
.refs li::before { content: "[" counter(ref) "]"; position: absolute; left: 0; }
""")


def plain(text):
    return re.sub(r"<[^>]+>", "", text).strip()


def build_cover(markdown, base):
    """Lay out the title page from the lines before the first chapter."""
    def find(pattern):
        match = re.search(pattern, markdown, re.M)
        if not match:
            sys.exit(f"Cover: nothing matches {pattern!r}")
        return html.escape(match[1].strip(), quote=False)

    title = find(r"^# (.+)$")
    kind = find(r"^\*\*([^*\n]+)\*\*\s*$")
    course = find(r"\*\*(COMP[^*]+)\*\*")
    group = find(r"^\| (Group [^|]+?) \|")
    members = re.findall(r"^\| ([^|]+?) \| (V\d+) \|", markdown, re.M)
    github = find(r"\*\*GitHub:\*\* <([^>]+)>")
    supervisor = find(r"\*\*Under the supervision of:\*\* (.+)$")
    assistants = "<br>".join(find(r"\*\*Teaching Assistants:\*\* (.+)$").split(", "))
    logo = (base / unquote(find(r"!\[VinUniversity\]\(([^)]+)\)"))).resolve().as_uri()
    college, university, month_day, year = [
        part.strip() for part in find(r"^(College of .+)$").split(",")]
    rows = "".join(f"<tr><td>{name}</td><td>{sid}</td></tr>" for name, sid in members)

    def block(content, space, css=""):
        return f'<div class="{css}" style="margin-top:{space}">{content}</div>'

    return "".join([
        block(title, "0", "huge"),
        block(kind, "0.55cm", "big"),
        block("<i>Submitted in partial fulfillment of the<br>requirements for the Term "
              "Project</i>", "0.9cm"),
        block("<i>of</i>", "0.55cm"),
        block(course, "0.55cm", "large"),
        block("<i>by</i>", "0.55cm"),
        block(f'<table class="team">{rows}</table>', "0.45cm", "large"),
        block(f"<b>{group}</b>", "0.3cm"),
        block(f'<b>GitHub:</b> <a class="tt" href="{github}">{github}</a>', "0.3cm", "small"),
        block("Under the supervision of", "0.7cm"),
        block(supervisor, "0.4cm", "large"),
        block("Teaching Assistants", "0.3cm"),
        block(assistants, "0.2cm", "large"),
        block(f'<img src="{logo}">', "0.8cm"),
        block(f"<b>{college.upper()}</b>", "0.8cm"),
        block(f"<b>{university.upper()}</b>", "0.2cm"),
        block(f"<b>{month_day.upper()}, {year}</b>", "0.8cm"),
    ])


def gantt(source):
    """Draw a Mermaid gantt chart as the schedule table of the LaTeX report."""
    groups, tasks = [], []
    for line in source.splitlines():
        line = line.strip()
        if line.startswith("section "):
            tasks = []
            groups.append(tasks)
            continue
        task = re.match(r"(.+?) :(?:(milestone|crit), )?(\d{4}-\d\d-\d\d), (\S+)$", line)
        if task:
            start = dt.date.fromisoformat(task[3])
            end = start if task[2] == "milestone" else dt.date.fromisoformat(task[4])
            tasks.append((task[1], task[2], start, end))
    if not any(groups):
        sys.exit("Only Mermaid gantt charts with sections are supported")
    everything = [task for group in groups for task in group]
    first = min(task[2] for task in everything)
    last = max(task[3] for task in everything)
    busy = {start + dt.timedelta(d) for _, _, start, end in everything
            for d in range((end - start).days + 1)}

    # One column per day. More than three days without any activity share one "..." column.
    columns, idle = [], []
    for day in (first + dt.timedelta(d) for d in range((last - first).days + 1)):
        if day not in busy:
            idle.append(day)
            continue
        columns += [None] if len(idle) > 3 else idle
        columns.append(day)
        idle = []
    size = min(17, 285 // len(columns))  # pt; keeps the chart inside the text width
    width = f'style="width:{len(columns) * size}pt"'
    months = []
    for i, day in enumerate(columns):
        # A "..." column inside one month stays under the label of that month
        name = f"{day or columns[i + 1]:%B %Y}"
        if not day and months[-1][0] != name:
            name = ""
        if months and months[-1][0] == name:
            months[-1][1] += 1
        else:
            months.append([name, 1])

    def cells(css, items):
        return "".join(f'<span class="{css}" style="width:{n * size}pt">{text}</span>'
                       for text, n in items)

    month_row = cells("month", months)
    day_row = cells("day", [(day.day if day else "\u22ef", 1) for day in columns])
    rows = [f'<tr><td><b>Activity or milestone</b></td>'
            f'<td><div class="track" {width[:-1]};font-size:0">{month_row}</div></td></tr>',
            f'<tr><td></td><td><div class="track" {width[:-1]};font-size:0">{day_row}</div></td></tr>']
    for group in groups:
        for i, (name, tag, start, end) in enumerate(group):
            left = columns.index(start) * size
            span = (columns.index(end) - columns.index(start) + 1) * size
            if tag == "milestone":
                mark = f'<span class="stone" style="left:{left}pt;width:{size}pt">&#8900;</span>'
            else:
                mark = (f'<span class="bar{" open" if tag == "crit" else ""}" '
                        f'style="left:{left + 1}pt;width:{span - 2}pt"></span>')
            label = re.sub(r"^(\d+\.)", r"<b>\1</b>", html.escape(name, quote=False))
            rows.append(f'<tr class="{"mid" if i == 0 else ""}"><td>{label}</td>'
                        f'<td><div class="track" {width}>{mark}</div></td></tr>')
    return f'<table class="gantt">{"".join(rows)}</table>\n'


def style_table(match):
    """Apply the LaTeX column layout to a table and move its caption underneath."""
    caption, table = match[1], match[2]
    header = tuple(plain(cell) for cell in re.findall(r"<th(?: [^>]*)?>(.*?)</th>", table, re.S))
    spec, style = TABLES.get(header, (" ".join(["l"] * (len(header) - 1) + ["X"]), ""))
    widths = spec.split()
    cols = "".join(
        f'<col style="width:{w}">' if w.endswith("cm") else
        '<col style="width:99%">' if w == "X" else "<col>" for w in widths)
    for tag in ("th", "td"):
        count = 0

        def mark(_):
            nonlocal count
            css = {"l": "n", "c": "n c"}.get(widths[count % len(widths)], "")
            count += 1
            return f'<{tag} class="{css}">'

        table = re.sub(rf"<{tag}(?: [^>]*)?>", mark, table)

    def cell_list(cell):
        items = re.split(r"<br>\s*• ", cell[2])
        return cell[1] + "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul></td>"

    table = re.sub(r"(<td[^>]*>)• (.*?)</td>", cell_list, table, flags=re.S)
    def fix_width(row):
        cells = iter(widths)

        def wrap(cell):
            width = next(cells)
            inner = (f'<div style="width:{width}">{cell[2]}</div>'
                     if width.endswith("cm") else cell[2])
            return cell[1] + inner + cell[3]

        return re.sub(r"(<(?:th|td)\b[^>]*>)(.*?)(</(?:th|td)>)", wrap, row[0], flags=re.S)

    table = re.sub(r"<tr>.*?</tr>", fix_width, table, flags=re.S)
    table = table.replace("<table>", f"<table><colgroup>{cols}</colgroup>", 1)
    caption = f'<div class="caption">{caption}</div>' if caption else ""
    return f'<div class="table {style}">{table}{caption}</div>'


def sql_columns(section):
    """Set the listings of one appendix section in the two columns of the LaTeX report."""
    listing = re.compile(r"<p><strong>((?:(?!</p>).)*?)</strong></p>\s*"
                         r'<pre><code class="language-sql">(.*?)</code></pre>\s*', re.S)
    found = list(listing.finditer(section))
    if not found:
        return section
    rows = [[[], []]]
    side = 0
    for item in found:
        name = plain(item[1])
        if name in NEW_ROW:
            rows.append([[], []])
            side = 0
        elif name in RIGHT_COLUMN:
            side = 1
        code = re.sub(r"^([ \t]*--.*)$", r"<i>\1</i>", item[2].rstrip(), flags=re.M)
        rows[-1][side].append(f'<div class="sql"><b>{name}</b><pre>{code}</pre></div>')
    columns = "".join(
        f'<div class="cols"><div>{"".join(left)}</div><div>{"".join(right)}</div></div>'
        for left, right in rows)
    return section[:found[0].start()] + columns + section[found[-1].end():]


def fix_links(children, base):
    """Make image paths absolute. Drop relative links, which would put local paths in the PDF."""
    dropping = False
    for child in children or []:
        if child.type == "image":
            src = child.attrGet("src")
            if "://" not in src:
                target = (base / unquote(src)).resolve()
                if not target.is_file():
                    sys.exit(f"Missing image: {src}")
                child.attrSet("src", target.as_uri())
                if "workbench" in target.parts:
                    # Saved at 2 pixels per screen pixel; one screen pixel is .524pt on paper
                    width = int.from_bytes(target.read_bytes()[16:20], "big")
                    child.attrSet("class", "wb")
                    child.attrSet("style", f"width:{width * .262:.1f}pt")
        elif child.type == "link_open":
            href = child.attrGet("href")
            dropping = not href.startswith(("http://", "https://", "mailto:", "#"))
            if dropping:
                child.type, child.tag, child.attrs = "text", "", {}
        elif child.type == "link_close" and dropping:
            child.type, child.tag, dropping = "text", "", False


def render(md_path):
    """Return (cover_html, body_html, toc_entries)."""
    source = md_path.read_text(encoding="utf-8")
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    head = source.split("\n## ", 1)[0]
    cover = build_cover(head, md_path.parent)
    tokens = md.parse(source)
    split = next((i for i, t in enumerate(tokens)
                  if t.type == "heading_open" and t.tag == "h2"), len(tokens))
    tokens = tokens[split:]

    toc = []
    for i, token in enumerate(tokens):
        if token.type == "inline":
            fix_links(token.children, md_path.parent)
        elif token.type == "fence" and token.info.strip() == "mermaid":
            token.type, token.content = "html_block", gantt(token.content)
    for i, token in enumerate(tokens):
        if token.type != "heading_open" or token.tag not in ("h2", "h3", "h4"):
            continue
        text = tokens[i + 1].content.replace("`", "").replace("\\", "")
        match = (re.match(r"Appendix ([A-Z]):\s*(.+)$", text)
                 or re.match(r"([A-Z]\.\d+|\d+(?:\.\d+)*)\s+(.+)$", text))
        number, title = (match[1], match[2]) if match else ("", text)
        if not number and token.tag != "h2":
            continue  # unnumbered headings are not listed in the contents
        anchor = f"sec{len(toc)}"
        token.attrSet("id", anchor)
        if number in NEW_PAGE:
            token.attrSet("style", "break-before: page")
        toc.append((int(token.tag[1]), number, title, anchor))
        inline = tokens[i + 1].children
        del inline[1:]
        inline[0].type = "html_inline"
        inline[0].content = ((f"<span>{number}</span>" if number else "")
                             + f"<span>{html.escape(title, quote=False)}</span>")

    body = md.renderer.render(tokens, md.options, {})

    body = re.sub(r"(?:<p><strong>(Table (?:(?!</p>).)*?)</strong></p>\s*)?(<table>.*?</table>)",
                  style_table, body, flags=re.S)
    body = re.sub(r'(<table class="gantt">.*?</table>)\s*<p><strong>(Figure [^<]*)</strong></p>',
                  r'<div class="figure">\1<div class="caption">\2</div></div>', body, flags=re.S)
    body = re.sub(r"<blockquote>\s*<p>(.*?)</p>\s*</blockquote>",
                  lambda m: f'<div class="math">{re.sub(r"</?code>", "", m[1])}</div>',
                  body, flags=re.S)

    # The entity diagram gets its own page, placed as LaTeX placed it.
    figure = re.search(r'<p>(<img [^>]*erd\.svg"[^>]*>)</p>\s*<p><strong>(Figure [^<]*)</strong>'
                       r"</p>\s*", body)
    if figure:
        page = (f'<div class="erd-page">{figure[1]}'
                f'<div class="caption">{figure[2]}</div></div>')
        before, after = body[:figure.start()], body[figure.end():]
        cut = after.find("<h3")  # after the subsections that describe it, before the next section
        body = before + after[:cut] + page + after[cut:]
    body = re.sub(r"<p>(<img [^>]*>)</p>\s*<p><strong>(Figure [^<]*)</strong></p>",
                  r'<div class="figure">\1<div class="caption">\2</div></div>', body)

    # Name each appendix screenshot below it
    body = re.sub(r'<p>(<img [^>]*alt="MySQL Workbench: ([^"]*)"[^>]*style="(width:[^"]*)"[^>]*>)</p>',
                  lambda m: (f'<div class="wbfig" style="{m[3]}"><p>{m[1]}</p><div class="caption">{m[2]}</div></div>'
                             if re.search(r"workbench/(schema|views|procedures)/", m[1]) else m[0]), body)

    body = "".join(sql_columns(part) for part in re.split(r"(?=<h[23])", body))
    body = re.sub(r"(<span>References</span></h2>\s*)<ol>", r'\1<ol class="refs">', body)
    body = re.sub(r"(?<![\w])\[([1-9])\]", r'<span class="cite">[\1]</span>', body)
    parts = re.split(r"(<pre.*?</pre>|<code.*?</code>|<[^>]+>)", body, flags=re.S)
    parts[::2] = [text.replace("_", '<span class="us">_</span>') for text in parts[::2]]
    return cover, "".join(parts), toc


def build_html(cover, body, toc, pages):
    dots = " ." * 120
    rows = "".join(
        f'<a class="l{level}" href="#{anchor}">'
        + (f'<span class="num">{number}</span>' if number else "")
        + f'<span>{html.escape(title, quote=False)}</span><span class="dots">{dots}</span>'
        f'<span class="pg">{pages.get(anchor, "00")}</span></a>'
        for level, number, title, anchor in toc)
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>{CSS}</style>'
            f'</head><body><div class="cover">{cover}</div>'
            f'<div class="toc"><h2>Contents</h2>{rows}</div>{body}</body></html>')


def launch(playwright):
    for channel in ("chrome", "msedge", None):
        try:
            return playwright.chromium.launch(channel=channel)
        except Exception as error:  # this browser is not installed
            last = error
    sys.exit(f"No Chrome or Edge found: {last}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, nargs="?", default=SOURCE, help="Markdown file (default: the final report)")
    parser.add_argument("-o", "--output", type=Path, help="PDF file (default: RLMS-<name>.pdf in the folder of the document)")
    args = parser.parse_args()
    source = args.source.resolve()
    folder = ROOT / FOLDERS[source.stem] if source.stem in FOLDERS else source.parent
    output = (args.output or folder / f"RLMS-{source.stem}.pdf").resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    cover, body, toc = render(source)
    title = source.read_text(encoding="utf-8").split("\n", 1)[0].lstrip("# ")

    with sync_playwright() as playwright, tempfile.TemporaryDirectory() as temporary:
        page_html = Path(temporary) / "report.html"
        browser = launch(playwright)
        page = browser.new_page()

        def print_pdf(pages):
            page_html.write_text(build_html(cover, body, toc, pages), encoding="utf-8")
            page.goto(page_html.as_uri())
            page.evaluate("async t => { document.title = t; await document.fonts.ready; }", title)
            page.pdf(path=str(output), prefer_css_page_size=True, print_background=True,
                     outline=True, tagged=True)

        # First pass finds the page of each heading, second pass writes the numbers.
        print_pdf({})
        reader = PdfReader(output)
        pages = {name.lstrip("/"): reader.get_destination_page_number(dest) + 1
                 for name, dest in reader.named_destinations.items()}
        missing = [name for _, _, name, anchor in toc if anchor not in pages]
        print_pdf(pages)
        browser.close()

    if missing:
        print(f"Warning: no page number for {missing}")
    print(f"Wrote {output} ({len(PdfReader(output).pages)} pages, {len(toc)} contents entries)")


if __name__ == "__main__":
    main()
