<p align="center">
  <img src="https://img.shields.io/badge/Status-In%20Development-blue?style=for-the-badge" />
</p>

# 🗺 OMA CRM — Roadmap

> Von der Lead-Tabelle zum vollständigen Akquise-System.

Dieses Dokument beschreibt die geplante Weiterentwicklung des OMA CRM. Die Roadmap ist in Phasen unterteilt — jede Phase baut auf der vorherigen auf und ist für sich genommen ein funktionsfähiger Meilenstein.

---

## ✅ Phase 0 — Foundation (abgeschlossen)

> *Das Fundament steht.*

- [x] Django Backend mit DRF API
- [x] Angular Frontend mit Material UI
- [x] Lead-Model mit 3-Kriterien-Scoring (1–5)
- [x] Automatische Potenzial-Berechnung (HOCH / MITTEL / NIEDRIG)
- [x] Token-basierte Authentifizierung
- [x] Rollen: Admin / Mitarbeiter
- [x] CSV-Export (Semikolon, BOM, UPPERCASE-Header)
- [x] Dashboard mit Statistiken, Suche, Filter
- [x] Docker Compose Setup (Backend, Frontend, DB, Nginx)
- [x] Backend-Testsuite (31 Tests, pytest + factory-boy)
- [x] Pylance/Type-Checking konfiguriert (0 Errors)

---

## ✅ Phase 1 — Datenqualität & UX (abgeschlossen)

> *Aus Daten werden Entscheidungen.*

- [x] **Duplikat-Erkennung** — Warnung bei ähnlichen Firmennamen / Domains
- [x] **Bulk-Import** — CSV-Upload für bestehende Lead-Listen
- [x] **Bulk-Aktionen** — Mehrere Leads gleichzeitig bearbeiten / löschen
- [x] **Kommentar-Funktion** — Notizen und Verlauf pro Lead
- [x] **Validierungs-Verbesserung** — E-Mail-Format, URL-Prüfung, PLZ
- [x] **Pagination-Optionen** — 25 / 50 / 100 Leads pro Seite
- [x] **Frontend-Testsuite** — Vitest für Services (16 Tests)
- [x] **Dark Mode** — Angular Material Theming

---

## ✅ Phase 2 — Analytics & Reporting (abgeschlossen)

> *Das große Bild sehen.*

- [x] **Dashboard-Charts** — Score-Verteilung (Donut), Trends (Line), Branchen (Bar), Conversion-Funnel
- [x] **Branchen-Analyse** — Durchschnittliche Scores, Potenzialverteilung pro Branche
- [x] **Regional-Heatmap** — Top-50-Städte: Leads, Ø Score, Heatbar-Visualisierung
- [x] **Erweiterte Filter** — Branche, Ort, Potenzial, Score-Range Kombinationsfilter
- [x] **Gespeicherte Filter** — CRUD für Filter-Presets pro User (`/api/v1/gespeicherte-filter/`)
- [x] **PDF-Export** — Lead-Liste als PDF-Download mit reportlab (`/api/v1/leads/export-pdf/`)
- [x] **Scheduled Reports** — Wöchentlicher E-Mail-Report via Celery Beat

---

## ✅ Phase 3 — Workflow & Akquise-Pipeline (abgeschlossen)

> *Vom Lead zum Kunden.*

- [x] **Pipeline-Stages** — `Recherchiert → Kontaktiert → Termin → Angebot → Gewonnen / Verloren`
- [x] **Drag & Drop Board** — Kanban-Ansicht für die Pipeline (`/pipeline`)
- [x] **Aufgaben-System** — Todos pro Lead mit Deadlines und Zuweisungen
- [x] **E-Mail-Vorlagen** — Erst-Kontakt-Templates mit Platzhaltern (`/email-vorlagen`)
- [x] **Aktivitäten-Log** — Wer hat was wann getan (Audit Trail)
- [x] **Wiedervorlage-System** — Erinnerungen für Follow-ups pro Lead
- [x] **Lead-Zuweisung** — Leads bestimmten Mitarbeitern zuweisen

---

## ✅ Phase 4 — Team & Zusammenarbeit (abgeschlossen)

> *Gemeinsam stärker.*

- [x] **Team-Dashboard** — Performance pro Mitarbeiter (erfasste Leads, Conversion)
- [x] **Rollen-Erweiterung** — Rechercheur (nur Erfassung), Manager (Reports), Admin (alles)
- [x] **Benachrichtigungen** — In-App Notifications bei Änderungen an eigenen Leads
- [x] **Kommentar-Mentions** — @user in Kommentaren taggen
- [x] **Import/Export-Historie** — Wer hat wann was importiert/exportiert
- [ ] **SSO-Integration** — Login via Microsoft 365 / Google Workspace

---

## ✅ Phase 5 — Integrationen (abgeschlossen)

> *Das CRM als Zentrale.*

