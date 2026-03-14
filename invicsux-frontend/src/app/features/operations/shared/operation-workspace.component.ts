import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, signal } from '@angular/core';
import { FormArray, FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { OperationDocumentSummary, ReceiptDetailResponse, DeliveryDetailResponse, TransferDetailResponse, AdjustmentDetailResponse } from '../../../core/models/operation.models';
import { LocationOption, ProductItem, WarehouseOption } from '../../../core/models/product.models';
import { CatalogService } from '../../../core/services/catalog.service';
import { OperationKind, OperationsService } from '../../../core/services/operations.service';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';
import { StatusBadgeComponent } from '../../../shared/components/status-badge/status-badge.component';

function createLineForm(fb: FormBuilder) {
  return fb.nonNullable.group({
    product_id: ['', [Validators.required]],
    quantity: [1, [Validators.required, Validators.min(0.01)]],
    unit_cost: [0, [Validators.min(0)]],
    counted_quantity: [0, [Validators.min(0)]]
  });
}

@Component({
  selector: 'app-operation-workspace',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, EmptyStateComponent, PageHeaderComponent, StatusBadgeComponent],
  templateUrl: './operation-workspace.component.html',
  styleUrl: './operation-workspace.component.scss'
})
export class OperationWorkspaceComponent {
  readonly kind = input.required<OperationKind>();
  readonly title = input.required<string>();
  readonly description = input.required<string>();

  private readonly fb = inject(FormBuilder);
  private readonly operationsService = inject(OperationsService);
  private readonly catalogService = inject(CatalogService);

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly actionLoading = signal(false);
  readonly errorMessage = signal('');
  readonly successMessage = signal('');
  readonly documents = signal<OperationDocumentSummary[]>([]);
  readonly selectedDetail = signal<ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse | null>(null);
  readonly products = signal<ProductItem[]>([]);
  readonly warehouses = signal<WarehouseOption[]>([]);

  readonly filterForm = this.fb.nonNullable.group({
    status: [''],
    warehouseId: [''],
    search: ['']
  });

  readonly documentForm = this.fb.nonNullable.group({
    warehouse_id: ['', [Validators.required]],
    location_id: [''],
    source_warehouse_id: [''],
    source_location_id: [''],
    destination_warehouse_id: [''],
    destination_location_id: [''],
    scheduled_date: [''],
    notes: [''],
    delivery_address: [''],
    lines: this.fb.array([createLineForm(this.fb)])
  });

  readonly statusOptions = ['', 'DRAFT', 'WAITING', 'READY', 'DONE', 'CANCELED'];
  readonly currentWarehouseLocations = computed(() => this.getLocations(this.documentForm.controls.warehouse_id.value));
  readonly currentSourceLocations = computed(() => this.getLocations(this.documentForm.controls.source_warehouse_id.value));
  readonly currentDestinationLocations = computed(() => this.getLocations(this.documentForm.controls.destination_warehouse_id.value));

  constructor() {
    void this.loadReferenceData();
    void this.loadDocuments();
  }

  get lines(): FormArray<FormGroup> {
    return this.documentForm.controls.lines as FormArray<FormGroup>;
  }

  async loadReferenceData(): Promise<void> {
    try {
      const [warehouses, products] = await Promise.all([
        firstValueFrom(this.catalogService.listWarehouses()),
        firstValueFrom(this.catalogService.listProducts(''))
      ]);
      this.warehouses.set(warehouses);
      this.products.set(products);
      if (!this.documentForm.controls.warehouse_id.value && warehouses[0] && this.kind() !== 'transfers') {
        this.documentForm.patchValue({ warehouse_id: warehouses[0].id });
      }
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load products and warehouses.');
    }
  }

