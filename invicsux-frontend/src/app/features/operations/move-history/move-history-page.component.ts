import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { WarehouseOption } from '../../../core/models/product.models';
import { OperationsService } from '../../../core/services/operations.service';
import { CatalogService } from '../../../core/services/catalog.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-move-history-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, EmptyStateComponent, PageHeaderComponent],
  templateUrl: './move-history-page.component.html',
  styleUrl: './move-history-page.component.scss'
})
export class MoveHistoryPageComponent {
  private readonly operationsService = inject(OperationsService);
  private readonly catalogService = inject(CatalogService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly errorMessage = signal('');
  readonly entries = signal<any[]>([]);
  readonly warehouses = signal<WarehouseOption[]>([]);
  readonly form = this.fb.nonNullable.group({
    documentType: [''],
    movementType: [''],
    warehouseId: [''],
    search: ['']
  });

  constructor() {
    void this.loadWarehouses();
    void this.load();
  }

  async loadWarehouses(): Promise<void> {
    this.warehouses.set(await firstValueFrom(this.catalogService.listWarehouses()));
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const raw = this.form.getRawValue();
      const response = await firstValueFrom(this.operationsService.ledger({
        documentType: raw.documentType || undefined,
        movementType: raw.movementType || undefined,
        warehouseId: raw.warehouseId || undefined,
        search: raw.search || undefined
      }));
      this.entries.set(response);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load stock ledger.');
    } finally {
      this.loading.set(false);
    }
  }
}
