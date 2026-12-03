import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatTableModule } from '@angular/material/table';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { Chart } from 'chart.js';
import { ThemeService } from '../../services/theme.service';
import { MatDialogModule, MatDialog } from '@angular/material/dialog';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { BaseChartDirective } from 'ng2-charts';
import { ChartConfiguration, ChartType } from 'chart.js';
import { LeadService } from '../../services/lead.service';
import {
  ScoreVerteilung,
  TrendPunkt,
  BranchenAnalyse,
  RegionalDaten,
  ConversionStufe,
  GespeicherterFilter,
} from '../../models/interfaces';
import { SaveFilterDialogComponent } from './save-filter-dialog.component';

@Component({
  selector: 'app-analytics',
  standalone: true,
  imports: [
    CommonModule, FormsModule, RouterLink,
    MatCardModule, MatButtonModule, MatIconModule,
    MatSelectModule, MatFormFieldModule, MatInputModule,
    MatTableModule, MatSnackBarModule, MatDialogModule,
    MatChipsModule, MatProgressSpinnerModule, MatTooltipModule,
    BaseChartDirective,
  ],
  template: `
    <div class="analytics-page">
      <div class="header">
        <h1>Analytics & Reporting</h1>
        <div class="header-actions">
          <button mat-raised-button (click)="exportPdf()">
            <mat-icon>picture_as_pdf</mat-icon> PDF-Export
          </button>
          <button mat-raised-button color="primary" routerLink="/">
            <mat-icon>arrow_back</mat-icon> Dashboard
          </button>
        </div>
      </div>

      @if (loading) {
        <div class="loading-container">
          <mat-spinner diameter="48"></mat-spinner>
        </div>
      }

      <!-- Gespeicherte Filter -->
      <mat-card class="filter-card">
        <mat-card-header>
          <mat-card-title>Gespeicherte Filter</mat-card-title>
        </mat-card-header>
        <mat-card-content>
          <div class="filter-chips">
            @for (f of gespeicherteFilter; track f.id) {
              <mat-chip-row (removed)="deleteFilter(f.id!)">
                <button matChipButton (click)="applyFilter(f)">{{ f.name }}</button>
                <button matChipRemove>
                  <mat-icon>cancel</mat-icon>
                </button>
              </mat-chip-row>
            }
            <button mat-stroked-button (click)="openSaveFilterDialog()">
              <mat-icon>save</mat-icon> Filter speichern
            </button>
          </div>

          <!-- Erweiterte Filter -->
          <div class="extended-filters">
            <mat-form-field appearance="outline">
              <mat-label>Branche</mat-label>
              <input matInput [(ngModel)]="filterBranche" (change)="loadAll()">
            </mat-form-field>
            <mat-form-field appearance="outline">
              <mat-label>Ort</mat-label>
              <input matInput [(ngModel)]="filterOrt" (change)="loadAll()">
            </mat-form-field>
            <mat-form-field appearance="outline">
              <mat-label>Potenzial</mat-label>
              <mat-select [(ngModel)]="filterPotenzial" (selectionChange)="loadAll()">
                <mat-option value="">Alle</mat-option>
                <mat-option value="HOCH">Hoch</mat-option>
                <mat-option value="MITTEL">Mittel</mat-option>
                <mat-option value="NIEDRIG">Niedrig</mat-option>
              </mat-select>
            </mat-form-field>
            <mat-form-field appearance="outline">
              <mat-label>Min. Score</mat-label>
              <input matInput type="number" [(ngModel)]="filterScoreMin" (change)="loadAll()" min="1" max="5">
            </mat-form-field>
            <mat-form-field appearance="outline">
              <mat-label>Max. Score</mat-label>
              <input matInput type="number" [(ngModel)]="filterScoreMax" (change)="loadAll()" min="1" max="5">
            </mat-form-field>
          </div>
        </mat-card-content>
      </mat-card>

      <div class="charts-grid">
        <!-- Score-Verteilung (Donut) -->
        <mat-card>
          <mat-card-header>
            <mat-card-title>Score-Verteilung</mat-card-title>
          </mat-card-header>
          <mat-card-content>
            @if (scoreChartData.datasets[0].data.length) {
              <canvas baseChart
                [data]="scoreChartData"
                [type]="'doughnut'"
                [options]="doughnutOptions">
              </canvas>
            }
          </mat-card-content>
        </mat-card>

        <!-- Trends (Line) -->
        <mat-card>
          <mat-card-header>
            <mat-card-title>Lead-Trends (12 Monate)</mat-card-title>
          </mat-card-header>
          <mat-card-content>
            @if (trendChartData.datasets[0].data.length) {
              <canvas baseChart
                [data]="trendChartData"
                [type]="'line'"
                [options]="lineOptions">
              </canvas>
            }
          </mat-card-content>
        </mat-card>

        <!-- Branchen-Analyse (Bar) -->
        <mat-card>
          <mat-card-header>
            <mat-card-title>Branchen-Analyse</mat-card-title>
          </mat-card-header>
          <mat-card-content>
            @if (branchenChartData.datasets[0].data.length) {
              <canvas baseChart
                [data]="branchenChartData"
                [type]="'bar'"
                [options]="barOptions">
              </canvas>
            }
          </mat-card-content>
        </mat-card>

        <!-- Conversion Funnel (Horizontal Bar) -->
        <mat-card>
          <mat-card-header>
            <mat-card-title>Conversion-Funnel</mat-card-title>
          </mat-card-header>
          <mat-card-content>
            @if (conversionChartData.datasets[0].data.length) {
              <canvas baseChart
                [data]="conversionChartData"
                [type]="'bar'"
                [options]="funnelOptions">
              </canvas>
            }
          </mat-card-content>
        </mat-card>

        <!-- Regional-Analyse (Table + Bar) -->
        <mat-card class="full-width">
          <mat-card-header>
            <mat-card-title>Regional-Heatmap (Top 20 Städte)</mat-card-title>
          </mat-card-header>
          <mat-card-content>
            <div class="regional-container">
              <div class="regional-chart">
                @if (regionalChartData.datasets[0].data.length) {
                  <canvas baseChart
                    [data]="regionalChartData"
                    [type]="'bar'"
                    [options]="regionalBarOptions">
                  </canvas>
                }
              </div>
              <table mat-table [dataSource]="regionalTop20" class="regional-table">
                <ng-container matColumnDef="ort">
                  <th mat-header-cell *matHeaderCellDef>Stadt</th>
                  <td mat-cell *matCellDef="let r">{{ r.ort }}</td>
                </ng-container>
                <ng-container matColumnDef="count">
                  <th mat-header-cell *matHeaderCellDef>Leads</th>
                  <td mat-cell *matCellDef="let r">{{ r.count }}</td>
                </ng-container>
                <ng-container matColumnDef="avg_score">
                  <th mat-header-cell *matHeaderCellDef>Ø Score</th>
                  <td mat-cell *matCellDef="let r">{{ r.avg_score | number:'1.1-1' }}</td>
                </ng-container>
                <ng-container matColumnDef="heatbar">
                  <th mat-header-cell *matHeaderCellDef>Verteilung</th>
                  <td mat-cell *matCellDef="let r">
                    <div class="heatbar" [style.width.%]="getHeatPercent(r.count)" [style.background]="getHeatColor(r.avg_score)"></div>
                  </td>
                </ng-container>
                <tr mat-header-row *matHeaderRowDef="['ort', 'count', 'avg_score', 'heatbar']"></tr>
                <tr mat-row *matRowDef="let row; columns: ['ort', 'count', 'avg_score', 'heatbar'];"></tr>
              </table>
            </div>
          </mat-card-content>
        </mat-card>
      </div>
    </div>
  `,
  styles: [`
    .analytics-page { padding: 24px; max-width: 1400px; margin: 0 auto; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
    .header h1 { margin: 0; font-size: 24px; }
    .header-actions { display: flex; gap: 8px; }
    .loading-container { display: flex; justify-content: center; padding: 48px; }
    .filter-card { margin-bottom: 24px; }
    .filter-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; align-items: center; }
    .extended-filters { display: flex; flex-wrap: wrap; gap: 12px; }
    .extended-filters mat-form-field { width: 180px; }
    .charts-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 24px;
    }
    .charts-grid mat-card { min-height: 350px; }
    .charts-grid mat-card canvas { max-height: 300px; }
    .full-width { grid-column: 1 / -1; }
    .regional-container { display: flex; gap: 24px; overflow: hidden; }
    .regional-chart { flex: 1; min-width: 300px; overflow: hidden; }
    .regional-table { flex: 1; min-width: 0; overflow-x: auto; width: 100%; }
    .heatbar { height: 16px; border-radius: 4px; min-width: 4px; transition: width 0.3s; }
    @media (max-width: 960px) {
      .charts-grid { grid-template-columns: 1fr; }
      .regional-container { flex-direction: column; }
    }
  `],
})
export class AnalyticsComponent implements OnInit {
  loading = true;

