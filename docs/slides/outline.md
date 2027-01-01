# Slide outline

10 to 15 minutes, then questions. Numbers come from the final report and `docs/test_results.md`.

| # | Slide | Main point | Show | Min |
| --- | --- | --- | --- | --- |
| 1 | Title and team | RLMS, group maxVinStappen | names and roles | 0.5 |
| 2 | Problem | One penalty changes the order, the points and the next race | the five points of report section 1.2 | 1 |
| 3 | ERD | 14 tables around seasons, races, drivers and teams | `docs/report/figures/erd.svg` | 1 |
| 4 | Normalization | 3NF with one exception: `driver_ban.status` repeats `served_on`, and a `CHECK` keeps them consistent | report section 2.3 | 1 |
| 5 | Rules in the database | 3 procedures and 27 triggers hold for every client | ban trigger, report section 3.5 | 1.5 |
| 6 | Security and audit | One MySQL account per role; the log cannot be changed | report Table 5.2 | 1 |
| 7 | Performance | Composite indexes on 712,279 laps | report Table 4.2, from Khanh | 1 |
| 8 | Testing | 30 rule tests, 89 web tests, 29 permission checks | defect D1 as the example | 1 |
| 9 | Live demo | From a penalty to a ban to a locked race | steps below | 4 |
| 10 | Limits and next steps | HTTP only, no appeals, one open permission gap | report section 7.3 | 0.5 |

## Live demo, application part

Reset the demo data first, see `db/demo/README.md`.

1. **Steward.** Race control shows round 9. Open Penalties and choose Cao Minh Khoa, who has 10 points. Type 2 points: the page warns about the ban. Record the penalty.
2. Open round 10. The driver is marked as banned in the entry list.
3. Return to round 9, step 3. Check the list, then finalize. The results are locked.
4. **Public.** The standings include round 9.
5. **Admin.** Search "Khoa". The driver page shows the penalty and the coming ban. Add a second contract: it is rejected and the form keeps its values. The overview shows who changed what.
6. **Manager.** Show the budget of one team, then open `/admin/drivers`: error 403.

If the demo fails, use the screenshots in `docs/evidence/tam/website/`.
