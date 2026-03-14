import { CommonModule, DatePipe } from '@angular/common';
import { Component, inject } from '@angular/core';

import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { SessionService } from '../../core/services/session.service';

@Component({
  selector: 'app-profile-page',
  standalone: true,
  imports: [CommonModule, DatePipe, PageHeaderComponent],
  templateUrl: './profile-page.component.html',
  styleUrl: './profile-page.component.scss'
})
export class ProfilePageComponent {
  readonly session = inject(SessionService);
}
