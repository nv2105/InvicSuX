export type DocumentStatus = 'DRAFT' | 'WAITING' | 'READY' | 'DONE' | 'CANCELED';
export type StockDocumentType = 'RECEIPT' | 'DELIVERY' | 'TRANSFER' | 'ADJUSTMENT';
export type StockMovementType = 'RECEIPT' | 'DELIVERY' | 'TRANSFER_OUT' | 'TRANSFER_IN' | 'ADJUSTMENT_GAIN' | 'ADJUSTMENT_LOSS';

export interface ProductStockSnapshot {
  warehouse_id: string;
  warehouse_name: string;
  location_id: string | null;
  location_name: string | null;
  on_hand_quantity: string;
  reserved_quantity: string;
  available_quantity: string;
}

export interface ProductItem {
  id: string;
  name: string;
  sku: string;
  barcode: string | null;
  category_id: string | null;
  category_name: string | null;
  unit_of_measure: string;
  initial_stock: string;
  reorder_threshold: string;
  standard_cost: string;
  is_active: boolean;
  total_on_hand_quantity: string;
  total_available_quantity: string;
  stock_by_location: ProductStockSnapshot[];
}

export interface ProductUpsertRequest {
  name: string;
  sku: string;
  barcode?: string | null;
  category_id?: string | null;
  unit_of_measure: string;
  description?: string | null;
  initial_stock: number;
  reorder_threshold: number;
  standard_cost: number;
  is_active: boolean;
}

export interface LocationOption {
  id: string;
  warehouse_id: string;
  name: string;
  short_code: string;
  location_type: string;
  description: string | null;
  is_active: boolean;
}

export interface WarehouseOption {
  id: string;
  name: string;
  short_code: string;
  description: string | null;
  address: string | null;
  status: string;
  locations: LocationOption[];
}
