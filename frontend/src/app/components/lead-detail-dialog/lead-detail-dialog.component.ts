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
import { MatTabsModule } from '@angular/material/tabs';
import { MatSelectModule } from '@angular/material/select';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { Aktivitaet, Aufgabe, Kommentar, Lead, PIPELINE_STAGES, PipelineStage, Wiedervorlage, EmailVorlage, RenderedEmail, WebsiteAnalyse } from '../../models/interfaces';
import { LeadService } from '../../services/lead.service';
import { AufgabeService } from '../../services/aufgabe.service';
import { WiedervorlageService } from '../../services/wiedervorlage.service';
import { EmailVorlageService } from '../../services/email-vorlage.service';
import { IntegrationService } from '../../services/integration.service';

@Component({
  selector: 'app-lead-detail-dialog',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatDialogModule, MatButtonModule, MatIconModule,
    MatFormFieldModule, MatInputModule, MatChipsModule,
    MatDividerModule, MatSnackBarModule, MatTabsModule,
    MatSelectModule, MatCheckboxModule,
  ],
  template: `
    <h2 mat-dialog-title>
      {{ lead.firmenname }}
      <span class="potenzial-chip" [class]="'potenzial-' + lead.potenzial.toLowerCase()">
        {{ lead.potenzial }}
      </span>
    </h2>

    <mat-dialog-content>
      <!-- Pipeline Stage -->
      <div class="stage-bar">
        @for (stage of pipelineStages; track stage.value) {
          <button class="stage-btn"
                  [class.active]="lead.pipeline_stage === stage.value"
                  [style.border-color]="lead.pipeline_stage === stage.value ? stage.color : 'transparent'"
                  (click)="setStage(stage.value)">
            <mat-icon [style.color]="stage.color">{{ stage.icon }}</mat-icon>
            <span>{{ stage.label }}</span>
          </button>
        }
      </div>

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
          <span>{{ lead.plz ? lead.plz + ' ' : '' }}{{ lead.ort }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Adresse</span>
          <span>{{ (lead.strasse || '') + (lead.hausnummer ? ' ' + lead.hausnummer : '') || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Telefon</span>
          @if (lead.telefon) {
            <a [href]="'tel:' + lead.telefon">{{ lead.telefon }}</a>
          } @else {
            <span>—</span>
          }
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
          <span class="label">Zugewiesen an</span>
          <span>{{ lead.zugewiesen_an_name || '— Nicht zugewiesen —' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">Erfasst von</span>
          <span>{{ lead.erfasst_von_name || '—' }}</span>
        </div>
      </div>

      <mat-divider class="divider"></mat-divider>

      <mat-tab-group>
        <!-- Kommentare -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>comment</mat-icon>&nbsp;Kommentare ({{ kommentare.length }})
          </ng-template>
          <div class="tab-content">
            <div class="kommentar-input">
              <mat-form-field appearance="outline" class="full-width">
                <mat-label>Neuer Kommentar...</mat-label>
                <textarea matInput [(ngModel)]="neuerKommentar" rows="2"></textarea>
              </mat-form-field>
              <button mat-raised-button color="primary" (click)="addKommentar()"
                      [disabled]="!neuerKommentar.trim() || submitting">
                <mat-icon>send</mat-icon>
              </button>
            </div>
            <div class="kommentare-list">
              @for (k of kommentare; track k.id) {
                <div class="kommentar">
                  <div class="kommentar-header">
                    <strong>{{ k.autor_name }}</strong>
                    <span class="kommentar-date">{{ k.erstellt_am | date:'dd.MM.yyyy HH:mm' }}</span>
                    <button mat-icon-button class="kommentar-delete" (click)="deleteKommentar(k)">
                      <mat-icon>close</mat-icon>
                    </button>
                  </div>
                  <p class="kommentar-text">{{ k.text }}</p>
                </div>
              }
              @if (kommentare.length === 0) {
                <p class="no-data">Noch keine Kommentare.</p>
              }
            </div>
          </div>
        </mat-tab>

        <!-- Aufgaben -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>task_alt</mat-icon>&nbsp;Aufgaben ({{ aufgaben.length }})
          </ng-template>
          <div class="tab-content">
            <div class="inline-form">
              <mat-form-field appearance="outline" class="flex-grow">
                <mat-label>Neue Aufgabe...</mat-label>
                <input matInput [(ngModel)]="neueAufgabeTitel" />
              </mat-form-field>
              <mat-form-field appearance="outline">
                <mat-label>Deadline</mat-label>
                <input matInput type="date" [(ngModel)]="neueAufgabeDeadline" />
              </mat-form-field>
              <button mat-raised-button color="primary" (click)="addAufgabe()"
                      [disabled]="!neueAufgabeTitel.trim()">
                <mat-icon>add</mat-icon>
              </button>
            </div>
            @for (a of aufgaben; track a.id) {
              <div class="aufgabe-item" [class.erledigt]="a.status === 'ERLEDIGT'">
                <mat-checkbox [checked]="a.status === 'ERLEDIGT'"
                              (change)="toggleAufgabe(a)"></mat-checkbox>
                <div class="aufgabe-info">
                  <strong>{{ a.titel }}</strong>
                  @if (a.deadline) {
                    <span class="aufgabe-deadline">
                      <mat-icon class="mini-icon">event</mat-icon> {{ a.deadline }}
                    </span>
                  }
                </div>
                <mat-form-field appearance="outline" class="status-select">
                  <mat-select [value]="a.status" (selectionChange)="updateAufgabeStatus(a, $event.value)">
                    <mat-option value="OFFEN">Offen</mat-option>
                    <mat-option value="IN_ARBEIT">In Arbeit</mat-option>
                    <mat-option value="ERLEDIGT">Erledigt</mat-option>
                  </mat-select>
                </mat-form-field>
                <button mat-icon-button color="warn" (click)="deleteAufgabe(a)">
                  <mat-icon>delete</mat-icon>
                </button>
              </div>
            }
            @if (aufgaben.length === 0) {
              <p class="no-data">Keine Aufgaben vorhanden.</p>
            }
          </div>
        </mat-tab>

        <!-- Wiedervorlagen -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>notifications</mat-icon>&nbsp;Wiedervorlagen ({{ wiedervorlagen.length }})
          </ng-template>
          <div class="tab-content">
            <div class="inline-form">
              <mat-form-field appearance="outline">
                <mat-label>Datum</mat-label>
                <input matInput type="date" [(ngModel)]="neueWvDatum" />
              </mat-form-field>
              <mat-form-field appearance="outline" class="flex-grow">
                <mat-label>Notiz</mat-label>
                <input matInput [(ngModel)]="neueWvNotiz" />
              </mat-form-field>
              <button mat-raised-button color="primary" (click)="addWiedervorlage()"
                      [disabled]="!neueWvDatum">
                <mat-icon>add</mat-icon>
              </button>
            </div>
            @for (wv of wiedervorlagen; track wv.id) {
              <div class="wv-item" [class.erledigt]="wv.erledigt">
                <mat-checkbox [checked]="wv.erledigt" (change)="toggleWiedervorlage(wv)"></mat-checkbox>
                <div class="wv-info">
                  <strong>{{ wv.datum }}</strong>
                  <span>{{ wv.notiz }}</span>
                </div>
                <button mat-icon-button color="warn" (click)="deleteWiedervorlage(wv)">
                  <mat-icon>delete</mat-icon>
                </button>
              </div>
            }
            @if (wiedervorlagen.length === 0) {
              <p class="no-data">Keine Wiedervorlagen.</p>
            }
          </div>
        </mat-tab>

        <!-- E-Mail -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>email</mat-icon>&nbsp;E-Mail
          </ng-template>
          <div class="tab-content">
            <mat-form-field appearance="outline" class="full-width">
              <mat-label>Vorlage wählen</mat-label>
              <mat-select (selectionChange)="renderEmail($event.value)">
                @for (v of emailVorlagen; track v.id) {
                  <mat-option [value]="v.id">{{ v.name }}</mat-option>
                }
              </mat-select>
            </mat-form-field>
            @if (renderedEmail) {
              <div class="rendered-email">
                <div class="email-betreff"><strong>Betreff:</strong> {{ renderedEmail.betreff }}</div>
                <div class="email-text">{{ renderedEmail.text }}</div>
              </div>
            }
            @if (emailVorlagen.length === 0) {
              <p class="no-data">Keine E-Mail-Vorlagen vorhanden.</p>
            }
          </div>
        </mat-tab>

        <!-- Website-Analyse -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>language</mat-icon>&nbsp;Website-Scan
          </ng-template>
          <div class="tab-content">
            <div class="scan-actions">
              <button mat-raised-button color="primary" (click)="startScan()"
                      [disabled]="scanning">
                <mat-icon>radar</mat-icon>
                {{ scanning ? 'Scannt...' : 'Website scannen' }}
              </button>
              @if (!lead.website) {
                <span class="no-data">Keine Website hinterlegt</span>
              }
            </div>
            @for (a of websiteAnalysen; track a.id) {
              <div class="analyse-card">
                <div class="analyse-header">
                  <strong>{{ a.url }}</strong>
                  <span class="analyse-date">{{ a.erstellt_am | date:'dd.MM.yyyy HH:mm' }}</span>
                </div>
                @if (a.fehler) {
                  <div class="analyse-error">
                    <mat-icon>error</mat-icon> {{ a.fehler }}
                  </div>
                } @else {
                  <div class="analyse-checks">
                    <span [class.check-ok]="a.ssl_gueltig" [class.check-fail]="!a.ssl_gueltig">
                      <mat-icon>{{ a.ssl_gueltig ? 'lock' : 'lock_open' }}</mat-icon> SSL
                    </span>
                    <span [class.check-ok]="a.mobil_optimiert" [class.check-fail]="!a.mobil_optimiert">
                      <mat-icon>{{ a.mobil_optimiert ? 'smartphone' : 'desktop_windows' }}</mat-icon> Mobil
                    </span>
                    <span [class.check-ok]="a.hat_impressum" [class.check-fail]="!a.hat_impressum">
                      <mat-icon>{{ a.hat_impressum ? 'check_circle' : 'cancel' }}</mat-icon> Impressum
                    </span>
                    <span [class.check-ok]="a.hat_datenschutz" [class.check-fail]="!a.hat_datenschutz">
                      <mat-icon>{{ a.hat_datenschutz ? 'check_circle' : 'cancel' }}</mat-icon> Datenschutz
                    </span>
                    @if (a.ladezeit_ms) {
                      <span class="ladezeit">
                        <mat-icon>speed</mat-icon> {{ a.ladezeit_ms }}ms
                      </span>
                    }
                  </div>
                  @if (a.seo_titel) {
                    <div class="seo-info">
                      <strong>SEO-Titel:</strong> {{ a.seo_titel }}
                    </div>
                  }
                }
              </div>
            }
            @if (websiteAnalysen.length === 0 && !scanning) {
              <p class="no-data">Noch keine Website-Analyse durchgeführt.</p>
            }
          </div>
        </mat-tab>

        <!-- Aktivitäten-Log -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>history</mat-icon>&nbsp;Aktivitäten
          </ng-template>
          <div class="tab-content">
            @for (a of aktivitaeten; track a.id) {
              <div class="aktivitaet-item">
                <div class="aktivitaet-header">
                  <strong>{{ a.benutzer_name || 'System' }}</strong>
                  <span class="aktivitaet-date">{{ a.erstellt_am | date:'dd.MM.yyyy HH:mm' }}</span>
                </div>
                <span class="aktivitaet-typ">{{ a.typ }}</span>
                <p class="aktivitaet-text">{{ a.beschreibung }}</p>
              </div>
            }
            @if (aktivitaeten.length === 0) {
              <p class="no-data">Keine Aktivitäten.</p>
            }
          </div>
        </mat-tab>
      </mat-tab-group>
    </mat-dialog-content>

    <mat-dialog-actions align="end">
      <button mat-button (click)="dialogRef.close(edited ? 'edited' : null)">Schließen</button>
    </mat-dialog-actions>
  `,
  styles: [`
    .stage-bar {
      display: flex;
      gap: 0.25rem;
      margin-bottom: 1rem;
      flex-wrap: wrap;
    }
    .stage-btn {
      display: flex;
      align-items: center;
      gap: 0.3rem;
      padding: 0.4rem 0.75rem;
      border: 2px solid transparent;
      border-radius: 20px;
      background: var(--crm-surface-raised);
      cursor: pointer;
      font-size: 0.8rem;
      transition: all 0.2s;
    }
    .stage-btn:hover { background: var(--crm-accent-soft); }
    .stage-btn.active { background: var(--crm-accent-soft); color: var(--crm-accent); font-weight: 600; }
    .stage-btn mat-icon { font-size: 18px; width: 18px; height: 18px; }

    .detail-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.75rem 2rem;
    }
    .detail-item { display: flex; flex-direction: column; }
    .label { font-size: 0.75rem; color: var(--crm-text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
    .detail-item a { color: var(--crm-accent); text-decoration: none; }

    .score-badge {
      padding: 0.15rem 0.5rem;
      border-radius: 12px;
      font-weight: 600;
      font-size: 0.85rem;
      display: inline-block;
    }
    .score-low { background: var(--crm-success-soft); color: var(--crm-success); }
    .score-mid { background: var(--crm-warning-soft); color: var(--crm-warning); }
    .score-high { background: var(--crm-accent-soft); color: var(--crm-accent); }

    .potenzial-chip {
      padding: 0.15rem 0.6rem;
      border-radius: 12px;
      font-size: 0.7rem;
      font-weight: 600;
      vertical-align: middle;
      margin-left: 0.5rem;
    }
    .potenzial-hoch { background: var(--crm-success-soft); color: var(--crm-success); }
    .potenzial-mittel { background: var(--crm-warning-soft); color: var(--crm-warning); }
    .potenzial-niedrig { background: var(--crm-surface-raised); color: var(--crm-text-muted); }

    .divider { margin: 1rem 0; }

    .tab-content { padding: 1rem 0; min-height: 200px; }

    .inline-form { display: flex; gap: 0.5rem; align-items: flex-start; }
    .flex-grow { flex: 1; }
    .full-width { width: 100%; }

    .kommentar-input { display: flex; gap: 0.5rem; align-items: flex-start; }
    .kommentare-list { max-height: 250px; overflow-y: auto; }
    .kommentar, .analyse-card {
      padding: 0.75rem;
      border-radius: 8px;
      background: var(--crm-surface-raised);
      margin-bottom: 0.5rem;
    }
    .kommentar-header {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      font-size: 0.85rem;
    }
    .kommentar-date, .aktivitaet-date, .analyse-date { color: var(--crm-text-muted); font-size: 0.75rem; }
    .kommentar-delete { margin-left: auto; }
    .kommentar-delete mat-icon { font-size: 16px; width: 16px; height: 16px; }
    .kommentar-text { margin: 0.25rem 0 0; font-size: 0.9rem; white-space: pre-wrap; }

    .aufgabe-item, .wv-item {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      padding: 0.5rem;
      border-radius: 8px;
      margin-bottom: 0.25rem;
      background: var(--crm-surface-raised);
    }
    .aufgabe-item.erledigt, .wv-item.erledigt { color: var(--crm-text-muted); text-decoration: line-through; }
    .aufgabe-info, .wv-info { flex: 1; display: flex; flex-direction: column; gap: 0.15rem; }
    .aufgabe-deadline { font-size: 0.75rem; color: var(--crm-text-muted); display: flex; align-items: center; gap: 0.2rem; }
    .status-select { width: 120px; }
    .mini-icon { font-size: 14px; width: 14px; height: 14px; }

    .rendered-email {
      border: 1px solid var(--crm-border);
      border-radius: 8px;
      padding: 1rem;
    }
    .email-betreff { margin-bottom: 0.75rem; padding-bottom: 0.75rem; border-bottom: 1px solid var(--crm-border); }
    .email-text { white-space: pre-wrap; font-size: 0.9rem; }

    .aktivitaet-item {
      padding: 0.5rem;
      border-left: 3px solid var(--crm-accent);
      margin-bottom: 0.5rem;
      margin-left: 0.5rem;
    }
    .aktivitaet-header { display: flex; gap: 0.5rem; align-items: center; font-size: 0.85rem; }
    .aktivitaet-typ {
      display: inline-block;
      font-size: 0.7rem;
      padding: 0.1rem 0.4rem;
      border-radius: 4px;
      background: var(--crm-accent-soft);
      color: var(--crm-accent);
      margin-top: 0.2rem;
    }
    .aktivitaet-text { margin: 0.25rem 0 0; font-size: 0.85rem; color: var(--crm-text-muted); }

    .no-data { color: var(--crm-text-muted); text-align: center; padding: 1rem; }

    .scan-actions { display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem; }
    .analyse-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.5rem;
    }
    .analyse-checks {
      display: flex;
      gap: 1rem;
      flex-wrap: wrap;
      span { display: flex; align-items: center; gap: 0.25rem; font-size: 0.85rem; }
    }
    .check-ok { color: var(--crm-success); }
    .check-fail { color: var(--crm-danger); }
    .ladezeit { color: var(--crm-accent); }
    .analyse-error { color: var(--crm-danger); display: flex; align-items: center; gap: 0.25rem; }
    .seo-info { margin-top: 0.5rem; font-size: 0.85rem; color: var(--crm-text-muted); }
  `]
})
export class LeadDetailDialogComponent implements OnInit {
  lead: Lead;
  pipelineStages = PIPELINE_STAGES;
  kommentare: Kommentar[] = [];
  aufgaben: Aufgabe[] = [];
  wiedervorlagen: Wiedervorlage[] = [];
  aktivitaeten: Aktivitaet[] = [];
  emailVorlagen: EmailVorlage[] = [];
  renderedEmail: RenderedEmail | null = null;
  websiteAnalysen: WebsiteAnalyse[] = [];
  scanning = false;