  // Filter state
  filterBranche = '';
  filterOrt = '';
  filterPotenzial = '';
  filterScoreMin: number | null = null;
  filterScoreMax: number | null = null;
  gespeicherteFilter: GespeicherterFilter[] = [];

  // Data
  regionalDaten: RegionalDaten[] = [];
  regionalTop20: RegionalDaten[] = [];

  // Score Doughnut
  scoreChartData: ChartConfiguration<'doughnut'>['data'] = {
    labels: [], datasets: [{ data: [], backgroundColor: ['#66bb6a', '#42a5f5', '#ff9800', '#ef5350'] }],
  };
  doughnutOptions: ChartConfiguration<'doughnut'>['options'] = {
    responsive: true, plugins: { legend: { position: 'bottom' } },
  };

  // Trend Line
  trendChartData: ChartConfiguration<'line'>['data'] = {
    labels: [], datasets: [{
      data: [], label: 'Neue Leads', borderColor: '#1976d2',
      backgroundColor: 'rgba(25, 118, 210, 0.1)', fill: true, tension: 0.3,
    }],
  };
  lineOptions: ChartConfiguration<'line'>['options'] = {
    responsive: true,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } },
  };

  // Branchen Bar
  branchenChartData: ChartConfiguration<'bar'>['data'] = {
    labels: [], datasets: [
      { data: [], label: 'Anzahl Leads', backgroundColor: '#42a5f5' },
      { data: [], label: 'Ø Score', backgroundColor: '#ff9800', yAxisID: 'y1' },
    ],
  };
  barOptions: ChartConfiguration<'bar'>['options'] = {
    responsive: true,
    plugins: { legend: { position: 'bottom' } },
    scales: {
      y: { beginAtZero: true, position: 'left', title: { display: true, text: 'Leads' } },
      y1: { beginAtZero: true, position: 'right', max: 5, title: { display: true, text: 'Score' }, grid: { drawOnChartArea: false } },
    },
  };

  // Conversion Funnel
  conversionChartData: ChartConfiguration<'bar'>['data'] = {
    labels: [], datasets: [{
      data: [], backgroundColor: ['#78909c', '#42a5f5', '#ab47bc', '#ff9800', '#66bb6a', '#ef5350'],
    }],
  };
  funnelOptions: ChartConfiguration<'bar'>['options'] = {
    responsive: true, indexAxis: 'y',
    plugins: { legend: { display: false } },
    scales: { x: { beginAtZero: true } },
  };

  // Regional Bar
  regionalChartData: ChartConfiguration<'bar'>['data'] = {
    labels: [], datasets: [{ data: [], label: 'Leads', backgroundColor: '#1976d2' }],
  };
  regionalBarOptions: ChartConfiguration<'bar'>['options'] = {
    responsive: true,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true } },
  };

  private maxRegionalCount = 1;

  constructor(
    private leadService: LeadService,
    private snackBar: MatSnackBar,
    private dialog: MatDialog,
    private theme: ThemeService,
  ) {
    this.applyChartTheme();
  }

  private applyChartTheme(): void {
    const dark = this.theme.isDark();
    Chart.defaults.color = dark ? '#b4bccf' : '#5a6078';
    Chart.defaults.borderColor = dark ? 'rgba(255, 255, 255, 0.08)' : 'rgba(20, 24, 45, 0.08)';
  }

  ngOnInit(): void {
    this.loadAll();
    this.loadFilter();
  }

  loadAll(): void {
    this.loading = true;
    let completed = 0;
    const done = () => { completed++; if (completed >= 5) this.loading = false; };

    this.leadService.getScoreVerteilung().subscribe({
      next: (data) => {
        this.scoreChartData = {
          ...this.scoreChartData,
          labels: data.map(d => d.range),
          datasets: [{ ...this.scoreChartData.datasets[0], data: data.map(d => d.count) }],
        };
        done();
      },
      error: () => done(),
    });

    this.leadService.getTrends().subscribe({
      next: (data) => {
        this.trendChartData = {
          ...this.trendChartData,
          labels: data.map(d => d.monat),
          datasets: [{ ...this.trendChartData.datasets[0], data: data.map(d => d.count) }],
        };
        done();
      },
      error: () => done(),
    });

    this.leadService.getBranchenAnalyse().subscribe({
      next: (data) => {
        this.branchenChartData = {
          ...this.branchenChartData,
          labels: data.map(d => d.branche || 'Unbekannt'),
          datasets: [
            { ...this.branchenChartData.datasets[0], data: data.map(d => d.count) },
            { ...this.branchenChartData.datasets[1], data: data.map(d => d.avg_score) },
          ],
        };
        done();
      },
      error: () => done(),
    });

    this.leadService.getRegionalDaten().subscribe({
      next: (data) => {
        this.regionalDaten = data;
        this.regionalTop20 = data.slice(0, 20);
        this.maxRegionalCount = Math.max(...data.map(d => d.count), 1);
        const top20 = this.regionalTop20;
        this.regionalChartData = {
          ...this.regionalChartData,
          labels: top20.map(d => d.ort),
          datasets: [{ ...this.regionalChartData.datasets[0], data: top20.map(d => d.count) }],
        };
        done();
      },
      error: () => done(),
    });

    this.leadService.getConversionFunnel().subscribe({
      next: (data) => {
        this.conversionChartData = {
          ...this.conversionChartData,
          labels: data.map(d => `${d.stage} (${d.prozent}%)`),
          datasets: [{ ...this.conversionChartData.datasets[0], data: data.map(d => d.count) }],
        };
        done();
      },
      error: () => done(),
    });
  }

  loadFilter(): void {
    this.leadService.getGespeicherteFilter().subscribe({
      next: (filters) => this.gespeicherteFilter = filters,
    });
  }

  applyFilter(f: GespeicherterFilter): void {
    const cfg = f.filter_config as Record<string, string | number | null>;
    this.filterBranche = (cfg['branche'] as string) || '';
    this.filterOrt = (cfg['ort'] as string) || '';
    this.filterPotenzial = (cfg['potenzial'] as string) || '';
    this.filterScoreMin = (cfg['score_min'] as number) || null;
    this.filterScoreMax = (cfg['score_max'] as number) || null;
    this.loadAll();
    this.snackBar.open(`Filter "${f.name}" angewendet`, 'OK', { duration: 2000 });
  }

  openSaveFilterDialog(): void {
    const ref = this.dialog.open(SaveFilterDialogComponent, { width: '400px' });
    ref.afterClosed().subscribe((name: string) => {
      if (name) {
        const config: Record<string, unknown> = {};
        if (this.filterBranche) config['branche'] = this.filterBranche;
        if (this.filterOrt) config['ort'] = this.filterOrt;
        if (this.filterPotenzial) config['potenzial'] = this.filterPotenzial;
        if (this.filterScoreMin) config['score_min'] = this.filterScoreMin;
        if (this.filterScoreMax) config['score_max'] = this.filterScoreMax;
        this.leadService.saveFilter({ name, filter_config: config }).subscribe({
          next: () => {
            this.loadFilter();
            this.snackBar.open('Filter gespeichert', 'OK', { duration: 2000 });
          },
          error: () => this.snackBar.open('Fehler beim Speichern', 'OK', { duration: 3000 }),
        });
      }
    });
  }

  deleteFilter(id: number): void {
    this.leadService.deleteFilter(id).subscribe({
      next: () => {
        this.gespeicherteFilter = this.gespeicherteFilter.filter(f => f.id !== id);
        this.snackBar.open('Filter gelöscht', 'OK', { duration: 2000 });
      },
    });
  }

  exportPdf(): void {
    this.leadService.exportPdf();
  }

  getHeatPercent(count: number): number {
    return Math.round((count / this.maxRegionalCount) * 100);
  }

  getHeatColor(score: number): string {
    if (score >= 3.5) return '#66bb6a';
    if (score >= 2.5) return '#ff9800';
    return '#ef5350';
  }
}
