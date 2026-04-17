import { Routes } from '@angular/router';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
  {
    path: '',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/dashboard/dashboard.component').then(m => m.DashboardComponent),
  },
  {
    path: 'pipeline',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/pipeline-board/pipeline-board.component').then(m => m.PipelineBoardComponent),
  },
  {
    path: 'email-vorlagen',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/email-vorlagen/email-vorlagen.component').then(m => m.EmailVorlagenComponent),
  },
  {
    path: 'team',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/team-dashboard/team-dashboard.component').then(m => m.TeamDashboardComponent),
  },
  {
    path: 'integrationen',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/integrationen/integrationen.component').then(m => m.IntegrationenComponent),
  },
  {
    path: 'analytics',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/analytics/analytics.component').then(m => m.AnalyticsComponent),
  },
  {
    path: 'lead-machine',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/lead-machine/lead-machine.component').then(m => m.LeadMachineComponent),
  },
  {
    path: 'opt-in/bestaetigen/:token',
    loadComponent: () =>
      import('./pages/opt-in/opt-in.component').then(m => m.OptInComponent),
    data: { action: 'bestaetigen' },
  },
  {
    path: 'opt-in/ablehnen/:token',
    loadComponent: () =>
      import('./pages/opt-in/opt-in.component').then(m => m.OptInComponent),
    data: { action: 'ablehnen' },
  },
  {
    path: 'login',
    loadComponent: () =>
      import('./pages/login/login.component').then(m => m.LoginComponent),
  },
  { path: '**', redirectTo: '' },
];
