import { Component, Inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatButtonModule } from '@angular/material/button';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { Lead } from '../../models/interfaces';
import { LeadService } from '../../services/lead.service';

@Component({
  selector: 'app-lead-form-dialog',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatDialogModule, MatFormFieldModule, MatInputModule,
    MatSelectModule, MatSlideToggleModule, MatButtonModule,
    MatSnackBarModule,
  ],
  template: `
    <h2 mat-dialog-title>{{ isEdit ? 'Lead bearbeiten' : 'Neuer Lead' }}</h2>
    <mat-dialog-content>
      <form #leadForm="ngForm" class="lead-form">
        <!-- Stammdaten -->
        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>FIRMENNAME</mat-label>
            <input matInput [(ngModel)]="lead.firmenname" name="firmenname" required />
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>WEBSITE</mat-label>
            <input matInput [(ngModel)]="lead.website" name="website" placeholder="https://..." />
          </mat-form-field>
        </div>

        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>BRANCHE</mat-label>
            <input matInput [(ngModel)]="lead.branche" name="branche" required />
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>ORT</mat-label>
            <input matInput [(ngModel)]="lead.ort" name="ort" required />
          </mat-form-field>
        </div>

        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>ANSPRECHPARTNER</mat-label>
            <input matInput [(ngModel)]="lead.ansprechpartner" name="ansprechpartner" />
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>E-MAIL / KONTAKT</mat-label>
            <input matInput [(ngModel)]="lead.email_kontakt" name="email_kontakt" />
          </mat-form-field>
        </div>

        <!-- Bewertungen -->
        <h3>Bewertungen (1-5)</h3>
        <div class="form-row three-col">
          <mat-form-field appearance="outline">
            <mat-label>WEBSITE MODERN?</mat-label>
            <mat-select [(ngModel)]="lead.website_modern" name="website_modern" required>
              @for (n of scores; track n) {
                <mat-option [value]="n">{{ n }}</mat-option>
              }
            </mat-select>
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>MOBIL OPTIMIERT?</mat-label>
            <mat-select [(ngModel)]="lead.mobil_optimiert" name="mobil_optimiert" required>
              @for (n of scores; track n) {
                <mat-option [value]="n">{{ n }}</mat-option>
              }
            </mat-select>
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>KLAR VERSTÄNDLICH?</mat-label>
            <mat-select [(ngModel)]="lead.klar_verstaendlich" name="klar_verstaendlich" required>
              @for (n of scores; track n) {
                <mat-option [value]="n">{{ n }}</mat-option>
              }
            </mat-select>
          </mat-form-field>
        </div>

        <!-- Social Media & Potenzial -->
        <div class="form-row">
          <mat-slide-toggle [(ngModel)]="lead.social_media" name="social_media">
            SOCIAL MEDIA VORHANDEN
          </mat-slide-toggle>
          <mat-form-field appearance="outline">
            <mat-label>POTENZIAL (optional, wird auto-berechnet)</mat-label>
            <mat-select [(ngModel)]="lead.potenzial" name="potenzial">
              <mat-option value="">Automatisch</mat-option>
              <mat-option value="HOCH">HOCH</mat-option>
              <mat-option value="MITTEL">MITTEL</mat-option>
              <mat-option value="NIEDRIG">NIEDRIG</mat-option>
            </mat-select>
          </mat-form-field>
        </div>
      </form>
    </mat-dialog-content>

    <mat-dialog-actions align="end">
      <button mat-button mat-dialog-close>Abbrechen</button>
      <button mat-raised-button color="primary" (click)="save()" [disabled]="!leadForm.valid">
        {{ isEdit ? 'Speichern' : 'Anlegen' }}
      </button>
    </mat-dialog-actions>
  `,
  styles: [`
    .lead-form { display: flex; flex-direction: column; gap: 0.5rem; min-width: 500px; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-row.three-col { grid-template-columns: 1fr 1fr 1fr; }
    h3 { margin: 0.5rem 0; color: #666; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em; }
    mat-form-field { width: 100%; }
  `]
})
export class LeadFormDialogComponent {
  lead: Partial<Lead>;
  isEdit: boolean;
  scores = [1, 2, 3, 4, 5];

  constructor(
    private dialogRef: MatDialogRef<LeadFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: Lead | null,
    private leadService: LeadService,
    private snackBar: MatSnackBar,
  ) {
    this.isEdit = !!data;
    this.lead = data ? { ...data } : {
      firmenname: '',
      website: '',
      branche: '',
      ort: '',
      ansprechpartner: '',
      email_kontakt: '',
      website_modern: 1,
      mobil_optimiert: 1,
      klar_verstaendlich: 1,
      social_media: false,
      potenzial: '',
    };
  }

  save() {
    const obs = this.isEdit
      ? this.leadService.updateLead(this.lead.id!, this.lead)
      : this.leadService.createLead(this.lead);

    obs.subscribe({
      next: () => {
        this.snackBar.open(
          this.isEdit ? 'Lead aktualisiert.' : 'Lead angelegt.',
          'OK',
          { duration: 3000 },
        );
        this.dialogRef.close(true);
      },
      error: () => {
        this.snackBar.open('Fehler beim Speichern.', 'OK', { duration: 3000 });
      },
    });
  }
}
