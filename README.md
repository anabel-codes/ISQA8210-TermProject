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
| Sprint 2 fixes | Editable City, map pin and database coordinates removed, dashboard removed | Deployed to gigson2 after a database backup. Protected browser retest and teammate review remain open |
| Sprint 3 (Nov 23 to Dec 14) | US-06 Listing details, US-12 Price filter and completed-search logging, US-13 Featured home | Implemented on this branch and deployed to gigson2; in Review / Test |
| Sprint 3 navigation | US-14 Site menu | In Progress. About currently opens the landing-page section; the broker profile and Local Area destinations depend on US-17 and US-23 |
| Other Sprint 3 work | Photos (US-04), price and status changes, featured selection (US-15), inquiries, monthly report | See Trello for each owner's progress and remaining tasks |

This table was last updated on November 29, 2026. The Scrum Master updates it at the end of each sprint.

I tested the changes below on `twumasi-development` and the gigson2 testing account. They are in [draft PR #10](https://github.com/anabel-codes/ISQA8210-TermProject/pull/10) and have not been merged into `main` or deployed to the project account. Ethan owns deployment to `ejvincent10` after review. The [verification report](markdown/SPRINT3_VERIFICATION.md) records the tests and open items.

## What this branch includes

Visitors can browse active listings and open a details page with the address, price, status, description, features, home type, neighborhood, stored photos and a link to email the office. The landing page shows the featured home when an active listing has been selected, and loads without one. Administrator selection still depends on US-15; photo uploads depend on US-04. Listings without photos use labeled stock images.

The shared menu includes Home, Listings, About the Broker and the broker's name. About currently opens the landing-page section. The full broker profile and Local Area links remain open. Visitors can filter listings by neighborhood, home type and $50,000 price range. A submitted Show homes search with a valid filter records a completed search for reporting. The site has phone layouts and light and dark themes.

Carlos and Janet can log in and log out of the admin area. After logging in they land on the listings page, which has search, filters and paging. They can add a new listing with its city, features and a formatted description. The city is typed in, so homes outside Omaha, such as Millard or Papillion, can be listed. The site records every log in, log out and new listing, with who did it and when.

The office address is still undecided. `office@ckrealestate.example` is a labeled demo address, not a working mailbox. The contact link can open an email draft, but delivery to the office remains unverified.

The next stories are listing photos (US-04), price and status changes, choosing the featured home (US-15), the broker and local area pages, inquiries by email and the monthly search report. The product backlog and the Trello board list every story.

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
inquiries/     email-only inquiry forms (Sprint 3)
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
| `DJANGO_EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Outgoing email. Locally, emails print in the terminal |
| `OFFICE_EMAIL` | The real office contact address once agreed. The current demo fallback cannot receive mail |
| `CK_CARLOS_PASSWORD`, `CK_JANET_PASSWORD` | Optional, for the non-interactive `create_admins` command only |

The `.env` file, `seed/admins.json`, `db.sqlite3` and uploaded media are never committed to the repository.

## Tests

Run these three checks before every push:

```
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```

I ran all 94 Django tests locally, nine notification timer tests and seven deployment-helper tests; all passed. On gigson2, the first deployed revision passed all 90 tests, and the later search-logging revision passed all 11 focused acceptance tests. Django's configuration and migration checks passed.

The tests check login and logout, valid and invalid listing saves, administrator ownership, active listing visibility, details and four-photo rendering, price boundaries, completed-search logging and featured-home cases. They also check access restrictions, CSRF protection, logout without JavaScript and tampered fields. These results do not close every acceptance criterion: US-14 destinations, real photo uploads, office email delivery and the final protected hosted browser retest remain open.

The notification timer tests run with `node --test tests/admin-feedback.test.cjs`. Deployment-helper tests run with `python -m unittest discover -s deploy -p "test_*.py"`. I kept the browser screenshots and the US-03 course-template test record local in `docs/sprint3/`, as requested.

Every new story comes with its own tests, and all of the tests must pass before a merge.

## Deployment

Ethan deploys to the live site, and he deploys from `main` only. New work is tried on the testing site first.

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
| Gage Heithold | Scrum Master (Sprint 2), Gantt chart, contact with the product owner |
| Twumasi Adomako | Frontend and interface design, prototype and mockups, Kanban board, US-01 to US-03 build, Sprint 2 corrections, US-05, US-06, US-12, US-13 and ongoing US-14 work |
| Ethan Vincent | Scrum Master for Sprint 3, sprint administration and final deployment to PythonAnywhere; product backlog and first live listings |
| Cole Beiermann | Data model and SQL |
| Anabel Diaz | Repository owner and cost-benefit analysis; assigned US-07 Update a Listing's Status, US-08 Update a Listing's Price, US-09 Deactivate a Sold Listing, US-19 Reactivate a Previously Deactivated Listing and US-20 Record Which Administrator Made Each Change for Sprint 3 |
| Jake Madison | User descriptions and user stories (Sprint 0) |

The product owner is Paul van Vliet. Gage was Scrum Master for Sprint 2, and Ethan is Scrum Master for Sprint 3.

Ethan's Sprint 3 plan covers US-04 through US-24 and five user-story test cases using the professor's template. He is handling the sprint administration and final PythonAnywhere deployment. Anabel's five stories above are her Sprint 3 assignments; their current progress is tracked on Trello.

## Project documents

- [Blueprint](markdown/BLUEPRINT.md): the scope, decisions and design system
- [Data model mapping](markdown/DATABASE_MAPPING.md): Cole's data model and how Django implements it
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
