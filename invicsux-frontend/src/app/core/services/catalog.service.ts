import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

import { API_BASE_URL } from '../constants/api';
import { ProductItem, ProductUpsertRequest, WarehouseOption } from '../models/product.models';

@Injectable({ providedIn: 'root' })
export class CatalogService {
  private readonly http = inject(HttpClient);

  listProducts(search = '') {
    const params = search ? new HttpParams().set('search', search) : undefined;
    return this.http.get<ProductItem[]>(`${API_BASE_URL}/products`, { params });
  }

  createProduct(payload: ProductUpsertRequest) {
    return this.http.post<ProductItem>(`${API_BASE_URL}/products`, payload);
  }

  updateProduct(productId: string, payload: ProductUpsertRequest) {
    return this.http.put<ProductItem>(`${API_BASE_URL}/products/${productId}`, payload);
  }

  listWarehouses() {
    return this.http.get<WarehouseOption[]>(`${API_BASE_URL}/warehouses`);
  }
}
