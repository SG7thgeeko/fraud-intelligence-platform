import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { AuthService, User } from '../../../core/services/auth.service';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './sidebar.component.html',
  styleUrls: ['./sidebar.component.css']
})
export class SidebarComponent {
  authService = inject(AuthService);
  
  menuItems = [
    { label: 'Dashboard', icon: 'LayoutDashboard', route: '/dashboard', roles: [] },
    { label: 'Transactions', icon: 'List', route: '/transactions', roles: [] },
    { label: 'Evidence Explorer', icon: 'FileSearch', route: '/evidence', roles: [] },
    { label: 'Audit Trail', icon: 'History', route: '/audit', roles: ['admin', 'compliance'] },
    { label: 'System Metrics', icon: 'Activity', route: '/monitoring', roles: ['admin'] }
  ];

  hasAccess(roles: string[]): boolean {
    if (!roles || roles.length === 0) return true;
    return this.authService.hasRole(roles);
  }
}
