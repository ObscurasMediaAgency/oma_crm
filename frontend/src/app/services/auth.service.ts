import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { tap } from 'rxjs/operators';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { AuthResponse, User } from '../models/interfaces';
import { LoggingService } from './logging.service';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly apiUrl = `${environment.apiUrl}/auth`;
  currentUser = signal<User | null>(null);

  constructor(private http: HttpClient, private router: Router, private logger: LoggingService) {
    this.loadUser();
  }

  get token(): string | null {
    return localStorage.getItem('token');
  }

  get isLoggedIn(): boolean {
    return !!this.token;
  }

  login(username: string, password: string): Observable<AuthResponse> {
    this.logger.info(`Login-Versuch: user=${username}`);
    return this.http.post<AuthResponse>(`${this.apiUrl}/login/`, { username, password }).pipe(
      tap(res => {
        localStorage.setItem('token', res.token);
        this.currentUser.set(res.user);
        this.logger.info(`Login erfolgreich: user=${res.user.username} rolle=${res.user.rolle}`);
      })
    );
  }

  register(data: { username: string; password: string; email: string; first_name: string; last_name: string }): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.apiUrl}/register/`, data).pipe(
      tap(res => {
        localStorage.setItem('token', res.token);
        this.currentUser.set(res.user);
      })
    );
  }

  logout(): void {
    this.logger.info(`Logout: user=${this.currentUser()?.username}`);
    this.http.post(`${this.apiUrl}/logout/`, {}).subscribe();
    localStorage.removeItem('token');
    this.currentUser.set(null);
    this.router.navigate(['/login']);
  }

  private loadUser(): void {
    if (this.token) {
      this.http.get<User>(`${this.apiUrl}/me/`).subscribe({
        next: user => this.currentUser.set(user),
        error: () => {
          localStorage.removeItem('token');
          this.currentUser.set(null);
        }
      });
    }
  }
}
