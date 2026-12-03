import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatBadgeModule } from '@angular/material/badge';
import { MatMenuModule } from '@angular/material/menu';
import { MatDividerModule } from '@angular/material/divider';
import { BenachrichtigungService } from '../../services/benachrichtigung.service';
import { Benachrichtigung } from '../../models/interfaces';

@Component({
  selector: 'app-notification-bell',
  standalone: true,
  imports: [CommonModule, MatIconModule, MatButtonModule, MatBadgeModule, MatMenuModule, MatDividerModule],
  template: `
    <button mat-icon-button [matMenuTriggerFor]="notifMenu" (menuOpened)="load()"
            [matBadge]="unreadCount() || null" matBadgeColor="warn" matBadgeSize="small">
      <mat-icon>notifications</mat-icon>
    </button>
    <mat-menu #notifMenu="matMenu" class="notif-menu">
      <div class="notif-header" (click)="$event.stopPropagation()">
        <strong>Benachrichtigungen</strong>
        @if (unreadCount() > 0) {
          <button mat-button color="primary" (click)="markAllRead()">Alle gelesen</button>
        }
      </div>
      <mat-divider></mat-divider>
      @for (n of notifications(); track n.id) {
        <button mat-menu-item [class.unread]="!n.gelesen" (click)="markRead(n)">
          <mat-icon>{{ iconFor(n.typ) }}</mat-icon>
          <div class="notif-content">
            <div class="notif-title">{{ n.titel }}</div>
            <div class="notif-msg">{{ n.nachricht }}</div>
            <div class="notif-time">{{ n.erstellt_am | date:'dd.MM. HH:mm' }}</div>
          </div>
        </button>
      } @empty {
        <div class="notif-empty" (click)="$event.stopPropagation()">Keine Benachrichtigungen</div>
      }
    </mat-menu>
  `,
  styles: [`
    .notif-header { display: flex; justify-content: space-between; align-items: center; padding: 8px 16px; }
    .notif-content { display: flex; flex-direction: column; line-height: 1.3; }
    .notif-title { font-weight: 500; font-size: 13px; }
    .notif-msg { font-size: 12px; color: var(--crm-text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 280px; }
    .notif-time { font-size: 11px; color: var(--crm-text-muted); }
    .notif-empty { padding: 16px; text-align: center; color: var(--crm-text-muted); }
    :host ::ng-deep .unread { background: var(--crm-accent-soft); }
  `]
})
export class NotificationBellComponent implements OnInit {
  notifications = signal<Benachrichtigung[]>([]);
  unreadCount = signal(0);

  constructor(private service: BenachrichtigungService) {}

  ngOnInit(): void {
    this.loadCount();
  }

  load(): void {
    this.service.getAll().subscribe(r => this.notifications.set(r.results));
    this.loadCount();
  }

  loadCount(): void {
    this.service.getUnreadCount().subscribe(r => this.unreadCount.set(r.count));
  }

  markRead(n: Benachrichtigung): void {
    if (!n.gelesen) {
      this.service.markAsRead(n.id).subscribe(() => {
        n.gelesen = true;
        this.unreadCount.update(c => Math.max(0, c - 1));
      });
    }
  }

  markAllRead(): void {
    this.service.markAllAsRead().subscribe(() => {
      this.notifications.update(list => list.map(n => ({ ...n, gelesen: true })));
      this.unreadCount.set(0);
    });
  }

  iconFor(typ: string): string {
    const map: Record<string, string> = {
      LEAD_ZUGEWIESEN: 'person_add',
      KOMMENTAR: 'comment',
      MENTION: 'alternate_email',
      STAGE_GEAENDERT: 'swap_horiz',
      AUFGABE: 'task_alt',
      WIEDERVORLAGE: 'schedule',
    };
    return map[typ] || 'notifications';
  }
}
