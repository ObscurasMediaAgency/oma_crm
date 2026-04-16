import { Component, Inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatChipsModule } from '@angular/material/chips';
import { MatDividerModule } from '@angular/material/divider';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { Kommentar, Lead } from '../../models/interfaces';
import { LeadService } from '../../services/lead.service';

@Component({
  selector: 'app-lead-detail-dialog',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatDialogModule, MatButtonModule, MatIconModule,
    MatFormFieldModule, MatInputModule, MatChipsModule,
    MatDividerModule, MatSnackBarModule,
  ],
  template: `
    <h2 mat-dialog-title>
      {{ lead.firmenname }}
      <span class="potenzial-chip" [class]="'potenzial-' + lead.potenzial.toLowerCase()">
        {{ lead.potenzial }}
      </span>
    </h2>

    <mat-dialog-content>
      <!-- Lead-Details -->
      <div class="detail-grid">
        <div class="detail-item">
          <span class="label">Website</span>
          <a [href]="lead.website" target="_blank" rel="noopener">{{ lead.website || '—' }}</a>
        </div>
        <div class="detail-item">
          <span class="label">Branche</span>
          <span>{{ lead.branche }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Ort</span>
          <span>{{ lead.ort }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Ansprechpartner</span>
          <span>{{ lead.ansprechpartner || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">E-Mail / Kontakt</span>
          <span>{{ lead.email_kontakt || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Gesamt-Score</span>
          <span class="score-badge" [class]="getScoreClass(lead.gesamt_score || 0)">{{ lead.gesamt_score }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Website Modern</span>
          <span>{{ lead.website_modern }}/5</span>
        </div>
        <div class="detail-item">
          <span class="label">Mobil Optimiert</span>
          <span>{{ lead.mobil_optimiert }}/5</span>
        </div>
        <div class="detail-item">
          <span class="label">Klar Verständlich</span>
          <span>{{ lead.klar_verstaendlich }}/5</span>
        </div>
        <div class="detail-item">
          <span class="label">Social Media</span>
          <mat-icon [class.active-social]="lead.social_media">
            {{ lead.social_media ? 'check_circle' : 'cancel' }}
          </mat-icon>
        </div>
        <div class="detail-item">
          <span class="label">Erfasst am</span>
          <span>{{ lead.datum }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Erfasst von</span>
          <span>{{ lead.erfasst_von_name || '—' }}</span>
        </div>
      </div>

      <mat-divider class="divider"></mat-divider>

      <!-- Kommentare -->
      <h3>
        <mat-icon>comment</mat-icon>
        Kommentare ({{ kommentare.length }})
      </h3>

      <div class="kommentar-input">
        <mat-form-field appearance="outline" class="full-width">
          <mat-label>Neuer Kommentar...</mat-label>
          <textarea matInput [(ngModel)]="neuerKommentar" rows="2"></textarea>
        </mat-form-field>
        <button mat-raised-button color="primary" (click)="addKommentar()"
                [disabled]="!neuerKommentar.trim() || submitting">
          <mat-icon>send</mat-icon> Senden
        </button>
      </div>

      <div class="kommentare-list">
        @for (k of kommentare; track k.id) {
          <div class="kommentar">
            <div class="kommentar-header">
              <strong>{{ k.autor_name }}</strong>
              <span class="kommentar-date">{{ k.erstellt_am | date:'dd.MM.yyyy HH:mm' }}</span>
              <button mat-icon-button class="kommentar-delete" matTooltip="Löschen"
                      (click)="deleteKommentar(k)">
                <mat-icon>close</mat-icon>
              </button>
            </div>
            <p class="kommentar-text">{{ k.text }}</p>
          </div>
        }
        @if (kommentare.length === 0) {
          <p class="no-comments">Noch keine Kommentare vorhanden.</p>
        }
      </div>
    </mat-dialog-content>

    <mat-dialog-actions align="end">
      <button mat-button (click)="dialogRef.close(edited ? 'edited' : null)">Schließen</button>
    </mat-dialog-actions>
  `,
  styles: [`
    .detail-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.75rem 2rem;
    }
    .detail-item { display: flex; flex-direction: column; }
    .label { font-size: 0.75rem; opacity: 0.5; text-transform: uppercase; letter-spacing: 0.05em; }
    .detail-item a { color: #1976d2; text-decoration: none; }
    .detail-item a:hover { text-decoration: underline; }

    .score-badge {
      padding: 0.15rem 0.5rem;
      border-radius: 12px;
      font-weight: 600;
      font-size: 0.85rem;
      display: inline-block;
    }
    .score-low { background: #e8f5e9; color: #2e7d32; }
    .score-mid { background: #fff3e0; color: #e65100; }
    .score-high { background: #efebe9; color: #795548; }

    .potenzial-chip {
      padding: 0.15rem 0.6rem;
      border-radius: 12px;
      font-size: 0.7rem;
      font-weight: 600;
      vertical-align: middle;
      margin-left: 0.5rem;
    }
    .potenzial-hoch { background: #c8e6c9; color: #1b5e20; }
    .potenzial-mittel { background: #fff9c4; color: #f57f17; }
    .potenzial-niedrig { background: #e0e0e0; color: #616161; }

    .active-social { color: #4caf50; }

    .divider { margin: 1.5rem 0; }
    h3 { display: flex; align-items: center; gap: 0.5rem; margin: 0 0 1rem; }

    .kommentar-input { display: flex; gap: 0.5rem; align-items: flex-start; }
    .full-width { flex: 1; }

    .kommentare-list { max-height: 300px; overflow-y: auto; }
    .kommentar {
      padding: 0.75rem;
      border-radius: 8px;
      background: rgba(0,0,0,0.03);
      margin-bottom: 0.5rem;
    }
    .kommentar-header {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      font-size: 0.85rem;
    }
    .kommentar-date { opacity: 0.5; font-size: 0.75rem; }
    .kommentar-delete { margin-left: auto; }
    .kommentar-delete mat-icon { font-size: 16px; width: 16px; height: 16px; }
    .kommentar-text { margin: 0.25rem 0 0; font-size: 0.9rem; white-space: pre-wrap; }
    .no-comments { opacity: 0.4; text-align: center; padding: 1rem; }
  `]
})
export class LeadDetailDialogComponent implements OnInit {
  lead: Lead;
  kommentare: Kommentar[] = [];
  neuerKommentar = '';
  submitting = false;
  edited = false;

