# CK Real Estate

This is a website for broker Carlos Kosala's office in Omaha. Visitors browse homes for sale, and Carlos and his office administrator Janet manage the listings.

The project was built by Team 3 for ISQA 8210 Management of Software Development at the University of Nebraska at Omaha in Fall 2026. The site runs on Django 5.2 with Python 3.12 and is hosted on PythonAnywhere.

## Live links

| What | Address |
| --- | --- |
| Live site | https://ejvincent10.pythonanywhere.com/ |
| Admin log in | https://ejvincent10.pythonanywhere.com/manage/ |
| Testing site | https://gigson2.pythonanywhere.com/ |
| Kanban board (Trello) | https://trello.com/b/pak3uqXw/ck-real-estate-kanban |

The administrator accounts are shared privately. Ask the team if you need one. New work is checked on the testing site first, then deployed to the live site from `main`.

## Project status

| Sprint | Stories | Status |
| --- | --- | --- |
| Sprint 2 (Nov 2 to Nov 23) | US-01 Log in, US-02 Log out, US-03 Add a listing | Original release deployed Nov 21. US-03 reopened in Review / Test after the evaluation |
| Sprint 2 stretch | US-05 Browse all listings | Review / Test. Photo uploads depend on US-04; the course test record and project-site performance check remain open |
| Sprint 2 fixes | Editable City, map pin and database coordinates removed, dashboard removed | Merged and deployed to gigson2 after a verified database backup. Editable City and direct login verified on gigson2; the new four-photo Millard listing passed locally on December 10 |
| Sprint 3 integration | Listing details, filters, photos, price/status changes, reactivation, activity history and broker profile | Merged to main at `6787719` and deployed to gigson2; 183 hosted tests pass. Final photo-upload browser verification remains open |
| Sprint 3 navigation | US-14 Site menu | Home, Listings, About the Broker and Local Area are connected on desktop and phone in this branch |
| December 10 integration | Protected featured selection, inquiries/recovery, monthly report, Local Area and real demo photos | Merged at `fd3421f` and tested on gigson2: 254 Django tests pass; real email delivery and recovery verified |
| December 10 UI restoration | Property gallery, mobile contact action, About/Local Area layouts, report charts and admin controls | Public and admin UI verified on gigson2 at `d438a7c`; 260 Django tests passed locally and hosted |

The approved homepage polish adds four credited Omaha-area photographs, uploaded property photos in the broker section, a clipped card slider, live listing counts and office hours of Monday to Friday, 8 am to 4 pm. All 262 Django tests passed locally. Image sources and reuse terms are in [neighborhood photo credits](markdown/NEIGHBORHOOD_PHOTOS.md).

I updated this status on December 10, 2026. The final submission and presentation to Paul are Friday, December 11. I handle review, pull requests, merging and testing on gigson2. Ethan is the Sprint 3 Scrum Master and deploys the verified release to `ejvincent10`. The [December release notes](markdown/SPRINT3_RELEASE.md) record the current scope and validation; they supersede the older blueprint notes about maps and email-only inquiries.

## What this integration includes

Visitors can browse active listings and open a details page with the address, price, status, description, features, home type, neighborhood and stored photographs. The landing page displays the selected active featured home when one exists. Administrators can select one active, Available home through a protected POST form. Each changed featured flag is recorded in the activity log. Existing listings without photos use labeled stock images.

The shared menu includes Home, Listings, About the Broker, Local Area and the broker's name. About the Broker now opens Gage's profile page. Visitors can filter by neighborhood, home type and $50,000 price range. A submitted Show homes search with a valid filter records a completed search. Cole's Local Area page and editor are included. The site has phone layouts and light and dark themes.

Carlos and Janet land on All listings after login. The Add Listing form accepts an editable city, so a home can be listed in Millard or Papillion. Publishing now requires exactly four JPEG or PNG photographs, each at most 5 MB, with a description for each. The server fully decodes the images before saving, resizes them to a maximum long side of 1600 pixels, and removes new files if the database transaction fails. On the Photos page, choose a new file for any slot you want to replace. Leave its description blank to keep the saved one. Slots without a new file stay in place. Fill any missing slots so the gallery still has four photos.

Anabel's changes let administrators update a price or status, record a sale date, hide a Sold listing and reactivate it. Activity history records who made each change. Gage's profile editor supplies the public About the Broker page. I preserved both contributors' commits while resolving the shared routes, forms, menus and scripts.

