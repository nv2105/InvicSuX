import { inject } from '@angular/core';
import { ActivatedRouteSnapshot, CanActivateFn, Router } from '@angular/router';

import { PermissionService } from '../services/permission.service';

export const permissionGuard: CanActivateFn = (route: ActivatedRouteSnapshot) => {
  const permissions = route.data['requiredPermissions'] as string[] | undefined;
  const permissionService = inject(PermissionService);
  const router = inject(Router);
  return permissionService.hasAny(permissions ?? []) ? true : router.createUrlTree(['/dashboard']);
};
