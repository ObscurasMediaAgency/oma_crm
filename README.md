<p align="center">
  <img src="https://img.shields.io/badge/Django-5.1-092E20?style=for-the-badge&logo=django&logoColor=white" />
  <img src="https://img.shields.io/badge/Angular-19-DD0031?style=for-the-badge&logo=angular&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
</p>

# 🏢 OMA CRM — Lead-Scoring & Akquise-Pipeline

> **Firmen bewerten. Potenziale erkennen. Gezielt akquirieren.**

OMA CRM ist ein internes Lead-Management-System für die Recherche und Bewertung potenzieller Kunden. Mitarbeiter und externe Rechercheure erfassen Firmendaten, bewerten Websites anhand eines 3-Kriterien-Scores (1–5), und das System berechnet automatisch das Akquise-Potenzial.

---

## ✨ Features

| Feature | Beschreibung |
|---|---|
| **Lead-Scoring** | 3 Kriterien (Website modern, Mobil-optimiert, Klar verständlich) → automatischer Gesamt-Score |
| **Potenzial-Automatik** | Score ≤ 2.5 → `HOCH`, ≤ 3.5 → `MITTEL`, > 3.5 → `NIEDRIG` |
| **CSV-Export** | Semikolon-separiert, UTF-8 BOM, UPPERCASE-Header — Excel-ready |
| **Live-Dashboard** | Statistiken, Suche, Filter nach Potenzial, sortierbare Tabelle |
| **Rollen-System** | Admin / Mitarbeiter mit Token-Auth |
| **REST API** | Vollständige CRUD-API unter `/api/v1/` |
| **Docker-first** | Ein `docker compose up` — fertig |

---

## 🏗 Architektur

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Angular    │────▶│    Nginx     │────▶│   Django     │
│  Frontend    │     │  :80         │     │  DRF API     │
│  :4200       │     │              │     │  :8000       │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                                │
                                         ┌──────▼──────┐
                                         │ PostgreSQL   │
                                         │  :5432       │
                                         └─────────────┘
```

| Layer | Stack |
|---|---|
| **Frontend** | Angular 19, Angular Material 21, Standalone Components, Lazy Loading |
| **Backend** | Django 5.1, Django REST Framework 3.17, django-filter |
| **Datenbank** | PostgreSQL 16 (Alpine) |
| **Proxy** | Nginx (Reverse Proxy, Static Files) |
| **Infrastruktur** | Docker Compose, Gunicorn (3 Workers) |
| **Tests** | pytest, pytest-django, factory-boy, Faker |

---

## 🚀 Schnellstart

### Voraussetzungen

- [Docker](https://docs.docker.com/get-docker/) ≥ 24.0
- [Docker Compose](https://docs.docker.com/compose/install/) ≥ 2.20
- (Optional) Python 3.12+ & Node.js 20+ für lokale Entwicklung

### 1. Repository klonen

```bash
git clone https://github.com/your-org/oma-crm.git
cd oma-crm
```

### 2. Environment konfigurieren

```bash
cp .env.example .env
```

`.env` anpassen — **mindestens** den Secret Key ändern:

```env
DJANGO_SECRET_KEY=dein-sicherer-geheimer-schlüssel-hier
DJANGO_DEBUG=True
POSTGRES_PASSWORD=ein-starkes-passwort
```

### 3. Starten

```bash
docker compose up --build -d
```

Beim ersten Start passiert automatisch:
- PostgreSQL initialisiert sich
- Django führt `migrate` + `collectstatic` aus
- Angular baut sich auf

### 4. Admin-User anlegen

```bash
docker compose exec backend python manage.py createsuperuser
```

### 5. Aufrufen

| Service | URL |
|---|---|
| **App (via Nginx)** | [http://localhost](http://localhost) |
| **Angular Dev-Server** | [http://localhost:4200](http://localhost:4200) |
| **Django API** | [http://localhost:8000/api/v1/](http://localhost:8000/api/v1/) |
| **Django Admin** | [http://localhost:8000/admin/](http://localhost:8000/admin/) |

---

## 🛠 Lokale Entwicklung (ohne Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# SQLite für lokale Entwicklung
export DJANGO_SETTINGS_MODULE=config.settings
python manage.py migrate
python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
npx ng serve
```

### Tests ausführen

```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -v
```

```
31 passed in 0.5s ✅
```

---

## 📡 API-Referenz

Basis-URL: `http://localhost:8000/api/v1/`

### Auth

| Methode | Endpoint | Beschreibung |
|---|---|---|
| `POST` | `/auth/register/` | Neuen Mitarbeiter registrieren |
| `POST` | `/auth/login/` | Login → Token |
| `POST` | `/auth/logout/` | Logout (Token invalidieren) |
| `GET` | `/auth/me/` | Aktueller User (Auth erforderlich) |

