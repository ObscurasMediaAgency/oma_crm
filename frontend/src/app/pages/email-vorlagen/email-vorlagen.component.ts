import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatDialogModule } from '@angular/material/dialog';
import { EmailVorlage } from '../../models/interfaces';
import { EmailVorlageService } from '../../services/email-vorlage.service';
import { ThemeService } from '../../services/theme.service';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-email-vorlagen',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatCardModule, MatButtonModule, MatIconModule,
    MatFormFieldModule, MatInputModule, MatSnackBarModule,
    MatDialogModule,
  ],
  template: `
    <div class="page">
      <div class="header">
        <h1>E-Mail-Vorlagen</h1>
        <div class="header-actions">
          <button mat-stroked-button (click)="router.navigate(['/'])">
            <mat-icon>arrow_back</mat-icon> Zurück
          </button>
          <button mat-icon-button (click)="themeService.toggleDarkMode()">
            <mat-icon>{{ themeService.isDark() ? 'light_mode' : 'dark_mode' }}</mat-icon>
          </button>
          <button mat-icon-button (click)="auth.logout()">
            <mat-icon>logout</mat-icon>
          </button>
        </div>
      </div>

      <!-- Formular -->
      <mat-card class="form-card">
        <mat-card-content>
          <h3>{{ editId ? 'Vorlage bearbeiten' : 'Neue Vorlage' }}</h3>
          <div class="form-row">
            <mat-form-field appearance="outline" class="flex-1">
              <mat-label>Name</mat-label>
              <input matInput [(ngModel)]="formName" />
            </mat-form-field>
            <mat-form-field appearance="outline" class="flex-2">
              <mat-label>Betreff</mat-label>
              <input matInput [(ngModel)]="formBetreff" placeholder="z.B. Anfrage an {firmenname}" />
            </mat-form-field>
          </div>
          <mat-form-field appearance="outline" class="full-width">
            <mat-label>Text</mat-label>
            <textarea matInput [(ngModel)]="formText" rows="6"
                      placeholder="Platzhalter: {firmenname}, {ansprechpartner}, {branche}, {ort}"></textarea>
          </mat-form-field>
          <div class="form-actions">
            <button mat-raised-button color="primary" (click)="save()"
                    [disabled]="!formName.trim() || !formBetreff.trim() || !formText.trim()">
              <mat-icon>{{ editId ? 'save' : 'add' }}</mat-icon> {{ editId ? 'Speichern' : 'Erstellen' }}
            </button>
            @if (editId) {
              <button mat-stroked-button (click)="resetForm()">Abbrechen</button>
            }
          </div>
        </mat-card-content>
      </mat-card>

      <!-- Liste -->
      <div class="vorlagen-list">
        @for (v of vorlagen; track v.id) {
          <mat-card class="vorlage-card">
            <mat-card-content>
              <div class="vorlage-header">
                <strong>{{ v.name }}</strong>
                <div class="vorlage-actions">
                  <button mat-icon-button (click)="editVorlage(v)">
                    <mat-icon>edit</mat-icon>
                  </button>
                  <button mat-icon-button color="warn" (click)="deleteVorlage(v)">
                    <mat-icon>delete</mat-icon>
                  </button>
                </div>
              </div>
              <div class="vorlage-betreff">Betreff: {{ v.betreff }}</div>
              <div class="vorlage-text">{{ v.text }}</div>
            </mat-card-content>
          </mat-card>
        }
        @if (vorlagen.length === 0) {
          <p class="no-data">Noch keine Vorlagen vorhanden. Erstellen Sie die erste!</p>
        }
      </div>
    </div>
  `,
  styles: [`
    .page { padding: 1.5rem; max-width: 900px; margin: 0 auto; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; }
    .header h1 { margin: 0; }
    .header-actions { display: flex; gap: 0.5rem; align-items: center; }

    .form-card { margin-bottom: 1.5rem; }
    .form-row { display: flex; gap: 1rem; }
    .flex-1 { flex: 1; }
    .flex-2 { flex: 2; }
    .full-width { width: 100%; }
    .form-actions { display: flex; gap: 0.5rem; }

    .vorlagen-list { display: flex; flex-direction: column; gap: 0.75rem; }
    .vorlage-card { cursor: default; }
    .vorlage-header { display: flex; justify-content: space-between; align-items: center; }
    .vorlage-actions { display: flex; gap: 0.25rem; }
    .vorlage-betreff { font-size: 0.85rem; color: var(--crm-text-muted); margin: 0.25rem 0; }
    .vorlage-text { font-size: 0.85rem; white-space: pre-wrap; color: var(--crm-text-muted); max-height: 100px; overflow: hidden; }
    .no-data { text-align: center; color: var(--crm-text-muted); padding: 2rem; }
  `]
})
export class EmailVorlagenComponent implements OnInit {
  vorlagen: EmailVorlage[] = [];
  formName = '';
  formBetreff = '';
  formText = '';
  editId: number | null = null;

  constructor(
    private emailVorlageService: EmailVorlageService,
    private snackBar: MatSnackBar,
    public router: Router,
    public themeService: ThemeService,
    public auth: AuthService,
  ) {}

  ngOnInit() {
    this.loadVorlagen();
  }

  loadVorlagen() {
    this.emailVorlageService.list().subscribe(res => {
      this.vorlagen = res.results;
    });
  }

  save() {
    const data = { name: this.formName.trim(), betreff: this.formBetreff.trim(), text: this.formText.trim() };
    if (this.editId) {
      this.emailVorlageService.update(this.editId, data).subscribe(() => {
        this.snackBar.open('Vorlage gespeichert.', 'OK', { duration: 2000 });
        this.resetForm();
        this.loadVorlagen();
      });
    } else {
      this.emailVorlageService.create(data).subscribe(() => {
        this.snackBar.open('Vorlage erstellt.', 'OK', { duration: 2000 });
        this.resetForm();
        this.loadVorlagen();
      });
    }
  }

  editVorlage(v: EmailVorlage) {
    this.editId = v.id;
    this.formName = v.name;
    this.formBetreff = v.betreff;
    this.formText = v.text;
  }

  deleteVorlage(v: EmailVorlage) {
    if (confirm(`Vorlage "${v.name}" wirklich löschen?`)) {
      this.emailVorlageService.delete(v.id).subscribe(() => {
        this.snackBar.open('Vorlage gelöscht.', 'OK', { duration: 2000 });
        this.loadVorlagen();
      });
    }
  }

  resetForm() {
    this.editId = null;
    this.formName = '';
    this.formBetreff = '';
    this.formText = '';
  }
}
