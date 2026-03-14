import { Component } from '@angular/core';

import { OperationWorkspaceComponent } from '../shared/operation-workspace.component';

@Component({
  selector: 'app-transfers-page',
  standalone: true,
  imports: [OperationWorkspaceComponent],
  template: '<app-operation-workspace kind="transfers" title="Internal Transfers" description="Move stock between warehouses and locations without changing the global total, with matching outbound and inbound ledger entries." />'
})
export class TransfersPageComponent {}
