# Sprint 2 testing completion and deployment handoff

November 21, 2026

I completed testing of the integrated CK Real Estate project on my PythonAnywhere
account, `gigson2`, and confirmed that the project worked. I used that account
as a testing environment. I have handed the implementation and deployment
instructions to Ethan Vincent, who is responsible for deploying the project to
the team's PythonAnywhere account, `ejvincent10`.

| Environment | Account | Status / owner |
| --- | --- | --- |
| Testing | gigson2 | Testing completed and confirmed by Twumasi Adomako |
| Project deployment | ejvincent10 | Public home/login verified November 22; Ethan owns the release record and protected workflow verification |

The tested application commit is `f126e06` on `twumasi-development`.
[PR #7](https://github.com/anabel-codes/ISQA8210-TermProject/pull/7) has been merged
into `main` as `f9eb1a4`, which includes the tested application commit. Ethan can
deploy that merged release. The project URL is
`https://ejvincent10.pythonanywhere.com/`. On November 22, 2026, I verified that
its public home and login pages returned HTTP 200 and served CK Real Estate.
I have not established the deployed commit or tested authenticated writes on
that account. Those release checks remain with Ethan.

## Work included in the handoff

I integrated the Django application, frontend and management workflows with
Cole Beiermann's database model. I completed the login, logout and add-listing
workflows, validation and access checks, along with the day/night photography,
confirmation dialogs and timed dashboard notifications. I prepared the setup
scripts and deployment guide so Ethan can configure the project account.

The recorded checks include 62 Django tests and nine JavaScript timer tests.
The original 55 Django tests passed on PythonAnywhere Python 3.13, as did the
seven later message and photography tests. Subsequent changes were checked
with the relevant tests and browser verification. Detailed outcomes are in
[SPRINT2_STATUS.md](SPRINT2_STATUS.md) and
[PHOTO_AND_FEEDBACK_REPORT.md](PHOTO_AND_FEEDBACK_REPORT.md).

I kept screenshots and QA files local in the ignored `docs/sprint2/` folder.
Passwords, server configuration, sessions and the test database are not included
in the Git handoff. Ethan will create the project account's configuration and
administrator credentials privately.

## Team responsibilities

I have kept contribution credit tied to the repository and blueprint. The roles
below describe how the team divides the work; they do not replace individual
contribution records or peer evaluations.

| Team member | Contribution or responsibility |
| --- | --- |
| Twumasi Adomako | Frontend design and implementation, application integration, testing on gigson2 and deployment preparation |
| Cole Beiermann | Data model and SQL reference integrated into the Django database mapping |
| Ethan Vincent | Deployment and verification on ejvincent10; final sprint Scrum Master |
| Anabel Diaz | Repository documentation and cost-benefit analysis; Sprint 3 listing price/status, hide/reactivate and activity-history changes |
| Gage Heithold | Sprint 2 Scrum Master, Gantt chart and product-owner coordination; Sprint 3 broker profile editor and public page |
| Jake Madison | Sprint 0 user descriptions and user stories; earlier application and deployment exploration |

## Ethan's next steps

1. Use the merged release on `main` and note the exact commit being deployed.
2. Follow [PYTHONANYWHERE.md](PYTHONANYWHERE.md) in the `ejvincent10` account.
   Use Ethan's Python 3.12 environment at `~/.virtualenvs/ck-real-estate` and
   the project checkout at `~/ck-real-estate`. The testing account's Python
   3.13 `.venv` and paths remain separate.
3. Create private project settings and administrator credentials, run migrations,
   seed lookup data, collect static assets and reload the project app.
4. Repeat the login, logout, add-listing, theme and notification checks on the
   project account. Record the deployed commit, URL and results in the status
   document once that verification is complete.

I have recorded the handoff and public-site check in the repository. Ethan's
deployed commit record and protected workflow verification remain outstanding.

## December 7 integrated release

I merged PRs #10, #11 and #12 into `main` at `6787719`, preserving Anabel's and Gage's original commits alongside my corrections and the US-04 photo workflow. I deployed that revision to the gigson2 test account on Python 3.13.1. All 183 Django tests passed there in 97.948 seconds, and seven deployment-helper tests passed. Configuration and migration checks were clean; I collected the static assets and reloaded the application.

Before updating the checkout, I verified the SQLite backup at `/home/gigson2/ISQA8210-TermProject/db.backup.integration-20261207T232026Z.sqlite3` and the media archive at `/home/gigson2/ck-media-before-integration-20261207.tgz`. SQLite reported integrity ok before and after testing, with zero listings and zero photos before browser acceptance work. Test data and credentials stay in the testing environment.

I checked the public day/night landing page, empty browse page, unavailable-listing page and mobile About the Broker navigation. Carlos's normal login opens All listings. The Add Listing form blocks a save without four images, the empty profile form shows field errors, and Activity attributes the login to Carlos. Positive browser uploads and the remaining listing changes are still being checked; the local automated suite covers them.

I selected real Gamble House photographs and its archived first-floor plan for a clearly labeled demonstration listing. Sources and license details are retained locally with the images. These assets do not identify a home represented by CK Real Estate.

Ethan remains the Sprint 3 Scrum Master and deploys the reviewed release to `ejvincent10`. He must back up that account's database and media before deployment, use its Python 3.12 environment, and repeat protected browser checks there. I have not changed the production account. Featured selection, Local Area, inquiry retention/email delivery, the monthly report and the remaining course deliverables keep their existing acceptance requirements.

## December 10 hosted integration

I pushed `twumasi-development` and merged PR #13 into `main` at `fd3421f`. I then updated gigson2 from that exact revision after creating these backups outside the checkout:

- `/home/gigson2/ck-db-before-dec10-20261210T070208Z.sqlite3`
- `/home/gigson2/ck-media-before-dec10-20261210T070208Z.tgz`

The inquiry recovery migration applied successfully. All 254 hosted Django tests passed in 126.475 seconds, and all seven deployment-helper tests passed in 0.120 seconds. Configuration and migration checks were clean. SQLite reported integrity ok. The test site now has four labeled fictional listings and 16 stored real images. I collected static files and reloaded the app. Node is unavailable in this account; the 12 JavaScript tests passed locally.

In hosted Chrome, I checked featured-selection cancellation and confirmed save, its public landing-page result and Carlos's activity record. I checked the monthly report with zero rows, the protected recovery page, the four-image public gallery and the phone menu at 390 pixels. Local Area opens and the menu closes. The site is renewed through January 10, 2027.

The normal Windows picker completed both creation and replacement locally. The hosted replacement form loads, but native browser-window capture became unavailable before I could attach its files; I have not claimed a successful hosted browser upload. Automated upload validation and rollback tests pass on gigson2.

Local Brevo inbox delivery passed for both contact forms. Hosted Brevo key entry, real hosted inbox receipt and a hosted recovery/resend check remain open. Ethan retains production configuration and deployment to ejvincent10. I have not changed production.

## December 10 UI restoration: local verification

I restored the prototype’s in-scope presentation around the integrated application. Property pages now have photo thumbnails, a lightbox, labels/counts, full-size image links, keyboard navigation, a facts strip, copy-details and a phone inquiry shortcut. Images use contain sizing so floor plans remain uncropped. The original inquiry forms, validations and recovery flow remain in place.

I added real-photo About/Local Area banners, breadcrumbs, category-jump links, responsive resource rows, a paired About contact section and browse/contact calls to action. The home teaser uses active Local Area records only. Footer links connect the existing pages. I kept the approved real-photograph direction and did not add scheduling, newsletters, maps, pointers or the removed dashboard.

The report now has month navigation, summary counts, comparison bars and a daily chart with a table alternative. These use the existing completed-search data, including zero rows; no abandoned-search count is invented. Admin Local Area has category filtering and a public-page link. I fixed preview-photo containment, consistent select/category controls and outdated Add Listing guidance.

All 257 Django tests passed locally in 38.228 seconds, as did 12 JavaScript tests and seven deployment-helper tests. Configuration and migration checks were clean. I checked desktop and 390-pixel layouts, light/dark pages, the gallery’s fourth-image floor plan, arrow wraparound, Escape close, the phone contact action and form errors, preview metadata, report month navigation/columns, category filtering and home teaser content. The report and phone property page had no horizontal page overflow. Native touch swiping was not separately exercised in this browser run.

The broker portrait and office hours still need approved content. I left their existing placeholders rather than inventing those details. The earlier real-email hosted checks passed on fd3421f. I will verify this UI revision on gigson2 after merge; Ethan retains production deployment.


## December 10 admin page refinement

I aligned Activity, Search report, Add Entry, Inquiry recovery and Profile with the existing CK admin style. Filters now use labeled, themed dropdown menus with keyboard support. Activity has date-range fields and server-side sorting; its selected page size matches the displayed rows. Recovery has status/search filters, stable sorting, clear delivery badges and readable message cards. I added sortable report/category columns, aligned month controls and mobile export actions, improved the profile editor width and file control, and replaced the category-removal browser prompt with the shared confirmation dialog. I preserved Anabel’s activity history, Cole’s Local Area editor and Gage’s broker profile behavior.

All 260 Django tests passed locally with the normal password settings, alongside 12 JavaScript and seven deployment-helper tests. Configuration and migration checks passed. I checked desktop and 390-pixel phone layouts, light/dark menus, custom date fields, sorting, the category-removal cancellation and the report toolbar. No database migration is required. Hosted verification of this refinement follows the merge. Ethan retains production deployment to ejvincent10.
