import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { API_BASE_URL } from '../constants/api';
import { AuthResponse, LoginRequest, PasswordResetOtpResponse, SignupRequest, UserContext } from '../models/auth.models';
import { SessionService } from './session.service';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly session = inject(SessionService);
  private readonly authUrl = `${API_BASE_URL}/auth`;

  login(payload: LoginRequest) {
    return this.http.post<AuthResponse>(`${this.authUrl}/login`, payload);
  }

  signup(payload: SignupRequest) {
    return this.http.post<UserContext>(`${this.authUrl}/signup`, payload);
  }

  me() {
    return this.http.get<UserContext>(`${this.authUrl}/me`);
  }

  refresh(refreshToken: string) {
    return this.http.post<AuthResponse>(`${this.authUrl}/refresh`, { refresh_token: refreshToken });
  }

  requestPasswordResetOtp(identifier: string) {
    return this.http.post<PasswordResetOtpResponse>(`${this.authUrl}/forgot-password/request-otp`, { identifier });
  }

  resetPassword(identifier: string, otpCode: string, newPassword: string) {
    return this.http.post<{ message: string }>(`${this.authUrl}/forgot-password/reset`, {
      identifier,
      otp_code: otpCode,
      new_password: newPassword
    });
  }

  logout() {
    const refreshToken = this.session.refreshToken();
    if (!refreshToken) {
      this.session.clear();
      return Promise.resolve();
    }
    return firstValueFrom(this.http.post(`${this.authUrl}/logout`, { refresh_token: refreshToken })).finally(() => {
      this.session.clear();
    });
  }

  async ensureSession(): Promise<boolean> {
    if (this.session.isAuthenticated()) {
      return true;
    }

    const accessToken = this.session.accessToken();
    const refreshToken = this.session.refreshToken();

    try {
      if (accessToken) {
        const user = await firstValueFrom(this.me());
        this.session.setUser(user);
        return true;
      }
      if (refreshToken) {
        const response = await firstValueFrom(this.refresh(refreshToken));
        this.session.setSession(response);
        return true;
      }
    } catch {
      this.session.clear();
    }

    return false;
  }
}
