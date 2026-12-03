import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { CdkDragDrop, DragDropModule } from '@angular/cdk/drag-drop';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatChipsModule } from '@angular/material/chips';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatBadgeModule } from '@angular/material/badge';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { Lead, PIPELINE_STAGES, PipelineStage } from '../../models/interfaces';
import { LeadService } from '../../services/lead.service';
import { AuthService } from '../../services/auth.service';
import { ThemeService } from '../../services/theme.service';
import { LeadDetailDialogComponent } from '../../components/lead-detail-dialog/lead-detail-dialog.component';

@Component({
  selector: 'app-pipeline-board',
  standalone: true,
  imports: [
    CommonModule, DragDropModule,
    MatCardModule, MatIconModule, MatButtonModule,
    MatChipsModule, MatTooltipModule, MatSnackBarModule,
    MatBadgeModule, MatDialogModule,
  ],
  template: `
    <div class="pipeline-board">
      <div class="board-header">
        <h1>Pipeline-Board</h1>
        <div class="header-actions">
          <button mat-stroked-button (click)="router.navigate(['/'])">
            <mat-icon>list</mat-icon> Listenansicht
          </button>
          <button mat-icon-button (click)="themeService.toggleDarkMode()"
                  [matTooltip]="themeService.isDark() ? 'Helles Design' : 'Dunkles Design'">
            <mat-icon>{{ themeService.isDark() ? 'light_mode' : 'dark_mode' }}</mat-icon>
          </button>
          <button mat-icon-button (click)="auth.logout()" matTooltip="Abmelden">
            <mat-icon>logout</mat-icon>
          </button>
        </div>
      </div>

      <div class="board-columns">
        @for (stage of stages; track stage.value) {
          <div class="column">
            <div class="column-header" [style.border-top-color]="stage.color">
              <mat-icon [style.color]="stage.color">{{ stage.icon }}</mat-icon>
              <span class="column-title">{{ stage.label }}</span>
              <span class="column-count">{{ getLeadsForStage(stage.value).length }}</span>
            </div>
            <div class="column-body"
                 cdkDropList
                 [cdkDropListData]="stage.value"
                 [cdkDropListConnectedTo]="stageIds"
                 [id]="stage.value"
                 (cdkDropListDropped)="onDrop($any($event))">
              @for (lead of getLeadsForStage(stage.value); track lead.id) {
                <mat-card class="lead-card" cdkDrag [cdkDragData]="lead">
                  <div class="card-header" (click)="openDetail(lead)">
                    <strong>{{ lead.firmenname }}</strong>
                    @if (lead.kommentar_count) {
                      <mat-icon class="mini-icon" [matBadge]="lead.kommentar_count" matBadgeSize="small">comment</mat-icon>
                    }
                  </div>
                  <div class="card-meta">
                    <span><mat-icon class="mini-icon">location_on</mat-icon> {{ lead.ort }}</span>
                    <span><mat-icon class="mini-icon">work</mat-icon> {{ lead.branche }}</span>
                  </div>
                  <div class="card-footer">
                    <span class="potenzial-chip" [class]="'potenzial-' + lead.potenzial.toLowerCase()">
                      {{ lead.potenzial }}
                    </span>
                    @if (lead.zugewiesen_an_name) {
                      <span class="assignee" matTooltip="Zugewiesen an {{ lead.zugewiesen_an_name }}">
                        <mat-icon class="mini-icon">person</mat-icon> {{ lead.zugewiesen_an_name }}
                      </span>
                    }
                  </div>
                </mat-card>
              }
              @if (getLeadsForStage(stage.value).length === 0) {
                <div class="empty-column">Keine Leads</div>
              }
            </div>
          </div>
        }
      </div>
    </div>
  `,
  styles: [`
    .pipeline-board { padding: 1.5rem; }

    .board-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1.5rem;
    }
    .board-header h1 { margin: 0; font-size: 1.5rem; }
    .header-actions { display: flex; gap: 0.5rem; align-items: center; }

    .board-columns {
      display: flex;
      gap: 1rem;
      overflow-x: auto;
      padding-bottom: 1rem;
      min-height: calc(100vh - 140px);
    }

    .column {
      min-width: 260px;
      max-width: 300px;
      flex: 1;
      display: flex;
      flex-direction: column;
    }

    .column-header {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      padding: 0.75rem;
      border-top: 3px solid;
      background: var(--crm-surface-raised);
      border-radius: 8px 8px 0 0;
      font-weight: 600;
    }
    .column-title { flex: 1; }
    .column-count {
      background: var(--crm-accent-soft);
      color: var(--crm-accent);
      border-radius: 12px;
      padding: 0.1rem 0.5rem;
      font-size: 0.8rem;
    }

    .column-body {
      flex: 1;
      background: var(--crm-surface-raised);
      border-radius: 0 0 8px 8px;
      padding: 0.5rem;
      min-height: 100px;
    }

    .lead-card {
      margin-bottom: 0.5rem;
      cursor: grab;
      transition: box-shadow 0.2s;
    }
    .lead-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
    :host-context(body.dark-theme) .lead-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,0.5); }

    .card-header {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      cursor: pointer;
      font-size: 0.9rem;
    }
    .card-header:hover { text-decoration: underline; }

    .card-meta {
      display: flex;
      flex-direction: column;
      gap: 0.15rem;
      margin-top: 0.5rem;
      font-size: 0.8rem;
      color: var(--crm-text-muted);
    }
    .card-meta span { display: flex; align-items: center; gap: 0.25rem; }

    .card-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 0.5rem;
    }

    .mini-icon { font-size: 14px; width: 14px; height: 14px; }

    .potenzial-chip {
      padding: 0.1rem 0.5rem;
      border-radius: 12px;
      font-size: 0.7rem;
      font-weight: 600;
    }
    .potenzial-hoch { background: var(--crm-success-soft); color: var(--crm-success); }
    .potenzial-mittel { background: var(--crm-warning-soft); color: var(--crm-warning); }
    .potenzial-niedrig { background: var(--crm-surface-raised); color: var(--crm-text-muted); }

    .assignee {
      display: flex;
      align-items: center;
      gap: 0.2rem;
      font-size: 0.75rem;
      color: var(--crm-text-muted);
    }

    .empty-column {
      text-align: center;
      padding: 2rem 1rem;
      color: var(--crm-text-muted);
      font-size: 0.85rem;
    }

    /* CDK Drag styles */
    .cdk-drag-preview {
      box-shadow: 0 8px 24px rgba(0,0,0,0.2);
      border-radius: 8px;
    }
    .cdk-drag-placeholder {
      opacity: 0.3;
    }
    .cdk-drag-animating {
      transition: transform 200ms ease;
    }
    .cdk-drop-list-dragging .lead-card:not(.cdk-drag-placeholder) {
      transition: transform 200ms ease;
    }
  `]
})
export class PipelineBoardComponent implements OnInit {
  stages = PIPELINE_STAGES;
  stageIds: string[] = PIPELINE_STAGES.map(s => s.value as string);
  leads: Lead[] = [];

