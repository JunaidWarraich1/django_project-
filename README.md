# Pinmark

Pinmark is a high-performance, minimalist social bookmarking platform inspired by Pinboard, built on a hypermedia-driven architecture using Django 5 and HTMX.

---

## Architecture & Design Highlights

Pinmark eliminates Single Page Application (SPA) bloat by pairing Django server-rendered HTML partials with HTMX client-side DOM swapping:

- **Hypermedia-Driven Updates:** Real-time bookmark additions, privacy toggles, and deletions swap HTML fragments directly into the DOM without full page reloads or client-side state engines.
- **Debounced Multi-Field Search:** Powered by Django `Q` objects across titles, descriptions, URLs, and tags with 300ms input debouncing.
- **Asymmetrical Social Graph:** Self-referential `ManyToManyField` with `symmetrical=False`, powering independent user follow/unfollow streams and customized follower feeds.
- **Netscape Bookmark File Ingestion:** Automated ingestion of standard browser export HTML files (`bookmarks.html` from Chrome, Firefox, Safari) using BeautifulSoup DOM traversal.
- **Vim-Style Keyboard Navigation:** Native navigation shortcuts (`/` for search, `n` for new bookmark, `?` for cheatsheet, `j`/`k` for scrolling).
- **Custom Template Filters:** Clean hostname extraction via `urllib.parse` and search term highlight formatting.

---

## Tech Stack

- **Backend:** Python 3.12+, Django 5.2
- **Hypermedia / Frontend:** HTMX 1.9.12, Tailwind CSS
- **HTML Parsing:** BeautifulSoup4
- **Database:** SQLite for local development; PostgreSQL in production (selected with DATABASE_URL, tested in CI)
- **Testing:** Django Test Suite, pytest + Playwright (browser tests), ruff (linting)
---

## Project Structure

```text
pinmark/
├── bookmarks/
│   ├── models.py             # Tag, Bookmark, UserProfile models
│   ├── views.py              # Feed, vault, HTMX partial endpoints, follow system
│   ├── urls.py               # Route definitions
│   ├── forms.py              # BookmarkForm, BookmarkImportForm, RegisterForm
│   ├── importer.py           # BeautifulSoup Netscape HTML parser
│   ├── tags.py               # Tag cleaning, de-duplication and tag limits
│   ├── tests.py              # Core unit & integration tests
│   ├── test_security.py      # Privacy, ownership, CSRF and redirect tests
│   ├── test_htmx_contract.py # HTMX response and import page tests
│   ├── test_deployment.py    # Settings, PostgreSQL, atomic import, static files tests
│   ├── test_robustness.py    # Odd input must never cause a 500 error
│   ├── test_import_safety.py # Tag limits and the private-by-default import
│   ├── test_rule_coverage.py # Own-bookmarks list, POST-only privacy toggle, web-links-only import, highlight escaping
│   ├── test_guards.py        # One test for each security rule and setting
│   ├── test_seed.py          # The demo seed script refuses to run in production
│   ├── test_tags.py          # Tag names, C/C++/C#, Urdu tags, browser folders
│   ├── test_links.py         # Search terms stay whole in links
│   ├── test_add_button.py    # Add Bookmark only where it works
│   ├── test_rate_limit.py    # Repeated wrong passwords are locked out
│   ├── test_guide.py         # The code shown in the PDF guide still exists in the project
│   ├── admin.py              # Admin configurations
│   └── templatetags/
│       └── bookmark_filters.py # Custom domain and highlight filters
├── config/
│   ├── settings.py           # Application settings with .env loading, static files
│   ├── urls.py               # Root URL configuration
│   └── wsgi.py
├── templates/
│   ├── base.html             # Main layout, Tailwind, HTMX, keyboard listener
│   ├── auth/                 # Login and registration templates
│   └── bookmarks/            # Full-page templates and HTMX partial fragments
├── e2e/                      # Playwright browser tests
├── sample_bookmarks.html     # Sample file for trying the import
├── build_learning_guide_pdf.py # Rebuilds the PDF guide (needs: pip install reportlab)
├── guide_snippets.py     # Reads the guide's code from the real files
├── seed_demo.py              # Demo data for local development only (refuses unless DEBUG=True)
├── requirements.txt          # Project dependencies
└── manage.py
```

---

## Local Development Setup

### 1. Clone & Set Up Virtual Environment

```bash
git clone https://github.com/JunaidWarraich1/django_project-.git
cd django_project-
python -m venv .venv
```

Activate the virtual environment:
- **Windows (cmd.exe):** `.venv\Scripts\activate`
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **Linux / macOS:** `source .venv/bin/activate`

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Copy the example environment file:

- **Windows (cmd.exe):** `copy .env.example .env`
- **Linux / macOS:** `cp .env.example .env`

Open `.env` and make sure it contains `DEBUG=True` for local development.

### 4. Apply Migrations & Seed Data

```bash
python manage.py migrate
python seed_demo.py
```

`seed_demo.py` creates demo accounts whose password is written in the file, so it only runs when `DEBUG=True`. Never use these accounts on a public server.

