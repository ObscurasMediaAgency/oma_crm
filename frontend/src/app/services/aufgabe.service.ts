import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { Aufgabe, PaginatedResponse } from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class AufgabeService {
  private readonly apiUrl = `${environment.apiUrl}/aufgaben`;

  constructor(private http: HttpClient) {}

  list(params?: { lead?: number; status?: string; zugewiesen_an?: number }): Observable<PaginatedResponse<Aufgabe>> {
    let httpParams = new HttpParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) httpParams = httpParams.set(key, String(value));
      });
    }
    return this.http.get<PaginatedResponse<Aufgabe>>(`${this.apiUrl}/`, { params: httpParams });
  }

  create(aufgabe: Partial<Aufgabe>): Observable<Aufgabe> {
    return this.http.post<Aufgabe>(`${this.apiUrl}/`, aufgabe);
  }

  update(id: number, aufgabe: Partial<Aufgabe>): Observable<Aufgabe> {
    return this.http.patch<Aufgabe>(`${this.apiUrl}/${id}/`, aufgabe);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}/`);
  }
}
