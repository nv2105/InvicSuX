import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { ProductItem, ProductUpsertRequest } from '../../core/models/product.models';
import { CatalogService } from '../../core/services/catalog.service';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-products-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, EmptyStateComponent, PageHeaderComponent],
  templateUrl: './products-page.component.html',
  styleUrl: './products-page.component.scss'
})
export class ProductsPageComponent {
  private readonly catalogService = inject(CatalogService);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly errorMessage = signal('');
  readonly products = signal<ProductItem[]>([]);
  readonly selected = signal<ProductItem | null>(null);
  readonly search = this.fb.nonNullable.control('');
  readonly form = this.fb.nonNullable.group({
    name: ['', [Validators.required]],
    sku: ['', [Validators.required]],
    barcode: [''],
    unit_of_measure: ['', [Validators.required]],
    initial_stock: [0, [Validators.required, Validators.min(0)]],
    reorder_threshold: [0, [Validators.required, Validators.min(0)]],
    standard_cost: [0, [Validators.required, Validators.min(0)]],
    is_active: [true, [Validators.required]]
  });

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const response = await firstValueFrom(this.catalogService.listProducts(this.search.value));
      this.products.set(response);
      if (this.selected()) {
        const refreshed = response.find((item) => item.id === this.selected()?.id) ?? null;
        this.selected.set(refreshed);
      }
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to load products.');
    } finally {
      this.loading.set(false);
    }
  }

  selectProduct(product: ProductItem): void {
    this.selected.set(product);
    this.form.patchValue({
      name: product.name,
      sku: product.sku,
      barcode: product.barcode ?? '',
      unit_of_measure: product.unit_of_measure,
      initial_stock: Number(product.initial_stock),
      reorder_threshold: Number(product.reorder_threshold),
      standard_cost: Number(product.standard_cost),
      is_active: product.is_active
    });
  }

  createNew(): void {
    this.selected.set(null);
    this.form.reset({
      name: '',
      sku: '',
      barcode: '',
      unit_of_measure: '',
      initial_stock: 0,
      reorder_threshold: 0,
      standard_cost: 0,
      is_active: true
    });
  }

  async save(): Promise<void> {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.errorMessage.set('');
    const payload: ProductUpsertRequest = {
      ...this.form.getRawValue(),
      barcode: this.form.getRawValue().barcode || null,
      category_id: null,
      description: null
    };
    try {
      const selected = this.selected();
      const response = selected
        ? await firstValueFrom(this.catalogService.updateProduct(selected.id, payload))
        : await firstValueFrom(this.catalogService.createProduct(payload));
      this.selected.set(response);
      await this.load();
      this.selectProduct(response);
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to save product.');
    } finally {
      this.saving.set(false);
    }
  }
}
