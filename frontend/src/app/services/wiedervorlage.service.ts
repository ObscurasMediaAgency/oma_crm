import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { Wiedervorlage, PaginatedResponse } from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class WiedervorlageService {
  private readonly apiUrl = `${environment.apiUrl}/wiedervorlagen`;

  constructor(private http: HttpClient) {}

  list(params?: { lead?: number; erledigt?: boolean }): Observable<PaginatedResponse<Wiedervorlage>> {
    let httpParams = new HttpParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) httpParams = httpParams.set(key, String(value));
      });
    }
    return this.http.get<PaginatedResponse<Wiedervorlage>>(`${this.apiUrl}/`, { params: httpParams });
  }

  create(wv: Partial<Wiedervorlage>): Observable<Wiedervorlage> {
    return this.http.post<Wiedervorlage>(`${this.apiUrl}/`, wv);
  }

  update(id: number, wv: Partial<Wiedervorlage>): Observable<Wiedervorlage> {
    return this.http.patch<Wiedervorlage>(`${this.apiUrl}/${id}/`, wv);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}/`);
  }
}
