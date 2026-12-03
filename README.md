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

Produktiv läuft das CRM unter **https://oma-crm.obscuras-media-agency.de** hinter dem Edge-Proxy
`obscuras-media-agencyde-web` (Projekt `/opt/obscuras-media-agency.de`), der TLS terminiert.
Der interne `oma_crm-nginx` (Angular-Build + Proxy zu Django/MinIO) hängt dafür im externen Docker-Netz `reverse-proxy`
und öffnet keine Host-Ports.

```
Internet → Edge-Proxy :443 (TLS) → oma_crm-nginx :80 → backend:8000 / minio:9000 / Angular (statisch)
```

### 1. `.env` auf dem Server (`/opt/oma_crm/.env`)

```env
CRM_DOMAIN=oma-crm.obscuras-media-agency.de
DJANGO_SECRET_KEY=<python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())">
POSTGRES_PASSWORD=<bestehendes DB-Passwort – siehe Hinweis>
REDIS_PASSWORD=<openssl rand -hex 32>
MINIO_ROOT_USER=<…>
MINIO_ROOT_PASSWORD=<…>
```

`ALLOWED_HOSTS`, CSRF-/CORS-Origins, `FRONTEND_URL` und die öffentliche MinIO-URL werden in
`docker-compose.prod.yml` aus `CRM_DOMAIN` abgeleitet. Alle übrigen Variablen (E-Mail, Sentry, Webshare …)
werden per `env_file` an Backend und Celery durchgereicht.

> **Hinweis:** `POSTGRES_PASSWORD` wirkt nur beim *ersten* Initialisieren des Volumes. Bei bestehendem Volume
> das bisherige Passwort verwenden oder vorher per `ALTER USER oma_crm PASSWORD '…';` ändern.

### 2. Stack starten / Updates deployen

```bash
cd /opt/oma_crm
git pull
docker compose -f docker-compose.prod.yml up -d --build --remove-orphans
docker compose -f docker-compose.prod.yml exec backend python manage.py check --deploy
```

Migrationen und `collectstatic` laufen beim Start des Backends automatisch.

### 3. Edge-Proxy einbinden

Die vHost-Dateien liegen in [`deploy/edge/`](deploy/edge/) und werden im Compose-File des Edge-Proxys
als Datei-Mount eingehängt (analog `ai-agents.conf`):

1. `oma-crm.http.conf` (ACME-Challenge + Redirect) einhängen, Edge neu erstellen, Zertifikat per Webroot holen.
2. Erst danach `oma-crm.https.conf` einhängen (sonst startet der Edge-Nginx ohne Zertifikat nicht → alle Sites down).

> Datei-Mounts zeigen auf den Inode: Nach Änderungen an diesen Dateien (z. B. durch `git pull`)
> `docker restart obscuras-media-agencyde-web-1` statt nur `nginx -s reload`.

### 4. Datei-Downloads (MinIO)

Signierte Download-Links werden für `https://<CRM_DOMAIN>/<bucket>/…` erzeugt (`AWS_S3_PUBLIC_ENDPOINT_URL`);
`oma_crm-nginx` leitet `/<bucket>/` nur lesend an MinIO weiter. Die MinIO-Konsole ist nur lokal erreichbar:
`ssh -L 9011:127.0.0.1:9011 <server>` → http://localhost:9011

### 5. Datenbank-Backups

```bash
# Backup erstellen
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U oma_crm oma_crm > backup_$(date +%Y%m%d).sql

# Backup wiederherstellen
docker compose -f docker-compose.prod.yml exec -T db psql -U oma_crm oma_crm < backup_20260416.sql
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
