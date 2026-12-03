import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { LeadService } from '../../services/lead.service';
import { ImportResult } from '../../models/interfaces';

@Component({
  selector: 'app-csv-import-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule, MatButtonModule, MatIconModule,
    MatProgressBarModule, MatSnackBarModule,
  ],
  template: `
    <h2 mat-dialog-title>CSV Import</h2>
    <mat-dialog-content>
      <div class="import-area" (dragover)="onDragOver($event)" (drop)="onDrop($event)"
           [class.drag-over]="isDragOver">
        @if (!selectedFile) {
          <mat-icon class="upload-icon">cloud_upload</mat-icon>
          <p>CSV-Datei hierher ziehen oder klicken</p>
          <p class="hint">Semikolon-getrennt (;), UTF-8, max. 5 MB</p>
          <input type="file" accept=".csv" (change)="onFileSelected($event)" #fileInput hidden />
          <button mat-stroked-button (click)="fileInput.click()">
            <mat-icon>attach_file</mat-icon> Datei auswählen
          </button>
        } @else {
          <mat-icon class="file-icon">description</mat-icon>
          <p><strong>{{ selectedFile.name }}</strong> ({{ formatSize(selectedFile.size) }})</p>
          <button mat-stroked-button (click)="selectedFile = null">
            <mat-icon>close</mat-icon> Andere Datei
          </button>
        }
      </div>

      @if (uploading) {
        <mat-progress-bar mode="indeterminate" class="progress"></mat-progress-bar>
      }

      @if (result) {
        <div class="result">
          <div class="result-success" *ngIf="result.created > 0">
            <mat-icon>check_circle</mat-icon> {{ result.created }} Leads importiert
          </div>
          @if (result.total_errors > 0) {
            <div class="result-errors">
              <mat-icon>error</mat-icon> {{ result.total_errors }} Fehler
              <ul>
                @for (err of result.errors; track err) {
                  <li>{{ err }}</li>
                }
              </ul>
              @if (result.total_errors > result.errors.length) {
                <p class="hint">... und {{ result.total_errors - result.errors.length }} weitere Fehler</p>
              }
            </div>
          }
        </div>
      }

      <div class="format-info">
        <h4>Erwartetes Format (Semikolon-getrennt):</h4>
        <code>FIRMENNAME;WEBSITE;BRANCHE;ORT;ANSPRECHPARTNER;E-MAIL / KONTAKT;WEBSITE MODERN? (1-5);MOBIL OPTIMIERT? (1-5);KLAR VERSTÄNDLICH? (1-5);SOCIAL MEDIA;POTENZIAL</code>
      </div>
    </mat-dialog-content>

    <mat-dialog-actions align="end">
      <button mat-button mat-dialog-close>{{ result ? 'Schließen' : 'Abbrechen' }}</button>
      @if (!result) {
        <button mat-raised-button color="primary" [disabled]="!selectedFile || uploading" (click)="upload()">
          <mat-icon>upload</mat-icon> Importieren
        </button>
      } @else if (result.created > 0) {
        <button mat-raised-button color="primary" (click)="dialogRef.close(true)">
          Fertig
        </button>
      }
    </mat-dialog-actions>
  `,
  styles: [`
    .import-area {
      border: 2px dashed color-mix(in srgb, var(--crm-text-muted) 45%, transparent);
      border-radius: 12px;
      padding: 2rem;
      text-align: center;
      cursor: pointer;
      transition: border-color 0.2s, background 0.2s;
    }
    .import-area.drag-over { border-color: var(--crm-accent); background: var(--crm-accent-soft); }
    .upload-icon, .file-icon { font-size: 48px; width: 48px; height: 48px; opacity: 0.4; }
    .hint { font-size: 0.8rem; color: var(--crm-text-muted); }
    .progress { margin-top: 1rem; }
    .result { margin-top: 1rem; }
    .result-success { display: flex; align-items: center; gap: 0.5rem; color: var(--crm-success); font-weight: 600; }
    .result-errors { margin-top: 0.5rem; color: var(--crm-danger); }
    .result-errors ul { font-size: 0.85rem; max-height: 150px; overflow-y: auto; }
    .format-info { margin-top: 1.5rem; padding: 1rem; background: var(--crm-surface-raised); border-radius: 8px; }
    .format-info h4 { margin: 0 0 0.5rem; font-size: 0.85rem; }
    .format-info code { font-size: 0.7rem; word-break: break-all; }
  `]
})
export class CsvImportDialogComponent {
  selectedFile: File | null = null;
  uploading = false;
  isDragOver = false;
  result: ImportResult | null = null;

  constructor(
    public dialogRef: MatDialogRef<CsvImportDialogComponent>,
    private leadService: LeadService,
    private snackBar: MatSnackBar,
  ) {}

  onFileSelected(event: Event) {
    const input = event.target as HTMLInputElement;
    if (input.files?.length) {
      this.selectedFile = input.files[0];
    }
  }

  onDragOver(event: DragEvent) {
    event.preventDefault();
    this.isDragOver = true;
  }

  onDrop(event: DragEvent) {
    event.preventDefault();
    this.isDragOver = false;
    const file = event.dataTransfer?.files[0];
    if (file?.name.endsWith('.csv')) {
      this.selectedFile = file;
    }
  }

  upload() {
    if (!this.selectedFile) return;
    this.uploading = true;
    this.result = null;

    this.leadService.importCsv(this.selectedFile).subscribe({
      next: (res) => {
        this.uploading = false;
        this.result = res;
        if (res.created > 0) {
          this.snackBar.open(`${res.created} Leads importiert!`, 'OK', { duration: 3000 });
        }
      },
      error: (err) => {
        this.uploading = false;
        if (err.error) {
          this.result = err.error;
        } else {
          this.snackBar.open('Import fehlgeschlagen.', 'OK', { duration: 3000 });
        }
      },
    });
  }

  formatSize(bytes: number): string {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  }
}
