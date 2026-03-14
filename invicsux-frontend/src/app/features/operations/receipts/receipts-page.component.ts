import { Component } from '@angular/core';

import { OperationWorkspaceComponent } from '../shared/operation-workspace.component';

@Component({
  selector: 'app-receipts-page',
  standalone: true,
  imports: [OperationWorkspaceComponent],
  template: '<app-operation-workspace kind="receipts" title="Receipts" description="Create incoming goods documents, add received quantities, then validate to increase stock and write ledger entries." />'
})
export class ReceiptsPageComponent {}
