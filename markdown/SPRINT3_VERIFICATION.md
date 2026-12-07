# Sprint 2 corrections and Sprint 3 verification

I reviewed the changes on `twumasi-development` on November 29, 2026. I kept the course test records and browser screenshots local in `docs/sprint3/`, as requested.

## Changes I checked

The Add Listing form accepts a city instead of assuming Omaha. Both the browser and server validate it. Migration `0003_remove_map_pin` removes latitude and longitude. The form no longer loads the map. Login goes to All listings, and `/manage/` redirects there.

Listing cards open the new details page. It displays the listing fields and all available property photographs. Missing and deactivated listings return a friendly 404 page. The landing page links to the featured home's details when an active listing has been selected. The shared menu includes the broker's name and an About section link.

## Local results

I ran 94 Django tests, nine notification timer tests and seven deployment-helper tests; all passed. Django's configuration check passed, and the migration check found no missing migrations. JavaScript syntax and diff checks passed.

In Chrome, I checked the details page in both themes and at a 390-pixel phone width. All four fixture images loaded, and the page had no horizontal overflow. The mobile Listings menu opened and navigated to the browse page. The $300,000 to $350,000 filter included $300,000 and $349,999, excluded $350,000 and hidden listings, and displayed two matches in the isolated fixture database.

For US-03, I checked empty-field messages, the editable City field, the publish confirmation and a saved Millard listing on the public site. Automated tests separately cover missing required fields saving nothing, administrator attribution, Available status, audit recording, city validation and Papillion/La Vista values. I backed up the local database before applying migration 0003.

I filled the course's original test-case layout in `docs/sprint3/US03_Course_Test_Case.docx`. I rendered and inspected the one-page record using installed Word; the bundled renderer could not run because LibreOffice is unavailable. The source template and all package parts outside the edited document content remain unchanged. The record distinguishes the local pass from the pending hosted browser sign-in check.

Trello's US-12 checklist also required search logging. I added it through the existing `SearchLog` table: a submitted Show homes search with a valid filter is recorded after the results page renders. Unfiltered visits, invalid-only submissions and ordinary filter links do not create completed-search rows. Four automated checks pass. One browser submission produced one completed row with the selected price band in the isolated database.

## Dependencies still open

- US-04 must provide the photograph upload workflow. The details page supports four stored photographs; fixture images verify rendering, not upload completion.
- US-15 must provide administrator selection of the featured property. I used a flag in the isolated QA database to check US-13; I did not add a selection interface outside my assigned stories.
- US-14 still needs the Local Area page from US-23. The current About link opens the landing-page section; acceptance of that interim destination remains open pending the broker profile in US-17.
- `office@ckrealestate.example` is a labeled demonstration address. It does not create a working mailbox. The team must choose and configure the real address before accepting email delivery.
- The Gantt owner still needs to record my 25 application development hours and ensure every member has an assigned task. I have not marked that task complete.
- Cole's reference SQL already includes City and has no map coordinates. Its missing features field still needs alignment with the Django model; I have not marked Cole's ERD/SQL follow-up complete.

## Hosting and review

`gigson2.pythonanywhere.com` is the test environment. Before updating it, I verified its clean checkout and created `db.before-sprint3-20261129-214355.sqlite3`; SQLite reported `integrity ok`. The database contained zero listings at that point. I deployed commit `606aa44`, applied migration 0003, ran Django's configuration check, collected static files and reloaded the app. All 90 tests in that revision passed on Python 3.13 in 61.756 seconds. I then deployed `baa26fe` and ran all 11 focused acceptance tests, including the four new logging checks; they passed in 0.198 seconds. Django's check passed again and all three listing migrations are applied. SQLite still reports `integrity ok`; City is present, both map columns are absent, and the listing count remains zero. The local database also retained its 11 pre-migration listings and passed its integrity check.

In the hosted Chrome browser, I checked the empty browse page and the collapsed mobile menu, verified the broker name and demo address, and confirmed that Show homes includes its completed-search marker. The landing page loads without a selected featured home. Protected browser acceptance still requires the user's administrator sign-in; I have not claimed that step passed.