- [x] **Website-Scanner** — Automatische Bewertung per URL (SSL-Check, Mobile-Check, SEO-Basics, Impressum/Datenschutz)
- [ ] **Google Maps API** — Adress-Validierung, Entfernungsberechnung *(vorbereitet, API-Key erforderlich)*
- [ ] **Handelsregister-API** — Firmendaten automatisch anreichern *(vorbereitet, API-Key erforderlich)*
- [x] **E-Mail-Integration** — Gesendete Mails direkt am Lead tracken
- [ ] **Kalender-Sync** — Termine mit Google Calendar / Outlook synchronisieren *(geplant, OAuth erforderlich)*
- [x] **Webhook-System** — Events an externe Systeme pushen (HMAC-Signatur, Logs, Test-Funktion)
- [x] **REST API v2** — OpenAPI 3.0 Dokumentation (Swagger UI + ReDoc), Rate Limiting, API Keys
- [x] **Integrationen-Seite** — Admin-UI für Webhooks, API-Keys, API-Docs (`/integrationen`)
- [x] **Website-Scan im Lead-Detail** — Scan-Button direkt im Lead-Dialog
- [x] **Backend-Tests** — 31 neue Tests (Website-Scanner, Webhooks, API-Keys, OpenAPI)
- [x] **Frontend-Tests** — 17 neue Tests (IntegrationService)

---

## ✅ Phase 6 — Enterprise & Skalierung (Q4 2027)

> *Bereit für Wachstum.*

- [ ] **Multi-Tenancy** — Mehrere Mandanten / Kunden-Instanzen *(zurückgestellt)*
- [ ] **Kubernetes Deployment** — Helm Charts, Horizontal Pod Autoscaling *(zurückgestellt)*
- [x] **Redis Caching** — Dashboard-Stats, Session-Store, Cache-Invalidation
- [x] **Celery Task Queue** — Async Exports, Scheduled Jobs (Wiedervorlagen, Stats-Warmup, Backup)
- [x] **S3/MinIO Storage** — Datei-Uploads pro Lead (Angebote, Verträge, Rechnungen)
- [x] **Monitoring** — Sentry Error Tracking, Health-Check-Endpoint (/health/)
- [x] **CI/CD Pipeline** — GitHub Actions: Lint → Test → Build → Docker
- [x] **Backup-Automatisierung** — Tägliche DB-Backups mit 7-Tage-Retention (Celery Beat)

---

## ✅ Phase 7 — Lead Machine (abgeschlossen)

> *Vollautomatische Lead-Generierung — vom Crawl bis zum Opt-In.*

- [x] **Crawl-Job System** — Branche + Region wählen, Celery Task startet OSM Overpass Crawl
- [x] **OpenStreetMap Crawler** — Firmenname, Adresse, Website, Telefon aus Overpass API extrahieren
- [x] **Auto-Anreicherung** — Website-Scanner + E-Mail-Extraktion aus Impressum pro Fund
- [x] **Auto-Scoring** — 3-Kriterien-Bewertung + Potenzial automatisch berechnen
- [x] **Duplikat-Abgleich** — Crawl-Ergebnisse gegen bestehende Leads prüfen
- [x] **Double Opt-In** — Begrüßungs-Mail mit DSGVO-konformem Bestätigungslink (Token, 7 Tage Ablauf)
- [x] **Opt-In Tracking** — `opt_in_status` (PENDING → CONFIRMED / DENIED), `opt_in_token`, `opt_in_datum` am Lead
- [x] **Auto-Pipeline** — Confirmed → "Kontaktiert", Denied → "Verloren", kein Opt-In → "Recherchiert"
- [x] **Crawl-Scheduler** — Wiederkehrende Jobs ("Jeden Montag: Gastronomie in München")
- [x] **Lead-Machine Dashboard** — Crawl-Status, Erfolgsquoten, Opt-In-Rate, Übersicht `/lead-machine`
- [x] **Bestätigungsseite** — Öffentliche Seite für Opt-In Bestätigung (kein Login erforderlich)
- [x] **Backend-Tests** — Crawler, Opt-In-Flow, Scheduler, E-Mail-Versand (41 Tests)
- [x] **Frontend-Tests** — Lead-Machine Service + Komponenten (35 Tests)

---

## 💡 Ideen-Backlog (ungeplant)

> *Vielleicht. Irgendwann. Wenn die Zeit reif ist.*

- [ ] KI-gestütztes Scoring — Automatische Website-Analyse per LLM
- [ ] Chatbot-Integration — Leads per Messenger/WhatsApp erfassen
- [ ] Mobile App — React Native / Flutter für Außendienst
- [ ] Gamification — Punkte & Badges für erfasste Leads
- [ ] Branchen-Benchmarks — Vergleich mit Industrie-Durchschnitt
- [ ] White-Label — CRM für andere Agenturen anbieten
- [ ] Offline-Modus — PWA mit Service Workers

---

## 📐 Versions-Konventionen

| Version | Bedeutung |
|---|---|
| `0.x` | Phase 0 — MVP, aktive Entwicklung |
| `1.0` | Phase 1 abgeschlossen — Produktions-ready |
| `2.0` | Phase 3 abgeschlossen — Vollständige Akquise-Pipeline |
| `3.0` | Phase 5+ — Enterprise-Features |
| `4.0` | Phase 7 — Lead Machine, vollautomatische Akquise |

---

## 🎯 Priorisierung

Neue Features werden nach dem **ICE-Score** bewertet:

- **I**mpact — Wie stark profitieren die Nutzer?
- **C**onfidence — Wie sicher sind wir, dass es funktioniert?
- **E**ase — Wie schnell ist es umsetzbar?

```
ICE = (Impact + Confidence + Ease) / 3
```

Features mit dem höchsten ICE-Score werden zuerst umgesetzt.

---

<p align="center">
  <sub>Letzte Aktualisierung: April 2026 — OMA Business</sub>
</p>
