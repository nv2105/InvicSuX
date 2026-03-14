import { computed, inject, Injectable } from '@angular/core';

import { SessionService } from './session.service';

@Injectable({ providedIn: 'root' })
export class PermissionService {
  private readonly session = inject(SessionService);
  readonly permissions = computed(() => this.session.user()?.permission_codes ?? []);

  has(permission: string): boolean {
    const user = this.session.user();
    if (!user) {
      return false;
    }
    return user.is_superuser || user.permission_codes.includes(permission);
  }

  hasAny(permissions: string[] = []): boolean {
    if (!permissions.length) {
      return true;
    }
    return permissions.some((permission) => this.has(permission));
  }

  hasAll(permissions: string[] = []): boolean {
    return permissions.every((permission) => this.has(permission));
  }
}