  neuerKommentar = '';
  neueAufgabeTitel = '';
  neueAufgabeDeadline = '';
  neueWvDatum = '';
  neueWvNotiz = '';
  submitting = false;
  edited = false;

  constructor(
    public dialogRef: MatDialogRef<LeadDetailDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: Lead,
    private leadService: LeadService,
    private aufgabeService: AufgabeService,
    private wiedervorlageService: WiedervorlageService,
    private emailVorlageService: EmailVorlageService,
    private integrationService: IntegrationService,
    private snackBar: MatSnackBar,
  ) {
    this.lead = { ...data };
  }

  ngOnInit() {
    this.loadKommentare();
    this.loadAufgaben();
    this.loadWiedervorlagen();
    this.loadAktivitaeten();
    this.loadEmailVorlagen();
    this.loadWebsiteAnalysen();
  }

  // --- Pipeline Stage ---
  setStage(stage: PipelineStage) {
    if (stage === this.lead.pipeline_stage || !this.lead.id) return;
    this.leadService.setStage(this.lead.id, stage).subscribe({
      next: (updated) => {
        this.lead.pipeline_stage = updated.pipeline_stage;
        this.edited = true;
        this.loadAktivitaeten();
        this.snackBar.open(`Stage → ${stage}`, 'OK', { duration: 2000 });
      },
      error: () => this.snackBar.open('Stage-Änderung fehlgeschlagen.', 'OK', { duration: 3000 }),
    });
  }

