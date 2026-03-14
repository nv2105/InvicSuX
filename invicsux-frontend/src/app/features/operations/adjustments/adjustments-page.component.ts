import { Component } from '@angular/core';

import { OperationWorkspaceComponent } from '../shared/operation-workspace.component';

@Component({
  selector: 'app-adjustments-page',
  standalone: true,
  imports: [OperationWorkspaceComponent],
  template: '<app-operation-workspace kind="adjustments" title="Inventory Adjustments" description="Capture counted quantities for a warehouse or location, reconcile the delta, and post immutable adjustment moves to the ledger." />'
})
export class AdjustmentsPageComponent {}
