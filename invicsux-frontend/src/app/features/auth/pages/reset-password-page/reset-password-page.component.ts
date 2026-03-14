import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { AbstractControl, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { AuthService } from '../../../../core/services/auth.service';

function matchingPasswords(control: AbstractControl) {
  const newPassword = control.get('new_password')?.value;
  const confirmPassword = control.get('confirm_password')?.value;
  return newPassword === confirmPassword ? null : { passwordMismatch: true };
}

@Component({
  selector: 'app-reset-password-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './reset-password-page.component.html',
  styleUrl: './reset-password-page.component.scss'
})
export class ResetPasswordPageComponent {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);

  readonly loading = signal(false);
  readonly errorMessage = signal('');
  readonly successMessage = signal('');
  readonly form = this.fb.group(
    {
      identifier: ['', [Validators.required]],
      otp_code: ['', [Validators.required, Validators.minLength(6), Validators.maxLength(6)]],
      new_password: ['', [Validators.required, Validators.minLength(8)]],
      confirm_password: ['', [Validators.required]]
    },
    { validators: matchingPasswords }
  );

  async submit(): Promise<void> {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.loading.set(true);
    this.errorMessage.set('');
    try {
      const raw = this.form.getRawValue();
      await firstValueFrom(this.authService.resetPassword(raw.identifier ?? '', raw.otp_code ?? '', raw.new_password ?? ''));
      this.successMessage.set('Password reset completed. Redirecting to login.');
      await this.router.navigateByUrl('/auth/login');
    } catch (error) {
      this.errorMessage.set((error as HttpErrorResponse).error?.detail ?? 'Unable to reset password.');
    } finally {
      this.loading.set(false);
    }
  }
}