The project office inbox is `ckestate.b@gmail.com`. The listing and broker-profile forms send through Brevo to the office with the visitor's address as Reply-To. At my request on December 9, failed deliveries are saved for administrators to review and resend at `/manage/inquiries/`; successful first deliveries are not retained. Visitor messages are excluded from server logs. I verified the Brevo sender, configured the local key privately and received both forms in the office inbox on December 10. I also verified both hosted forms and a recovered inquiry in the inbox from gigson2; Carlos’s resend is recorded in Activity. Production setup remains Ethan’s responsibility.

## Screenshots

These images are design references, not screenshots of the latest deployed pages. Some details, including the City field and removal of the map pin, have changed since these mockups. The site now uses real stock photography and stored listing photos where available.

| All listings (admin) | Add a listing | Home page on a phone |
| --- | --- | --- |
| ![All listings in the admin area](docs/design/mockups/v3/adm-listings.jpg) | ![Add a listing](docs/design/mockups/v3/adm-add.jpg) | ![Home page on a phone](docs/design/mockups/v3/mob-home.jpg) |

All of the mockups are in [docs/design/mockups/v3](docs/design/mockups/v3/).

## Tech stack

| Part | Choice |
| --- | --- |
| Backend | Django 5.2 on Python 3.12 |
| Database | SQLite, built with Django migrations from Cole's data model |
| Frontend | Django templates, two CSS files and plain JavaScript, with no build step |
| Libraries | Tom Select, Quill, DOMPurify, IMask, flatpickr and FilePond, stored in `static/vendor/` |
| Security | Django authentication, CSRF protection, descriptions cleaned with nh3 |
| Hosting | PythonAnywhere, with separate testing and live accounts |
| Version control | GitHub, one branch per member and reviewed pull requests into `main` |

The course requires a Django application deployed on PythonAnywhere, so the team chose this stack.

## Project structure

```
accounts/      log in, log out and administrator accounts
listings/      listings, lookup tables, admin and public pages
reports/       activity log and search log
siteprofile/   broker profile (Sprint 3)
localarea/     local area page (Sprint 3)
inquiries/     inquiry forms and failed-delivery recovery (Sprint 3)
templates/     page templates
static/        CSS, JavaScript, images and vendor libraries
prototype/     clickable HTML design reference
deploy/        PythonAnywhere setup scripts
markdown/      blueprint, deployment, data model and status notes
docs/design/   mockups
tests/         JavaScript tests
```

## Run it locally

You need Python 3.12 and Git on your computer. The commands below clone the project, create a virtual environment, install the requirements and copy the settings file.

On Windows (PowerShell):

```powershell
git clone --branch main https://github.com/anabel-codes/ISQA8210-TermProject.git
cd ISQA8210-TermProject
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS or Linux:

```bash
git clone --branch main https://github.com/anabel-codes/ISQA8210-TermProject.git
cd ISQA8210-TermProject
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

The next step is to create a secret key and paste it into `DJANGO_SECRET_KEY` in your `.env` file. Keep `DJANGO_DEBUG=1` while you work locally.

