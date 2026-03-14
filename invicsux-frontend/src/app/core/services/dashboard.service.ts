import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

import { API_BASE_URL } from '../constants/api';
import { DashboardKpisResponse } from '../models/dashboard.models';

@Injectable({ providedIn: 'root' })
export class DashboardService {
  private readonly http = inject(HttpClient);

  getKpis(filters: { documentTypes?: string[]; documentStatus?: string | null } = {}) {
    let params = new HttpParams();
    for (const item of filters.documentTypes ?? []) {
      params = params.append('document_types', item);
    }
    if (filters.documentStatus) {
      params = params.set('document_status', filters.documentStatus);
    }
    return this.http.get<DashboardKpisResponse>(`${API_BASE_URL}/dashboard/kpis`, { params });
  }
}
