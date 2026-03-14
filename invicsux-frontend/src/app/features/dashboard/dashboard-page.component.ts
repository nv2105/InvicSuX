import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { DashboardKpisResponse } from '../../core/models/dashboard.models';
import { DashboardService } from '../../core/services/dashboard.service';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge.component';

@Component({
  selector: 'app-dashboard-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, EmptyStateComponent, PageHeaderComponent, StatusBadgeComponent],
  templateUrl: './dashboard-page.component.html',
  styleUrl: './dashboard-page.component.scss'
})
export class DashboardPageComponent {
  private readonly dashboardService = inject(DashboardService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly errorMessage = signal('');
  readonly data = signal<DashboardKpisResponse | null>(null);
  readonly form = this.fb.nonNullable.group({
    documentStatus: [''],
    documentTypes: this.fb.nonNullable.control<string[]>([])
  });
  readonly documentTypeOptions = ['RECEIPT', 'DELIVERY', 'TRANSFER', 'ADJUSTMENT'];
  readonly statusOptions = ['', 'DRAFT', 'WAITING', 'READY', 'DONE', 'CANCELED'];

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const raw = this.form.getRawValue();
      const response = await firstValueFrom(
        this.dashboardService.getKpis({
          documentStatus: raw.documentStatus || null,
          documentTypes: raw.documentTypes.filter(Boolean)
        })
      );
      this.data.set(response);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load dashboard KPIs.');
    } finally {
      this.loading.set(false);
    }
  }

  toggleDocumentType(value: string, checked: boolean): void {
    const current = new Set(this.form.controls.documentTypes.value);
    if (checked) {
      current.add(value);
    } else {
      current.delete(value);
    }
    this.form.controls.documentTypes.setValue([...current]);
  }
}
