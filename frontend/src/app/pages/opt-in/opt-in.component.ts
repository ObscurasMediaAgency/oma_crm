import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { LeadMachineService } from '../../services/lead-machine.service';
import { OptInResult } from '../../models/interfaces';

@Component({
  selector: 'app-opt-in',
  standalone: true,
  imports: [CommonModule, MatCardModule, MatIconModule, MatProgressSpinnerModule],
  template: `
    <div class="opt-in-container">
      <mat-card class="opt-in-card">
        <mat-card-content>
          <div *ngIf="loading" class="center">
            <mat-spinner diameter="48"></mat-spinner>
            <p>Wird verarbeitet...</p>
          </div>

          <div *ngIf="!loading && result && result.success" class="center success">
            <mat-icon>{{ action === 'bestaetigen' ? 'check_circle' : 'info' }}</mat-icon>
            <h2 *ngIf="action === 'bestaetigen'">Vielen Dank!</h2>
            <h2 *ngIf="action === 'ablehnen'">Abmeldung erfolgreich</h2>
            <p *ngIf="action === 'bestaetigen'">
              Ihre Kontaktfreigabe für <strong>{{ result.firmenname }}</strong> wurde bestätigt.
              Wir werden Sie in Kürze kontaktieren.
            </p>
            <p *ngIf="action === 'ablehnen'">
              Ihre Daten für <strong>{{ result.firmenname }}</strong> wurden entfernt.
              Sie werden keine weiteren Nachrichten erhalten.
            </p>
          </div>

          <div *ngIf="!loading && result && !result.success" class="center error">
            <mat-icon>error</mat-icon>
            <h2>Fehler</h2>
            <p>{{ result.error }}</p>
          </div>

          <div *ngIf="!loading && !result" class="center error">
            <mat-icon>link_off</mat-icon>
            <h2>Ungültiger Link</h2>
            <p>Dieser Link ist nicht gültig oder bereits abgelaufen.</p>
          </div>
        </mat-card-content>
      </mat-card>
    </div>
  `,
  styles: [`
    .opt-in-container {
      display: flex; justify-content: center; align-items: center;
      min-height: 80vh; padding: 24px; background: var(--crm-bg);
    }
    .opt-in-card { max-width: 500px; width: 100%; }
    .center { text-align: center; padding: 32px 16px; }
    .center mat-icon { font-size: 64px; width: 64px; height: 64px; margin-bottom: 16px; }
    .success mat-icon { color: var(--crm-success); }
    .error mat-icon { color: var(--crm-danger); }
    h2 { margin: 8px 0; }
    p { color: var(--crm-text-muted); }
  `],
})
export class OptInComponent implements OnInit {
  loading = true;
  action: 'bestaetigen' | 'ablehnen' = 'bestaetigen';
  result: OptInResult | null = null;

  constructor(
    private route: ActivatedRoute,
    private lmService: LeadMachineService,
  ) {}

  ngOnInit(): void {
    const token = this.route.snapshot.paramMap.get('token') || '';
    this.action = this.route.snapshot.data['action'] || 'bestaetigen';

    if (!token) {
      this.loading = false;
      return;
    }

    const call$ = this.action === 'bestaetigen'
      ? this.lmService.confirmOptIn(token)
      : this.lmService.denyOptIn(token);

    call$.subscribe({
      next: (res) => {
        this.result = res;
        this.loading = false;
      },
      error: () => {
        this.result = null;
        this.loading = false;
      },
    });
  }
}