### Leads

| Methode | Endpoint | Beschreibung |
|---|---|---|
| `GET` | `/leads/` | Liste aller Leads (paginated, filterbar) |
| `POST` | `/leads/` | Neuen Lead anlegen |
| `GET` | `/leads/{id}/` | Lead-Details |
| `PUT` | `/leads/{id}/` | Lead aktualisieren |
| `DELETE` | `/leads/{id}/` | Lead löschen |
| `GET` | `/leads/stats/` | Statistiken (Gesamt, nach Potenzial) |
| `GET` | `/leads/export/` | CSV-Export (`;` Separator, BOM) |

### Filter & Suche

```
GET /leads/?search=München
GET /leads/?potenzial=HOCH
GET /leads/?ordering=-gesamt_score
GET /leads/?branche=IT&potenzial=HOCH
```

### Auth-Header

```
Authorization: Token <dein-token>
```

---

## 📁 Projektstruktur

```
oma_crm/
├── backend/
│   ├── apps/
│   │   ├── accounts/       # User-Model, Auth-Views, Rollen
│   │   └── leads/          # Lead-Model, CRUD, Export, Scoring
│   ├── config/             # Django Settings, URLs, WSGI
│   ├── tests/              # pytest-Suite (31 Tests)
│   │   ├── factories/      # factory-boy Factories
│   │   ├── test_auth_api.py
│   │   ├── test_leads_api.py
│   │   └── test_leads_model.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/app/
│   │   ├── pages/          # Login, Dashboard
│   │   ├── components/     # Lead-Form-Dialog
│   │   ├── services/       # AuthService, LeadService
│   │   ├── guards/         # AuthGuard
│   │   └── interceptors/   # Token-Interceptor
│   └── Dockerfile
├── nginx/
│   └── nginx.conf
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🧮 Lead-Scoring erklärt

```
Gesamt-Score = Ø(Website Modern, Mobil Optimiert, Klar Verständlich)

Score ≤ 2.5  →  Potenzial: HOCH      🟢  (schlecht aufgestellt = große Chance)
Score ≤ 3.5  →  Potenzial: MITTEL    🟡
Score > 3.5  →  Potenzial: NIEDRIG   🔴  (gut aufgestellt = wenig Bedarf)
```

> **Niedrigerer Score = höheres Potenzial** — Firmen mit schlechter Web-Präsenz brauchen am ehesten Unterstützung.

---

## 🔐 Sicherheit

- Token-basierte Authentifizierung (DRF `TokenAuthentication`)
- CORS konfiguriert (nur erlaubte Origins)
- Environment Variables für Secrets (`.env` nicht im Repo)
- PostgreSQL mit Health-Check
- Gunicorn als WSGI-Server (nicht Django dev-server)
- `DJANGO_DEBUG=False` in Produktion setzen!

---

## 🚢 Production Deployment

### 1. Environment absichern

```env
DJANGO_SECRET_KEY=<generiere-mit: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())">
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=deine-domain.de,www.deine-domain.de
POSTGRES_PASSWORD=<starkes-passwort-hier>
CORS_ALLOWED_ORIGINS=https://deine-domain.de
```

### 2. Frontend für Production bauen

Im `docker-compose.yml` den Frontend-Service anpassen oder separat bauen:

```bash
cd frontend
npx ng build --configuration production
```

Die Build-Artefakte aus `dist/` über Nginx ausliefern.

### 3. SSL/TLS mit Let's Encrypt

```nginx
server {
    listen 443 ssl;
    server_name deine-domain.de;

    ssl_certificate     /etc/letsencrypt/live/deine-domain.de/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/deine-domain.de/privkey.pem;

    location / {
        root /app/frontend/dist/browser;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /app/staticfiles/;
    }
}
```

### 4. Datenbank-Backups

```bash
# Backup erstellen
docker compose exec db pg_dump -U oma_crm oma_crm > backup_$(date +%Y%m%d).sql

# Backup wiederherstellen
docker compose exec -T db psql -U oma_crm oma_crm < backup_20260416.sql
```

### 5. Updates deployen

```bash
git pull origin main
docker compose down
docker compose up --build -d
docker compose exec backend python manage.py migrate --noinput
```

---

## 🤝 Contributing

1. Feature-Branch erstellen: `git checkout -b feature/mein-feature`
2. Tests schreiben: `python -m pytest tests/ -v`
3. Commit: `git commit -m "feat: Beschreibung"`
4. Push: `git push origin feature/mein-feature`
5. Pull Request erstellen

---

## 📄 Lizenz

Proprietary — Nur für internen Gebrauch.

---

<p align="center">
  <sub>Built with ☕ and Django + Angular — OMA Business</sub>
</p>
