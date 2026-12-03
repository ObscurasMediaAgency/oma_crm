import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatTabsModule } from '@angular/material/tabs';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { MatChipsModule } from '@angular/material/chips';
import { MatInputModule } from '@angular/material/input';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatDialogModule, MatDialog } from '@angular/material/dialog';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { RouterModule } from '@angular/router';
import { IntegrationService } from '../../services/integration.service';
import { AuthService } from '../../services/auth.service';
import { Webhook, WebhookLog, ApiKey, WebhookEvent } from '../../models/interfaces';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-integrationen',
  standalone: true,
  imports: [
    CommonModule, FormsModule, RouterModule,
    MatTabsModule, MatCardModule, MatButtonModule, MatIconModule,
    MatTableModule, MatChipsModule, MatInputModule, MatFormFieldModule,
    MatSelectModule, MatDialogModule, MatSnackBarModule,
    MatProgressSpinnerModule, MatTooltipModule, MatSlideToggleModule,
  ],
  template: `
    <div class="integrationen-container">
      <div class="header">
        <h1>
          <mat-icon>integration_instructions</mat-icon>
          Integrationen
        </h1>
        <button mat-raised-button color="primary" routerLink="/">
          <mat-icon>arrow_back</mat-icon> Dashboard
        </button>
      </div>

      <mat-tab-group animationDuration="200ms">
        <!-- Webhooks Tab -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>webhook</mat-icon>&nbsp;Webhooks
          </ng-template>
          <div class="tab-content">
            <div class="tab-header">
              <p class="tab-description">
                Webhooks senden automatisch Events an externe URLs wenn Leads erstellt, aktualisiert oder gelöscht werden.
              </p>
              @if (isAdmin()) {
                <button mat-raised-button color="primary" (click)="showWebhookForm = !showWebhookForm">
                  <mat-icon>add</mat-icon> Neuer Webhook
                </button>
              }
            </div>

            @if (showWebhookForm) {
              <mat-card class="form-card">
                <mat-card-content>
                  <div class="form-row">
                    <mat-form-field appearance="outline">
                      <mat-label>URL</mat-label>
                      <input matInput [(ngModel)]="newWebhook.url" placeholder="https://...">
                    </mat-form-field>
                    <mat-form-field appearance="outline">
                      <mat-label>Event</mat-label>
                      <mat-select [(ngModel)]="newWebhook.event">
                        @for (e of webhookEvents; track e) {
                          <mat-option [value]="e">{{ e }}</mat-option>
                        }
                      </mat-select>
                    </mat-form-field>
                    <mat-form-field appearance="outline">
                      <mat-label>Secret (optional)</mat-label>
                      <input matInput [(ngModel)]="newWebhook.secret" type="password">
                    </mat-form-field>
                  </div>
                  <button mat-raised-button color="primary" (click)="createWebhook()"
                          [disabled]="!newWebhook.url || !newWebhook.event">
                    Erstellen
                  </button>
                  <button mat-button (click)="showWebhookForm = false">Abbrechen</button>
                </mat-card-content>
              </mat-card>
            }

            @if (webhooks().length === 0) {
              <mat-card class="empty-card">
                <mat-icon>webhook</mat-icon>
                <p>Keine Webhooks konfiguriert</p>
              </mat-card>
            } @else {
              <table mat-table [dataSource]="webhooks()" class="full-width">
                <ng-container matColumnDef="url">
                  <th mat-header-cell *matHeaderCellDef>URL</th>
                  <td mat-cell *matCellDef="let wh" class="url-cell">{{ wh.url }}</td>
                </ng-container>
                <ng-container matColumnDef="event">
                  <th mat-header-cell *matHeaderCellDef>Event</th>
                  <td mat-cell *matCellDef="let wh">
                    <mat-chip>{{ wh.event }}</mat-chip>
                  </td>
                </ng-container>
                <ng-container matColumnDef="aktiv">
                  <th mat-header-cell *matHeaderCellDef>Aktiv</th>
                  <td mat-cell *matCellDef="let wh">
                    <mat-slide-toggle [checked]="wh.aktiv"
                      (change)="toggleWebhook(wh)"></mat-slide-toggle>
                  </td>
                </ng-container>
                <ng-container matColumnDef="aktionen">
                  <th mat-header-cell *matHeaderCellDef>Aktionen</th>
                  <td mat-cell *matCellDef="let wh">
                    <button mat-icon-button matTooltip="Test senden" (click)="testWebhook(wh)">
                      <mat-icon>send</mat-icon>
                    </button>
                    <button mat-icon-button matTooltip="Logs anzeigen" (click)="loadLogs(wh)">
                      <mat-icon>history</mat-icon>
                    </button>
                    <button mat-icon-button matTooltip="Löschen" color="warn" (click)="deleteWebhook(wh)">
                      <mat-icon>delete</mat-icon>
                    </button>
                  </td>
                </ng-container>
                <tr mat-header-row *matHeaderRowDef="webhookColumns"></tr>
                <tr mat-row *matRowDef="let row; columns: webhookColumns"></tr>
              </table>
            }

            @if (selectedWebhookLogs().length > 0) {
              <mat-card class="logs-card">
                <mat-card-header>
                  <mat-card-title>Webhook-Logs</mat-card-title>
                </mat-card-header>
                <mat-card-content>
                  <table mat-table [dataSource]="selectedWebhookLogs()" class="full-width">
                    <ng-container matColumnDef="erstellt_am">
                      <th mat-header-cell *matHeaderCellDef>Zeitpunkt</th>
                      <td mat-cell *matCellDef="let log">{{ log.erstellt_am | date:'dd.MM.yy HH:mm' }}</td>
                    </ng-container>
                    <ng-container matColumnDef="event">
                      <th mat-header-cell *matHeaderCellDef>Event</th>
                      <td mat-cell *matCellDef="let log">{{ log.event }}</td>
                    </ng-container>
                    <ng-container matColumnDef="status_code">
                      <th mat-header-cell *matHeaderCellDef>Status</th>
                      <td mat-cell *matCellDef="let log">
                        <mat-chip [color]="log.erfolg ? 'primary' : 'warn'">
                          {{ log.status_code || 'Fehler' }}
                        </mat-chip>
                      </td>
                    </ng-container>
                    <tr mat-header-row *matHeaderRowDef="logColumns"></tr>
                    <tr mat-row *matRowDef="let row; columns: logColumns"></tr>
                  </table>
                </mat-card-content>
              </mat-card>
            }
          </div>
        </mat-tab>

        <!-- API-Keys Tab -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>vpn_key</mat-icon>&nbsp;API-Keys
          </ng-template>
          <div class="tab-content">
            <div class="tab-header">
              <p class="tab-description">
                API-Keys ermöglichen externen Systemen den Zugriff auf die OMA CRM API.
              </p>
              <button mat-raised-button color="primary" (click)="showApiKeyForm = !showApiKeyForm">
                <mat-icon>add</mat-icon> Neuer API-Key
              </button>
            </div>

            @if (showApiKeyForm) {
              <mat-card class="form-card">
                <mat-card-content>
                  <mat-form-field appearance="outline">
                    <mat-label>Name</mat-label>
                    <input matInput [(ngModel)]="newApiKeyName" placeholder="z.B. Zapier Integration">
                  </mat-form-field>
                  <button mat-raised-button color="primary" (click)="createApiKey()"
                          [disabled]="!newApiKeyName">
                    Erstellen
                  </button>
                  <button mat-button (click)="showApiKeyForm = false">Abbrechen</button>
                </mat-card-content>
              </mat-card>
            }

            @if (apiKeys().length === 0) {
              <mat-card class="empty-card">
                <mat-icon>vpn_key</mat-icon>
                <p>Keine API-Keys vorhanden</p>
              </mat-card>
            } @else {
              <table mat-table [dataSource]="apiKeys()" class="full-width">
                <ng-container matColumnDef="name">
                  <th mat-header-cell *matHeaderCellDef>Name</th>
                  <td mat-cell *matCellDef="let key">{{ key.name }}</td>
                </ng-container>
                <ng-container matColumnDef="key">
                  <th mat-header-cell *matHeaderCellDef>Key</th>
                  <td mat-cell *matCellDef="let key" class="key-cell">
                    <code>{{ key.key.substring(0, 8) }}...{{ key.key.substring(key.key.length - 4) }}</code>
                    <button mat-icon-button matTooltip="Kopieren" (click)="copyKey(key.key)">
                      <mat-icon>content_copy</mat-icon>
                    </button>
                  </td>
                </ng-container>
                <ng-container matColumnDef="erstellt_am">
                  <th mat-header-cell *matHeaderCellDef>Erstellt am</th>
                  <td mat-cell *matCellDef="let key">{{ key.erstellt_am | date:'dd.MM.yyyy' }}</td>
                </ng-container>
                <ng-container matColumnDef="letzter_zugriff">
                  <th mat-header-cell *matHeaderCellDef>Letzter Zugriff</th>
                  <td mat-cell *matCellDef="let key">
                    {{ key.letzter_zugriff ? (key.letzter_zugriff | date:'dd.MM.yy HH:mm') : 'Nie' }}
                  </td>
                </ng-container>
                <ng-container matColumnDef="aktionen">
                  <th mat-header-cell *matHeaderCellDef>Aktionen</th>
                  <td mat-cell *matCellDef="let key">
                    <button mat-icon-button matTooltip="Regenerieren" (click)="regenerateKey(key)">
                      <mat-icon>refresh</mat-icon>
                    </button>
                    <button mat-icon-button matTooltip="Löschen" color="warn" (click)="deleteApiKey(key)">
                      <mat-icon>delete</mat-icon>
                    </button>
                  </td>
                </ng-container>
                <tr mat-header-row *matHeaderRowDef="apiKeyColumns"></tr>
                <tr mat-row *matRowDef="let row; columns: apiKeyColumns"></tr>
              </table>
            }
          </div>
        </mat-tab>

        <!-- API-Docs Tab -->
        <mat-tab>
          <ng-template mat-tab-label>
            <mat-icon>api</mat-icon>&nbsp;API-Dokumentation
          </ng-template>
          <div class="tab-content">
            <mat-card>
              <mat-card-header>
                <mat-card-title>REST API v2 — OpenAPI 3.0</mat-card-title>
              </mat-card-header>
              <mat-card-content>
                <p>Die vollständige API-Dokumentation ist unter folgenden URLs verfügbar:</p>
                <div class="api-links">
                  <a mat-raised-button color="primary" [href]="apiBaseUrl + '/docs/'" target="_blank">
                    <mat-icon>description</mat-icon> Swagger UI
                  </a>
                  <a mat-raised-button [href]="apiBaseUrl + '/redoc/'" target="_blank">
                    <mat-icon>menu_book</mat-icon> ReDoc
                  </a>
                  <a mat-button [href]="apiBaseUrl + '/schema/'" target="_blank">
                    <mat-icon>download</mat-icon> OpenAPI Schema (JSON)
                  </a>
                </div>
                <div class="api-info">
                  <h3>Authentifizierung</h3>
                  <p>Nutze den Token-Header für API-Zugriff:</p>
                  <code>Authorization: Token &lt;dein-token&gt;</code>
                  <h3>Rate Limiting</h3>
                  <ul>
                    <li>Anonym: 100 Anfragen/Stunde</li>
                    <li>Authentifiziert: 1.000 Anfragen/Stunde</li>
                  </ul>
                </div>
              </mat-card-content>
            </mat-card>
          </div>
        </mat-tab>
      </mat-tab-group>
    </div>
  `,
  styles: [`
    .integrationen-container {
      padding: 24px;
      max-width: 1200px;
      margin: 0 auto;
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 24px;
    }
    h1 {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0;
      mat-icon { font-size: 32px; width: 32px; height: 32px; }
    }
    .tab-content { padding: 24px 0; }
    .tab-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
    }
    .tab-description {
      color: var(--crm-text-muted);
      max-width: 600px;
      margin: 0;
    }
    .form-card { margin-bottom: 16px; }
    .form-row {
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 8px;
      mat-form-field { flex: 1; min-width: 200px; }
    }
    .full-width { width: 100%; }
    .empty-card {
      text-align: center;
      padding: 48px 24px;
      mat-icon { font-size: 48px; width: 48px; height: 48px; opacity: 0.3; }
      p { color: var(--crm-text-muted); }
    }
    .url-cell { max-width: 300px; overflow: hidden; text-overflow: ellipsis; }
    .key-cell {
      display: flex;
      align-items: center;
      gap: 4px;
      code { font-size: 12px; background: var(--crm-surface-raised); padding: 2px 6px; border-radius: 4px; }
    }
    .logs-card { margin-top: 16px; }
    .api-links {
      display: flex;
      gap: 12px;
      margin: 16px 0;
      flex-wrap: wrap;
    }
    .api-info {
      margin-top: 24px;
      h3 { margin-top: 16px; }
      code {
        display: block;
        background: var(--crm-surface-raised);
        padding: 8px 12px;
        border-radius: 4px;
        margin: 8px 0;
        font-size: 13px;
      }
    }
  `],
})
export class IntegrationenComponent implements OnInit {
  webhooks = signal<Webhook[]>([]);
  apiKeys = signal<ApiKey[]>([]);
  selectedWebhookLogs = signal<WebhookLog[]>([]);