  // --- Kommentare ---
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
        this.loadAktivitaeten();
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

  // --- Aufgaben ---
  loadAufgaben() {
    if (this.lead.id) {
      this.aufgabeService.list({ lead: this.lead.id }).subscribe(res => {
        this.aufgaben = res.results;
      });
    }
  }

  addAufgabe() {
    if (!this.neueAufgabeTitel.trim() || !this.lead.id) return;
    this.aufgabeService.create({
      lead: this.lead.id,
      titel: this.neueAufgabeTitel.trim(),
      deadline: this.neueAufgabeDeadline || null,
    }).subscribe(a => {
      this.aufgaben.unshift(a);
      this.neueAufgabeTitel = '';
      this.neueAufgabeDeadline = '';
      this.edited = true;
      this.loadAktivitaeten();
    });
  }

  toggleAufgabe(a: Aufgabe) {
    const newStatus = a.status === 'ERLEDIGT' ? 'OFFEN' : 'ERLEDIGT';
    this.updateAufgabeStatus(a, newStatus);
  }

  updateAufgabeStatus(a: Aufgabe, status: string) {
    this.aufgabeService.update(a.id, { status: status as any }).subscribe(updated => {
      a.status = updated.status;
      this.edited = true;
    });
  }

  deleteAufgabe(a: Aufgabe) {
    this.aufgabeService.delete(a.id).subscribe(() => {
      this.aufgaben = this.aufgaben.filter(x => x.id !== a.id);
      this.edited = true;
    });
  }

