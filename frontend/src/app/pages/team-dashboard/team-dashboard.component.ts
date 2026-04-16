import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { MatChipsModule } from '@angular/material/chips';
import { MatTabsModule } from '@angular/material/tabs';
import { TeamService } from '../../services/team.service';
import { AuthService } from '../../services/auth.service';
import { TeamMemberStats, ImportExportLog } from '../../models/interfaces';

@Component({
  selector: 'app-team-dashboard',
  standalone: true,
  imports: [
    CommonModule, MatTableModule, MatButtonModule, MatIconModule,
    MatCardModule, MatChipsModule, MatTabsModule,
  ],
  template: `
    <div class="team-dashboard">
      <div class="header">
        <h1>Team-Dashboard</h1>
        <div class="header-actions">
          <button mat-stroked-button (click)="router.navigate([''])">
            <mat-icon>arrow_back</mat-icon> Zurück
          </button>
        </div>
      </div>

      <mat-tab-group>
        <mat-tab label="Team-Übersicht">
          <div class="tab-content">
            <table mat-table [dataSource]="teamStats()" class="mat-elevation-z2">
              <ng-container matColumnDef="name">
                <th mat-header-cell *matHeaderCellDef>Name</th>
                <td mat-cell *matCellDef="let m">{{ m.first_name }} {{ m.last_name }} ({{ m.username }})</td>
              </ng-container>
              <ng-container matColumnDef="rolle">
                <th mat-header-cell *matHeaderCellDef>Rolle</th>
                <td mat-cell *matCellDef="let m">
                  <mat-chip>{{ m.rolle }}</mat-chip>
                </td>
              </ng-container>
              <ng-container matColumnDef="erfasste_leads">
                <th mat-header-cell *matHeaderCellDef>Erfasste Leads</th>
                <td mat-cell *matCellDef="let m">{{ m.erfasste_leads }}</td>
              </ng-container>
              <ng-container matColumnDef="zugewiesene_leads_count">
                <th mat-header-cell *matHeaderCellDef>Zugewiesene Leads</th>
                <td mat-cell *matCellDef="let m">{{ m.zugewiesene_leads_count }}</td>
              </ng-container>
              <ng-container matColumnDef="gewonnene_leads">
                <th mat-header-cell *matHeaderCellDef>Gewonnene Leads</th>
                <td mat-cell *matCellDef="let m">{{ m.gewonnene_leads }}</td>
              </ng-container>
              <tr mat-header-row *matHeaderRowDef="teamColumns"></tr>
              <tr mat-row *matRowDef="let row; columns: teamColumns;"></tr>
            </table>
          </div>
        </mat-tab>

        <mat-tab label="Import/Export-Historie">
          <div class="tab-content">
            <div class="filter-row">
              <button mat-stroked-button (click)="loadLogs()">Alle</button>
              <button mat-stroked-button (click)="loadLogs('IMPORT')">Imports</button>
              <button mat-stroked-button (click)="loadLogs('EXPORT')">Exports</button>
            </div>
            <table mat-table [dataSource]="logs()" class="mat-elevation-z2">
              <ng-container matColumnDef="erstellt_am">
                <th mat-header-cell *matHeaderCellDef>Datum</th>
                <td mat-cell *matCellDef="let l">{{ l.erstellt_am | date:'dd.MM.yyyy HH:mm' }}</td>
              </ng-container>
              <ng-container matColumnDef="benutzer_name">
                <th mat-header-cell *matHeaderCellDef>Benutzer</th>
                <td mat-cell *matCellDef="let l">{{ l.benutzer_name }}</td>
              </ng-container>
              <ng-container matColumnDef="aktion">
                <th mat-header-cell *matHeaderCellDef>Aktion</th>
                <td mat-cell *matCellDef="let l">
                  <mat-icon>{{ l.aktion === 'IMPORT' ? 'upload_file' : 'download' }}</mat-icon>
                  {{ l.aktion }}
                </td>
              </ng-container>
              <ng-container matColumnDef="dateiname">
                <th mat-header-cell *matHeaderCellDef>Datei</th>
                <td mat-cell *matCellDef="let l">{{ l.dateiname }}</td>
              </ng-container>
              <ng-container matColumnDef="anzahl_datensaetze">
                <th mat-header-cell *matHeaderCellDef>Datensätze</th>
                <td mat-cell *matCellDef="let l">{{ l.anzahl_datensaetze }}</td>
              </ng-container>
              <ng-container matColumnDef="anzahl_fehler">
                <th mat-header-cell *matHeaderCellDef>Fehler</th>
                <td mat-cell *matCellDef="let l">{{ l.anzahl_fehler }}</td>
              </ng-container>
              <tr mat-header-row *matHeaderRowDef="logColumns"></tr>
              <tr mat-row *matRowDef="let row; columns: logColumns;"></tr>
            </table>
          </div>
        </mat-tab>
      </mat-tab-group>
    </div>
  `,
  styles: [`
    .team-dashboard { padding: 24px; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
    .tab-content { padding: 16px 0; }
    .filter-row { display: flex; gap: 8px; margin-bottom: 16px; }
    table { width: 100%; }
  `]
})
export class TeamDashboardComponent implements OnInit {
  teamStats = signal<TeamMemberStats[]>([]);
  logs = signal<ImportExportLog[]>([]);
  teamColumns = ['name', 'rolle', 'erfasste_leads', 'zugewiesene_leads_count', 'gewonnene_leads'];
  logColumns = ['erstellt_am', 'benutzer_name', 'aktion', 'dateiname', 'anzahl_datensaetze', 'anzahl_fehler'];

  constructor(
    private teamService: TeamService,
    public auth: AuthService,
    public router: Router,
  ) {}

  ngOnInit(): void {
    this.teamService.getTeamStats().subscribe(s => this.teamStats.set(s));
    this.loadLogs();
  }

  loadLogs(aktion?: string): void {
    this.teamService.getImportExportLogs(aktion).subscribe(r => this.logs.set(r.results));
  }
}
