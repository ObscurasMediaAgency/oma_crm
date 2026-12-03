import { Component, OnInit, signal, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { SelectionModel } from '@angular/cdk/collections';
import { MatTableModule, MatTableDataSource } from '@angular/material/table';
import { MatPaginatorModule, MatPaginator, PageEvent } from '@angular/material/paginator';
import { MatSortModule, MatSort } from '@angular/material/sort';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { MatChipsModule } from '@angular/material/chips';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatDialogModule, MatDialog } from '@angular/material/dialog';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatMenuModule } from '@angular/material/menu';
import { MatSelectModule } from '@angular/material/select';
import { MatBadgeModule } from '@angular/material/badge';
import { LeadService } from '../../services/lead.service';
import { AuthService } from '../../services/auth.service';
import { Lead, LeadStats } from '../../models/interfaces';
import { LeadFormDialogComponent } from '../../components/lead-form-dialog/lead-form-dialog.component';
import { CsvImportDialogComponent } from '../../components/csv-import-dialog/csv-import-dialog.component';
import { LeadDetailDialogComponent } from '../../components/lead-detail-dialog/lead-detail-dialog.component';
import { NotificationBellComponent } from '../../components/notification-bell/notification-bell.component';
import { ThemeService } from '../../services/theme.service';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatTableModule, MatPaginatorModule, MatSortModule,
    MatFormFieldModule, MatInputModule, MatButtonModule,
    MatIconModule, MatCardModule, MatChipsModule,
    MatTooltipModule, MatDialogModule, MatSnackBarModule,
    MatCheckboxModule, MatMenuModule, MatSelectModule, MatBadgeModule,
    NotificationBellComponent,
  ],
  template: `
    <div class="dashboard">
      <!-- Header -->
      <div class="header">
        <h1>OMA CRM – Lead-Übersicht</h1>
        <div class="header-actions">
          <span class="user-info">{{ auth.currentUser()?.first_name || auth.currentUser()?.username }}</span>
          <button mat-raised-button color="primary" (click)="openLeadDialog()">
            <mat-icon>add</mat-icon> Neuer Lead
          </button>
          <button mat-stroked-button (click)="router.navigate(['/pipeline'])">
            <mat-icon>view_kanban</mat-icon> Pipeline
          </button>
          <button mat-stroked-button (click)="router.navigate(['/email-vorlagen'])">
            <mat-icon>email</mat-icon> E-Mail-Vorlagen
          </button>
          <button mat-stroked-button (click)="router.navigate(['/team'])">
            <mat-icon>groups</mat-icon> Team
          </button>
          <button mat-stroked-button (click)="router.navigate(['/integrationen'])">
            <mat-icon>integration_instructions</mat-icon> Integrationen
          </button>
          <button mat-stroked-button (click)="router.navigate(['/analytics'])">
            <mat-icon>analytics</mat-icon> Analytics
          </button>
          <button mat-stroked-button (click)="router.navigate(['/lead-machine'])" color="accent">
            <mat-icon>precision_manufacturing</mat-icon> Lead Machine
          </button>
          <button mat-stroked-button (click)="openImportDialog()">
            <mat-icon>upload_file</mat-icon> CSV Import
          </button>
          <button mat-stroked-button (click)="exportCsv()">
            <mat-icon>download</mat-icon> CSV Export
          </button>
          <button mat-icon-button (click)="themeService.toggleDarkMode()" [matTooltip]="themeService.isDark() ? 'Helles Design' : 'Dunkles Design'">
            <mat-icon>{{ themeService.isDark() ? 'light_mode' : 'dark_mode' }}</mat-icon>
          </button>
          <app-notification-bell></app-notification-bell>
          <button mat-icon-button (click)="auth.logout()" matTooltip="Abmelden">
            <mat-icon>logout</mat-icon>
          </button>
        </div>
      </div>

      <!-- Statistik-Karten -->
      <div class="stats-row">
        <mat-card class="stat-card">
          <mat-card-content>
            <div class="stat-value">{{ stats()?.total || 0 }}</div>
            <div class="stat-label">GESAMT</div>
          </mat-card-content>
        </mat-card>
        <mat-card class="stat-card hoch">
          <mat-card-content>
            <div class="stat-value">{{ stats()?.potenzial_hoch || 0 }}</div>
            <div class="stat-label">HOHES POTENZIAL</div>
          </mat-card-content>
        </mat-card>
        <mat-card class="stat-card mittel">
          <mat-card-content>
            <div class="stat-value">{{ stats()?.potenzial_mittel || 0 }}</div>
            <div class="stat-label">MITTLERES POTENZIAL</div>
          </mat-card-content>
        </mat-card>
        <mat-card class="stat-card niedrig">
          <mat-card-content>
            <div class="stat-value">{{ stats()?.potenzial_niedrig || 0 }}</div>
            <div class="stat-label">NIEDRIGES POTENZIAL</div>
          </mat-card-content>
        </mat-card>
      </div>

      <!-- Bulk-Aktionen & Suche -->
      <div class="toolbar">
        @if (selection.hasValue()) {
          <div class="bulk-actions">
            <span class="selection-count">{{ selection.selected.length }} ausgewählt</span>
            <button mat-stroked-button color="warn" (click)="bulkDelete()">
              <mat-icon>delete_sweep</mat-icon> Löschen
            </button>
            <button mat-stroked-button [matMenuTriggerFor]="potenzialMenu">
              <mat-icon>label</mat-icon> Potenzial setzen
            </button>
            <mat-menu #potenzialMenu="matMenu">
              <button mat-menu-item (click)="bulkSetPotenzial('HOCH')">HOCH</button>
              <button mat-menu-item (click)="bulkSetPotenzial('MITTEL')">MITTEL</button>
              <button mat-menu-item (click)="bulkSetPotenzial('NIEDRIG')">NIEDRIG</button>
            </mat-menu>
            <button mat-stroked-button (click)="selection.clear()">
              <mat-icon>deselect</mat-icon> Auswahl aufheben
            </button>
          </div>
        }
        <mat-form-field appearance="outline" class="search-field">
          <mat-label>Suche (Firma, Branche, Ort...)</mat-label>
          <input matInput [(ngModel)]="searchValue" (keyup)="applyFilter($event)" placeholder="Suchbegriff eingeben" />
          <mat-icon matSuffix>search</mat-icon>
        </mat-form-field>
      </div>

      <!-- Lead-Tabelle -->
      <div class="table-container mat-elevation-z2">
        <table mat-table [dataSource]="dataSource" matSort>
          <!-- Checkbox -->
          <ng-container matColumnDef="select">
            <th mat-header-cell *matHeaderCellDef>
              <mat-checkbox
                (change)="$event ? toggleAllRows() : null"
                [checked]="selection.hasValue() && isAllSelected()"
                [indeterminate]="selection.hasValue() && !isAllSelected()">
              </mat-checkbox>
            </th>
            <td mat-cell *matCellDef="let lead">
              <mat-checkbox
                (click)="$event.stopPropagation()"
                (change)="$event ? selection.toggle(lead) : null"
                [checked]="selection.isSelected(lead)">
              </mat-checkbox>
            </td>
          </ng-container>

          <!-- NR -->
          <ng-container matColumnDef="nr">
            <th mat-header-cell *matHeaderCellDef>NR</th>
            <td mat-cell *matCellDef="let lead; let i = index">{{ paginator.pageIndex * paginator.pageSize + i + 1 }}</td>
          </ng-container>

          <!-- FIRMENNAME -->
          <ng-container matColumnDef="firmenname">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>FIRMENNAME</th>
            <td mat-cell *matCellDef="let lead" class="clickable" (click)="openDetailDialog(lead)">
              {{ lead.firmenname }}
              @if (lead.kommentar_count) {
                <mat-icon class="comment-icon" [matBadge]="lead.kommentar_count" matBadgeSize="small">comment</mat-icon>
              }
            </td>
          </ng-container>

          <!-- BRANCHE -->
          <ng-container matColumnDef="branche">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>BRANCHE</th>
            <td mat-cell *matCellDef="let lead">{{ lead.branche }}</td>
          </ng-container>

          <!-- ORT -->
          <ng-container matColumnDef="ort">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>ORT</th>
            <td mat-cell *matCellDef="let lead">{{ lead.plz ? lead.plz + ' ' : '' }}{{ lead.ort }}</td>
          </ng-container>

          <!-- TELEFON -->
          <ng-container matColumnDef="telefon">
            <th mat-header-cell *matHeaderCellDef>TELEFON</th>
            <td mat-cell *matCellDef="let lead">
              @if (lead.telefon) {
                <a [href]="'tel:' + lead.telefon" class="contact-link">{{ lead.telefon }}</a>
              }
            </td>
          </ng-container>

          <!-- E-MAIL -->
          <ng-container matColumnDef="email_kontakt">
            <th mat-header-cell *matHeaderCellDef>E-MAIL</th>
            <td mat-cell *matCellDef="let lead">
              @if (lead.email_kontakt) {
                <a [href]="'mailto:' + lead.email_kontakt" class="contact-link">{{ lead.email_kontakt }}</a>
              }
            </td>
          </ng-container>

          <!-- ANSPRECHPARTNER -->
          <ng-container matColumnDef="ansprechpartner">
            <th mat-header-cell *matHeaderCellDef>ANSPRECHPARTNER</th>
            <td mat-cell *matCellDef="let lead">{{ lead.ansprechpartner }}</td>
          </ng-container>

          <!-- GESAMT-SCORE -->
          <ng-container matColumnDef="gesamt_score">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>SCORE</th>
            <td mat-cell *matCellDef="let lead">
              <span class="score-badge" [class]="getScoreClass(lead.gesamt_score)">
                {{ lead.gesamt_score }}
              </span>
            </td>
          </ng-container>

          <!-- POTENZIAL -->
          <ng-container matColumnDef="potenzial">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>POTENZIAL</th>
            <td mat-cell *matCellDef="let lead">
              <span class="potenzial-chip" [class]="'potenzial-' + lead.potenzial?.toLowerCase()">
                {{ lead.potenzial }}
              </span>
            </td>
          </ng-container>

          <!-- SOCIAL MEDIA -->
          <ng-container matColumnDef="social_media">
            <th mat-header-cell *matHeaderCellDef>SOCIAL</th>
            <td mat-cell *matCellDef="let lead">
              <mat-icon [class.active-social]="lead.social_media">
                {{ lead.social_media ? 'check_circle' : 'cancel' }}
              </mat-icon>
            </td>
          </ng-container>

          <!-- DATUM -->
          <ng-container matColumnDef="datum">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>DATUM</th>
            <td mat-cell *matCellDef="let lead">{{ lead.datum }}</td>
          </ng-container>

          <!-- AKTIONEN -->
          <ng-container matColumnDef="aktionen">
            <th mat-header-cell *matHeaderCellDef>AKTIONEN</th>
            <td mat-cell *matCellDef="let lead">
              <button mat-icon-button matTooltip="Details" (click)="openDetailDialog(lead)">
                <mat-icon>visibility</mat-icon>
              </button>
              <button mat-icon-button matTooltip="Bearbeiten" (click)="openLeadDialog(lead)">
                <mat-icon>edit</mat-icon>
              </button>
              <button mat-icon-button matTooltip="Löschen" color="warn" (click)="deleteLead(lead)">
                <mat-icon>delete</mat-icon>
              </button>
            </td>
          </ng-container>

          <tr mat-header-row *matHeaderRowDef="displayedColumns"></tr>
          <tr mat-row *matRowDef="let row; columns: displayedColumns;"
              [class.selected-row]="selection.isSelected(row)"></tr>

          <tr class="mat-row" *matNoDataRow>
            <td class="mat-cell no-data" [attr.colspan]="displayedColumns.length">
              Keine Leads gefunden.
            </td>
          </tr>
        </table>

        <mat-paginator [pageSizeOptions]="[10, 25, 50, 100]" showFirstLastButtons></mat-paginator>
      </div>
    </div>
  `,
  styles: [`
    .dashboard { padding: 2rem 2.25rem; max-width: 100%; margin: 0 auto; }

    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1.75rem;
      flex-wrap: wrap;
      gap: 1rem;
    }
    .header h1 {
      margin: 0;
      font-size: 1.6rem;
      font-weight: 700;
      letter-spacing: -0.02em;
      background: linear-gradient(90deg, var(--crm-text) 0%, var(--crm-accent) 140%);
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
    }
    .header-actions { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .user-info {
      font-weight: 500;
      margin-right: 0.5rem;
      color: var(--crm-text-muted);
    }

    .stats-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 1rem;
      margin-bottom: 1.75rem;
    }
    .stat-card {
      position: relative;
      overflow: hidden;
      text-align: left;
    }
    .stat-card::before {
      content: '';
      position: absolute;
      inset: 0 auto 0 0;
      width: 4px;
      background: var(--crm-accent);
    }
    .stat-card.hoch::before { background: var(--crm-success); }
    .stat-card.mittel::before { background: var(--crm-warning); }
    .stat-card.niedrig::before { background: var(--crm-neutral); }
    .stat-value {
      font-size: 2.1rem;
      font-weight: 700;
      letter-spacing: -0.03em;
      line-height: 1.1;
    }
    .stat-label {
      font-size: 0.72rem;
      font-weight: 600;
      color: var(--crm-text-muted);
      letter-spacing: 0.06em;
      margin-top: 0.35rem;
    }
    .stat-card.hoch .stat-value { color: var(--crm-success); }
    .stat-card.mittel .stat-value { color: var(--crm-warning); }
    .stat-card.niedrig .stat-value { color: var(--crm-text-muted); }

    .toolbar { display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; margin-bottom: 1rem; }
    .bulk-actions { display: flex; gap: 0.5rem; align-items: center; }
    .selection-count { font-weight: 600; margin-right: 0.5rem; color: var(--crm-accent); }
    .search-field { flex: 1; min-width: 250px; }

    .table-container {
      overflow-x: auto;
      border-radius: 16px;
      background: var(--crm-surface);
      border: 1px solid var(--crm-border);
      box-shadow: var(--crm-shadow);
    }
    table { width: 100%; }
    th { font-weight: 600 !important; }

    .clickable { cursor: pointer; font-weight: 600; }
    .clickable:hover { color: var(--crm-accent); text-decoration: underline; }

    .comment-icon { font-size: 16px; width: 16px; height: 16px; vertical-align: middle; margin-left: 4px; color: var(--crm-text-muted); }

    .score-badge {
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
      font-weight: 600;
      font-size: 0.85rem;
      font-variant-numeric: tabular-nums;
    }
    .score-low { background: var(--crm-success-soft); color: var(--crm-success); }
    .score-mid { background: var(--crm-warning-soft); color: var(--crm-warning); }
    .score-high { background: var(--crm-neutral-soft); color: var(--crm-neutral); }

    .potenzial-chip {
      padding: 0.2rem 0.75rem;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 600;
      letter-spacing: 0.05em;
    }
    .potenzial-hoch { background: var(--crm-success-soft); color: var(--crm-success); }
    .potenzial-mittel { background: var(--crm-warning-soft); color: var(--crm-warning); }
    .potenzial-niedrig { background: var(--crm-neutral-soft); color: var(--crm-neutral); }

    .active-social { color: var(--crm-success); }
    mat-icon:not(.active-social) { color: var(--crm-text-muted); }

    .contact-link { color: inherit; text-decoration: none; white-space: nowrap; }
    .contact-link:hover { text-decoration: underline; color: var(--crm-accent); }

    .selected-row { background: var(--crm-accent-soft); }

    .no-data { text-align: center; padding: 2rem; color: var(--crm-text-muted); }
  `]
})
export class DashboardComponent implements OnInit {
  displayedColumns = [
    'select', 'nr', 'firmenname', 'branche', 'ort', 'telefon',
    'email_kontakt', 'ansprechpartner', 'gesamt_score', 'potenzial', 'datum', 'aktionen',
  ];