I updated the Trello implementation checklists and moved US-05, US-12 and US-13 to Review / Test alongside US-06. US-14 is In Progress with its missing destinations recorded. US-03 is in Review / Test with its old completion marker removed. The fixes card records the backup and local course-template retest; its final hosted acceptance and handoff items remain open until verified. I preserved other team members' cards and the Gantt owner's assignment.

Ethan owns the project deployment to `ejvincent10`. These changes remain subject to teammate review before merging into `main`; testing on gigson2 does not establish production acceptance.

I opened [draft PR 10](https://github.com/anabel-codes/ISQA8210-TermProject/pull/10) for the review handoff. It remains a draft until the final verification is recorded.

## December 7 integration review

I reviewed Twumasi's PR #10, Anabel's PR #12 at `2e2f62c`, and Gage's PR #11 at `61790c8`. I reused the supplied bundle's conflict resolutions, checked the combined behavior and added the US-04 photo commit `dc0c71c`. This retains each contributor's original commits. The inquiry-form commits in the bundle are excluded pending the email-only versus failed-inquiry retention decision.

I fixed two photo defects: an administrator could publish without photos, and a truncated JPEG could pass verification before failing during resizing. Publishing now requires four fully decoded JPEG/PNG files and four descriptions. New file writes are tracked and removed if a storage, database or audit operation fails. Replacement retains the previous photo rows and files until a successful commit. Regression tests cover damaged uploads and failures during storage and audit recording.

All 183 Django tests, 12 JavaScript tests and seven deployment-helper tests passed locally. Django's configuration and migration checks passed. In the isolated Chrome test database, I checked missing-photo messages, a price change, Sold status with its date, hiding and reactivation, four stored public photographs, administrator attribution in activity history, profile editing and the public About the Broker page. I did not change the regular local database during these browser tests.

The Chrome extension currently blocks file uploads because its file-URL permission is disabled. Actual uploads and rollback behavior passed automated server tests; the positive browser upload check remains open. PythonAnywhere is signed out, so deployment and hosted verification await private sign-in to gigson2. I have not changed either hosted site during this review. Ethan retains production deployment to `ejvincent10`.

US-14 still needs Local Area, US-13 still needs US-15's selection interface, and email delivery remains unverified. The five course test records, actual-hours Gantt, burndown, sprint/project retrospectives, cost-benefit review and final presentation need their owners' final checks before Friday, December 11. I have verified the existing US-03 record, but have not verified that the other four required story records are complete.

## December 7 hosted results

I merged PRs #10, #11 and #12 into `main` at `6787719` and synchronized `twumasi-development`. I then deployed that revision to gigson2 on Python 3.13.1. All 183 Django tests passed in 97.948 seconds with exit status 0, and all seven deployment-helper tests passed in 0.151 seconds. Configuration and migration checks were clean. I collected static assets and reloaded the web app.

Before the update, I created `db.backup.integration-20261207T232026Z.sqlite3` in the test checkout and `/home/gigson2/ck-media-before-integration-20261207.tgz`. I verified the configured database and backup using the model's `LISTING` and `LISTING_PHOTO` table names. SQLite reported integrity ok before and after the test run. Listing and photo counts remained zero before browser acceptance work. The earlier November backup remains untouched.

In the hosted Chrome browser, I checked the day/night landing images, the empty browse page, the friendly unavailable-listing page and the mobile link to About the Broker. Carlos's normal login opens All listings, and Activity attributes that login to him. I entered a fictional Millard listing and verified that Save listing reports the four missing images instead of publishing. I also checked required-field errors on the protected broker profile form. The public profile still needs its real bio and office details.

At the owner's request, I downloaded three real Jim Heaphy photographs of the Gamble House and an archived first-floor plan of the same house. I verified the source records, file types and sizes, and inspected the exterior and plan. All four original JPEGs are under 5 MB. The set is local in `docs/sprint3/real-photo-demo/`, with source/license notes and a SHA-256 manifest. I prepared a demonstration listing with explicit reference-image credits and a disclaimer that the fictional Millard listing is not the Gamble House.

The final positive browser upload and subsequent hosted price/status/hide/reactivate checks remain open. Chrome's automated upload helper requires its local-file permission, and the native picker could not attach files through automation. I have requested a temporary permission change or manual file selection; I have not enabled that permission. Automated photo upload, resizing, rollback and listing-management tests passed on both machines. I have not marked the corresponding hosted browser acceptance complete or changed Ethan's production account.
