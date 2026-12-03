import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, map, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { BulkResult, DuplicateResult, ImportResult, Kommentar, Lead, LeadStats, PaginatedResponse, PipelineSummary, Aktivitaet, RenderedEmail, ScoreVerteilung, TrendPunkt, BranchenAnalyse, RegionalDaten, ConversionStufe, GespeicherterFilter } from '../models/interfaces';
import { LoggingService } from './logging.service';

@Injectable({ providedIn: 'root' })
export class LeadService {
  private readonly apiUrl = `${environment.apiUrl}/leads`;
  private readonly kommentarUrl = `${environment.apiUrl}/kommentare`;

  constructor(private http: HttpClient, private logger: LoggingService) {}

  getLeads(params?: {
    page?: number;
    page_size?: number;
    search?: string;
    ordering?: string;
    potenzial?: string;
    branche?: string;
    ort?: string;
  }): Observable<PaginatedResponse<Lead>> {
    let httpParams = new HttpParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          httpParams = httpParams.set(key, String(value));
        }
      });
    }
    return this.http.get<PaginatedResponse<Lead>>(`${this.apiUrl}/`, { params: httpParams });
  }

  getLead(id: number): Observable<Lead> {
    return this.http.get<Lead>(`${this.apiUrl}/${id}/`);
  }

  createLead(lead: Partial<Lead>): Observable<Lead> {
    return this.http.post<Lead>(`${this.apiUrl}/`, lead).pipe(
      tap(created => this.logger.info(`Lead erstellt: id=${created.id} firma="${created.firmenname}"`))
    );
  }

  updateLead(id: number, lead: Partial<Lead>): Observable<Lead> {
    return this.http.patch<Lead>(`${this.apiUrl}/${id}/`, lead).pipe(
      tap(updated => this.logger.info(`Lead aktualisiert: id=${updated.id} firma="${updated.firmenname}"`))
    );
  }

  deleteLead(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}/`).pipe(
      tap(() => this.logger.info(`Lead gelöscht: id=${id}`))
    );
  }

  getStats(): Observable<LeadStats> {
    return this.http.get<LeadStats>(`${this.apiUrl}/stats/`);
  }

  exportCsv(): void {
    this.logger.info('CSV-Export gestartet');
    this.http.get(`${this.apiUrl}/export/`, { responseType: 'blob', observe: 'response' }).subscribe({
      next: (resp) => {
        const disposition = resp.headers.get('Content-Disposition') || '';
        const match = disposition.match(/filename="?([^"]+)"?/);
        const filename = match?.[1] || `leads_export_${new Date().toISOString().slice(0, 10)}.csv`;
        const url = window.URL.createObjectURL(resp.body!);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        window.URL.revokeObjectURL(url);
        this.logger.info('CSV-Export heruntergeladen');
      },
      error: (err) => this.logger.error('CSV-Export fehlgeschlagen', err),
    });
  }

  // --- Phase 1 Features ---

  checkDuplicates(firmenname: string, website: string, excludeId?: number): Observable<{ duplicates: DuplicateResult[] }> {
    return this.http.post<{ duplicates: DuplicateResult[] }>(`${this.apiUrl}/check-duplicates/`, {
      firmenname, website, exclude_id: excludeId
    });
  }

  importCsv(file: File): Observable<ImportResult> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<ImportResult>(`${this.apiUrl}/import-csv/`, formData).pipe(
      tap(result => this.logger.info(`CSV-Import: ${result.created} erstellt, ${result.total_errors} Fehler`))
    );
  }

  bulkDelete(ids: number[]): Observable<BulkResult> {
    return this.http.post<BulkResult>(`${this.apiUrl}/bulk-delete/`, { ids }).pipe(
      tap(result => this.logger.info(`Bulk-Delete: ${result.deleted} gelöscht`))
    );
  }

  bulkUpdate(ids: number[], updates: Record<string, string>): Observable<BulkResult> {
    return this.http.post<BulkResult>(`${this.apiUrl}/bulk-update/`, { ids, updates }).pipe(
      tap(result => this.logger.info(`Bulk-Update: ${result.updated} aktualisiert`))
    );
  }

  // Kommentare
  getKommentare(leadId: number): Observable<Kommentar[]> {
    return this.http.get<Kommentar[]>(`${this.kommentarUrl}/`, { params: { lead: String(leadId) } });
  }

  addKommentar(leadId: number, text: string): Observable<Kommentar> {
    return this.http.post<Kommentar>(`${this.kommentarUrl}/`, { lead: leadId, text });
  }

  deleteKommentar(id: number): Observable<void> {
    return this.http.delete<void>(`${this.kommentarUrl}/${id}/`);
  }

  // --- Phase 3: Pipeline & Workflow ---

  setStage(leadId: number, stage: string): Observable<Lead> {
    return this.http.post<Lead>(`${this.apiUrl}/${leadId}/set-stage/`, { stage }).pipe(
      tap(l => this.logger.info(`Lead ${leadId} → Stage ${stage}`))
    );
  }

  assignLead(leadId: number, userId?: number): Observable<Lead> {
    const body = userId ? { user_id: userId } : {};
    return this.http.post<Lead>(`${this.apiUrl}/${leadId}/assign/`, body).pipe(
      tap(l => this.logger.info(`Lead ${leadId} zugewiesen an User ${userId ?? 'niemand'}`))
    );
  }

  getPipelineSummary(): Observable<PipelineSummary> {
    return this.http.get<PipelineSummary>(`${this.apiUrl}/pipeline-summary/`);
  }

  getAktivitaeten(leadId: number): Observable<Aktivitaet[]> {
    return this.http.get<Aktivitaet[]>(`${this.apiUrl}/${leadId}/aktivitaeten/`);
  }

  renderEmail(leadId: number, vorlageId: number): Observable<RenderedEmail> {
    return this.http.post<RenderedEmail>(`${this.apiUrl}/${leadId}/render-email/`, { vorlage_id: vorlageId });
  }

  // --- Phase 2: Analytics & Reporting ---

  getScoreVerteilung(): Observable<ScoreVerteilung[]> {
    return this.http.get<ScoreVerteilung[]>(`${this.apiUrl}/analytics/score-verteilung/`);
  }

  getTrends(): Observable<TrendPunkt[]> {
    return this.http.get<TrendPunkt[]>(`${this.apiUrl}/analytics/trends/`);
  }

  getBranchenAnalyse(): Observable<BranchenAnalyse[]> {
    return this.http.get<BranchenAnalyse[]>(`${this.apiUrl}/analytics/branchen/`);
  }

  getRegionalDaten(): Observable<RegionalDaten[]> {
    return this.http.get<RegionalDaten[]>(`${this.apiUrl}/analytics/regional/`);
  }

  getConversionFunnel(): Observable<ConversionStufe[]> {
    return this.http.get<ConversionStufe[]>(`${this.apiUrl}/analytics/conversion/`);
  }

  exportPdf(): void {
    this.logger.info('PDF-Export gestartet');
    this.http.get(`${this.apiUrl}/export-pdf/`, { responseType: 'blob', observe: 'response' }).subscribe({
      next: (resp) => {
        const disposition = resp.headers.get('Content-Disposition') || '';
        const match = disposition.match(/filename="?([^"]+)"?/);
        const filename = match?.[1] || `leads_export_${new Date().toISOString().slice(0, 10)}.pdf`;
        const url = window.URL.createObjectURL(resp.body!);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        window.URL.revokeObjectURL(url);
        this.logger.info('PDF-Export heruntergeladen');
      },
      error: (err) => this.logger.error('PDF-Export fehlgeschlagen', err),
    });
  }

  // Gespeicherte Filter
  private readonly filterUrl = `${environment.apiUrl}/gespeicherte-filter`;

  getGespeicherteFilter(): Observable<GespeicherterFilter[]> {
    return this.http.get<PaginatedResponse<GespeicherterFilter>>(`${this.filterUrl}/`).pipe(
      map(res => res.results),
    );
  }

  saveFilter(filter: Partial<GespeicherterFilter>): Observable<GespeicherterFilter> {
    return this.http.post<GespeicherterFilter>(`${this.filterUrl}/`, filter);
  }

  deleteFilter(id: number): Observable<void> {
    return this.http.delete<void>(`${this.filterUrl}/${id}/`);
  }
}
