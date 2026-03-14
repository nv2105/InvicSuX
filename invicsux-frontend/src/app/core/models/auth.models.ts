export type UserStatus = 'ACTIVE' | 'INACTIVE' | 'LOCKED';

export interface UserContext {
  id: string;
  login_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string | null;
  status: UserStatus;
  is_superuser: boolean;
  role_names: string[];
  permission_codes: string[];
  warehouse_ids: string[];
  last_login: string | null;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  access_token_expires_at: string;
  refresh_token_expires_at: string;
  user: UserContext;
}

export interface LoginRequest {
  identifier: string;
  password: string;
}

export interface SignupRequest {
  login_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string | null;
  password: string;
}

export interface PasswordResetOtpResponse {
  message: string;
  expires_in_minutes: number;
  otp_code: string | null;
}
