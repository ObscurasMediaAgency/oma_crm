import { Component, OnInit, signal, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatTableModule, MatTableDataSource } from '@angular/material/table';
import { MatPaginatorModule, MatPaginator } from '@angular/material/paginator';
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
import { LeadService } from '../../services/lead.service';
import { AuthService } from '../../services/auth.service';
import { Lead, LeadStats } from '../../models/interfaces';
import { LeadFormDialogComponent } from '../../components/lead-form-dialog/lead-form-dialog.component';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [
    CommonModule, FormsModule,
    MatTableModule, MatPaginatorModule, MatSortModule,
    MatFormFieldModule, MatInputModule, MatButtonModule,
    MatIconModule, MatCardModule, MatChipsModule,
    MatTooltipModule, MatDialogModule, MatSnackBarModule,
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
          <button mat-stroked-button (click)="exportCsv()">
            <mat-icon>download</mat-icon> CSV Export
          </button>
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

      <!-- Suchfeld -->
      <mat-form-field appearance="outline" class="search-field">
        <mat-label>Suche (Firma, Branche, Ort...)</mat-label>
        <input matInput (keyup)="applyFilter($event)" placeholder="Suchbegriff eingeben" />
        <mat-icon matSuffix>search</mat-icon>
      </mat-form-field>

      <!-- Lead-Tabelle -->
      <div class="table-container mat-elevation-z2">
        <table mat-table [dataSource]="dataSource" matSort>
          <!-- NR -->
          <ng-container matColumnDef="nr">
            <th mat-header-cell *matHeaderCellDef>NR</th>
            <td mat-cell *matCellDef="let lead; let i = index">{{ i + 1 }}</td>
          </ng-container>

          <!-- FIRMENNAME -->
          <ng-container matColumnDef="firmenname">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>FIRMENNAME</th>
            <td mat-cell *matCellDef="let lead">{{ lead.firmenname }}</td>
          </ng-container>

          <!-- BRANCHE -->
          <ng-container matColumnDef="branche">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>BRANCHE</th>
            <td mat-cell *matCellDef="let lead">{{ lead.branche }}</td>
          </ng-container>

          <!-- ORT -->
          <ng-container matColumnDef="ort">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>ORT</th>
            <td mat-cell *matCellDef="let lead">{{ lead.ort }}</td>
          </ng-container>

          <!-- ANSPRECHPARTNER -->
          <ng-container matColumnDef="ansprechpartner">
            <th mat-header-cell *matHeaderCellDef>ANSPRECHPARTNER</th>
            <td mat-cell *matCellDef="let lead">{{ lead.ansprechpartner }}</td>
          </ng-container>

          <!-- GESAMT-SCORE -->
          <ng-container matColumnDef="gesamt_score">
            <th mat-header-cell *matHeaderCellDef mat-sort-header>GESAMT-SCORE</th>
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
            <th mat-header-cell *matHeaderCellDef>SOCIAL MEDIA</th>
            <td mat-cell *matCellDef="let lead">
              {{ lead.social_media ? 'JA' : 'NEIN' }}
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
              <button mat-icon-button matTooltip="Bearbeiten" (click)="openLeadDialog(lead)">
                <mat-icon>edit</mat-icon>
              </button>
              <button mat-icon-button matTooltip="Löschen" color="warn" (click)="deleteLead(lead)">
                <mat-icon>delete</mat-icon>
              </button>
            </td>
          </ng-container>

          <tr mat-header-row *matHeaderRowDef="displayedColumns"></tr>
          <tr mat-row *matRowDef="let row; columns: displayedColumns;"></tr>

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
    .dashboard { padding: 1.5rem; max-width: 1400px; margin: 0 auto; }

    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1.5rem;
      flex-wrap: wrap;
      gap: 1rem;
    }
    .header h1 { margin: 0; font-size: 1.5rem; }
    .header-actions { display: flex; align-items: center; gap: 0.5rem; }
    .user-info { font-weight: 500; margin-right: 0.5rem; color: #666; }

    .stats-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
      margin-bottom: 1.5rem;
    }
    .stat-card { text-align: center; }
    .stat-value { font-size: 2rem; font-weight: 700; }
    .stat-label { font-size: 0.75rem; color: #888; letter-spacing: 0.05em; margin-top: 0.25rem; }
    .stat-card.hoch .stat-value { color: #4caf50; }
    .stat-card.mittel .stat-value { color: #ff9800; }
    .stat-card.niedrig .stat-value { color: #9e9e9e; }

    .search-field { width: 100%; margin-bottom: 1rem; }

    .table-container { overflow-x: auto; border-radius: 8px; }
    table { width: 100%; }
    th { font-weight: 700 !important; text-transform: uppercase; letter-spacing: 0.03em; }

    .score-badge {
      padding: 0.2rem 0.6rem;
      border-radius: 12px;
      font-weight: 600;
      font-size: 0.85rem;
    }
    .score-low { background: #e8f5e9; color: #2e7d32; }
    .score-mid { background: #fff3e0; color: #e65100; }
    .score-high { background: #efebe9; color: #795548; }

    .potenzial-chip {
      padding: 0.2rem 0.75rem;
      border-radius: 12px;
      font-size: 0.75rem;
      font-weight: 600;
      letter-spacing: 0.05em;
    }
    .potenzial-hoch { background: #c8e6c9; color: #1b5e20; }
    .potenzial-mittel { background: #fff9c4; color: #f57f17; }
    .potenzial-niedrig { background: #e0e0e0; color: #616161; }

    .no-data { text-align: center; padding: 2rem; color: #999; }
  `]
})
export class DashboardComponent implements OnInit {
  displayedColumns = [
    'nr', 'firmenname', 'branche', 'ort', 'ansprechpartner',
    'gesamt_score', 'potenzial', 'social_media', 'datum', 'aktionen',
  ];

  dataSource = new MatTableDataSource<Lead>([]);
  stats = signal<LeadStats | null>(null);

  @ViewChild(MatPaginator) paginator!: MatPaginator;
  @ViewChild(MatSort) sort!: MatSort;

  constructor(
    public auth: AuthService,
    private leadService: LeadService,
    private dialog: MatDialog,
    private snackBar: MatSnackBar,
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
    this.leadService.getLeads({ page: 1 }).subscribe(res => {
      this.dataSource.data = res.results;
    });
  }

  loadStats() {
    this.leadService.getStats().subscribe(s => this.stats.set(s));
  }

  applyFilter(event: Event) {
    const value = (event.target as HTMLInputElement).value;
    this.dataSource.filter = value.trim().toLowerCase();
  }

  getScoreClass(score: number): string {
    if (score <= 2.5) return 'score-badge score-low';
    if (score <= 3.5) return 'score-badge score-mid';
    return 'score-badge score-high';
  }

  openLeadDialog(lead?: Lead) {
    const dialogRef = this.dialog.open(LeadFormDialogComponent, {
      width: '700px',
      data: lead || null,
    });

    dialogRef.afterClosed().subscribe(result => {
      if (result) {
        this.loadLeads();
        this.loadStats();
      }
    });
  }

  deleteLead(lead: Lead) {
    if (confirm(`Lead "${lead.firmenname}" wirklich löschen?`)) {
      this.leadService.deleteLead(lead.id!).subscribe(() => {
        this.snackBar.open('Lead gelöscht.', 'OK', { duration: 3000 });
        this.loadLeads();
        this.loadStats();
      });
    }
  }

  exportCsv() {
    this.leadService.exportCsv();
  }
}
