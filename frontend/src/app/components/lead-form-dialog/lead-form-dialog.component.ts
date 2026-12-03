import { Component, Inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { DuplicateResult, Lead } from '../../models/interfaces';
import { LeadService } from '../../services/lead.service';
import { Subject, debounceTime, distinctUntilChanged, switchMap } from 'rxjs';

@Component({
  selector: 'app-lead-form-dialog',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatDialogModule, MatFormFieldModule, MatInputModule,
    MatSelectModule, MatSlideToggleModule, MatButtonModule,
    MatIconModule, MatSnackBarModule,
  ],
  template: `
    <h2 mat-dialog-title>{{ isEdit ? 'Lead bearbeiten' : 'Neuer Lead' }}</h2>
    <mat-dialog-content>
      <form #leadForm="ngForm" class="lead-form">

        <!-- Duplikat-Warnung -->
        @if (duplicates.length > 0) {
          <div class="duplicate-warning">
            <mat-icon>warning</mat-icon>
            <div>
              <strong>Mögliche Duplikate gefunden:</strong>
              <ul>
                @for (dup of duplicates; track dup.id) {
                  <li>{{ dup.firmenname }} ({{ dup.ort }}) — {{ dup.website }}</li>
                }
              </ul>
            </div>
          </div>
        }

        <!-- Stammdaten -->
        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>FIRMENNAME</mat-label>
            <input matInput [(ngModel)]="lead.firmenname" name="firmenname" required
                   (ngModelChange)="onFieldChange()" minlength="2" #firmenname="ngModel" />
            @if (firmenname.errors?.['required'] && firmenname.touched) {
              <mat-error>Pflichtfeld</mat-error>
            }
            @if (firmenname.errors?.['minlength'] && firmenname.touched) {
              <mat-error>Mindestens 2 Zeichen</mat-error>
            }
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>WEBSITE</mat-label>
            <input matInput [(ngModel)]="lead.website" name="website"
                   (ngModelChange)="onFieldChange()" pattern="https?://.*" #website="ngModel"
                   placeholder="https://..." />
            @if (website.errors?.['pattern'] && website.touched) {
              <mat-error>Muss mit http:// oder https:// beginnen</mat-error>
            }
          </mat-form-field>
        </div>

        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>BRANCHE</mat-label>
            <input matInput [(ngModel)]="lead.branche" name="branche" required minlength="2" #branche="ngModel" />
            @if (branche.errors?.['required'] && branche.touched) {
              <mat-error>Pflichtfeld</mat-error>
            }
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>ORT</mat-label>
            <input matInput [(ngModel)]="lead.ort" name="ort" required minlength="2" #ort="ngModel" />
            @if (ort.errors?.['required'] && ort.touched) {
              <mat-error>Pflichtfeld</mat-error>
            }
          </mat-form-field>
        </div>

        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>ANSPRECHPARTNER</mat-label>
            <input matInput [(ngModel)]="lead.ansprechpartner" name="ansprechpartner" />
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>E-MAIL / KONTAKT</mat-label>
            <input matInput [(ngModel)]="lead.email_kontakt" name="email_kontakt"
                   #email="ngModel" />
          </mat-form-field>
        </div>

        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>TELEFON</mat-label>
            <input matInput [(ngModel)]="lead.telefon" name="telefon" />
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>PLZ</mat-label>
            <input matInput [(ngModel)]="lead.plz" name="plz" maxlength="10" />
          </mat-form-field>
        </div>

        <div class="form-row">
          <mat-form-field appearance="outline">
            <mat-label>STRASSE</mat-label>
            <input matInput [(ngModel)]="lead.strasse" name="strasse" />
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>HAUSNUMMER</mat-label>
            <input matInput [(ngModel)]="lead.hausnummer" name="hausnummer" />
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
      <button mat-raised-button color="primary" (click)="save()" [disabled]="!leadForm.valid || saving">
        {{ saving ? 'Speichert...' : (isEdit ? 'Speichern' : 'Anlegen') }}
      </button>
    </mat-dialog-actions>
  `,
  styles: [`
    .lead-form { display: flex; flex-direction: column; gap: 0.5rem; min-width: 500px; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-row.three-col { grid-template-columns: 1fr 1fr 1fr; }
    h3 { margin: 0.5rem 0; color: var(--crm-text-muted); font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em; }
    mat-form-field { width: 100%; }
    .duplicate-warning {
      display: flex;
      gap: 0.75rem;
      padding: 0.75rem 1rem;
      background: var(--crm-warning-soft);
      border-left: 4px solid var(--crm-warning);
      border-radius: 4px;
      margin-bottom: 0.5rem;
    }
    .duplicate-warning mat-icon { color: var(--crm-warning); margin-top: 2px; }
    .duplicate-warning ul { margin: 0.25rem 0 0; padding-left: 1.25rem; }
    .duplicate-warning li { font-size: 0.85rem; }
  `]
})
export class LeadFormDialogComponent {
  lead: Partial<Lead>;
  isEdit: boolean;
  saving = false;
  scores = [1, 2, 3, 4, 5];
  duplicates: DuplicateResult[] = [];

  private duplicateCheck$ = new Subject<void>();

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

    this.duplicateCheck$.pipe(
      debounceTime(500),
      distinctUntilChanged(),
      switchMap(() => this.leadService.checkDuplicates(
        this.lead.firmenname || '',
        this.lead.website || '',
        this.isEdit ? this.lead.id : undefined,
      ))
    ).subscribe(res => this.duplicates = res.duplicates);
  }

  onFieldChange() {
    if (this.lead.firmenname || this.lead.website) {
      this.duplicateCheck$.next();
    }
  }

  save() {
    this.saving = true;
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
      error: (err) => {
        this.saving = false;
        const detail = err.error ? JSON.stringify(err.error) : 'Unbekannter Fehler';
        this.snackBar.open(`Fehler: ${detail}`, 'OK', { duration: 5000 });
      },
    });
  }
}
