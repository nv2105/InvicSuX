export interface AdminUserSummary {
  id: string;
  login_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string | null;
  status: 'ACTIVE' | 'INACTIVE' | 'LOCKED';
  is_superuser: boolean;
  last_login: string | null;
  login_attempts: number;
  account_locked_until: string | null;
  role_ids: string[];
  role_names: string[];
  warehouse_ids: string[];
  default_warehouse_id: string | null;
}

export interface AdminUserUpsertRequest {
  login_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string | null;
  password?: string | null;
  status: 'ACTIVE' | 'INACTIVE' | 'LOCKED';
  is_superuser: boolean;
  role_ids: string[];
  warehouse_ids: string[];
  default_warehouse_id?: string | null;
}

export interface AdminRoleSummary {
  id: string;
  role_name: string;
  description: string | null;
  is_active: boolean;
  permission_ids: string[];
  permission_codes: string[];
}

export interface AdminRoleUpsertRequest {
  role_name: string;
  description?: string | null;
  is_active: boolean;
  permission_ids: string[];
}

export interface AdminPermissionSummary {
  id: string;
  permission_code: string;
  description: string | null;
  module_id: string | null;
  module_name: string | null;
  page_id: string | null;
  page_name: string | null;
  action: 'VIEW' | 'CREATE' | 'UPDATE' | 'DELETE' | 'VALIDATE' | 'CANCEL' | 'PRINT' | 'MANAGE';
  is_active: boolean;
}

export interface AdminPermissionUpsertRequest {
  permission_code: string;
  description?: string | null;
  module_id?: string | null;
  page_id?: string | null;
  action: 'VIEW' | 'CREATE' | 'UPDATE' | 'DELETE' | 'VALIDATE' | 'CANCEL' | 'PRINT' | 'MANAGE';
  is_active: boolean;
}

export interface AdminPageReference {
  id: string;
  module_id: string;
  page_name: string;
  route: string;
  component_name: string | null;
  display_order: number;
  is_active: boolean;
}

export interface AdminModuleReference {
  id: string;
  module_name: string;
  icon: string | null;
  route_path: string;
  display_order: number;
  is_active: boolean;
  pages: AdminPageReference[];
}

export interface AdminWarehouseReference {
  id: string;
  name: string;
  short_code: string;
  status: string;
}

export interface AdminAccessReferenceResponse {
  modules: AdminModuleReference[];
  warehouses: AdminWarehouseReference[];
}

export interface AuditLogItem {
  id: string;
  user_id: string | null;
  user_name: string | null;
  action_type: string;
  module: string;
  description: string;
  ip_address: string | null;
  created_at: string;
}
