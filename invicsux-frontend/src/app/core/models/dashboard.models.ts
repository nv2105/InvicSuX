import { DocumentStatus, StockDocumentType, StockMovementType } from './product.models';

export interface DashboardRecentMove {
  ledger_id: string;
  occurred_at: string;
  movement_type: StockMovementType;
  document_type: StockDocumentType;
  document_reference: string;
  product_id: string;
  product_name: string;
  sku: string;
  warehouse_id: string;
  warehouse_name: string;
  location_id: string | null;
  location_name: string | null;
  quantity_delta: string;
}

export interface DashboardStatusCount {
  document_type: StockDocumentType;
  status: DocumentStatus;
  total: number;
}

export interface DashboardKpisResponse {
  total_products_in_stock: number;
  total_on_hand_quantity: string;
  low_stock_items: number;
  out_of_stock_items: number;
  pending_receipts: number;
  pending_deliveries: number;
  internal_transfers_scheduled: number;
  recent_moves: DashboardRecentMove[];
  status_counts: DashboardStatusCount[];
}
