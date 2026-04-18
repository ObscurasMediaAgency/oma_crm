export type PipelineStage = 'RECHERCHIERT' | 'KONTAKTIERT' | 'TERMIN' | 'ANGEBOT' | 'GEWONNEN' | 'VERLOREN';

export const PIPELINE_STAGES: { value: PipelineStage; label: string; icon: string; color: string }[] = [
  { value: 'RECHERCHIERT', label: 'Recherchiert', icon: 'search', color: '#78909c' },
  { value: 'KONTAKTIERT', label: 'Kontaktiert', icon: 'phone', color: '#42a5f5' },
  { value: 'TERMIN', label: 'Termin', icon: 'event', color: '#ab47bc' },
  { value: 'ANGEBOT', label: 'Angebot', icon: 'description', color: '#ff9800' },
  { value: 'GEWONNEN', label: 'Gewonnen', icon: 'emoji_events', color: '#66bb6a' },
  { value: 'VERLOREN', label: 'Verloren', icon: 'block', color: '#ef5350' },
];

export interface Lead {
  id?: number;
  firmenname: string;
  website: string;
  branche: string;
  ort: string;
  plz?: string;
  strasse?: string;
  hausnummer?: string;
  telefon?: string;
  ansprechpartner: string;
  email_kontakt: string;
  website_modern: number;
  mobil_optimiert: number;
  klar_verstaendlich: number;
  social_media: boolean;
  gesamt_score?: number;
  potenzial: string;
  datum?: string;
  erfasst_von?: number;
  erfasst_von_name?: string;
  erstellt_am?: string;
  aktualisiert_am?: string;
  kommentare?: Kommentar[];
  kommentar_count?: number;
  pipeline_stage?: PipelineStage;
  zugewiesen_an?: number | null;
  zugewiesen_an_name?: string | null;
}

export interface Kommentar {
  id: number;
  lead: number;
  autor?: number;
  autor_name: string;
  text: string;
  erstellt_am: string;
}

export interface DuplicateResult {
  id: number;
  firmenname: string;
  website: string;
  ort: string;
}

export interface ImportResult {
  created: number;
  errors: string[];
  total_errors: number;
}

export interface BulkResult {
  deleted?: number;
  updated?: number;
}

export interface LeadStats {
  total: number;
  potenzial_hoch: number;
  potenzial_mittel: number;
  potenzial_niedrig: number;
}

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  rolle: 'ADMIN' | 'MANAGER' | 'MITARBEITER' | 'RECHERCHEUR';
}

export type BenachrichtigungTyp = 'LEAD_ZUGEWIESEN' | 'KOMMENTAR' | 'MENTION' | 'STAGE_GEAENDERT' | 'AUFGABE' | 'WIEDERVORLAGE';

export interface Benachrichtigung {
  id: number;
  empfaenger: number;
  typ: BenachrichtigungTyp;
  titel: string;
  nachricht: string;
  lead: number | null;
  gelesen: boolean;
  erstellt_am: string;
}

export interface ImportExportLog {
  id: number;
  benutzer: number;
  benutzer_name: string;
  aktion: 'IMPORT' | 'EXPORT';
  dateiname: string;
  anzahl_datensaetze: number;
  anzahl_fehler: number;
  details: string;
  erstellt_am: string;
}

export interface TeamMemberStats {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  rolle: string;
  erfasste_leads: number;
  zugewiesene_leads_count: number;
  gewonnene_leads: number;
}