  constructor(
    public dialogRef: MatDialogRef<LeadDetailDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: Lead,
    private leadService: LeadService,
    private snackBar: MatSnackBar,
  ) {
    this.lead = { ...data };
  }

  ngOnInit() {
    this.loadKommentare();
  }

  loadKommentare() {
    if (this.lead.id) {
      this.leadService.getKommentare(this.lead.id).subscribe(res => {
        this.kommentare = Array.isArray(res) ? res : (res as any).results || [];
      });
    }
  }

  addKommentar() {
    if (!this.neuerKommentar.trim() || !this.lead.id) return;
    this.submitting = true;
    this.leadService.addKommentar(this.lead.id, this.neuerKommentar.trim()).subscribe({
      next: (k) => {
        this.kommentare.unshift(k);
        this.neuerKommentar = '';
        this.submitting = false;
        this.edited = true;
      },
      error: () => {
        this.submitting = false;
        this.snackBar.open('Kommentar konnte nicht gespeichert werden.', 'OK', { duration: 3000 });
      },
    });
  }

  deleteKommentar(k: Kommentar) {
    if (confirm('Kommentar löschen?')) {
      this.leadService.deleteKommentar(k.id).subscribe(() => {
        this.kommentare = this.kommentare.filter(c => c.id !== k.id);
        this.edited = true;
      });
    }
  }

  getScoreClass(score: number): string {
    if (score <= 2.5) return 'score-badge score-low';
    if (score <= 3.5) return 'score-badge score-mid';
    return 'score-badge score-high';
  }
}