  // --- Wiedervorlagen ---
  loadWiedervorlagen() {
    if (this.lead.id) {
      this.wiedervorlageService.list({ lead: this.lead.id }).subscribe(res => {
        this.wiedervorlagen = res.results;
      });
    }
  }

  addWiedervorlage() {
    if (!this.neueWvDatum || !this.lead.id) return;
    this.wiedervorlageService.create({
      lead: this.lead.id,
      datum: this.neueWvDatum,
      notiz: this.neueWvNotiz,
    }).subscribe(wv => {
      this.wiedervorlagen.push(wv);
      this.neueWvDatum = '';
      this.neueWvNotiz = '';
      this.edited = true;
      this.loadAktivitaeten();
    });
  }

  toggleWiedervorlage(wv: Wiedervorlage) {
    this.wiedervorlageService.update(wv.id, { erledigt: !wv.erledigt }).subscribe(updated => {
      wv.erledigt = updated.erledigt;
      this.edited = true;
    });
  }

  deleteWiedervorlage(wv: Wiedervorlage) {
    this.wiedervorlageService.delete(wv.id).subscribe(() => {
      this.wiedervorlagen = this.wiedervorlagen.filter(x => x.id !== wv.id);
      this.edited = true;
    });
  }

  // --- E-Mail ---
  loadEmailVorlagen() {
    this.emailVorlageService.list().subscribe(res => {
      this.emailVorlagen = res.results;
    });
  }