export interface AuthResponse {
  token: string;
  user: User;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export type AufgabeStatus = 'OFFEN' | 'IN_ARBEIT' | 'ERLEDIGT';

export interface Aufgabe {
  id: number;
  lead: number;
  titel: string;
  beschreibung: string;
  status: AufgabeStatus;
  deadline: string | null;
  zugewiesen_an: number | null;
  zugewiesen_an_name: string | null;
  erstellt_von: number;
  erstellt_von_name: string;
  erstellt_am: string;
  aktualisiert_am: string;
}

export interface EmailVorlage {
  id: number;
  name: string;
  betreff: string;
  text: string;
  erstellt_von: number;
  erstellt_am: string;
  aktualisiert_am: string;
}

export interface RenderedEmail {
  betreff: string;
  text: string;
}

export interface Aktivitaet {
  id: number;
  lead: number;
  typ: string;
  beschreibung: string;
  benutzer: number | null;
  benutzer_name: string | null;
  erstellt_am: string;
}

export interface Wiedervorlage {
  id: number;
  lead: number;
  datum: string;
  notiz: string;
  erledigt: boolean;
  erstellt_von: number;
  erstellt_von_name: string;
  erstellt_am: string;
}

export interface PipelineSummary {
  [stage: string]: number;
}

// --- Phase 5: Integrationen ---

export interface WebsiteAnalyse {
  id: number;
  lead: number;
  url: string;
  ssl_gueltig: boolean;
  mobil_optimiert: boolean;
  ladezeit_ms: number | null;
  hat_viewport_meta: boolean;
  hat_impressum: boolean;
  hat_datenschutz: boolean;
  seo_titel: string;
  seo_description: string;
  fehler: string;
  erstellt_von: number;
  erstellt_von_name: string;
  erstellt_am: string;
}

export interface EmailNachricht {
  id: number;
  lead: number;
  an: string;
  betreff: string;
  text: string;
  gesendet_von: number;
  gesendet_von_name: string;
  gesendet_am: string;
}

export type WebhookEvent = 'lead.erstellt' | 'lead.aktualisiert' | 'lead.geloescht' | 'stage.geaendert' | 'kommentar.erstellt';

export interface Webhook {
  id: number;
  url: string;
  event: WebhookEvent;
  secret?: string;
  aktiv: boolean;
  erstellt_von: number;
  erstellt_am: string;
}

export interface WebhookLog {
  id: number;
  webhook: number;
  event: string;
  payload: Record<string, unknown>;
  status_code: number | null;
  response_body: string;
  erfolg: boolean;
  erstellt_am: string;
}

export interface ApiKey {
  id: number;
  name: string;
  key: string;
  benutzer: number;
  aktiv: boolean;
  letzter_zugriff: string | null;
  erstellt_am: string;
}

// --- Phase 2: Analytics & Reporting ---

export interface ScoreVerteilung {
  range: string;
  count: number;
}

export interface TrendPunkt {
  monat: string;
  count: number;
}

export interface BranchenAnalyse {
  branche: string;
  count: number;
  avg_score: number;
  potenzial: { hoch: number; mittel: number; niedrig: number };
}

export interface RegionalDaten {
  ort: string;
  count: number;
  avg_score: number;
}

export interface ConversionStufe {
  stage: string;
  count: number;
  prozent: number;
}

export interface GespeicherterFilter {
  id?: number;
  name: string;
  filter_config: Record<string, unknown>;
  erstellt_am?: string;
  aktualisiert_am?: string;
}

// --- Phase 7: Lead Machine ---

export type OptInStatus = 'KEINER' | 'PENDING' | 'CONFIRMED' | 'DENIED' | 'EXPIRED';

export type CrawlJobStatus = 'AUSSTEHEND' | 'LAEUFT' | 'ABGESCHLOSSEN' | 'FEHLGESCHLAGEN';

export type CrawlJobQuelle = 'OSM' | 'GELBE_SEITEN';

export interface CrawlJob {
  id: number;
  branche: string;
  region: string;
  radius_km: number;
  quelle: CrawlJobQuelle;
  status: CrawlJobStatus;
  gefundene_firmen: number;
  neue_leads: number;
  duplikate: number;
  fehler_details: string;
  auto_enrich: boolean;
  auto_outreach: boolean;
  email_vorlage: number | null;
  erstellt_von: number;
  erstellt_von_name: string;
  gestartet_am: string | null;
  abgeschlossen_am: string | null;
  erstellt_am: string;
}

export type CrawlIntervall = 'TAEGLICH' | 'WOECHENTLICH' | 'MONATLICH';

export interface CrawlSchedule {
  id: number;
  name: string;
  branche: string;
  region: string;
  radius_km: number;
  intervall: CrawlIntervall;
  auto_enrich: boolean;
  auto_outreach: boolean;
  email_vorlage: number | null;
  aktiv: boolean;
  letzter_lauf: string | null;
  naechster_lauf: string | null;
  erstellt_von: number;
  erstellt_von_name: string;
  erstellt_am: string;
}

export interface BrancheOption {
  key: string;
  label: string;
  tags: string;
}

export interface LeadMachineStats {
  jobs_gesamt: number;
  jobs_laufend: number;
  jobs_abgeschlossen: number;
  jobs_fehlgeschlagen: number;
  leads_gecrawlt: number;
  duplikate_gesamt: number;
  opt_in_pending: number;
  opt_in_confirmed: number;
  opt_in_denied: number;
  opt_in_expired: number;
  opt_in_rate: number;
}

export interface OptInResult {
  success: boolean;
  firmenname: string;
  error: string;
}