  async loadDocuments(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const filters = this.filterForm.getRawValue();
      const documents = await firstValueFrom(
        this.operationsService.list(this.kind(), {
          status: filters.status || undefined,
          warehouseId: filters.warehouseId || undefined,
          search: filters.search || undefined
        })
      );
      this.documents.set(documents);
      if (this.selectedDetail()) {
        const selectedId = this.selectedDetail()?.id;
        const exists = documents.some((item) => item.id === selectedId);
        if (!exists) {
          this.selectedDetail.set(null);
        }
      }
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load documents.');
    } finally {
      this.loading.set(false);
    }
  }

  async selectDocument(document: OperationDocumentSummary): Promise<void> {
    this.actionLoading.set(true);
    this.errorMessage.set('');
    try {
      const detail = await firstValueFrom(this.operationsService.get(this.kind(), document.id));
      this.selectedDetail.set(detail as ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse);
      this.patchDocumentForm(detail as ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load document detail.');
    } finally {
      this.actionLoading.set(false);
    }
  }

  createNew(): void {
    this.selectedDetail.set(null);
    this.successMessage.set('');
    this.lines.clear();
    this.lines.push(createLineForm(this.fb));
    this.documentForm.reset({
      warehouse_id: this.warehouses()[0]?.id ?? '',
      location_id: '',
      source_warehouse_id: this.warehouses()[0]?.id ?? '',
      source_location_id: '',
      destination_warehouse_id: this.warehouses()[1]?.id ?? this.warehouses()[0]?.id ?? '',
      destination_location_id: '',
      scheduled_date: '',
      notes: '',
      delivery_address: '',
      lines: []
    });
  }

  addLine(): void {
    this.lines.push(createLineForm(this.fb));
  }

  removeLine(index: number): void {
    if (this.lines.length > 1) {
      this.lines.removeAt(index);
    }
  }

  async save(): Promise<void> {
    if (this.documentForm.invalid) {
      this.documentForm.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');
    try {
      const payload = this.buildPayload();
      const selected = this.selectedDetail();
      const response = selected
        ? await firstValueFrom(this.operationsService.update(this.kind(), selected.id, payload))
        : await firstValueFrom(this.operationsService.create(this.kind(), payload));
      this.selectedDetail.set(response as ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse);
      this.patchDocumentForm(response as ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse);
      this.successMessage.set(selected ? 'Document updated successfully.' : 'Draft created successfully.');
      await this.loadDocuments();
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to save document.');
    } finally {
      this.saving.set(false);
    }
  }

  async markReady(): Promise<void> {
    await this.runAction('mark-ready', () => this.operationsService.markReady(this.kind(), this.selectedDetail()!.id));
  }

  async validateDocument(): Promise<void> {
    await this.runAction('validated', () => this.operationsService.validate(this.kind(), this.selectedDetail()!.id));
  }

  async cancelDocument(): Promise<void> {
    await this.runAction('canceled', () => this.operationsService.cancel(this.kind(), this.selectedDetail()!.id));
  }

  print(): void {
    window.print();
  }

  private async runAction(label: string, action: () => ReturnType<OperationsService['markReady']>): Promise<void> {
    if (!this.selectedDetail()) {
      return;
    }
    this.actionLoading.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');
    try {
      const response = await firstValueFrom(action());
      this.selectedDetail.set(response as ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse);
      this.patchDocumentForm(response as ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse);
      this.successMessage.set(`Document ${label} successfully.`);
      await this.loadDocuments();
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? `Unable to change document status.`);
    } finally {
      this.actionLoading.set(false);
    }
  }

  private patchDocumentForm(detail: ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse): void {
    this.lines.clear();
    if (this.kind() === 'receipts') {
      const receipt = detail as ReceiptDetailResponse;
      this.documentForm.patchValue({
        warehouse_id: receipt.warehouse_id ?? '',
        location_id: receipt.location_id ?? '',
        scheduled_date: receipt.scheduled_date ?? '',
        notes: receipt.notes ?? '',
        delivery_address: ''
      });
      receipt.lines.forEach((line) => this.lines.push(this.fb.nonNullable.group({ product_id: line.product_id, quantity: Number(line.quantity_received), unit_cost: Number(line.unit_cost ?? 0), counted_quantity: 0 })));
      return;
    }
    if (this.kind() === 'deliveries') {
      const delivery = detail as DeliveryDetailResponse;
      this.documentForm.patchValue({
        warehouse_id: delivery.warehouse_id ?? '',
        location_id: delivery.location_id ?? '',
        scheduled_date: delivery.scheduled_date ?? '',
        notes: delivery.notes ?? '',
        delivery_address: delivery.delivery_address ?? ''
      });
      delivery.lines.forEach((line) => this.lines.push(this.fb.nonNullable.group({ product_id: line.product_id, quantity: Number(line.quantity), unit_cost: 0, counted_quantity: 0 })));
      return;
    }
    if (this.kind() === 'transfers') {
      const transfer = detail as TransferDetailResponse;
      this.documentForm.patchValue({
        source_warehouse_id: transfer.source_warehouse_id,
        source_location_id: transfer.source_location_id ?? '',
        destination_warehouse_id: transfer.destination_warehouse_id,
        destination_location_id: transfer.destination_location_id ?? '',
        scheduled_date: transfer.scheduled_date ?? '',
        notes: transfer.notes ?? ''
      });
      transfer.lines.forEach((line) => this.lines.push(this.fb.nonNullable.group({ product_id: line.product_id, quantity: Number(line.quantity), unit_cost: 0, counted_quantity: 0 })));
      return;
    }
    const adjustment = detail as AdjustmentDetailResponse;
    this.documentForm.patchValue({
      warehouse_id: adjustment.warehouse_id ?? '',
      location_id: adjustment.location_id ?? '',
      scheduled_date: adjustment.scheduled_date ?? '',
      notes: adjustment.notes ?? ''
    });
    adjustment.lines.forEach((line) => this.lines.push(this.fb.nonNullable.group({ product_id: line.product_id, quantity: 0, unit_cost: 0, counted_quantity: Number(line.counted_quantity) })));
  }

  private buildPayload(): Record<string, unknown> {
    const raw = this.documentForm.getRawValue();
    if (this.kind() === 'receipts') {
      return {
        warehouse_id: raw.warehouse_id,
        location_id: raw.location_id || null,
        scheduled_date: raw.scheduled_date || null,
        notes: raw.notes || null,
        supplier_id: null,
        responsible_user_id: null,
        lines: raw.lines.map((line) => ({ product_id: line.product_id, quantity_received: Number(line.quantity), unit_cost: Number(line.unit_cost) || null }))
      };
    }
    if (this.kind() === 'deliveries') {
      return {
        warehouse_id: raw.warehouse_id,
        location_id: raw.location_id || null,
        scheduled_date: raw.scheduled_date || null,
        delivery_address: raw.delivery_address || null,
        notes: raw.notes || null,
        contact_id: null,
        responsible_user_id: null,
        lines: raw.lines.map((line) => ({ product_id: line.product_id, quantity: Number(line.quantity) }))
      };
    }
    if (this.kind() === 'transfers') {
      return {
        source_warehouse_id: raw.source_warehouse_id,
        source_location_id: raw.source_location_id || null,
        destination_warehouse_id: raw.destination_warehouse_id,
        destination_location_id: raw.destination_location_id || null,
        scheduled_date: raw.scheduled_date || null,
        notes: raw.notes || null,
        responsible_user_id: null,
        lines: raw.lines.map((line) => ({ product_id: line.product_id, quantity: Number(line.quantity) }))
      };
    }
    return {
      warehouse_id: raw.warehouse_id,
      location_id: raw.location_id || null,
      scheduled_date: raw.scheduled_date || null,
      notes: raw.notes || null,
      responsible_user_id: null,
      lines: raw.lines.map((line) => ({ product_id: line.product_id, counted_quantity: Number(line.counted_quantity) }))
    };
  }

  private getLocations(warehouseId: string): LocationOption[] {
    return this.warehouses().find((warehouse) => warehouse.id === warehouseId)?.locations ?? [];
  }
}
