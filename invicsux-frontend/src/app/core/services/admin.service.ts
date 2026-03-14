import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

import { API_BASE_URL } from '../constants/api';
import {
  AdminAccessReferenceResponse,
  AdminPermissionSummary,
  AdminPermissionUpsertRequest,
  AdminRoleSummary,
  AdminRoleUpsertRequest,
  AdminUserSummary,
  AdminUserUpsertRequest,
  AuditLogItem,
} from '../models/admin.models';

@Injectable({ providedIn: 'root' })
export class AdminService {
  private readonly http = inject(HttpClient);
  private readonly adminUrl = `${API_BASE_URL}/admin`;

  listUsers(search = '') {
    const params = search ? new HttpParams().set('search', search) : undefined;
    return this.http.get<AdminUserSummary[]>(`${this.adminUrl}/users`, { params });
  }

  createUser(payload: AdminUserUpsertRequest) {
    return this.http.post<AdminUserSummary>(`${this.adminUrl}/users`, payload);
  }

  updateUser(userId: string, payload: AdminUserUpsertRequest) {
    return this.http.put<AdminUserSummary>(`${this.adminUrl}/users/${userId}`, payload);
  }

  listRoles() {
    return this.http.get<AdminRoleSummary[]>(`${this.adminUrl}/roles`);
  }

  createRole(payload: AdminRoleUpsertRequest) {
    return this.http.post<AdminRoleSummary>(`${this.adminUrl}/roles`, payload);
  }

  updateRole(roleId: string, payload: AdminRoleUpsertRequest) {
    return this.http.put<AdminRoleSummary>(`${this.adminUrl}/roles/${roleId}`, payload);
  }

  listPermissions() {
    return this.http.get<AdminPermissionSummary[]>(`${this.adminUrl}/permissions`);
  }

  createPermission(payload: AdminPermissionUpsertRequest) {
    return this.http.post<AdminPermissionSummary>(`${this.adminUrl}/permissions`, payload);
  }

  updatePermission(permissionId: string, payload: AdminPermissionUpsertRequest) {
    return this.http.put<AdminPermissionSummary>(`${this.adminUrl}/permissions/${permissionId}`, payload);
  }

  getAccessReference() {
    return this.http.get<AdminAccessReferenceResponse>(`${this.adminUrl}/access-reference`);
  }

  listAuditLogs(filters: { module?: string; actionType?: string; search?: string } = {}) {
    let params = new HttpParams();
    if (filters.module) {
      params = params.set('module', filters.module);
    }
    if (filters.actionType) {
      params = params.set('action_type', filters.actionType);
    }
    if (filters.search) {
      params = params.set('search', filters.search);
    }
    return this.http.get<AuditLogItem[]>(`${this.adminUrl}/audit-logs`, { params });
  }
}
