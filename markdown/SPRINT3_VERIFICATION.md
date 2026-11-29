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
