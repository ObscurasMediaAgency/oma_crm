import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { environment } from '../../environments/environment';
import {
  CrawlJob,
  CrawlSchedule,
  BrancheOption,
  LeadMachineStats,
  OptInResult,
} from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class LeadMachineService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // ── Crawl Jobs ──

  getCrawlJobs(): Observable<CrawlJob[]> {
    return this.http.get<{ results: CrawlJob[] }>(`${this.api}/crawl-jobs/`).pipe(
      map(res => res.results),
    );
  }

  getCrawlJob(id: number): Observable<CrawlJob> {
    return this.http.get<CrawlJob>(`${this.api}/crawl-jobs/${id}/`);
  }

  createCrawlJob(data: Partial<CrawlJob>): Observable<CrawlJob> {
    return this.http.post<CrawlJob>(`${this.api}/crawl-jobs/`, data);
  }

  deleteCrawlJob(id: number): Observable<void> {
    return this.http.delete<void>(`${this.api}/crawl-jobs/${id}/`);
  }

  startenCrawlJob(id: number): Observable<{ status: string; job_id: number }> {
    return this.http.post<{ status: string; job_id: number }>(
      `${this.api}/crawl-jobs/${id}/starten/`,
      {}
    );
  }

  schnellCrawl(data: Partial<CrawlJob>): Observable<CrawlJob> {
    return this.http.post<CrawlJob>(`${this.api}/crawl-jobs/schnell-crawl/`, data);
  }

  getBranchen(quelle?: string): Observable<BrancheOption[]> {
    const params = quelle ? `?quelle=${quelle}` : '';
    return this.http.get<BrancheOption[]>(`${this.api}/crawl-jobs/branchen/${params}`);
  }

  getQuellen(): Observable<{ key: string; label: string }[]> {
    return this.http.get<{ key: string; label: string }[]>(`${this.api}/crawl-jobs/quellen/`);
  }

  getStatistik(): Observable<LeadMachineStats> {
    return this.http.get<LeadMachineStats>(`${this.api}/crawl-jobs/statistik/`);
  }

  // ── Crawl Schedules ──

  getCrawlSchedules(): Observable<CrawlSchedule[]> {
    return this.http.get<{ results: CrawlSchedule[] }>(`${this.api}/crawl-schedules/`).pipe(
      map(res => res.results),
    );
  }

  createCrawlSchedule(data: Partial<CrawlSchedule>): Observable<CrawlSchedule> {
    return this.http.post<CrawlSchedule>(`${this.api}/crawl-schedules/`, data);
  }

  updateCrawlSchedule(id: number, data: Partial<CrawlSchedule>): Observable<CrawlSchedule> {
    return this.http.patch<CrawlSchedule>(`${this.api}/crawl-schedules/${id}/`, data);
  }

  deleteCrawlSchedule(id: number): Observable<void> {
    return this.http.delete<void>(`${this.api}/crawl-schedules/${id}/`);
  }

  toggleCrawlSchedule(id: number): Observable<CrawlSchedule> {
    return this.http.post<CrawlSchedule>(`${this.api}/crawl-schedules/${id}/toggle/`, {});
  }

  // ── Opt-In (öffentlich) ──

  confirmOptIn(token: string): Observable<OptInResult> {
    return this.http.get<OptInResult>(`${this.api}/opt-in/bestaetigen/${token}/`);
  }

  denyOptIn(token: string): Observable<OptInResult> {
    return this.http.get<OptInResult>(`${this.api}/opt-in/ablehnen/${token}/`);
  }
}
