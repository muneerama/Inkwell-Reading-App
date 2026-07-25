# ✦ Inkwell — Creative Writing Platform

A full-stack creative writing platform where users can write, publish, and discover stories, poems, and song lyrics.

## Features

- **Three sections**: Stories, Poems, Songs (lyrics only)
- **Sub-categories** in each section (e.g. Haiku, Sonnet, Free Verse for poems)
- **Rich text editor** with formatting toolbar + inline image upload
- **Cover images** for each work
- **Draft / Publish** system — drafts are private, only published works are visible
- **Series support** — link works as "Part 1, Part 2..." of a continuing story
- **Favorites** — heart works while reading
- **Library** — save works to read later
- **Search** — live search across all published works
- **User dashboard** — manage works, drafts, series, favorites, library
- **Author profiles** — filterable by category

## Setup

```bash
# 1. Install dependencies
pip install flask flask-sqlalchemy pillow werkzeug

# 2. Run the app
cd inkwell
python app.py

# 3. Open browser
http://localhost:5000
```

## Demo Accounts

| Username | Password |
|----------|----------|
| elara_voss | demo123 |
| marco_night | demo123 |

## Project Structure

```
inkwell/
├── app.py              # Flask app, models, all routes
├── inkwell.db          # SQLite database (auto-created)
├── uploads/            # User-uploaded images
│   ├── covers/         # Work cover images
│   └── content/        # Images embedded in content
├── static/
│   ├── css/main.css    # Full design system
│   └── js/main.js      # All interactive features
└── templates/
    ├── base.html        # Nav, footer, search overlay
    ├── index.html       # Homepage
    ├── auth.html        # Sign in / Register
    ├── explore.html     # Browse by category
    ├── write.html       # Rich editor (write & edit)
    ├── work.html        # Read a work
    ├── dashboard.html   # User dashboard
    └── profile.html     # Author profile
```

## Database Models

- **User** — username, email, password hash, bio
- **Work** — title, content (HTML), cover, summary, category, subcategory, tags, status (draft/published), views, series link
- **Series** — title, description, category, links to parts
- **Favorite** — user ↔ work many-to-many
- **Library** — user ↔ work many-to-many

## Production Deployment

For production, replace the Flask dev server with gunicorn:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

Set a strong `SECRET_KEY` in app.py before deploying.
