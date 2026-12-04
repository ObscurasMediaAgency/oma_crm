import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatCardModule, MatFormFieldModule, MatInputModule,
    MatButtonModule, MatProgressSpinnerModule,
  ],
  template: `
    <div class="login-wrapper">
      <img class="login-logo" src="/logo.png" alt="OBSCURAS Logo" />
      <mat-card class="login-card">
        <mat-card-header>
          <mat-card-title>OMA CRM – Anmelden</mat-card-title>
        </mat-card-header>
        <mat-card-content>
          @if (error()) {
            <p class="error">{{ error() }}</p>
          }
          <form (ngSubmit)="onLogin()" #loginForm="ngForm">
            <mat-form-field appearance="outline" class="full-width">
              <mat-label>Benutzername</mat-label>
              <input matInput [(ngModel)]="username" name="username" required />
            </mat-form-field>
            <mat-form-field appearance="outline" class="full-width">
              <mat-label>Passwort</mat-label>
              <input matInput type="password" [(ngModel)]="password" name="password" required />
            </mat-form-field>
            <button mat-flat-button color="primary" type="submit" class="full-width"
                    [disabled]="loading()">
              @if (loading()) {
                <mat-spinner diameter="20"></mat-spinner>
              } @else {
                Anmelden
              }
            </button>
          </form>
        </mat-card-content>
      </mat-card>
    </div>
  `,
  styles: [`
    .login-wrapper {
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      background: var(--crm-bg);
    }
    .login-logo {
      width: 120px;
      height: auto;
      margin-bottom: 1.5rem;
    }
    .login-card {
      width: 100%;
      max-width: 400px;
      padding: 2rem;
    }
    .full-width { width: 100%; }
    .error {
      color: var(--crm-danger);
      margin-bottom: 1rem;
      text-align: center;
    }
    mat-form-field { margin-bottom: 0.5rem; }
  `]
})
export class LoginComponent {
  username = '';
  password = '';
  loading = signal(false);
  error = signal('');

  constructor(private auth: AuthService, private router: Router) {}

  onLogin() {
    this.loading.set(true);
    this.error.set('');
    this.auth.login(this.username, this.password).subscribe({
      next: () => {
        this.loading.set(false);
        this.router.navigate(['/']);
      },
      error: () => {
        this.loading.set(false);
        this.error.set('Ungültige Anmeldedaten.');
      }
    });
  }
}
