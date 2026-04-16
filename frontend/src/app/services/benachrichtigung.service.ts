import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { Benachrichtigung, PaginatedResponse } from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class BenachrichtigungService {
  private readonly apiUrl = `${environment.apiUrl}/benachrichtigungen`;

  constructor(private http: HttpClient) {}

  getAll(): Observable<PaginatedResponse<Benachrichtigung>> {
    return this.http.get<PaginatedResponse<Benachrichtigung>>(`${this.apiUrl}/`);
  }

  getUnreadCount(): Observable<{ count: number }> {
    return this.http.get<{ count: number }>(`${this.apiUrl}/ungelesen/`);
  }

  markAsRead(id: number): Observable<Benachrichtigung> {
    return this.http.patch<Benachrichtigung>(`${this.apiUrl}/${id}/`, { gelesen: true });
  }

  markAllAsRead(): Observable<{ updated: number }> {
    return this.http.post<{ updated: number }>(`${this.apiUrl}/alle-gelesen/`, {});
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}/`);
  }
}