### 5. Launch Development Server

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## Production Setup

In production, never use the development defaults. Set these environment variables on your server:

| Variable | Value |
| :--- | :--- |
| `DEBUG` | `False` |
| `SECRET_KEY` | A long, random, private string |
| `ALLOWED_HOSTS` | Your domain name, for example `example.com` |
| `DATABASE_URL` | Your PostgreSQL connection, for example `postgres://user:password@host:5432/dbname` |

**Why `DATABASE_URL` is required:** local development stores data in a SQLite file. Many hosting platforms wipe local files on every restart or redeploy, which would delete all accounts and bookmarks. With `DEBUG=False` the app refuses to start without `DATABASE_URL`, so this can never happen silently. After setting it, create the tables once with `python manage.py migrate`.

**On every deploy:** run `python manage.py migrate` before starting the new version, so any database changes are applied.

**Static files:** Pinmark's own pages load their CSS and JavaScript from CDNs. Only the Django admin (`/admin/`) uses static files from your server. `STATIC_URL` is `/static/`, `STATIC_ROOT` is the `staticfiles/` folder, and [WhiteNoise](https://whitenoise.readthedocs.io/) serves the files, so no separate file server is needed. On every deploy, after `migrate`, run:

```bash
python manage.py collectstatic --noinput
```

This copies the admin's CSS and JavaScript into `staticfiles/` (which is not committed to git). CI runs the same command.

**Web server:** `runserver` is only for development. In production, run `config.wsgi` with a WSGI server such as gunicorn (not included in `requirements.txt`).

**Login rate limit:** after 5 wrong passwords for one username from one IP address, that pair is locked for 15 minutes (`django-axes`, also covers `/admin/`). A successful login resets the count. To unlock everyone by hand: `python manage.py axes_reset`.

**Known limit:** behind a reverse proxy every visitor can appear to come from the proxy's address, so anyone could lock another username for 15 minutes. Configure the client IP for your host (see the django-axes documentation). Registration is not rate limited.

Before deploying, run Django's deployment check and fix anything it reports:

```bash
python manage.py check --deploy
```

---

## Importing Browser Bookmarks

Pinmark can import the bookmarks export file (`bookmarks.html`) from Chrome, Firefox, or Safari.

1. Sign in and go to `http://127.0.0.1:8000/import/`.
2. Choose your export file (a sample file, `sample_bookmarks.html`, is included in the project root) and click **Start HTML Ingestion**.
3. Bookmarks are added to your personal vault, and the name of the folder that directly holds each one becomes a tag. The browser's own top folders (such as "Bookmarks bar") are not used as tags.

**Privacy:** the box **Import all as private** is ticked by default, so imported bookmarks are only visible to you. Untick it only if you want every imported bookmark to appear in the community feed and on your public profile.

**Import limits:**
- Maximum file size: **2 MB**
- Maximum bookmarks per import: **1000**
- Maximum tags per bookmark: **10** (the folder name is kept first, extra tags are ignored)
- Maximum tags per import file: **2000** (after that, bookmarks are still imported but get no more tags)

Tags are trimmed and de-duplicated before they are saved, so `Python`, `python` and ` PYTHON ` count as one tag. The add bookmark form allows at most 10 different tags too. Bookmarks cannot be edited after saving (only deleted or switched between public and private).

Files that break the file-size or bookmark limits, or that contain no links at all, are rejected with an error message. Only `http://` and `https://` links are imported; other links (`javascript:`, `ftp:`, `file:` and so on) are skipped.

**All or nothing:** an import runs as one database transaction. If anything goes wrong part-way through, none of the file is saved, so you never end up with half an import. Fix the problem and upload the file again.

---

## Testing

Run the unit and integration tests:

```bash
python manage.py test
```

Run the code style check:

```bash
pip install ruff
ruff check .
```

Run the browser tests (they use Playwright and a real Chromium browser):

```bash
pip install -r requirements-e2e.txt
python -m playwright install chromium
python -m pytest e2e
```

### Continuous Integration

Every push and pull request runs GitHub Actions (`.github/workflows/ci.yml`). It checks code style with ruff, runs `manage.py check`, checks for missing migrations, runs the test suite on SQLite, runs the deployment check and `collectstatic`, runs the test suite again against a real PostgreSQL database, and runs the browser tests.

---

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `/` | Focus search bar |
| `n` | Open new bookmark modal (Public Feed and My Bookmarks) |
| `?` | Toggle shortcuts modal |
| `j` / `k` | Scroll down / up |
| `Esc` | Close modal / defocus |

---

## Author

**Muhammad Junaid Warraich**  
Full-Stack & Backend Systems Engineer  
- GitHub: [@JunaidWarraich1](https://github.com/JunaidWarraich1)  
- Portfolio: [myportfolio-seven-eta-43.vercel.app](https://myportfolio-seven-eta-43.vercel.app/)  
- LinkedIn: [linkedin.com/in/muhammad-junaid-warraich-dev](https://www.linkedin.com/in/muhammad-junaid-warraich-dev)
