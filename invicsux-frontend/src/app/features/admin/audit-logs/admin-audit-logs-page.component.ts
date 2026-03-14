import { CommonModule, DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { AuditLogItem } from '../../../core/models/admin.models';
import { AdminService } from '../../../core/services/admin.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-admin-audit-logs-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, DatePipe, EmptyStateComponent, PageHeaderComponent],
  templateUrl: './admin-audit-logs-page.component.html',
  styleUrl: './admin-audit-logs-page.component.scss'
})
export class AdminAuditLogsPageComponent {
  private readonly adminService = inject(AdminService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly errorMessage = signal('');
  readonly logs = signal<AuditLogItem[]>([]);
  readonly filters = this.fb.nonNullable.group({
    module: [''],
    actionType: [''],
    search: ['']
  });

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const raw = this.filters.getRawValue();
      const logs = await firstValueFrom(this.adminService.listAuditLogs({
        module: raw.module || undefined,
        actionType: raw.actionType || undefined,
        search: raw.search || undefined
      }));
      this.logs.set(logs);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load audit logs.');
    } finally {
      this.loading.set(false);
    }
  }
}
