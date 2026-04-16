export interface Lead {
  id?: number;
  firmenname: string;
  website: string;
  branche: string;
  ort: string;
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
  rolle: 'ADMIN' | 'MITARBEITER';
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