  dataSource = new MatTableDataSource<Lead>([]);
  selection = new SelectionModel<Lead>(true, []);
  stats = signal<LeadStats | null>(null);
  searchValue = '';

  @ViewChild(MatPaginator) paginator!: MatPaginator;
  @ViewChild(MatSort) sort!: MatSort;

  constructor(
    public auth: AuthService,
    private leadService: LeadService,
    private dialog: MatDialog,
    private snackBar: MatSnackBar,
    public themeService: ThemeService,
    public router: Router,
  ) {}

  ngOnInit() {
    this.loadLeads();
    this.loadStats();
  }

  ngAfterViewInit() {
    this.dataSource.paginator = this.paginator;
    this.dataSource.sort = this.sort;
  }

  loadLeads() {
    this.leadService.getLeads({ page: 1, page_size: 1000 }).subscribe(res => {
      this.dataSource.data = res.results;
      this.selection.clear();
    });
  }

  loadStats() {
    this.leadService.getStats().subscribe(s => this.stats.set(s));
  }

  applyFilter(event: Event) {
    const value = (event.target as HTMLInputElement).value;
    this.dataSource.filter = value.trim().toLowerCase();
    this.selection.clear();
  }

  getScoreClass(score: number): string {
    if (score <= 2.5) return 'score-badge score-low';
    if (score <= 3.5) return 'score-badge score-mid';
    return 'score-badge score-high';
  }

