import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { EmailVorlage, PaginatedResponse } from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class EmailVorlageService {
  private readonly apiUrl = `${environment.apiUrl}/email-vorlagen`;

  constructor(private http: HttpClient) {}

  list(): Observable<PaginatedResponse<EmailVorlage>> {
    return this.http.get<PaginatedResponse<EmailVorlage>>(`${this.apiUrl}/`);
  }

  create(vorlage: Partial<EmailVorlage>): Observable<EmailVorlage> {
    return this.http.post<EmailVorlage>(`${this.apiUrl}/`, vorlage);
  }

  update(id: number, vorlage: Partial<EmailVorlage>): Observable<EmailVorlage> {
    return this.http.patch<EmailVorlage>(`${this.apiUrl}/${id}/`, vorlage);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}/`);
  }
}
