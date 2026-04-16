import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { Lead, LeadStats, PaginatedResponse } from '../models/interfaces';
import { LoggingService } from './logging.service';

@Injectable({ providedIn: 'root' })
export class LeadService {
  private readonly apiUrl = `${environment.apiUrl}/leads`;

  constructor(private http: HttpClient, private logger: LoggingService) {}

  getLeads(params?: {
    page?: number;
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
    window.open(`${this.apiUrl}/export/?format=csv`, '_blank');
  }
}