  // --- Selection ---
  isAllSelected(): boolean {
    return this.selection.selected.length === this.dataSource.filteredData.length;
  }

  toggleAllRows() {
    if (this.isAllSelected()) {
      this.selection.clear();
    } else {
      this.selection.select(...this.dataSource.filteredData);
    }
  }

  // --- Dialoge ---
  openLeadDialog(lead?: Lead) {
    const dialogRef = this.dialog.open(LeadFormDialogComponent, {
      width: '700px',
      data: lead || null,
    });
    dialogRef.afterClosed().subscribe(result => {
      if (result) { this.loadLeads(); this.loadStats(); }
    });
  }

  openDetailDialog(lead: Lead) {
    const dialogRef = this.dialog.open(LeadDetailDialogComponent, {
      width: '800px',
      data: lead,
    });
    dialogRef.afterClosed().subscribe(result => {
      if (result === 'edited') { this.loadLeads(); this.loadStats(); }
    });
  }

  openImportDialog() {
    const dialogRef = this.dialog.open(CsvImportDialogComponent, {
      width: '500px',
    });
    dialogRef.afterClosed().subscribe(result => {
      if (result) { this.loadLeads(); this.loadStats(); }
    });
  }

  // --- Aktionen ---
  deleteLead(lead: Lead) {
    if (confirm(`Lead "${lead.firmenname}" wirklich löschen?`)) {
      this.leadService.deleteLead(lead.id!).subscribe(() => {
        this.snackBar.open('Lead gelöscht.', 'OK', { duration: 3000 });
        this.loadLeads();
        this.loadStats();
      });
    }
  }

  bulkDelete() {
    const ids = this.selection.selected.map(l => l.id!);
    if (confirm(`${ids.length} Leads wirklich löschen?`)) {
      this.leadService.bulkDelete(ids).subscribe(res => {
        this.snackBar.open(`${res.deleted} Leads gelöscht.`, 'OK', { duration: 3000 });
        this.loadLeads();
        this.loadStats();
      });
    }
  }

  bulkSetPotenzial(potenzial: string) {
    const ids = this.selection.selected.map(l => l.id!);
    this.leadService.bulkUpdate(ids, { potenzial }).subscribe(res => {
      this.snackBar.open(`${res.updated} Leads aktualisiert.`, 'OK', { duration: 3000 });
      this.loadLeads();
      this.loadStats();
    });
  }

  exportCsv() {
    this.leadService.exportCsv();
  }
}
