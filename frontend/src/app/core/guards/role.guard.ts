import { inject } from '@angular/core';
import { Router, CanActivateFn } from '@angular/router';
import { AuthService } from '../services/auth.service';

export const roleGuard: CanActivateFn = (route, state) => {
  const authService = inject(AuthService);
  const router = inject(Router);

  const expectedRoles = route.data['roles'] as Array<string>;
  
  if (!authService.isAuthenticated()) {
    router.navigate(['/login']);
    return false;
  }

  if (!expectedRoles || expectedRoles.length === 0) {
    return true; // No roles defined, meaning any authenticated user
  }

  if (authService.hasRole(expectedRoles)) {
    return true;
  }

  router.navigate(['/']); // Redirect to home/dashboard if unauthorized
  return false;
};
