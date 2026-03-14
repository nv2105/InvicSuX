import { CommonModule } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { NAV_ITEMS } from '../../core/constants/navigation';
import { NavItem } from '../../core/models/navigation.models';
import { PermissionService } from '../../core/services/permission.service';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [CommonModule, RouterLink, RouterLinkActive],
  templateUrl: './sidebar.component.html',
  styleUrl: './sidebar.component.scss'
})
export class SidebarComponent {
  private readonly permissions = inject(PermissionService);
  readonly navItems = computed(() => this.filterItems(NAV_ITEMS));

  private filterItems(items: NavItem[]): NavItem[] {
    return items
      .map((item) => ({
        ...item,
        children: item.children ? this.filterItems(item.children) : undefined
      }))
      .filter((item) => this.permissions.hasAny(item.permissions ?? []) || !!item.children?.length);
  }
}