  /** Base URL for API docs (e.g. http://localhost:8000/api) */
  readonly apiBaseUrl = environment.apiUrl.replace(/\/v1\/?$/, '');

  webhookColumns = ['url', 'event', 'aktiv', 'aktionen'];
  logColumns = ['erstellt_am', 'event', 'status_code'];
  apiKeyColumns = ['name', 'key', 'erstellt_am', 'letzter_zugriff', 'aktionen'];

  webhookEvents: WebhookEvent[] = [
    'lead.erstellt', 'lead.aktualisiert', 'lead.geloescht',
    'stage.geaendert', 'kommentar.erstellt',
  ];

  showWebhookForm = false;
  showApiKeyForm = false;
  newWebhook: Partial<Webhook> = {};
  newApiKeyName = '';

  constructor(
    private integrationService: IntegrationService,
    private authService: AuthService,
    private snackBar: MatSnackBar,
  ) {}

  ngOnInit(): void {
    this.loadWebhooks();
    this.loadApiKeys();
  }

  isAdmin(): boolean {
    const u = this.authService.currentUser();
    return u?.rolle === 'ADMIN' || u?.rolle === 'MANAGER';
  }

  // --- Webhooks ---

  loadWebhooks(): void {
    this.integrationService.getWebhooks().subscribe(res => {
      this.webhooks.set(res.results);
    });
  }

