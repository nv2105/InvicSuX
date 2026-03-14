import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { AdminModuleReference, AdminPermissionSummary, AdminPermissionUpsertRequest } from '../../../core/models/admin.models';
import { AdminService } from '../../../core/services/admin.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-admin-permissions-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, PageHeaderComponent, EmptyStateComponent],
  templateUrl: './admin-permissions-page.component.html',
  styleUrl: './admin-permissions-page.component.scss'
})
export class AdminPermissionsPageComponent {
  private readonly adminService = inject(AdminService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly errorMessage = signal('');
  readonly permissions = signal<AdminPermissionSummary[]>([]);
  readonly modules = signal<AdminModuleReference[]>([]);
  readonly selected = signal<AdminPermissionSummary | null>(null);
  readonly form = this.fb.nonNullable.group({
    permission_code: ['', [Validators.required]],
    description: [''],
    module_id: [''],
    page_id: [''],
    action: ['VIEW' as AdminPermissionUpsertRequest['action']],
    is_active: [true]
  });
  readonly currentPages = computed(() => this.modules().find((item) => item.id === this.form.controls.module_id.value)?.pages ?? []);
  readonly actionOptions: AdminPermissionUpsertRequest['action'][] = ['VIEW', 'CREATE', 'UPDATE', 'DELETE', 'VALIDATE', 'CANCEL', 'PRINT', 'MANAGE'];

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const [permissions, reference] = await Promise.all([
        firstValueFrom(this.adminService.listPermissions()),
        firstValueFrom(this.adminService.getAccessReference())
      ]);
      this.permissions.set(permissions);
      this.modules.set(reference.modules);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load permissions.');
    } finally {
      this.loading.set(false);
    }
  }

  createNew(): void {
    this.selected.set(null);
    this.form.reset({ permission_code: '', description: '', module_id: '', page_id: '', action: 'VIEW', is_active: true });
  }

  selectPermission(permission: AdminPermissionSummary): void {
    this.selected.set(permission);
    this.form.reset({
      permission_code: permission.permission_code,
      description: permission.description ?? '',
      module_id: permission.module_id ?? '',
      page_id: permission.page_id ?? '',
      action: permission.action,
      is_active: permission.is_active
    });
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
      const payload: AdminPermissionUpsertRequest = {
        permission_code: raw.permission_code,
        description: raw.description || null,
        module_id: raw.module_id || null,
        page_id: raw.page_id || null,
        action: raw.action as AdminPermissionUpsertRequest['action'],
        is_active: raw.is_active
      };
      const selected = this.selected();
      const response = selected
        ? await firstValueFrom(this.adminService.updatePermission(selected.id, payload))
        : await firstValueFrom(this.adminService.createPermission(payload));
      this.selectPermission(response);
      await this.load();
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to save permission.');
    } finally {
      this.saving.set(false);
    }
  }
}
