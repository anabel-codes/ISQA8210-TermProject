# December 10 product release

I integrated Cole's Local Area and featured-property work with the existing inquiry, monthly-report and demonstration-data commits on my local `twumasi-development` branch. I resolved `reports/views.py` and `templates/base_admin.html`, retaining the activity log, monthly report and both navigation additions. Anabel's listing-management changes and Gage's broker-profile work remain included.

## Current scope

I confirmed on December 9 that the map and pointer are excluded. This replaces the map requirements in the November 13 blueprint and older mockups. City stays editable when a listing is created; latitude and longitude remain removed.

I chose to retain failed inquiries for recovery. This replaces the older email-only/no-storage decision for failed deliveries. Successful first deliveries are emailed without creating a recovery record. Failed inquiries are kept in `FailedInquiry`, visible only to administrators at `/manage/inquiries/`. Retried messages are marked sent, attributed to the administrator and recorded in the activity log. A successful retry cannot be submitted again through the recovery action. Visitor messages and email addresses are excluded from failure logs.

The project office inbox is `ckestate.b@gmail.com`. On December 10, I changed outgoing delivery to Brevo’s HTTPS API. The website uses a private Brevo API key; it does not use the Gmail password or a Google app password. The receiving inbox’s sign-in security is separate.

## Product changes

- Featured selection and removal require an administrator session, POST and CSRF protection. Selection accepts only active Available homes. Switching the featured home updates both records and the activity log in one transaction. Unchanged selections do not duplicate audit events.
- Desktop and phone navigation include Home, Listings, About the Broker and Local Area, with the broker's name. I verified the phone menu at 390 pixels and checked that selecting Local Area closes the menu and opens its page.
- Both inquiry forms send office email with the visitor's Reply-To address. Failed deliveries can be reviewed and resent through a themed confirmation.
- The month selector and report include completed searches only, with every lookup/price band, zero counts, daily totals, CSV and print. No map is expected.
- Four real demo photo/plan sets are included under `seed/demo_photos/`. Their source links and reuse terms are in the manifest and public photo credits. The addresses are fictional and the interiors/plans may show different properties.
- Numbered upload slots show selected-file previews. Replacing photos asks for confirmation. The admin listing table now uses the stored cover photo when one exists.
- `seed_demo_site` prepares labeled sample office information and Local Area resources without overwriting existing content. The sample phone/address are demonstration details. A broker portrait still requires an approved photograph.

## Local validation

I ran 241 Django tests: all passed in 32.141 seconds. The 12 JavaScript tests and seven deployment-helper tests passed. Django checks are clean and the migration-drift check found no missing migrations.

On December 10, all 253 Django tests passed in 32.796 seconds after I added Brevo delivery and private configuration. The new provider tests use simulated HTTP responses. I then added safe HTML formatting after checking actual delivery. The final local run passed all 254 Django tests in 40.877 seconds. I also fixed a Windows test cleanup issue by explicitly closing the Django image-file wrapper.

I verified featured selection and cancellation, the report page, the public four-photo gallery, phone navigation, dark theme and image loading in Chrome. I backed up the local database before migrating and preserved the existing 11 sample listings. Four new sample listings added 16 stored photos.

On December 10, I completed four-photo replacement through the normal Windows file picker in Chrome, including cancellation and confirmed save. I published the fictional 9001 QA Demo Lane listing in Millard and verified its four images and descriptions on the public details page. No extension permission change was needed.

The Brevo account and sender are verified. After private local configuration and a server restart, I received the test email, listing inquiry and general inquiry in the project Gmail inbox. I checked Reply-To, visitor email, message text and the property link. An additional formatting test confirmed that angle-bracketed visitor text displays safely as text. Hosted delivery still needs its own private configuration and inbox checks.

## Review and deployment sequence

I handle code review, the pull request, merging and gigson2 testing. Ethan deploys the verified release to `ejvincent10` from `main`. I will finish local acceptance before pushing this release to my branch.

Before either hosted migration, back up `db.sqlite3` and uploaded media. The new `inquiries/0001_initial` migration adds recovery storage. It does not remove listing data. The existing coordinate-removal migration remains part of the history.

On the test site, apply migrations, collect static files, run the full suite and reload. Load the sample listings/profile/resources only in the agreed demonstration environment. Preserve existing production data; Ethan must review any proposed sample load separately.

To configure Brevo privately after migrations, run `python manage.py configure_brevo --address ckestate.b@gmail.com` in an interactive terminal. First verify that sending address in Brevo and create an API key. The command hides the key, writes the ignored `.env` and synchronizes the profile email. Use `--sender` if Brevo requires a different verified sending address. Restart the local server or reload the hosted app afterward. Verify a listing inquiry and a general inquiry in the office inbox; a console email or an API acceptance receipt is insufficient. If sending fails, verify the recovery page and a successful retry after restoring email.

The Brevo backend uses HTTPS with a ten-second timeout and requires a 201 response containing a message ID. It preserves the visitor’s Reply-To and reports failures without logging the API key or provider response body. It does not automatically retry an uncertain request. Brevo setup needs no additional Python packages.

I renewed gigson2 on December 10; its Web tab now shows January 10, 2027 as the next expiry. Production deployment and its final smoke test remain Ethan's responsibility.

## December 10 UI restoration: local verification

I restored the prototype’s in-scope presentation around the integrated application. Property pages now have photo thumbnails, a lightbox, labels/counts, full-size image links, keyboard navigation, a facts strip, copy-details and a phone inquiry shortcut. Images use contain sizing so floor plans remain uncropped. The original inquiry forms, validations and recovery flow remain in place.

I added real-photo About/Local Area banners, breadcrumbs, category-jump links, responsive resource rows, a paired About contact section and browse/contact calls to action. The home teaser uses active Local Area records only. Footer links connect the existing pages. I kept the approved real-photograph direction and did not add scheduling, newsletters, maps, pointers or the removed dashboard.

The report now has month navigation, summary counts, comparison bars and a daily chart with a table alternative. These use the existing completed-search data, including zero rows; no abandoned-search count is invented. Admin Local Area has category filtering and a public-page link. I fixed preview-photo containment, consistent select/category controls and outdated Add Listing guidance.

All 257 Django tests passed locally in 38.228 seconds, as did 12 JavaScript tests and seven deployment-helper tests. Configuration and migration checks were clean. I checked desktop and 390-pixel layouts, light/dark pages, the gallery’s fourth-image floor plan, arrow wraparound, Escape close, the phone contact action and form errors, preview metadata, report month navigation/columns, category filtering and home teaser content. The report and phone property page had no horizontal page overflow. Native touch swiping was not separately exercised in this browser run.

The broker portrait and office hours still need approved content. I left their existing placeholders rather than inventing those details. The earlier real-email hosted checks passed on fd3421f. I will verify this UI revision on gigson2 after merge; Ethan retains production deployment.

### Home-page slider follow-up

I reproduced the card-photo bug: the card-wide listing link intercepted a second-photo click and opened the details page. I raised the independently interactive photo area above that link, restored direct photo links and enlarged the dot hit areas. On the local home page, photo controls and left/right keys change the active image without navigation; clicking a photo still opens its listing. This fix applies to the shared home/browse listing cards. It adds no autoplay or new data behavior.