  createWebhook(): void {
    this.integrationService.createWebhook(this.newWebhook).subscribe(() => {
      this.snackBar.open('Webhook erstellt', 'OK', { duration: 3000 });
      this.showWebhookForm = false;
      this.newWebhook = {};
      this.loadWebhooks();
    });
  }

  toggleWebhook(wh: Webhook): void {
    this.integrationService.updateWebhook(wh.id, { aktiv: !wh.aktiv }).subscribe(() => {
      this.loadWebhooks();
    });
  }

  testWebhook(wh: Webhook): void {
    this.integrationService.testWebhook(wh.id).subscribe(log => {
      const msg = log.erfolg ? 'Test erfolgreich!' : `Test fehlgeschlagen (${log.status_code})`;
      this.snackBar.open(msg, 'OK', { duration: 3000 });
    });
  }

  loadLogs(wh: Webhook): void {
    this.integrationService.getWebhookLogs(wh.id).subscribe(logs => {
      this.selectedWebhookLogs.set(logs);
    });
  }

  deleteWebhook(wh: Webhook): void {
    if (!confirm(`Webhook "${wh.url}" wirklich löschen?`)) return;
    this.integrationService.deleteWebhook(wh.id).subscribe(() => {
      this.snackBar.open('Webhook gelöscht', 'OK', { duration: 3000 });
      this.loadWebhooks();
    });
  }

