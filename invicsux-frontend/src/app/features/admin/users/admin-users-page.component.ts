import { CommonModule, DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { AdminRoleSummary, AdminUserSummary, AdminUserUpsertRequest } from '../../../core/models/admin.models';
import { AdminService } from '../../../core/services/admin.service';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';

@Component({
  selector: 'app-admin-users-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, DatePipe, PageHeaderComponent, EmptyStateComponent],
  templateUrl: './admin-users-page.component.html',
  styleUrl: './admin-users-page.component.scss'
})
export class AdminUsersPageComponent {
  private readonly adminService = inject(AdminService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly errorMessage = signal('');
  readonly users = signal<AdminUserSummary[]>([]);
  readonly roles = signal<AdminRoleSummary[]>([]);
  readonly warehouses = signal<{ id: string; name: string; short_code: string; status: string }[]>([]);
  readonly selected = signal<AdminUserSummary | null>(null);
  readonly search = this.fb.nonNullable.control('');
  readonly form = this.fb.nonNullable.group({
    login_id: ['', [Validators.required, Validators.minLength(6)]],
    first_name: ['', [Validators.required]],
    last_name: ['', [Validators.required]],
    email: ['', [Validators.required, Validators.email]],
    phone: [''],
    password: [''],
    status: ['ACTIVE' as AdminUserUpsertRequest['status']],
    is_superuser: [false],
    role_ids: this.fb.nonNullable.control<string[]>([]),
    warehouse_ids: this.fb.nonNullable.control<string[]>([]),
    default_warehouse_id: ['']
  });
  readonly availableDefaultWarehouses = computed(() => this.warehouses().filter((warehouse) => this.form.controls.warehouse_ids.value.includes(warehouse.id)));

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const [users, roles, reference] = await Promise.all([
        firstValueFrom(this.adminService.listUsers(this.search.value)),
        firstValueFrom(this.adminService.listRoles()),
        firstValueFrom(this.adminService.getAccessReference())
      ]);
      this.users.set(users);
      this.roles.set(roles);
      this.warehouses.set(reference.warehouses);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load admin users.');
    } finally {
      this.loading.set(false);
    }
  }

  createNew(): void {
    this.selected.set(null);
    this.form.reset({
      login_id: '',
      first_name: '',
      last_name: '',
      email: '',
      phone: '',
      password: '',
      status: 'ACTIVE',
      is_superuser: false,
      role_ids: [],
      warehouse_ids: [],
      default_warehouse_id: ''
    });
  }

  selectUser(user: AdminUserSummary): void {
    this.selected.set(user);
    this.form.reset({
      login_id: user.login_id,
      first_name: user.first_name,
      last_name: user.last_name,
      email: user.email,
      phone: user.phone ?? '',
      password: '',
      status: user.status,
      is_superuser: user.is_superuser,
      role_ids: [...user.role_ids],
      warehouse_ids: [...user.warehouse_ids],
      default_warehouse_id: user.default_warehouse_id ?? ''
    });
  }

  toggleRole(roleId: string, checked: boolean): void {
    const set = new Set(this.form.controls.role_ids.value);
    checked ? set.add(roleId) : set.delete(roleId);
    this.form.controls.role_ids.setValue([...set]);
  }

  toggleWarehouse(warehouseId: string, checked: boolean): void {
    const set = new Set(this.form.controls.warehouse_ids.value);
    checked ? set.add(warehouseId) : set.delete(warehouseId);
    this.form.controls.warehouse_ids.setValue([...set]);
    if (!set.has(this.form.controls.default_warehouse_id.value)) {
      this.form.controls.default_warehouse_id.setValue('');
    }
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
      const payload: AdminUserUpsertRequest = {
        ...raw,
        status: raw.status as AdminUserUpsertRequest['status'],
        phone: raw.phone || null,
        password: raw.password || null,
        default_warehouse_id: raw.default_warehouse_id || null,
      };
      const selected = this.selected();
      const response = selected
        ? await firstValueFrom(this.adminService.updateUser(selected.id, payload))
        : await firstValueFrom(this.adminService.createUser(payload));
      this.selectUser(response);
      await this.load();
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to save user.');
    } finally {
      this.saving.set(false);
    }
  }
}