  renderEmail(vorlageId: number) {
    if (!this.lead.id) return;
    this.leadService.renderEmail(this.lead.id, vorlageId).subscribe({
      next: (rendered) => this.renderedEmail = rendered,
      error: () => this.snackBar.open('E-Mail konnte nicht gerendert werden.', 'OK', { duration: 3000 }),
    });
  }

  // --- Website-Analyse ---
  loadWebsiteAnalysen() {
    if (this.lead.id) {
      this.integrationService.getAnalysen(this.lead.id).subscribe(res => {
        this.websiteAnalysen = res.results;
      });
    }
  }

  startScan() {
    if (!this.lead.id) return;
    this.scanning = true;
    this.integrationService.scanWebsite(this.lead.id).subscribe({
      next: (analyse: any) => {
        this.websiteAnalysen.unshift(analyse);
        this.scanning = false;
        this.loadAktivitaeten();

        // Lead-Scores aus Scan-Ergebnis aktualisieren
        if (analyse.lead_scores) {
          this.lead.website_modern = analyse.lead_scores.website_modern;
          this.lead.mobil_optimiert = analyse.lead_scores.mobil_optimiert;
          this.lead.klar_verstaendlich = analyse.lead_scores.klar_verstaendlich;
          this.lead.gesamt_score = parseFloat(analyse.lead_scores.gesamt_score);
          this.lead.potenzial = analyse.lead_scores.potenzial;
        }

        this.snackBar.open('Website-Scan abgeschlossen — Bewertung aktualisiert', 'OK', { duration: 3000 });
      },
      error: (err) => {
        this.scanning = false;
        this.snackBar.open(err.error?.error || 'Scan fehlgeschlagen', 'OK', { duration: 3000 });
      },
    });
  }

  // --- Aktivitäten ---
  loadAktivitaeten() {
    if (this.lead.id) {
      this.leadService.getAktivitaeten(this.lead.id).subscribe(res => {
        this.aktivitaeten = Array.isArray(res) ? res : (res as any).results || [];
      });
    }
  }

  getScoreClass(score: number): string {
    if (score <= 2.5) return 'score-badge score-low';
    if (score <= 3.5) return 'score-badge score-mid';
    return 'score-badge score-high';
  }
}
