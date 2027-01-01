---
name: "Racing League Management System"
description: "A race broadcast timing board for championship standings and league operations."
colors:
  bg: "#0e0f15"
  surface: "#191b24"
  raised: "#232631"
  line: "#343744"
  field: "#12141b"
  edge: "#686e80"
  text: "#f6f7fa"
  muted: "#b1b6c6"
  red: "#ff3347"
  action: "#d51831"
  focus: "#6de4ff"
  team-0: "#86dc72"
  team-1: "#30dcc3"
  team-2: "#bec7dc"
  team-3: "#9281ff"
  team-4: "#ffc94e"
  team-5: "#ff8054"
  team-6: "#4dacf9"
  team-7: "#da99ff"
  team-8: "#ff5271"
  team-9: "#77ddf8"
typography:
  display:
    fontFamily: "Exo, sans-serif"
    fontSize: "3.5rem"
    fontWeight: 900
    lineHeight: 0.98
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Exo, sans-serif"
    fontSize: "2.25rem"
    fontWeight: 850
    lineHeight: 1.05
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Exo, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 850
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Inter, \"Segoe UI\", sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Inter, \"Segoe UI\", sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 600
    lineHeight: 1.5
  button:
    fontFamily: "Inter, \"Segoe UI\", sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 650
    lineHeight: 1.5
  column:
    fontFamily: "Inter, \"Segoe UI\", sans-serif"
    fontSize: "0.75rem"
    fontWeight: 700
    lineHeight: 1.5
    letterSpacing: "0.065em"
rounded:
  radius: "12px"
  control: "7px"
  tag: "5px"
  bar: "2px"
spacing:
  actions: "12px"
  fields: "12px"
  panel: "20px"
  mobile: "16px"
components:
  button-primary:
    backgroundColor: "{colors.action}"
    textColor: "#ffffff"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "7px 16px"
  button-secondary:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.text}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "7px 16px"
  button-danger:
    backgroundColor: "#a81730"
    textColor: "#ffffff"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "7px 16px"
  field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
  tabs:
    textColor: "{colors.muted}"
    padding: "8px 12px"
  tag:
    backgroundColor: "#29334e"
    textColor: "#ccdaff"
    rounded: "{rounded.tag}"
    padding: "2px 8px"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.radius}"
    padding: "{spacing.panel}"
  competitor:
    textColor: "{colors.text}"
  points-bar:
    height: "9px"
    rounded: "{rounded.bar}"
---

# Design System: Racing League Management System

<!-- impeccable:design-map -->
Name: Racing League Management System
Colors: primary: red #ff3347; secondary: focus #6de4ff; neutral: bg #0e0f15; primary: action #d51831; secondary: team-0 #86dc72; secondary: team-1 #30dcc3; secondary: team-2 #bec7dc (+14 more in the sidecar)
Fonts: Exo (display, headline, title); Inter (body, label, button, column)
Type sizes: display 3.5rem, headline 2.25rem, title 1.25rem, body 1rem, label 0.9375rem, button 0.9375rem, column 0.75rem
Spacing: actions 12px, fields 12px, panel 20px, mobile 16px
Radius: radius 12px, control 7px, tag 5px, bar 2px
North Star: "Race broadcast"
Rules:
- The Team Color Rule. Use team ID modulo 10 for both the stripe and the points bar.
Don't:
- Don't rely on color alone to distinguish Completed from Finalized.
- Don't hide points or pit times behind a hover interaction.
- Don't replace the compact driver table with stacked records on phones.
Do:
- Do keep the season and the number of finalized rounds together on standings.
- Do keep the chart values accessible through View data.
- Do keep the 3px cyan outline visible inside scrolling tables.
Components (15): Navigation and tabs, Buttons, Fields, Status tags, Timing panels, Constructor points, Primary action, Secondary action, Finalization, Search, Race workspace, Race status, Timing panel, Driver identification, Constructor score
Full: .impeccable/design-full.md (local file, not in Git; read a section when you need its detail)

## Workspaces and record pages

Full list of pain points and features: [PRODUCT.md](PRODUCT.md).

- **Workbench:** a list of drivers on the left and the form for the chosen driver on the right. On phones the form comes first.
- **Steps:** numbered tabs for one race. Each step shows its progress as text.
- **Entry row:** position, team stripe, driver, team, then one value or status tag. The whole row is the link.
- **Facts:** label above value, in a grid at the top of a record page.
- **Record navigation:** record types and one search box, in the same place on every administration page.
- **Density:** controls are 40px and table rows 42px with a mouse, 44px and 46px on touch screens and below 992px. Panels have 20px padding and 16px between them, 16px and 12px on phones.
- **Rhythm:** 4px from a heading to its note, 12px to the content, 16px to the next group.
- **Emphasis:** only exceptions get a colored tag. A finished result is plain text. The selected row has a lighter fill and a full outline.
- **Columns:** text left, short numbers centered, money, points and the row action right.
- **Empty section:** one line of text. No table header and no search.
- Do show a search box only from 10 rows. The standings always keep theirs, because it highlights a team in the chart.
- Do link every driver, team, season and track name to its record. Don't show ID numbers.
- Do write race times as `1:12:58.489`.
- Do put Delete on the record itself. Don't repeat it in table rows.
- Do keep the values of a rejected form.
