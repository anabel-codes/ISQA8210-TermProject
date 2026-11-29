# Sprint 2 corrections and Sprint 3 verification

I reviewed the changes on `twumasi-development` on November 29, 2026. I kept the course test records and browser screenshots local in `docs/sprint3/`, as requested.

## Changes I checked

The Add Listing form accepts a city instead of assuming Omaha. Both the browser and server validate it. Migration `0003_remove_map_pin` removes latitude and longitude. The form no longer loads the map. Login goes to All listings, and `/manage/` redirects there.

Listing cards open the new details page. It displays the listing fields and all available property photographs. Missing and deactivated listings return a friendly 404 page. The landing page links to the featured home's details when an active listing has been selected. The shared menu includes the broker's name and an About section link.

## Local results

I ran 90 Django tests, nine notification timer tests and seven deployment-helper tests; all passed. Django's configuration check passed, and the migration check found no missing migrations. JavaScript syntax and diff checks passed.

In Chrome, I checked the details page in both themes and at a 390-pixel phone width. All four fixture images loaded, and the page had no horizontal overflow. The mobile Listings menu opened and navigated to the browse page. The $300,000 to $350,000 filter included $300,000 and $349,999, excluded $350,000 and hidden listings, and displayed two matches in the isolated fixture database.

For US-03, I checked empty-field messages, the editable City field, the publish confirmation and a saved Millard listing on the public site. Automated tests separately cover missing required fields saving nothing, administrator attribution, Available status, audit recording, city validation and Papillion/La Vista values. I backed up the local database before applying migration 0003.

## Dependencies still open

- US-04 must provide the photograph upload workflow. The details page supports four stored photographs; fixture images verify rendering, not upload completion.
- US-15 must provide administrator selection of the featured property. I used a flag in the isolated QA database to check US-13; I did not add a selection interface outside my assigned stories.
- US-14 still needs the Local Area page from US-23. The current About link opens the landing-page section; acceptance of that interim destination remains open pending the broker profile in US-17.
- `office@ckrealestate.example` is a labeled demonstration address. It does not create a working mailbox. The team must choose and configure the real address before accepting email delivery.
- The Gantt owner still needs to record my 25 application development hours and ensure every member has an assigned task. I have not marked that task complete.

## Hosting and review

`gigson2.pythonanywhere.com` is the test environment. Before updating it, I verified its clean checkout and created `db.before-sprint3-20261129-214355.sqlite3`; SQLite reported `integrity ok`. The database contained zero listings at that point. Hosted migration and browser results will be recorded after deployment.

Ethan owns the project deployment to `ejvincent10`. These changes remain subject to teammate review before merging into `main`; testing on gigson2 does not establish production acceptance.
