import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

import { API_BASE_URL } from '../constants/api';
import {
  AdjustmentDetailResponse,
  DeliveryDetailResponse,
  OperationDocumentSummary,
  ReceiptDetailResponse,
  StockLedgerEntry,
  TransferDetailResponse
} from '../models/operation.models';

export type OperationKind = 'receipts' | 'deliveries' | 'transfers' | 'adjustments';

@Injectable({ providedIn: 'root' })
export class OperationsService {
  private readonly http = inject(HttpClient);

  list(kind: OperationKind, filters: { status?: string; warehouseId?: string; locationId?: string; search?: string } = {}) {
    let params = new HttpParams();
    if (filters.status) {
      params = params.set('document_status', filters.status);
    }
    if (filters.warehouseId) {
      params = params.set('warehouse_id', filters.warehouseId);
    }
    if (filters.locationId) {
      params = params.set('location_id', filters.locationId);
    }
    if (filters.search) {
      params = params.set('search', filters.search);
    }
    return this.http.get<OperationDocumentSummary[]>(`${API_BASE_URL}/${kind}`, { params });
  }

  get(kind: OperationKind, id: string) {
    return this.http.get<ReceiptDetailResponse | DeliveryDetailResponse | TransferDetailResponse | AdjustmentDetailResponse>(`${API_BASE_URL}/${kind}/${id}`);
  }

  create(kind: OperationKind, payload: unknown) {
    return this.http.post<unknown>(`${API_BASE_URL}/${kind}`, payload);
  }

  update(kind: OperationKind, id: string, payload: unknown) {
    return this.http.put<unknown>(`${API_BASE_URL}/${kind}/${id}`, payload);
  }

  markReady(kind: OperationKind, id: string) {
    return this.http.post<unknown>(`${API_BASE_URL}/${kind}/${id}/mark-ready`, {});
  }

  validate(kind: OperationKind, id: string) {
    return this.http.post<unknown>(`${API_BASE_URL}/${kind}/${id}/validate`, {});
  }

  cancel(kind: OperationKind, id: string) {
    return this.http.post<unknown>(`${API_BASE_URL}/${kind}/${id}/cancel`, {});
  }

  ledger(filters: { documentType?: string; movementType?: string; search?: string; warehouseId?: string } = {}) {
    let params = new HttpParams();
    if (filters.documentType) {
      params = params.set('document_type', filters.documentType);
    }
    if (filters.movementType) {
      params = params.set('movement_type', filters.movementType);
    }
    if (filters.search) {
      params = params.set('search', filters.search);
    }
    if (filters.warehouseId) {
      params = params.set('warehouse_id', filters.warehouseId);
    }
    return this.http.get<StockLedgerEntry[]>(`${API_BASE_URL}/stock-ledger`, { params });
  }
}
