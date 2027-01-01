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
    fontSize: "2.625rem"
    fontWeight: 850
    lineHeight: 1.05
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Exo, sans-serif"
    fontSize: "1.5rem"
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
  radius: "14px"
  control: "7px"
  tag: "5px"
  bar: "2px"
spacing:
  actions: "12px"
  fields: "20px"
  panel: "24px"
  mobile: "16px"
components:
  button-primary:
    backgroundColor: "{colors.action}"
    textColor: "#ffffff"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "9px 18px"
  button-secondary:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.text}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "9px 18px"
  button-danger:
    backgroundColor: "#a81730"
    textColor: "#ffffff"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "9px 18px"
  field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
  tabs:
    textColor: "{colors.muted}"
    padding: "10px 12px"
  tag:
    backgroundColor: "#29334e"
    textColor: "#ccdaff"
    rounded: "{rounded.tag}"
    padding: "4px 9px"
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
Type sizes: display 3.5rem, headline 2.625rem, title 1.5rem, body 1rem, label 0.9375rem, button 0.9375rem, column 0.75rem
Spacing: actions 12px, fields 20px, panel 24px, mobile 16px
Radius: radius 14px, control 7px, tag 5px, bar 2px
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
Full: .impeccable/design-full.md (read a section when you need its detail)
