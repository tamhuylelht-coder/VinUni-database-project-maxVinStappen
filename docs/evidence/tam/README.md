# Test evidence

Screenshots of the test runs and of the website. Every check shown here passed. The images listed here are in `before-redesign/` and were taken before the steward and administrator pages were redesigned. The images of the new pages are in `website/` and are listed in [docs/test_results.md](../../test_results.md).

The web screenshots use the demo data. The `T` screenshots include the records added during those tests.

## Test runs

| Image | What it tests | Result shown |
|---|---|---|
| [01-db-tests.png](before-redesign/01-db-tests.png) | Database rules T1-T19 (`db/tests/`) | **Pass.** 30 passed, including every case of T14-T19. |
| [02-web-tests.png](before-redesign/02-web-tests.png) | Login, role access, manager isolation and CSRF (`tests/tam/`) | **Pass.** 56 passed. The image shows the last part of the list. |

## Login and access

| Image | What it tests | Result shown |
|---|---|---|
| [03-wrong-password.png](before-redesign/03-wrong-password.png) | Sign-in with a wrong password | **Pass.** "Invalid username or password", and the visitor stays signed out. |
| [04-role-forbidden.png](before-redesign/04-role-forbidden.png) | A manager opens the admin page that edits team 5 (`/admin/teams/5/edit`) | **Pass.** The page answers "Forbidden". |
| [05-other-team-refused.png](before-redesign/05-other-team-refused.png) | A manager adds another team's ID to the address (`/manager?team_id=6`) | **Pass.** The ID is ignored. The page still shows Cobalt Works, the manager's own team. |

## Pages by role

| Image | What it tests | Result shown |
|---|---|---|
| [06-public-screen.png](before-redesign/06-public-screen.png) | The public account | **Pass.** It sees the standings and race calendar, with no management menus. |
| [07a-steward-finalized-race-results.png](before-redesign/07a-steward-finalized-race-results.png) | Results of a finalized race | **Pass.** The results are listed, with no form to add or change one. |
| [07b-steward-finalized-race-penalties.png](before-redesign/07b-steward-finalized-race-penalties.png) | Penalties of a finalized race | **Pass.** The decision is listed, with no penalty form and no "Finalize race" button. |
| [08a-steward-completed-race-results.png](before-redesign/08a-steward-completed-race-results.png) | Results of a completed race that is not finalized | **Pass.** The result form is available. |
| [08b-steward-completed-race-penalties.png](before-redesign/08b-steward-completed-race-penalties.png) | Penalties of a completed race that is not finalized | **Pass.** The penalty form and "Finalize race" button are available. |

## Database rules on the website

| Image | What it tests | Result shown |
|---|---|---|
| [T1-overlap-contract-refused.png](before-redesign/T1-overlap-contract-refused.png) | T1: a second contract for a driver in the same period | **Pass.** Refused: "This driver already has a contract in that period". |
| [T2-third-driver-refused.png](before-redesign/T2-third-driver-refused.png) | T2: a third race driver in one team | **Pass.** Refused: "This team already has two race drivers in that period". |
| [T4a_repeated-round-refused.png](before-redesign/T4a_repeated-round-refused.png) | T4: a round number used twice in a season | **Pass.** Refused: "This round number is already used". |
| [T4b-repeated-track-refused.png](before-redesign/T4b-repeated-track-refused.png) | T4: a track used twice in a season | **Pass.** Refused: "This track is already used this season". |
| [T4c-repeated-date-refused.png](before-redesign/T4c-repeated-date-refused.png) | T4: two races on one date | **Pass.** Refused: "There is already a race on this date". |
| [T5-driver-banned.png](before-redesign/T5-driver-banned.png) | T5: a driver reaches 12 penalty points | **Pass.** "Penalty recorded · Banned from race 30". |
| [T6-banned-driver-refused.png](before-redesign/T6-banned-driver-refused.png) | T6: a result for the banned driver in race 30 | **Pass.** Refused: "This driver is banned from this race". No result is listed. |
| [T8a-driver-order-before.png](before-redesign/T8a-driver-order-before.png) | T8: finishing order before the time penalty | Pavel Dorn is 1st (4,351,988 ms) and Kenji Morita is 2nd (4,371,386 ms). |
| [T8b-penalty-record.png](before-redesign/T8b-penalty-record.png) | T8: the penalty | Pavel Dorn receives 20 seconds. |
| [T8c-driver-order-after.png](before-redesign/T8c-driver-order-after.png) | T8: finishing order after the time penalty | **Pass.** Pavel Dorn's time is 4,371,988 ms, so they drop to 2nd and Kenji Morita moves to 1st. |
| [T11a-standing-before.png](before-redesign/T11a-standing-before.png) | T11: constructor points before the extra expense | The chart shows Cobalt Works 5th, ahead of Ember Motorsport. |
| [T11b-cost-cap-reduction.png](before-redesign/T11b-cost-cap-reduction.png) | T11: spending less than 5% over the cap | **Pass.** Cobalt Works spent 136,044,273 of 135,000,000: "Minor", 10 points deducted. |
| [T11c-constructor-standing-after.png](before-redesign/T11c-constructor-standing-after.png) | T11: constructor standings after the deduction | **Pass.** Cobalt Works has 25 points after a deduction of 10, and is 6th. |
| [T12-audit-log.png](before-redesign/T12-audit-log.png) | T12: changes to expenses are logged | **Pass.** Two inserts and one delete are listed with time, user, account and record. |
