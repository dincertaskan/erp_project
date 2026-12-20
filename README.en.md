<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/src/assets/brand/amberp-yatay-dark.svg">
    <img src="frontend/src/assets/brand/amberp-yatay.svg" alt="Amberp" width="320">
  </picture>
</p>

<p align="center">
  <strong>Product, stock, order and customer management for small and medium-sized online stores</strong>
</p>

<p align="center">
  <a href="https://github.com/dincertaskan/erp_project/actions/workflows/ci.yml"><img src="https://github.com/dincertaskan/erp_project/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/dincertaskan/erp_project/actions/workflows/e2e.yml"><img src="https://github.com/dincertaskan/erp_project/actions/workflows/e2e.yml/badge.svg?branch=main" alt="E2E"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="README.md">Türkçe</a> · <b>English</b>
</p>

---

Amberp is a web-based ERP (enterprise resource planning) system:

- Customers place orders in the shop.
- Warehouse staff manage stock and shipping.
- Managers approve orders, plan purchasing and follow reports.
- The system warns when stock runs low, forecasts weekly demand from sales history and suggests what to reorder.

The project is developed as "Akıllı ERP" (Smart ERP) for the YM 491 Research Project course. The demo data comes from the Olist public e-commerce dataset (about 33,000 products and 99,000 orders).

The user interface is in Turkish; the screenshot captions below are in English.

## Screenshots

| Manager: Overview | Customer: Shop |
|---|---|
| ![Manager overview dashboard](docs/images/30-yonetici-dashboard.jpg) | ![Customer product catalog](docs/images/10-musteri-katalog.jpg) |
| **Warehouse: Critical stock** | **Manager: Shortage resolved, ready to approve** |
| ![Critical stock list](docs/images/23-depo-kritik-stok.jpg) | ![Stock is enough notice with an Approve button](docs/images/53-yonetici-stok-yeterli-bildirimi.jpg) |
| **Manager: Sales report** | **ERP Assistant** |
| ![Sales report grouped by category](docs/images/40-yonetici-raporlar.jpg) | ![ERP assistant answer](docs/images/43-asistan.jpg) |
| **Warehouse: Stock entry** | **Dark theme** |
| ![Stock entry dialog](docs/images/21-depo-stok-giris-cikis.jpg) | ![Overview in the dark theme](docs/images/46-koyu-tema.jpg) |

Every screen is walked through step by step in the [user guide](docs/kullanici-kilavuzu.md) (in Turkish).

## What it does

**Customer**
- Search products, filter by category and price, add them to the cart and place orders.
- Track an order (carrier, tracking number, estimated delivery) and cancel it before it is approved.
- Ask to be notified when an out-of-stock product is back, and see "customers who bought this also bought" suggestions.

**Warehouse staff**
- Record stock in and stock out, and find products by barcode or with the camera.
- Watch critical and out-of-stock products, run stock counts and receive purchase orders.
- Ship orders with a tracking number and print pick lists.

**Manager**
- Manage products, categories, suppliers and customers.
- Approve orders. When stock is short, enter the missing stock directly from the order.
- Create purchase order drafts from critical stock and approve stock recommendations.
- View sales, stock and order reports, export them to Excel, and manage user roles and the audit log.

**Smart stock**
- Weekly demand forecasts per category and stock recommendations
- Reorder points calculated from sales history (optional)
- Anomaly detection on stock movements
- In-app notifications (critical stock, late purchase orders, pending recommendations)
- A read-only ERP assistant that answers stock and report questions in Turkish

## Quick start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
git clone https://github.com/dincertaskan/erp_project.git
cd erp_project
cp backend/.env.example backend/.env      # change SECRET_KEY in this file
docker compose up -d --build
docker compose exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed --with-orders --with-modules
```

Then open http://localhost:5173 in your browser.

| Address | What is there |
|---|---|
| http://localhost:5173 | The application |
| http://localhost:8000/docs | API documentation (Swagger) |
| http://localhost:8000/health | Health check |

Generate a random `SECRET_KEY` of at least 32 characters with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

The [setup and operations guide](docs/kurulum-ve-isletim.md) (in Turkish) covers the rest:

- port conflicts
- local development without Docker
- importing the Olist data
- scheduled commands
- production deployment

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Manager | yonetici@example.com | Demo1234 |
| Warehouse staff | depo@example.com | Demo1234 |
| Customer | musteri@example.com | Demo1234 |

The password is the `SEED_PASSWORD` value given to the seed command. These accounts are for local development and demos only.

The seed options add extra demo data:

- `--with-orders` adds sample orders.
- `--with-modules` adds suppliers, purchase orders, stock counts, recommendations, notifications and audit log entries.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, Ant Design, TanStack Query |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic |
| Database | PostgreSQL 16 |
| Testing | pytest, Vitest, Playwright |
| Infrastructure | Docker Compose, GitHub Actions |

The backend is layered: controller → service → repository → model. Order approval, the stock deduction and the audit record are written in a single database transaction. See the [architecture document](docs/mimari.md) (in Turkish) for details.

## Tests

```bash
docker compose --profile test run --rm backend-test          # backend tests (in Docker, Python 3.12)
cd frontend && npm ci && npm test                            # frontend tests
```

CI runs the following on every pull request:

- linting and type checks
- backend and frontend tests with coverage thresholds
- a migration check
- a dependency security audit
- Playwright end-to-end tests

## Documentation

All documents below are in Turkish.

| Document | Contents |
|---|---|
| [User guide](docs/kullanici-kilavuzu.md) | Screens and step-by-step tasks for each role |
| [Setup and operations](docs/kurulum-ve-isletim.md) | Local development, demo data, Olist import, scheduled commands, production and deployment |
| [API summary](docs/api.md) | Endpoints, roles and error codes |
| [Architecture](docs/mimari.md) | Components, layers, order approval flow, data model |
| [Security review](docs/guvenlik-kontrolu.md) | OWASP Top 10 review |
| [Experiments](experiments/README.md) | Measurement experiments and [results](experiments/results/README.md) |
| [End-to-end tests](e2e/README.md) | Playwright scenarios |
| [Changelog](CHANGELOG.md) | Release notes |

## Project structure

```
backend/        FastAPI application (controllers, services, repositories, models, schemas)
  migrations/   Alembic migrations
  tests/        pytest tests
frontend/       React + TypeScript frontend
e2e/            Playwright end-to-end tests
docs/           User guide, architecture, API and course deliverables
experiments/    Measurement experiments and results
scripts/        Demo setup/reset and screenshot scripts
```

## License

The source code is released under the [MIT License](LICENSE).

The demo uses the Olist Brazilian E-Commerce Public Dataset (Kaggle), which is licensed under CC BY-NC-SA 4.0. For that reason the dataset is not included in the repository. Customer names and email addresses are anonymised during import. Licenses of the packages used are listed in [docs/lisanslar.md](docs/lisanslar.md).
