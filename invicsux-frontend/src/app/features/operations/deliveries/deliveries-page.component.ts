import { Component } from '@angular/core';

import { OperationWorkspaceComponent } from '../shared/operation-workspace.component';

@Component({
  selector: 'app-deliveries-page',
  standalone: true,
  imports: [OperationWorkspaceComponent],
  template: '<app-operation-workspace kind="deliveries" title="Delivery Orders" description="Pick, pack, and validate outgoing stock movements while enforcing availability checks before stock leaves the warehouse." />'
})
export class DeliveriesPageComponent {}