  constructor(
    private leadService: LeadService,
    public auth: AuthService,
    public themeService: ThemeService,
    public router: Router,
    private dialog: MatDialog,
    private snackBar: MatSnackBar,
  ) {}

  ngOnInit() {
    this.loadAllLeads();
  }

  loadAllLeads() {
    // Load all leads (up to 500) for the board
    this.leadService.getLeads({ page_size: 500 }).subscribe(res => {
      this.leads = res.results;
    });
  }

  getLeadsForStage(stage: string): Lead[] {
    return this.leads.filter(l => l.pipeline_stage === stage);
  }

  onDrop(event: CdkDragDrop<string, string>) {
    if (event.previousContainer === event.container) return;

    const lead: Lead = event.item.data;
    const newStage = event.container.data;

    // Optimistic update
    const oldStage = lead.pipeline_stage;
    lead.pipeline_stage = newStage as PipelineStage;

    this.leadService.setStage(lead.id!, newStage).subscribe({
      next: () => {
        this.snackBar.open(
          `${lead.firmenname} → ${this.stages.find(s => s.value === newStage)?.label}`,
          'OK', { duration: 2000 }
        );
      },
      error: () => {
        lead.pipeline_stage = oldStage;
        this.snackBar.open('Stage-Änderung fehlgeschlagen.', 'OK', { duration: 3000 });
      },
    });
  }

  openDetail(lead: Lead) {
    const dialogRef = this.dialog.open(LeadDetailDialogComponent, {
      width: '800px',
      data: lead,
    });
    dialogRef.afterClosed().subscribe(result => {
      if (result === 'edited') this.loadAllLeads();
    });
  }
}
