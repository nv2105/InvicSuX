import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { AdminPermissionSummary, AdminRoleSummary } from '../../../core/models/admin.models';
import { AdminService } from '../../../core/services/admin.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-admin-roles-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, PageHeaderComponent, EmptyStateComponent],
  templateUrl: './admin-roles-page.component.html',
  styleUrl: './admin-roles-page.component.scss'
})
export class AdminRolesPageComponent {
  private readonly adminService = inject(AdminService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly errorMessage = signal('');
  readonly roles = signal<AdminRoleSummary[]>([]);
  readonly permissions = signal<AdminPermissionSummary[]>([]);
  readonly selected = signal<AdminRoleSummary | null>(null);
  readonly form = this.fb.nonNullable.group({
    role_name: ['', [Validators.required]],
    description: [''],
    is_active: [true],
    permission_ids: this.fb.nonNullable.control<string[]>([])
  });

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const [roles, permissions] = await Promise.all([
        firstValueFrom(this.adminService.listRoles()),
        firstValueFrom(this.adminService.listPermissions())
      ]);
      this.roles.set(roles);
      this.permissions.set(permissions);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load roles.');
    } finally {
      this.loading.set(false);
    }
  }

  createNew(): void {
    this.selected.set(null);
    this.form.reset({ role_name: '', description: '', is_active: true, permission_ids: [] });
  }

  selectRole(role: AdminRoleSummary): void {
    this.selected.set(role);
    this.form.reset({
      role_name: role.role_name,
      description: role.description ?? '',
      is_active: role.is_active,
      permission_ids: [...role.permission_ids]
    });
  }

  togglePermission(permissionId: string, checked: boolean): void {
    const set = new Set(this.form.controls.permission_ids.value);
    checked ? set.add(permissionId) : set.delete(permissionId);
    this.form.controls.permission_ids.setValue([...set]);
  }

  async save(): Promise<void> {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.errorMessage.set('');
    try {
      const raw = this.form.getRawValue();
      const payload = {
        role_name: raw.role_name,
        description: raw.description || null,
        is_active: raw.is_active,
        permission_ids: raw.permission_ids
      };
      const selected = this.selected();
      const response = selected
        ? await firstValueFrom(this.adminService.updateRole(selected.id, payload))
        : await firstValueFrom(this.adminService.createRole(payload));
      this.selectRole(response);
      await this.load();
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to save role.');
    } finally {
      this.saving.set(false);
    }
  }
}
