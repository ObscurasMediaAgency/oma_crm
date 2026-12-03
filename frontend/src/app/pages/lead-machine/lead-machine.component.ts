import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatTableModule } from '@angular/material/table';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatTabsModule } from '@angular/material/tabs';
import { MatBadgeModule } from '@angular/material/badge';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { LeadMachineService } from '../../services/lead-machine.service';
import { EmailVorlageService } from '../../services/email-vorlage.service';
import {
  CrawlJob,
  CrawlSchedule,
  BrancheOption,
  LeadMachineStats,
  EmailVorlage,
} from '../../models/interfaces';
import { Subject, interval } from 'rxjs';
import { takeUntil, switchMap, startWith } from 'rxjs/operators';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-lead-machine',
  standalone: true,
  imports: [
    CommonModule, FormsModule, RouterLink,
    MatCardModule, MatButtonModule, MatIconModule,
    MatSelectModule, MatFormFieldModule, MatInputModule,
    MatTableModule, MatSnackBarModule, MatChipsModule,
    MatProgressSpinnerModule, MatTooltipModule,
    MatSlideToggleModule, MatCheckboxModule,
    MatTabsModule, MatBadgeModule, MatProgressBarModule,
  ],
  template: `
    <div class="lead-machine-container">
      <div class="header">
        <h1>
          <mat-icon>precision_manufacturing</mat-icon>
          Lead Machine
        </h1>
        <button mat-raised-button color="primary" routerLink="/">
          <mat-icon>arrow_back</mat-icon> Dashboard
        </button>
      </div>

      <!-- Stats Cards -->
      <div class="stats-row" *ngIf="stats">
        <mat-card class="stat-card">
          <mat-card-content>
            <div class="stat-value">{{ stats.leads_gecrawlt }}</div>
            <div class="stat-label">Leads gecrawlt</div>
          </mat-card-content>
        </mat-card>
        <mat-card class="stat-card">
          <mat-card-content>
            <div class="stat-value">{{ stats.opt_in_confirmed }}</div>
            <div class="stat-label">Opt-In bestätigt</div>
          </mat-card-content>
        </mat-card>
        <mat-card class="stat-card">
          <mat-card-content>
            <div class="stat-value">{{ stats.opt_in_rate }}%</div>
            <div class="stat-label">Opt-In-Rate</div>
          </mat-card-content>
        </mat-card>
        <mat-card class="stat-card">
          <mat-card-content>
            <div class="stat-value">{{ stats.jobs_laufend }}</div>
            <div class="stat-label">Jobs laufend</div>
          </mat-card-content>
        </mat-card>
      </div>

      <mat-tab-group>
        <!-- Tab 1: Neuer Crawl -->
        <mat-tab label="Neuer Crawl">
          <div class="tab-content">
            <mat-card>
              <mat-card-header>
                <mat-card-title>Firmen-Crawl starten</mat-card-title>
                <mat-card-subtitle>Datenquelle wählen und Leads automatisch generieren</mat-card-subtitle>
              </mat-card-header>
              <mat-card-content>
                <div class="form-row">
                  <mat-form-field appearance="outline">
                    <mat-label>Datenquelle</mat-label>
                    <mat-select [(ngModel)]="newJob.quelle" (ngModelChange)="onQuelleChange($event)" required>
                      <mat-option *ngFor="let q of quellen" [value]="q.key">
                        {{ q.label }}
                      </mat-option>
                    </mat-select>
                    <mat-hint *ngIf="newJob.quelle === 'GELBE_SEITEN'">Telefon, E-Mail & Website via Gelbe Seiten</mat-hint>
                    <mat-hint *ngIf="newJob.quelle === 'OSM'">OpenStreetMap — nur Basisdaten</mat-hint>
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Branche</mat-label>
                    <mat-select [(ngModel)]="newJob.branche" required>
                      <mat-option *ngFor="let b of branchen" [value]="b.key">
                        {{ b.label }}
                      </mat-option>
                    </mat-select>
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Region / Stadt</mat-label>
                    <input matInput [(ngModel)]="newJob.region" placeholder="z.B. München" required>
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Radius (km)</mat-label>
                    <input matInput type="number" [(ngModel)]="newJob.radius_km" min="1" max="100">
                  </mat-form-field>
                </div>

                <div class="options-row">
                  <mat-checkbox [(ngModel)]="newJob.auto_enrich">
                    Auto-Enrich (Website scannen)
                  </mat-checkbox>
                  <mat-checkbox [(ngModel)]="newJob.auto_outreach">
                    Auto-Outreach (Opt-In E-Mail senden)
                  </mat-checkbox>
                </div>

                <mat-form-field appearance="outline" [class.hidden]="!newJob.auto_outreach" class="full-width">
                  <mat-label>E-Mail-Vorlage</mat-label>
                  <mat-select [(ngModel)]="newJob.email_vorlage">
                    <mat-option [value]="null">Standard</mat-option>
                    <mat-option *ngFor="let v of vorlagen" [value]="v.id">
                      {{ v.name }}
                    </mat-option>
                  </mat-select>
                </mat-form-field>

                <button mat-raised-button color="primary"
                        [disabled]="crawlRunning || !newJob.branche || !newJob.region"
                        (click)="startCrawl()">
                  <mat-icon>search</mat-icon>
                  Crawl starten
                </button>
              </mat-card-content>
            </mat-card>
          </div>
        </mat-tab>

        <!-- Tab 2: Crawl-Jobs -->
        <mat-tab>
          <ng-template mat-tab-label>
            Crawl-Jobs
            <span class="badge" *ngIf="stats?.jobs_laufend">{{ stats!.jobs_laufend }}</span>
          </ng-template>
          <div class="tab-content">
            <table mat-table [dataSource]="jobs" class="mat-elevation-z2 full-width">
              <ng-container matColumnDef="status">
                <th mat-header-cell *matHeaderCellDef>Status</th>
                <td mat-cell *matCellDef="let job">
                  <mat-icon [class]="'status-' + job.status.toLowerCase()">
                    {{ getStatusIcon(job.status) }}
                  </mat-icon>
                </td>
              </ng-container>

              <ng-container matColumnDef="quelle">
                <th mat-header-cell *matHeaderCellDef>Quelle</th>
                <td mat-cell *matCellDef="let job">
                  <mat-chip>{{ job.quelle === 'GELBE_SEITEN' ? 'Gelbe Seiten' : 'OSM' }}</mat-chip>
                </td>
              </ng-container>

              <ng-container matColumnDef="branche">
                <th mat-header-cell *matHeaderCellDef>Branche</th>
                <td mat-cell *matCellDef="let job">{{ job.branche }}</td>
              </ng-container>

              <ng-container matColumnDef="region">
                <th mat-header-cell *matHeaderCellDef>Region</th>
                <td mat-cell *matCellDef="let job">{{ job.region }}</td>
              </ng-container>

              <ng-container matColumnDef="ergebnis">
                <th mat-header-cell *matHeaderCellDef>Ergebnis</th>
                <td mat-cell *matCellDef="let job">
                  <span *ngIf="job.status === 'ABGESCHLOSSEN'">
                    {{ job.neue_leads }} neu / {{ job.duplikate }} Duplikate
                  </span>
                  <mat-progress-bar *ngIf="job.status === 'LAEUFT'" mode="indeterminate"></mat-progress-bar>
                  <span *ngIf="job.status === 'FEHLGESCHLAGEN'" class="error-text">
                    {{ job.fehler_details | slice:0:60 }}
                  </span>
                </td>
              </ng-container>

              <ng-container matColumnDef="erstellt_am">
                <th mat-header-cell *matHeaderCellDef>Erstellt</th>
                <td mat-cell *matCellDef="let job">{{ job.erstellt_am | date:'dd.MM.yy HH:mm' }}</td>
              </ng-container>

              <ng-container matColumnDef="aktionen">
                <th mat-header-cell *matHeaderCellDef></th>
                <td mat-cell *matCellDef="let job">
                  <button mat-icon-button
                          *ngIf="job.status === 'AUSSTEHEND' || job.status === 'FEHLGESCHLAGEN'"
                          (click)="starteJob(job)"
                          matTooltip="Starten">
                    <mat-icon>play_arrow</mat-icon>
                  </button>
                  <button mat-icon-button
                          *ngIf="job.status !== 'LAEUFT'"
                          (click)="deleteJob(job)"
                          matTooltip="Löschen">
                    <mat-icon>delete</mat-icon>
                  </button>
                </td>
              </ng-container>

              <tr mat-header-row *matHeaderRowDef="jobColumns"></tr>
              <tr mat-row *matRowDef="let row; columns: jobColumns;"></tr>
            </table>
          </div>
        </mat-tab>

        <!-- Tab 3: Schedules -->
        <mat-tab label="Zeitpläne">
          <div class="tab-content">
            <mat-card class="schedule-form">
              <mat-card-header>
                <mat-card-title>Neuer Zeitplan</mat-card-title>
              </mat-card-header>
              <mat-card-content>
                <div class="form-row">
                  <mat-form-field appearance="outline">
                    <mat-label>Name</mat-label>
                    <input matInput [(ngModel)]="newSchedule.name" placeholder="z.B. Wöchentlich Friseure München">
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Branche</mat-label>
                    <mat-select [(ngModel)]="newSchedule.branche">
                      <mat-option *ngFor="let b of branchen" [value]="b.key">{{ b.label }}</mat-option>
                    </mat-select>
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Region</mat-label>
                    <input matInput [(ngModel)]="newSchedule.region">
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Intervall</mat-label>
                    <mat-select [(ngModel)]="newSchedule.intervall">
                      <mat-option value="TAEGLICH">Täglich</mat-option>
                      <mat-option value="WOECHENTLICH">Wöchentlich</mat-option>
                      <mat-option value="MONATLICH">Monatlich</mat-option>
                    </mat-select>
                  </mat-form-field>
                </div>

                <div class="options-row">
                  <mat-checkbox [(ngModel)]="newSchedule.auto_enrich">Auto-Enrich</mat-checkbox>
                  <mat-checkbox [(ngModel)]="newSchedule.auto_outreach">Auto-Outreach</mat-checkbox>
                </div>

                <button mat-raised-button color="accent"
                        [disabled]="!newSchedule.name || !newSchedule.branche || !newSchedule.region"
                        (click)="createSchedule()">
                  <mat-icon>schedule</mat-icon>
                  Zeitplan erstellen
                </button>
              </mat-card-content>
            </mat-card>

            <table mat-table [dataSource]="schedules" class="mat-elevation-z2 full-width" *ngIf="schedules.length">
              <ng-container matColumnDef="aktiv">
                <th mat-header-cell *matHeaderCellDef>Aktiv</th>
                <td mat-cell *matCellDef="let s">
                  <mat-slide-toggle [checked]="s.aktiv" (change)="toggleSchedule(s)"></mat-slide-toggle>
                </td>
              </ng-container>

              <ng-container matColumnDef="name">
                <th mat-header-cell *matHeaderCellDef>Name</th>
                <td mat-cell *matCellDef="let s">{{ s.name }}</td>
              </ng-container>

              <ng-container matColumnDef="branche">
                <th mat-header-cell *matHeaderCellDef>Branche</th>
                <td mat-cell *matCellDef="let s">{{ s.branche }}</td>
              </ng-container>

              <ng-container matColumnDef="intervall">
                <th mat-header-cell *matHeaderCellDef>Intervall</th>
                <td mat-cell *matCellDef="let s">{{ s.intervall }}</td>
              </ng-container>

              <ng-container matColumnDef="naechster_lauf">
                <th mat-header-cell *matHeaderCellDef>Nächster Lauf</th>
                <td mat-cell *matCellDef="let s">{{ s.naechster_lauf | date:'dd.MM.yy HH:mm' }}</td>
              </ng-container>

              <ng-container matColumnDef="aktionen">
                <th mat-header-cell *matHeaderCellDef></th>
                <td mat-cell *matCellDef="let s">
                  <button mat-icon-button (click)="deleteSchedule(s)" matTooltip="Löschen">
                    <mat-icon>delete</mat-icon>
                  </button>
                </td>
              </ng-container>

              <tr mat-header-row *matHeaderRowDef="scheduleColumns"></tr>
              <tr mat-row *matRowDef="let row; columns: scheduleColumns;"></tr>
            </table>
          </div>
        </mat-tab>

        <!-- Tab 4: Opt-In Status -->
        <mat-tab label="Opt-In Übersicht">
          <div class="tab-content">
            <div class="stats-row" *ngIf="stats">
              <mat-card class="stat-card opt-pending">
                <mat-card-content>
                  <mat-icon>hourglass_empty</mat-icon>
                  <div class="stat-value">{{ stats.opt_in_pending }}</div>
                  <div class="stat-label">Ausstehend</div>
                </mat-card-content>
              </mat-card>
              <mat-card class="stat-card opt-confirmed">
                <mat-card-content>
                  <mat-icon>check_circle</mat-icon>
                  <div class="stat-value">{{ stats.opt_in_confirmed }}</div>
                  <div class="stat-label">Bestätigt</div>
                </mat-card-content>
              </mat-card>
              <mat-card class="stat-card opt-denied">
                <mat-card-content>
                  <mat-icon>cancel</mat-icon>
                  <div class="stat-value">{{ stats.opt_in_denied }}</div>
                  <div class="stat-label">Abgelehnt</div>
                </mat-card-content>
              </mat-card>
              <mat-card class="stat-card opt-expired">
                <mat-card-content>
                  <mat-icon>timer_off</mat-icon>
                  <div class="stat-value">{{ stats.opt_in_expired }}</div>
                  <div class="stat-label">Abgelaufen</div>
                </mat-card-content>
              </mat-card>
            </div>
          </div>
        </mat-tab>
      </mat-tab-group>
    </div>
  `,
  styles: [`
    .lead-machine-container { padding: 24px; max-width: 1200px; margin: 0 auto; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
    h1 { display: flex; align-items: center; gap: 8px; margin: 0; }
    .stats-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 24px; }
    .stat-card { text-align: center; }
    .stat-value { font-size: 2rem; font-weight: 700; }
    .stat-label { color: var(--crm-text-muted); font-size: 0.85rem; }
    .tab-content { padding: 24px 0; }
    .form-row { display: flex; gap: 16px; flex-wrap: wrap; }
    .form-row mat-form-field { flex: 1; min-width: 180px; }
    .options-row { display: flex; gap: 24px; margin: 12px 0 20px; }
    .full-width { width: 100%; }
    .hidden { display: none; }
    .error-text { color: var(--crm-danger); }
    .badge { background: var(--crm-danger); color: white; border-radius: 12px; padding: 2px 8px; font-size: 0.75rem; margin-left: 8px; }
    .status-ausstehend { color: var(--crm-text-muted); }
    .status-laeuft { color: var(--crm-accent); }
    .status-abgeschlossen { color: var(--crm-success); }
    .status-fehlgeschlagen { color: var(--crm-danger); }
    .schedule-form { margin-bottom: 24px; }
    .opt-pending mat-icon { color: var(--crm-warning); }
    .opt-confirmed mat-icon { color: var(--crm-success); }
    .opt-denied mat-icon { color: var(--crm-danger); }
    .opt-expired mat-icon { color: var(--crm-text-muted); }
    mat-card-content { display: flex; flex-direction: column; align-items: center; }
  `],
})
export class LeadMachineComponent implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();

  stats: LeadMachineStats | null = null;
  quellen: { key: string; label: string }[] = [];
  branchen: BrancheOption[] = [];
  vorlagen: EmailVorlage[] = [];
  jobs: CrawlJob[] = [];
  schedules: CrawlSchedule[] = [];
  crawlRunning = false;

  jobColumns = ['status', 'quelle', 'branche', 'region', 'ergebnis', 'erstellt_am', 'aktionen'];
  scheduleColumns = ['aktiv', 'name', 'branche', 'intervall', 'naechster_lauf', 'aktionen'];

  newJob: Partial<CrawlJob> = {
    branche: '',
    region: '',
    radius_km: 10,
    quelle: 'GELBE_SEITEN',
    auto_enrich: true,
    auto_outreach: false,
    email_vorlage: null,
  };

  newSchedule: Partial<CrawlSchedule> = {
    name: '',
    branche: '',
    region: '',
    radius_km: 10,
    intervall: 'WOECHENTLICH',
    auto_enrich: true,
    auto_outreach: false,
  };

  constructor(
    private lmService: LeadMachineService,
    private emailVorlageService: EmailVorlageService,
    private snackBar: MatSnackBar,
  ) {}

  ngOnInit(): void {
    this.loadQuellen();
    this.loadBranchen();
    this.loadVorlagen();
    this.loadData();

    // Auto-refresh alle 15 Sekunden
    interval(15000)
      .pipe(takeUntil(this.destroy$))
      .subscribe(() => this.loadData());
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  loadQuellen(): void {
    this.lmService.getQuellen().subscribe(q => this.quellen = q);
  }

  loadBranchen(): void {
    const quelle = this.newJob.quelle || 'GELBE_SEITEN';
    this.lmService.getBranchen(quelle).subscribe(b => this.branchen = b);
  }

  onQuelleChange(quelle: string): void {
    this.newJob.branche = '';
    this.lmService.getBranchen(quelle).subscribe(b => this.branchen = b);
  }

  loadVorlagen(): void {
    this.emailVorlageService.list().subscribe(v => this.vorlagen = v.results);
  }

  loadData(): void {
    this.lmService.getStatistik().subscribe(s => this.stats = s);
    this.lmService.getCrawlJobs().subscribe(j => this.jobs = j);
    this.lmService.getCrawlSchedules().subscribe(s => this.schedules = s);
  }

  startCrawl(): void {
    this.crawlRunning = true;
    this.lmService.schnellCrawl(this.newJob).subscribe({
      next: (job) => {
        this.snackBar.open(`Crawl-Job #${job.id} gestartet!`, 'OK', { duration: 3000 });
        this.crawlRunning = false;
        this.loadData();
      },
      error: () => {
        this.snackBar.open('Fehler beim Starten des Crawls.', 'OK', { duration: 3000 });
        this.crawlRunning = false;
      },
    });
  }

  starteJob(job: CrawlJob): void {
    this.lmService.startenCrawlJob(job.id).subscribe({
      next: () => {
        this.snackBar.open(`Job #${job.id} gestartet.`, 'OK', { duration: 3000 });
        this.loadData();
      },
      error: () => this.snackBar.open('Fehler beim Starten.', 'OK', { duration: 3000 }),
    });
  }

  deleteJob(job: CrawlJob): void {
    this.lmService.deleteCrawlJob(job.id).subscribe(() => {
      this.snackBar.open('Job gelöscht.', 'OK', { duration: 2000 });
      this.loadData();
    });
  }

  createSchedule(): void {
    this.lmService.createCrawlSchedule(this.newSchedule).subscribe({
      next: () => {
        this.snackBar.open('Zeitplan erstellt.', 'OK', { duration: 3000 });
        this.newSchedule = { name: '', branche: '', region: '', radius_km: 10, intervall: 'WOECHENTLICH', auto_enrich: true, auto_outreach: false };
        this.loadData();
      },
      error: () => this.snackBar.open('Fehler beim Erstellen.', 'OK', { duration: 3000 }),
    });
  }

  toggleSchedule(s: CrawlSchedule): void {
    this.lmService.toggleCrawlSchedule(s.id).subscribe({
      next: (updated) => {
        this.snackBar.open(`Zeitplan ${updated.aktiv ? 'aktiviert' : 'deaktiviert'}.`, 'OK', { duration: 2000 });
        this.loadData();
      },
    });
  }

  deleteSchedule(s: CrawlSchedule): void {
    this.lmService.deleteCrawlSchedule(s.id).subscribe(() => {
      this.snackBar.open('Zeitplan gelöscht.', 'OK', { duration: 2000 });
      this.loadData();
    });
  }

  getStatusIcon(status: string): string {
    switch (status) {
      case 'AUSSTEHEND': return 'schedule';
      case 'LAEUFT': return 'sync';
      case 'ABGESCHLOSSEN': return 'check_circle';
      case 'FEHLGESCHLAGEN': return 'error';
      default: return 'help';
    }
  }
}
