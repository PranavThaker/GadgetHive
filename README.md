# GadgetHive

A full-stack electronics e-commerce site built with Django 5.1: a 500-product catalog with image galleries, search and filters, a guest-aware cart, atomic checkout, reviews, wishlist, and account management, wrapped in a warm, responsive "Nordic retail" UI.

## Features

- **Catalog** — categories and products with brand, pricing, compare-at price (discount badge), stock, an image gallery per product (cover plus extra images, switchable via thumbnails) and a specifications table with key specs shown beside the price.
- **Browsing & search** — paginated product list with filters (category, brand, price range, in-stock, sort), per-category pages and keyword search.
- **Reviews & wishlist** — star-rating reviews (one per user per product, editable) and a per-user wishlist.
- **Cart** — works for guests (session) and logged-in users; guest carts merge into the account on login. Quantity updates, remove and clear are POST-only and owner-scoped.
- **Checkout & orders** — atomic checkout with stock validation, payment-method selection, order history/detail and customer cancellation (stock is restored).
- **Accounts** — registration, login/logout, profile view/edit, and email-based password reset.
- **Staff dashboard (`/manage/`)** — a custom back office for staff accounts: sales overview (revenue, orders and average order value with change vs the previous period, fulfilment/cancellation/repeat-customer rates, an interactive revenue chart with hover tooltips and click-through to the day/week/month behind each bar, weekday and order-value breakdowns, top products/brands/categories/cities/customers, payment split, inventory health, low and non-selling stock), every customer order with search, status filters and status updates (cancelling restores stock), full product management (add, edit, hide, delete, gallery images, specifications) and user management (view, deactivate, staff access, delete users without orders). Staff accounts don't shop: cart, checkout, orders and wishlist are hidden for them.
- **Privacy** — customers see a non-sequential order reference (e.g. `GH-7K3QX9AB`) instead of database ids, and product ids are never shown.
- **Profile** — users can edit their username along with contact and address details.
- **Django admin** — still available at `/admin/` for low-level data access, plus optional low-stock email alerts.
- **UI** — consistent responsive design (desktop, tablet, mobile), sticky-footer page shell, accessible focus states and `prefers-reduced-motion` support. Bootstrap 5 provides the grid; the theme lives in `static/custom.css`.
- **Production-ready settings** — environment-based config, optional PostgreSQL, WhiteNoise static serving, SMTP email and HTTPS hardening when `DEBUG` is off.

## Tech Stack

- **Backend:** Django 5.1, Pillow
- **Database:** SQLite by default; PostgreSQL via environment variables
- **Frontend:** Django templates, Bootstrap 5.3 + Bootstrap Icons (CDN), custom CSS, a few lines of vanilla JS
- **Static files:** WhiteNoise

## Project Structure

```
GadgetHive/                      # repository root (requirements.txt, README.md)
└── GadgetHive/                  # Django project directory (manage.py)
    ├── GadgetHive/              # settings, root URLconf, WSGI/ASGI
    ├── store/                   # categories, products, gallery images, reviews, wishlist
    │   └── management/commands/ # seed_demo_data, add_more_products, generate_catalog
    ├── cart/                    # guest/user cart, context processor (cart count)
    ├── orders/                  # checkout, order history, cancellation
    ├── users/                   # register, login, profile, password reset
    ├── dashboard/               # staff back office: stats, orders, products, users
    ├── templates/               # base layout + shared partials
    └── static/custom.css        # theme and shared components
```

| App | Models | Key URLs |
|---|---|---|
| `store` | `Category`, `Product` (with JSON `specifications`), `ProductImage`, `Review`, `WishlistItem` | `/`, `/products/`, `/category/<slug>/`, `/product/<slug>/`, `/search/`, `/wishlist/` |
| `cart` | `CartItem` | `/cart/`, `/cart/add/<id>/`, `/cart/update/<id>/`, `/cart/remove/<id>/`, `/cart/clear/` |
| `orders` | `Order`, `OrderItem` | `/orders/`, `/orders/checkout/`, `/orders/<reference>/`, `/orders/success/<reference>/` |
| `users` | `UserProfile` | `/users/register/`, `/users/login/`, `/users/profile/`, `/users/password-reset/` |
| `dashboard` | — | `/manage/`, `/manage/orders/`, `/manage/orders/<reference>/`, `/manage/products/`, `/manage/products/new/`, `/manage/users/` (staff only) |

## Setup

Requires Python 3.10+.

```bash
git clone https://github.com/PranavThaker/GadgetHive
cd GadgetHive
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cd GadgetHive
python manage.py migrate
python manage.py createsuperuser   # staff account for /manage/ and /admin/
python manage.py generate_catalog  # optional: 500 demo products with galleries
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

### Demo data

- `generate_catalog` grows the catalog to 500 products (`--total N` to change) across Mobiles, Laptops, Accessories, Cameras, Gaming and Smart Home. Each product gets a cover, 2–3 extra gallery images and type-appropriate specifications (phones, laptops, audio, cameras, consoles, smart-home devices and more; the values are plausible demo data, not real product specs). Images are procedurally generated SVG illustrations stored under `media/` (git-ignored), so re-run the command on each new machine. It is safe to re-run: existing products are kept.
- `generate_orders` creates demo customers (`demo_*`, cannot log in) and ~1,700 historical orders over two years so the staff dashboard has data (`--orders`, `--days`, `--customers` to tune; `--reset` removes them). Stock is not changed.
- `seed_demo_data` and `add_more_products` are the smaller original seeders.

### Tests

```bash
python manage.py test
```

## Performance notes

- The staff dashboard computes everything with grouped database queries (about 22) and caches the result for 2 minutes per period; use the **Refresh** link for live numbers. The cache is per process (in-memory); point `CACHES` at Redis or a database cache if you run several workers.
- Orders and products have indexes on the columns the dashboard and listings filter by (`created_at`, `status`, `is_active`, `stock`).
- The cart badge number is kept in the session and the staff low-stock badge is cached for 60 seconds, so ordinary page views don't query for them.

## Configuration

Everything is optional for local development; set these for deployment.

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Secret key (required in production) |
| `DJANGO_DEBUG` | `False` to enable production hardening |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins when behind HTTPS |
| `DJANGO_SSL_REDIRECT`, `DJANGO_HSTS_SECONDS` | HTTPS redirect / HSTS (when `DEBUG` is off) |
| `DB_ENGINE=postgres`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Use PostgreSQL |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | SMTP for password reset and alerts (console backend when unset) |
| `LOW_STOCK_THRESHOLD` | Stock level that triggers low-stock alerts (default 5) |

For production, run `python manage.py collectstatic` and serve with a WSGI server such as gunicorn; WhiteNoise serves the static files. Uploaded media needs its own storage or web-server route.
