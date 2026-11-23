# Pinmark

Pinmark is a high-performance, minimalist social bookmarking platform inspired by Pinboard, built on a hypermedia-driven architecture using Django 5 and HTMX.

---

## Architecture & Design Highlights

Pinmark eliminates Single Page Application (SPA) bloat by pairing Django server-rendered HTML partials with HTMX client-side DOM swapping:

- **Hypermedia-Driven CRUD:** Real-time bookmark additions, privacy toggles, and deletions swap HTML fragments directly into the DOM without full page reloads or client-side state engines.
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
- **Database:** Relational SQLite (Development) / PostgreSQL compatible
- **Testing:** Django Test Suite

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
│   ├── tests.py              # Unit & integration test suite
│   ├── admin.py              # Admin configurations
│   └── templatetags/
│       └── bookmark_filters.py # Custom domain and highlight filters
├── config/
│   ├── settings.py           # Application settings with .env loading
│   ├── urls.py               # Root URL configuration
│   └── wsgi.py
├── templates/
│   ├── base.html             # Main layout, Tailwind, HTMX, keyboard listener
│   ├── auth/                 # Login and registration templates
│   └── bookmarks/            # Full-page templates and HTMX partial fragments
├── seed_demo.py              # Demo database seed utility
├── requirements.txt          # Project dependencies
└── manage.py
```

---

## Quickstart

### 1. Clone & Set Up Virtual Environment

```bash
git clone https://github.com/JunaidWarraich1/django_project-.git
cd django_project-
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **Linux / macOS:** `source .venv/bin/activate`

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

```bash
cp .env.example .env
```

### 4. Apply Migrations & Seed Data

```bash
python manage.py migrate
python seed_demo.py
```

### 5. Launch Development Server

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

### 6. Testing HTML Bookmark Import

A Netscape-compliant browser export file `sample_bookmarks.html` is included in the project root. To test file ingestion:
1. Navigate to `http://127.0.0.1:8000/import/`.
2. Select `sample_bookmarks.html` and click **Upload & Import Bookmarks**.
3. Bookmarks and hierarchical folder tags will be extracted via BeautifulSoup into your personal vault.

---

## Test Suite Execution

Run the complete test suite:

```bash
python manage.py test bookmarks
```

---

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `/` | Focus search bar |
| `n` | Open new bookmark modal |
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