```
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

After that, set up your own database and start the server:

```
python manage.py migrate
python manage.py seed_lookups
python manage.py create_admins --interactive
python manage.py runserver
```

The `create_admins --interactive` command asks for the Carlos and Janet passwords and never stores them in a file. It keeps any passwords that already exist.

| Local address | Page |
| --- | --- |
| http://127.0.0.1:8000/ | Public site |
| http://127.0.0.1:8000/manage/login/ | Admin log in |
| http://127.0.0.1:8000/django-admin/ | Django administration (team only, after `createsuperuser`) |

If you want sample listings on your own machine, run `python manage.py seed_demo`. This command is for local work only and must never run on the live site.

## Configuration

The settings live in a `.env` file, which is never committed. The `.env.example` file lists the setting names.

| Setting | What it does |
| --- | --- |
| `DJANGO_SECRET_KEY` | Signs sessions and forms. Use a different long random value on every machine |
| `DJANGO_DEBUG` | `1` for local work, `0` on PythonAnywhere |
| `DJANGO_ALLOWED_HOSTS` | Addresses the site answers to, such as `127.0.0.1,localhost` |
| `DJANGO_EMAIL_BACKEND` | Console email during local development; `inquiries.backends.BrevoEmailBackend` for real delivery |
| `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL` | Private Brevo credential and verified sending address |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Optional legacy SMTP configuration; unused by the Brevo backend |
| `OFFICE_EMAIL` | Receiving office inbox: `ckestate.b@gmail.com` after private setup |
| `CK_CARLOS_PASSWORD`, `CK_JANET_PASSWORD` | Optional, for the non-interactive `create_admins` command only |

The `.env` file, `seed/admins.json`, `db.sqlite3` and uploaded media are never committed to the repository.

## Email setup (Brevo)

I switched website delivery to Brevo's HTTPS API. The office receives inquiries at `ckestate.b@gmail.com`; Gmail is the receiving inbox only. The website does not need the Gmail password or a Google app password. Both visitor forms and administrator retries use the same backend.

1. Create a free Brevo account and complete its verification. In Settings > Senders, Domains, IPs > Senders, add `CK Real Estate` with `ckestate.b@gmail.com` and verify the code sent to that inbox. Confirm that transactional sending is enabled for the account.
2. Create a Brevo API key in the account's API-key settings. Keep it private and enter it only through the command below, which hides input:

```bash
python manage.py configure_brevo --address ckestate.b@gmail.com
```

If Brevo requires a different verified sending address, pass it with `--sender verified-address@your-domain.com`; the office inbox stays unchanged. The command saves these values in this checkout's ignored `.env`:

```
DJANGO_EMAIL_BACKEND=inquiries.backends.BrevoEmailBackend
BREVO_API_KEY=your-private-api-key
DEFAULT_FROM_EMAIL=ckestate.b@gmail.com
OFFICE_EMAIL=ckestate.b@gmail.com
```

3. Restart the local server or reload the PythonAnywhere web app. Run `python manage.py sendtestemail ckestate.b@gmail.com`, then submit one property inquiry and one general inquiry. Open the office inbox and verify each message, its property link where applicable and the visitor's Reply-To address. API acceptance alone does not prove inbox receipt.

The backend uses the Python standard library and sends HTTPS requests to `api.brevo.com`, which is on [PythonAnywhere's free-account allowlist](https://www.pythonanywhere.com/whitelist/). It has a ten-second network timeout. HTTP errors, invalid receipts and connection failures trigger the existing failed-inquiry recovery flow. The app does not automatically retry an uncertain send.

Brevo's [free plan](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan) currently includes 300 sends per day. A Gmail sender may be replaced by a Brevo-managed sending address under its [sender-authentication rules](https://help.brevo.com/hc/en-us/articles/14925263522578-Comply-with-Gmail-Yahoo-and-Microsoft-s-requirements-for-email-senders); the visitor's Reply-To stays intact. Account/sender approval and actual delivery must be checked before the presentation.

Paul can inspect the receiving Gmail inbox. Its sign-in security is separate from website delivery. Share inbox access privately; the API key belongs only in server configuration. Configure local, gigson2 and production environments separately. I handle review, merging and gigson2 testing; Ethan configures production and deploys the verified release.

## Tests

I restored the prototype’s in-scope UI details on December 10: an accessible real-photo gallery and enlarged photo viewer, mobile inquiry shortcut, About/Local Area page composition, category navigation, home/footer links, report summary bars/daily chart and consistent admin controls. I fixed the Add Listing preview image and help text. The removed dashboard, maps and pointers stay excluded. The About page retains its large portrait area, with a labeled placeholder until Carlos supplies a photo. Office hours are Monday to Friday, 8 am to 4 pm.

Run these three checks before every push:

```
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```

I ran all 241 Django tests for the December 9 local release; all passed in 32.141 seconds. All 12 JavaScript tests and seven deployment-helper tests passed. Django's check was clean and no uncreated migrations were detected. The previous gigson2 release passed 183 tests in 97.948 seconds; that result does not establish acceptance of this new release. The integrated release at `fd3421f` subsequently passed 254 tests on gigson2; I also verified hosted email receipt and recovery.

On December 10, I ran the full suite after adding Brevo: all 253 Django tests passed in 32.796 seconds. The 12 new tests cover request/Reply-To mapping, provider failures, timeouts, invalid receipts, inquiry recovery and private setup. These use simulated provider responses. After checking actual delivery, I added an escaped HTML alternative to preserve visitor text and clickable property links. The final local run passed all 254 Django tests in 40.877 seconds.

The tests cover login and logout, listing validation and ownership, photo count/type/size validation, image resizing, damaged JPEG rejection and rollback cleanup, public visibility, filters and completed-search logging, price/status changes, reactivation, audit history and broker-profile editing. In Chrome, I checked the missing-photo errors, price changes, Sold status and date, hide/reactivate confirmations, the resulting public listing and activity history, and the public broker profile. For the December 9 release, I also checked the mobile Local Area link, featured-property cancel/confirm actions, the monthly report page and real public listing photos in Chrome. On December 10, I also replaced all four photos through Chrome, checked cancellation and confirmed save, then published a fictional Millard listing with four real images. All four appeared on its public details page. Both inquiry forms reached the office inbox; I checked the visitor reply address, readable message text and property link. The UI restoration passed 257 Django tests locally in 38.228 seconds; its hosted browser checks follow the UI merge.

The December 9 release adds regression coverage for featured-property authorization, POST/CSRF enforcement, rollback, navigation and failed-inquiry recovery. Its current results and remaining hosted checks are in the [release notes](markdown/SPRINT3_RELEASE.md).

Run JavaScript tests with `node --test tests/*.test.cjs` and deployment-helper tests with `python -m unittest discover -s deploy -p "test_*.py"`. I kept browser screenshots and course-template test records local in `docs/sprint3/`, as requested. Hosted results are recorded separately in the [verification report](markdown/SPRINT3_VERIFICATION.md); a local pass does not establish hosted or production acceptance.

Every new story comes with its own tests, and all of the tests must pass before a merge.

## Deployment

I review and merge changes and test the release on gigson2. Ethan deploys the verified `main` release to the live site. The new `inquiries/0001_initial` migration adds failed-inquiry recovery storage, so both database and media must be backed up before deployment.

On the server, an update looks like this:

```bash
cd ~/ck-real-estate
git switch main
git pull --ff-only origin main
CK_PYTHON=python3.12 CK_VENV="$HOME/.virtualenvs/ck-real-estate" bash deploy/prepare_pythonanywhere.sh
```

Ethan reports Python 3.12, `/home/ejvincent10/ck-real-estate` as the project directory, and `/home/ejvincent10/.virtualenvs/ck-real-estate` as the virtual environment. The testing account remains on Python 3.13. These environments have separate databases and administrator accounts. Creating a local administrator does not create a deployed account.

After these steps, reload the web app from the PythonAnywhere Web tab. The database and the uploaded media exist only on the server, so back up `db.sqlite3` before running migrations. The full first-time setup is in [markdown/PYTHONANYWHERE.md](markdown/PYTHONANYWHERE.md).

For this branch, migration `0003_remove_map_pin` removes latitude and longitude. I backed up the gigson2 database before applying it and verified its integrity afterward. City remained present, both coordinate columns were removed, and the listing count was unchanged. Ethan must back up the project database before applying this migration there.

## Team workflow

Each member works on their own branch, named `<name>-development`, and opens a pull request into `main`. At least one teammate reviews every pull request, and nobody merges their own.

Before you push, run `git fetch origin` and `git merge origin/main`, then run the three checks above. Each commit message names its story, for example `feat(listings): add listing validation (US-03)`. Tell the team before you create a migration, and build stories in priority order from the backlog.

A story is done when its tests pass, it matches the mockup, it works on a phone, it is merged after review, and it is live on PythonAnywhere.

## Team

| Member | Contribution |
| --- | --- |
| Gage Heithold | Scrum Master (Sprint 2), Gantt chart, contact with the product owner and broker-profile editor/page (US-17) |
| Twumasi Adomako | Frontend and interface design, prototype and mockups, Kanban board, US-01 to US-03 build, Sprint 2 corrections, US-05, US-06, US-12, US-13 and US-14 integration, photo-upload validation, inquiries/recovery and monthly-report integration, security fixes, branch review/merge and gigson2 testing |
| Ethan Vincent | Scrum Master for Sprint 3, sprint administration and final deployment to PythonAnywhere; product backlog and first live listings |
| Cole Beiermann | Data model and SQL; home-type/neighborhood filtering, Local Area page/editor and featured-property implementation |
| Anabel Diaz | Repository owner and cost-benefit analysis; assigned US-07 Update a Listing's Status, US-08 Update a Listing's Price, US-09 Deactivate a Sold Listing, US-19 Reactivate a Previously Deactivated Listing and US-20 Record Which Administrator Made Each Change for Sprint 3 |
| Jake Madison | User descriptions and user stories (Sprint 0) |

The product owner is Paul van Vliet. Gage was Scrum Master for Sprint 2, and Ethan is Scrum Master for Sprint 3.

Ethan's Sprint 3 plan covers US-04 through US-24 and five user-story test cases using the professor's template. He is handling the sprint administration and final PythonAnywhere deployment. Anabel's five stories above are her Sprint 3 assignments; their implementations are included in this integration, with final acceptance tracked on Trello.

## Project documents

- [Blueprint](markdown/BLUEPRINT.md): the scope, decisions and design system
- [Data model mapping](markdown/DATABASE_MAPPING.md): Cole's data model and how Django implements it
- [Current application ERD](markdown/CURRENT_ERD.md): implemented fields and relationships, including City and features, with map coordinates removed
- [PythonAnywhere deployment](markdown/PYTHONANYWHERE.md): the full server setup
- [Deployment handoff](markdown/DEPLOYMENT_HANDOFF.md): the notes for the person who deploys
- [Sprint 2 status](markdown/SPRINT2_STATUS.md): the test evidence and endpoints
- [Sprint 2 corrections and Sprint 3 verification](markdown/SPRINT3_VERIFICATION.md): current branch results, test deployment and remaining dependencies
- [Photo credits](markdown/PHOTO_CREDITS.md): the photographers whose images the site uses
- [Data model SQL](CKRealEstateDatabase.sql): the original SQL script
- [Trello board](https://trello.com/b/pak3uqXw/ck-real-estate-kanban): the Kanban board for every story

The sprint documents, such as the backlog, Gantt chart, cost-benefit analysis, meeting minutes and retrospectives, are submitted through the course site.

## Credits

The photographs on the site come from Unsplash photographers, who are credited in [markdown/PHOTO_CREDITS.md](markdown/PHOTO_CREDITS.md). The libraries in `static/vendor/` keep their own open-source licences.

This is an unlicensed course project for ISQA 8210. The sample listings, prices and descriptions are fictional.


## December 10 presentation and admin updates

I replaced the demonstration floor plans with real interior photographs, updated photo credits, and revised the sample home descriptions. Each sample set has one exterior and three interiors. The galleries fill their frames without stretching, and the full-size link opens the complete photograph. Demonstration disclosures appear beneath the descriptions in smaller italic text.

I revised the About page wording and spacing while preserving its large broker portrait area. I added live search, sorting and pagination to Activity, Local Area and Inquiry recovery. Searches query all records before pagination. Retained inquiries open on an administrator-only details page; resending remains a protected, confirmed POST action. Profile cards fill the available row, with floating Save and Cancel buttons. The Add Entry form and category table use a 5/7 desktop grid and stack on smaller screens.

The database and uploaded media remain private to each environment. Pulling code alone does not update existing demo copy or photo records. The testing/deployment owner should back up the database and media, inspect the previews, then apply the recognized sample updates:

```bash
python manage.py replace_demo_plans
python manage.py refresh_demo_content
python manage.py replace_demo_plans --apply
python manage.py refresh_demo_content --apply
python manage.py collectstatic --noinput
```

These commands preserve unrelated administrator content and can be run again. They do not create a schema migration. The content refresh records its changes in Activity; original photo files remain available for recovery. I verify the release on gigson2 before Ethan deploys it to ejvincent10. Local screenshots and detailed QA notes stay outside GitHub.

## Remaining acceptance follow-up

I added an owner-approved AI-edited portrait for the fictional Carlos profile. After backing up database and media, run `python manage.py install_demo_portrait` to preview and repeat with `--apply` to install it. The command preserves an existing portrait and office details, labels the image as a demo edit and records the change in Activity. The original supplied photograph and generated variants remain outside the repository; the approved asset and its provenance are in `seed/profile/`.

Both inquiry forms now reject a filled hidden spam field and allow five valid submission attempts per browser session in ten minutes. Blocked requests neither send mail nor create recovery records. The limit is a basic session-based safeguard; opening a fresh session resets it. Valid inquiries still use the existing delivery and recovery workflow.

The Local Area tests now check multiple category groups, ordering and hidden-entry exclusion. The current ERD is generated from model metadata and includes the City and features fields, with the removed coordinates absent. This follow-up does not require a database migration. Hosted browser acceptance is recorded on Trello after verification.
