import { DocumentStatus, StockDocumentType } from './product.models';

export interface OperationDocumentSummary {
  id: string;
  reference: string;
  status: DocumentStatus;
  scheduled_date: string | null;
  warehouse_id: string | null;
  warehouse_name: string | null;
  location_id: string | null;
  location_name: string | null;
  contact_id: string | null;
  contact_name: string | null;
  responsible_user_id: string | null;
  notes: string | null;
  total_lines: number;
  total_quantity: string;
  created_at: string;
  updated_at: string;
}

export interface ProductSnapshot {
  product_id: string;
  sku: string;
  product_name: string;
}

export interface ReceiptLineResponse extends ProductSnapshot {
  id: string;
  quantity_received: string;
  unit_cost: string | null;
}

export interface DeliveryLineResponse extends ProductSnapshot {
  id: string;
  quantity: string;
}

export interface TransferLineResponse extends ProductSnapshot {
  id: string;
  quantity: string;
}

export interface AdjustmentLineResponse extends ProductSnapshot {
  id: string;
  counted_quantity: string;
  system_quantity_snapshot: string;
  difference_quantity: string;
}

export interface ReceiptDetailResponse extends OperationDocumentSummary {
  supplier_id: string | null;
  supplier_name: string | null;
  validated_at: string | null;
  canceled_at: string | null;
  lines: ReceiptLineResponse[];
}

export interface DeliveryDetailResponse extends OperationDocumentSummary {
  delivery_address: string | null;
  validated_at: string | null;
  canceled_at: string | null;
  lines: DeliveryLineResponse[];
}

export interface TransferDetailResponse {
  id: string;
  reference: string;
  status: DocumentStatus;
  source_warehouse_id: string;
  source_warehouse_name: string | null;
  source_location_id: string | null;
  source_location_name: string | null;
  destination_warehouse_id: string;
  destination_warehouse_name: string | null;
  destination_location_id: string | null;
  destination_location_name: string | null;
  scheduled_date: string | null;
  notes: string | null;
  responsible_user_id: string | null;
  total_lines: number;
  total_quantity: string;
  validated_at: string | null;
  canceled_at: string | null;
  created_at: string;
  updated_at: string;
  lines: TransferLineResponse[];
}

export interface AdjustmentDetailResponse extends OperationDocumentSummary {
  validated_at: string | null;
  canceled_at: string | null;
  lines: AdjustmentLineResponse[];
}

export interface OperationActionResponse {
  message: string;
  status: DocumentStatus;
}

export interface StockLedgerEntry {
  id: string;
  movement_group_id: string;
  movement_type: string;
  document_type: StockDocumentType;
  document_id: string | null;
  document_reference: string;
  product_id: string;
  product_name: string | null;
  sku: string | null;
  warehouse_id: string;
  warehouse_name: string | null;
  location_id: string | null;
  location_name: string | null;
  from_warehouse_id: string | null;
  from_warehouse_name: string | null;
  from_location_id: string | null;
  from_location_name: string | null;
  to_warehouse_id: string | null;
  to_warehouse_name: string | null;
  to_location_id: string | null;
  to_location_name: string | null;
  quantity_delta: string;
  balance_after: string;
  unit_cost: string | null;
  occurred_at: string;
  created_at: string;
  notes: string | null;
}
