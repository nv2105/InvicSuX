import { Directive, TemplateRef, ViewContainerRef, effect, inject, input } from '@angular/core';

import { PermissionService } from '../../core/services/permission.service';

@Directive({
  selector: '[appHasPermission]',
  standalone: true
})
export class HasPermissionDirective {
  private readonly templateRef = inject(TemplateRef<unknown>);
  private readonly viewContainer = inject(ViewContainerRef);
  private readonly permissionService = inject(PermissionService);
  readonly appHasPermission = input<string[]>([]);

  constructor() {
    effect(() => {
      const permissions = this.appHasPermission();
      this.viewContainer.clear();
      if (this.permissionService.hasAny(permissions)) {
        this.viewContainer.createEmbeddedView(this.templateRef);
      }
    });
  }
}
