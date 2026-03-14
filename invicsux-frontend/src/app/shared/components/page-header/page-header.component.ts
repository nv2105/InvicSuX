import { Component, input } from '@angular/core';

@Component({
  selector: 'app-page-header',
  standalone: true,
  templateUrl: './page-header.component.html',
  styleUrl: './page-header.component.scss'
})
export class PageHeaderComponent {
  readonly eyebrow = input<string>('InvicSuX');
  readonly title = input.required<string>();
  readonly description = input<string>('');
}