  // --- API-Keys ---

  loadApiKeys(): void {
    this.integrationService.getApiKeys().subscribe(res => {
      this.apiKeys.set(res.results);
    });
  }

  createApiKey(): void {
    this.integrationService.createApiKey(this.newApiKeyName).subscribe(key => {
      this.snackBar.open(`API-Key erstellt: ${key.key}`, 'OK', { duration: 10000 });
      this.showApiKeyForm = false;
      this.newApiKeyName = '';
      this.loadApiKeys();
    });
  }

  regenerateKey(key: ApiKey): void {
    if (!confirm('Key wirklich neu generieren? Der alte Key wird sofort ungültig.')) return;
    this.integrationService.regenerateApiKey(key.id).subscribe(updated => {
      this.snackBar.open(`Neuer Key: ${updated.key}`, 'OK', { duration: 10000 });
      this.loadApiKeys();
    });
  }

  deleteApiKey(key: ApiKey): void {
    if (!confirm(`API-Key "${key.name}" wirklich löschen?`)) return;
    this.integrationService.deleteApiKey(key.id).subscribe(() => {
      this.snackBar.open('API-Key gelöscht', 'OK', { duration: 3000 });
      this.loadApiKeys();
    });
  }

  copyKey(key: string): void {
    navigator.clipboard.writeText(key).then(() => {
      this.snackBar.open('Key kopiert!', 'OK', { duration: 2000 });
    });
  }
}
