import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import {
  WebsiteAnalyse, EmailNachricht,
  Webhook, WebhookLog, ApiKey,
  PaginatedResponse,
} from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class IntegrationService {
  private readonly baseUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // --- Website-Analyse ---

  getAnalysen(leadId?: number): Observable<PaginatedResponse<WebsiteAnalyse>> {
    let params = new HttpParams();
    if (leadId) params = params.set('lead', leadId.toString());
    return this.http.get<PaginatedResponse<WebsiteAnalyse>>(
      `${this.baseUrl}/website-analysen/`, { params },
    );
  }

  scanWebsite(leadId: number, url?: string): Observable<WebsiteAnalyse> {
    const body: Record<string, unknown> = { lead_id: leadId };
    if (url) body['url'] = url;
    return this.http.post<WebsiteAnalyse>(
      `${this.baseUrl}/website-analysen/scan/`, body,
    );
  }

  // --- E-Mail-Nachrichten ---

  getEmails(leadId?: number): Observable<PaginatedResponse<EmailNachricht>> {
    let params = new HttpParams();
    if (leadId) params = params.set('lead', leadId.toString());
    return this.http.get<PaginatedResponse<EmailNachricht>>(
      `${this.baseUrl}/emails/`, { params },
    );
  }

  sendEmail(data: { lead: number; an: string; betreff: string; text: string }): Observable<EmailNachricht> {
    return this.http.post<EmailNachricht>(
      `${this.baseUrl}/emails/`, data,
    );
  }

  // --- Webhooks ---

  getWebhooks(): Observable<PaginatedResponse<Webhook>> {
    return this.http.get<PaginatedResponse<Webhook>>(
      `${this.baseUrl}/webhooks/`,
    );
  }

  createWebhook(data: Partial<Webhook>): Observable<Webhook> {
    return this.http.post<Webhook>(
      `${this.baseUrl}/webhooks/`, data,
    );
  }

  updateWebhook(id: number, data: Partial<Webhook>): Observable<Webhook> {
    return this.http.patch<Webhook>(
      `${this.baseUrl}/webhooks/${id}/`, data,
    );
  }

  deleteWebhook(id: number): Observable<void> {
    return this.http.delete<void>(
      `${this.baseUrl}/webhooks/${id}/`,
    );
  }

  testWebhook(id: number): Observable<WebhookLog> {
    return this.http.post<WebhookLog>(
      `${this.baseUrl}/webhooks/${id}/test/`, {},
    );
  }

  getWebhookLogs(id: number): Observable<WebhookLog[]> {
    return this.http.get<WebhookLog[]>(
      `${this.baseUrl}/webhooks/${id}/logs/`,
    );
  }

  // --- API-Keys ---

  getApiKeys(): Observable<PaginatedResponse<ApiKey>> {
    return this.http.get<PaginatedResponse<ApiKey>>(
      `${this.baseUrl}/api-keys/`,
    );
  }

  createApiKey(name: string): Observable<ApiKey> {
    return this.http.post<ApiKey>(
      `${this.baseUrl}/api-keys/`, { name },
    );
  }

  deleteApiKey(id: number): Observable<void> {
    return this.http.delete<void>(
      `${this.baseUrl}/api-keys/${id}/`,
    );
  }

  regenerateApiKey(id: number): Observable<ApiKey> {
    return this.http.post<ApiKey>(
      `${this.baseUrl}/api-keys/${id}/regenerate/`, {},
    );
  }
}
