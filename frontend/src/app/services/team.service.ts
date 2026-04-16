import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { ImportExportLog, PaginatedResponse, TeamMemberStats, User } from '../models/interfaces';

@Injectable({ providedIn: 'root' })
export class TeamService {
  private readonly leadsUrl = `${environment.apiUrl}/leads`;
  private readonly logsUrl = `${environment.apiUrl}/import-export-logs`;
  private readonly usersUrl = `${environment.apiUrl}/auth/users`;

  constructor(private http: HttpClient) {}

  getTeamStats(): Observable<TeamMemberStats[]> {
    return this.http.get<TeamMemberStats[]>(`${this.leadsUrl}/team-stats/`);
  }

  getUsers(): Observable<User[]> {
    return this.http.get<User[]>(`${this.usersUrl}/`);
  }

  getImportExportLogs(aktion?: string): Observable<PaginatedResponse<ImportExportLog>> {
    let params = new HttpParams();
    if (aktion) params = params.set('aktion', aktion);
    return this.http.get<PaginatedResponse<ImportExportLog>>(`${this.logsUrl}/`, { params });
  }
}
