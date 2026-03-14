import { computed, inject, Injectable, signal } from '@angular/core';

import { AuthResponse, UserContext } from '../models/auth.models';

const ACCESS_TOKEN_KEY = 'invicsux.accessToken';
const REFRESH_TOKEN_KEY = 'invicsux.refreshToken';
const USER_KEY = 'invicsux.user';

@Injectable({ providedIn: 'root' })
export class SessionService {
  readonly accessToken = signal<string | null>(null);
  readonly refreshToken = signal<string | null>(null);
  readonly user = signal<UserContext | null>(null);
  readonly loading = signal(false);
  readonly isAuthenticated = computed(() => !!this.accessToken() && !!this.user());
  readonly fullName = computed(() => {
    const user = this.user();
    return user ? `${user.first_name} ${user.last_name}`.trim() : 'Guest';
  });

  constructor() {
    this.restore();
  }

  restore(): void {
    if (typeof localStorage === 'undefined') {
      return;
    }
    this.accessToken.set(localStorage.getItem(ACCESS_TOKEN_KEY));
    this.refreshToken.set(localStorage.getItem(REFRESH_TOKEN_KEY));
    const serializedUser = localStorage.getItem(USER_KEY);
    this.user.set(serializedUser ? (JSON.parse(serializedUser) as UserContext) : null);
  }

  setSession(payload: AuthResponse): void {
    this.accessToken.set(payload.access_token);
    this.refreshToken.set(payload.refresh_token);
    this.user.set(payload.user);
    this.persist();
  }

  setUser(user: UserContext): void {
    this.user.set(user);
    this.persist();
  }

  clear(): void {
    this.accessToken.set(null);
    this.refreshToken.set(null);
    this.user.set(null);
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem(ACCESS_TOKEN_KEY);
      localStorage.removeItem(REFRESH_TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    }
  }

  private persist(): void {
    if (typeof localStorage === 'undefined') {
      return;
    }
    const accessToken = this.accessToken();
    const refreshToken = this.refreshToken();
    const user = this.user();
    if (accessToken) {
      localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
    }
    if (refreshToken) {
      localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    }
    if (user) {
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    }
  }
}
