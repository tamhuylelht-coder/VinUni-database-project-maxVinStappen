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

## Overview

**Creative North Star: "Race broadcast"**

Read the standings like a timing board. Start with the position, follow the driver and team across the row, then compare totals down the right edge. The same team colors connect that row to the constructor chart.

The championship header pairs a two-line title with a 2D side view of a generic racing car without team, brand or sponsor marks. A red gradient behind the car separates its white and red bodywork from the page. Working pages keep the slanted heading and put filters or actions alongside it.

**Key Characteristics**

- Dark panels with thin dividers
- Italic headings and upright tabular figures
- Matching team stripes and chart bars

## Colors

- **Race red** marks the logo, current navigation and checked controls. The deeper action red carries white button text.
- **Carbon and graphite** separate the page, panels and highlighted rows. Use the darker field tone for inputs and column headings, fine lines between records and stronger edges around controls.
- **White and cool gray** distinguish scores and names from team names, labels and explanatory text. Cyan marks keyboard focus and link hover.
- **Team colors** distinguish competitors across standings and timing charts. The cap chart uses two fixed series colors for spending and the limit.

**The Team Color Rule.** Use team ID modulo 10 for both the stripe and the points bar. Sorting or filtering must leave that color unchanged.

## Typography

Load local Exo 2 italic under the family name Exo for headings, ranks and summary figures. Use Inter for body copy, controls and data. Tabular digits keep columns aligned as values change.

- **Display** sets the championship title in uppercase. Its width caps at 9.5em.
- **Headline and title** distinguish the working page from each panel. Both use uppercase and balanced wrapping.
- **Body and label** keep instructions and inputs upright. In driver rows, the name uses weight 650 and the team sits below at 0.8125rem.
- **Column** labels use spaced capitals. Center rank and wins, then right-align points and monetary totals.

## Layout

Center content at 88% width up to 1320px. The driver table and timing charts share a 1.43fr / 1fr grid with a 16px gutter. The constructor table spans both columns. Paired work panels split evenly. Form columns fit as many 240px fields as space permits.

| Maximum width | Change |
| --- | --- |
| 1240px | Widen content to 92%, use 1.35fr / 1fr. |
| 991px | Collapse navigation and stack panels. Show drivers, constructor points, constructors and pit times in that order. |
| 740px | Use 16px page margins, full-width search and one form column. Place the car below the season controls and cap it at 470px. Fold wide records into labeled rows and keep calendar actions next to the race. |
| 380px | Reduce the championship title to 2rem and underline the active driver sort. |

## Elevation & Depth

Panels sit flat against the page. Hover, focus within a row and matching team selections use a lighter surface. The active race filter uses an inset red line (`inset 0 -3px var(--red)`). Navigation and tabs use a matching underline.

Use the 180ms transition for control feedback. Points and pit charts render immediately. Only the cap chart animates in (260ms). Respect reduced motion across CSS and charts.

## Shapes

Panel corners are the roundest. Controls, tags and bar ends use progressively tighter curves. The team stripe leans left by 9 degrees and measures 5px wide on desktop and 4px on phones. A 1px border separates panels and rows.

## Components

- **Navigation and tabs** use muted links with a white current label and red underline. Mark the current destination with `aria-current` and the selected filter with `aria-pressed`.
- **Buttons** use red for primary submissions, deeper red for finalization and graphite for secondary actions. Hover changes the fill and edge. A press moves the button down 1px. Disabled buttons use 60% opacity and pending submissions show a wait cursor.
- **Fields** use visible labels or an accessible name for compact controls. Keep fields and buttons 40px tall with a mouse and at least 44px on touch screens and below 992px. Lighten the field edge on hover and show a cyan outline on focus. Show submission feedback in an alert above the heading.
- **Status tags** pair text with blue by default, amber for completed races, green for finalized races and rose for disqualification. Keep these distinctions when records fold on mobile.
- **Timing panels** pair a heading with search. Sort the full filtered result before showing pages of 25 records. Keep the active column direction available through `aria-sort`. Distinguish an empty season from a search with no matches.
- **Constructor points** show the team and score above each horizontal bar. Hovering a row or narrowing a focused search to one record highlights the matching team and dims other bars. Pit times include the unit in each value.

## Do's and Don'ts

### Do:

- **Do** keep the season and the number of finalized rounds together on standings.
- **Do** keep the chart values accessible through View data.
- **Do** keep the 3px cyan outline visible inside scrolling tables.

### Don't:

- **Don't** rely on color alone to distinguish Completed from Finalized.
- **Don't** hide points or pit times behind a hover interaction.
- **Don't** replace the compact driver table with stacked records on phones.
