import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { roleGuard } from './core/guards/role.guard';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () => import('./features/auth/login/login.component').then(m => m.LoginComponent)
  },
  {
    path: '',
    loadComponent: () => import('./layouts/main-layout/main-layout.component').then(m => m.MainLayoutComponent),
    canActivate: [authGuard],
    children: [
      {
        path: '',
        redirectTo: 'dashboard',
        pathMatch: 'full'
      },
      {
        path: 'dashboard',
        loadComponent: () => import('./features/dashboard/overview/overview.component').then(m => m.OverviewComponent)
      },
      {
        path: 'transactions',
        loadComponent: () => import('./features/transactions/list/list.component').then(m => m.ListComponent)
      },
      {
        path: 'transactions/:id',
        loadComponent: () => import('./features/transactions/detail/detail.component').then(m => m.DetailComponent)
      },
      {
        path: 'investigation/:id',
        loadComponent: () => import('./features/investigation/workspace/workspace.component').then(m => m.WorkspaceComponent)
      },
      {
        path: 'evidence',
        loadComponent: () => import('./features/evidence/explorer/explorer.component').then(m => m.ExplorerComponent)
      },
      {
        path: 'audit',
        loadComponent: () => import('./features/audit/log-list/log-list.component').then(m => m.LogListComponent),
        canActivate: [roleGuard],
        data: { roles: ['admin', 'compliance'] }
      },
      {
        path: 'monitoring',
        loadComponent: () => import('./features/monitoring/metrics/metrics.component').then(m => m.MetricsComponent),
        canActivate: [roleGuard],
        data: { roles: ['admin'] }
      }
    ]
  },
  { path: '**', redirectTo: '' }
];
