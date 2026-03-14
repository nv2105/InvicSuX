/// Central inventory state: products, warehouses, stock, and all operations.
/// All mutations notify listeners so the UI reacts instantly.
import 'package:flutter/material.dart';
import '../models/product_model.dart';
import '../models/warehouse_model.dart';
import '../models/stock_entry_model.dart';
import '../models/operation_models.dart';
import '../models/move_history_model.dart';

// Convenience enum for stock health
enum StockStatus { normal, lowStock, outOfStock }

class InventoryProvider extends ChangeNotifier {
  // ─── Seed Data ────────────────────────────────────────────────────────────
  final List<WarehouseModel> _warehouses = [
    WarehouseModel(id: 'wh001', name: 'Main Warehouse',    code: 'WH-MAIN', address: '123 Industrial Ave, Block A', type: 'Main'),
    WarehouseModel(id: 'wh002', name: 'Secondary Store',   code: 'WH-SEC',  address: '45 Commerce Street, Unit 7', type: 'Secondary'),
    WarehouseModel(id: 'wh003', name: 'Transit Hub',       code: 'WH-TRN',  address: '78 Logistics Park',          type: 'Transit'),
  ];

  final List<ProductModel> _products = [
    ProductModel(id: 'p001', name: 'Industrial Widget A',  sku: 'IWA-001', category: 'Spare Parts',    unitOfMeasure: 'Units',  lowStockThreshold: 20, createdAt: DateTime(2024, 1, 10)),
    ProductModel(id: 'p002', name: 'Circuit Board XL',     sku: 'CBX-002', category: 'Electronics',    unitOfMeasure: 'Units',  lowStockThreshold: 15, createdAt: DateTime(2024, 1, 15)),
    ProductModel(id: 'p003', name: 'Steel Tube 2m',        sku: 'ST2M-003',category: 'Raw Materials',  unitOfMeasure: 'Meters', lowStockThreshold: 50, createdAt: DateTime(2024, 2, 1)),
    ProductModel(id: 'p004', name: 'Packaging Box M',      sku: 'PKG-004', category: 'Packaging',      unitOfMeasure: 'Boxes',  lowStockThreshold: 100,createdAt: DateTime(2024, 2, 5)),
    ProductModel(id: 'p005', name: 'Lubricant Oil 5L',     sku: 'LUB-005', category: 'Consumables',    unitOfMeasure: 'Liters', lowStockThreshold: 30, createdAt: DateTime(2024, 2, 10)),
    ProductModel(id: 'p006', name: 'Safety Gloves (pair)', sku: 'SFG-006', category: 'Consumables',    unitOfMeasure: 'Pairs',  lowStockThreshold: 40, createdAt: DateTime(2024, 3, 1)),
  ];

  final List<StockEntry> _stock = [
    StockEntry(productId: 'p001', warehouseId: 'wh001', quantity: 45),
    StockEntry(productId: 'p001', warehouseId: 'wh002', quantity: 12),
    StockEntry(productId: 'p002', warehouseId: 'wh001', quantity: 8),   // low stock
    StockEntry(productId: 'p003', warehouseId: 'wh001', quantity: 0),   // out of stock
    StockEntry(productId: 'p004', warehouseId: 'wh001', quantity: 250),
    StockEntry(productId: 'p004', warehouseId: 'wh002', quantity: 80),
    StockEntry(productId: 'p005', warehouseId: 'wh001', quantity: 22),  // low stock
    StockEntry(productId: 'p006', warehouseId: 'wh001', quantity: 55),
    StockEntry(productId: 'p006', warehouseId: 'wh002', quantity: 30),
  ];

  final List<ReceiptModel>    _receipts    = [];
  final List<DeliveryModel>   _deliveries  = [];
  final List<TransferModel>   _transfers   = [];
  final List<AdjustmentModel> _adjustments = [];
  final List<MoveHistoryEntry>_moveHistory = [];

  int _rcptCnt = 1, _dlvrCnt = 1, _trfCnt = 1, _adjCnt = 1;

  // ─── Read-only Getters ────────────────────────────────────────────────────
  List<WarehouseModel>  get warehouses  => List.unmodifiable(_warehouses);
  List<ProductModel>    get products    => List.unmodifiable(_products);
  List<StockEntry>      get stockEntries=> List.unmodifiable(_stock);
  List<ReceiptModel>    get receipts    => List.unmodifiable(_receipts);
  List<DeliveryModel>   get deliveries  => List.unmodifiable(_deliveries);
  List<TransferModel>   get transfers   => List.unmodifiable(_transfers);
  List<AdjustmentModel> get adjustments => List.unmodifiable(_adjustments);
  List<MoveHistoryEntry>get moveHistory => List.unmodifiable(_moveHistory);

  // ─── Stock Helpers ────────────────────────────────────────────────────────
  double getStock(String productId, String warehouseId) {
    try {
      return _stock.firstWhere(
        (e) => e.productId == productId && e.warehouseId == warehouseId,
      ).quantity;
    } catch (_) {
      return 0;
    }
  }

  double getTotalStock(String productId) =>
      _stock.where((e) => e.productId == productId).fold(0, (s, e) => s + e.quantity);

  void _setStock(String productId, String warehouseId, double qty) {
    final idx = _stock.indexWhere(
      (e) => e.productId == productId && e.warehouseId == warehouseId,
    );
    if (idx >= 0) {
      _stock[idx].quantity = qty;
    } else {
      _stock.add(StockEntry(productId: productId, warehouseId: warehouseId, quantity: qty));
    }
  }

  // ─── KPI Computed Properties ──────────────────────────────────────────────
  int get totalProductsInStock => _products.length;

  int get lowStockCount => _products.where((p) {
    final t = getTotalStock(p.id);
    return t > 0 && t <= p.lowStockThreshold;
  }).length;

  int get outOfStockCount => _products.where((p) => getTotalStock(p.id) == 0).length;

  int get pendingReceiptsCount => _receipts
      .where((r) => r.status != OperationStatus.done && r.status != OperationStatus.canceled)
      .length;

  int get pendingDeliveriesCount => _deliveries
      .where((d) => d.status != OperationStatus.done && d.status != OperationStatus.canceled)
      .length;

  int get scheduledTransfersCount => _transfers
      .where((t) => t.status != OperationStatus.done && t.status != OperationStatus.canceled)
      .length;

  // ─── Lookup Helpers ───────────────────────────────────────────────────────
  ProductModel?   getProduct(String id)   => _products.where((p) => p.id == id).isNotEmpty
      ? _products.firstWhere((p) => p.id == id) : null;

  WarehouseModel? getWarehouse(String id) => _warehouses.where((w) => w.id == id).isNotEmpty
      ? _warehouses.firstWhere((w) => w.id == id) : null;

  StockStatus getStockStatus(String productId) {
    final p = getProduct(productId);
    if (p == null) return StockStatus.normal;
    final t = getTotalStock(productId);
    if (t == 0) return StockStatus.outOfStock;
    if (t <= p.lowStockThreshold) return StockStatus.lowStock;
    return StockStatus.normal;
  }

  // ─── Product CRUD ─────────────────────────────────────────────────────────
  void addProduct(ProductModel product, {String? warehouseId, double initialStock = 0}) {
    _products.add(product);
    if (warehouseId != null && initialStock > 0) {
      _setStock(product.id, warehouseId, initialStock);
    }
    notifyListeners();
  }

  void updateProduct(ProductModel updated) {
    final idx = _products.indexWhere((p) => p.id == updated.id);
    if (idx >= 0) { _products[idx] = updated; notifyListeners(); }
  }

  // ─── Warehouse CRUD ───────────────────────────────────────────────────────
  void addWarehouse(WarehouseModel w) { _warehouses.add(w); notifyListeners(); }

  void updateWarehouse(WarehouseModel updated) {
    final idx = _warehouses.indexWhere((w) => w.id == updated.id);
    if (idx >= 0) { _warehouses[idx] = updated; notifyListeners(); }
  }

  // ─── Receipts ─────────────────────────────────────────────────────────────
  ReceiptModel createReceipt({
    required String supplierName,
    required String warehouseId,
    required String warehouseName,
    required List<ReceiptLine> lines,
    required DateTime scheduledDate,
    String notes = '',
  }) {
    final r = ReceiptModel(
      id:            'rcpt${DateTime.now().millisecondsSinceEpoch}',
      reference:     'IN/${DateTime.now().year}/${(_rcptCnt++).toString().padLeft(4, '0')}',
      supplierName:  supplierName,
      warehouseId:   warehouseId,
      warehouseName: warehouseName,
      lines:         lines,
      scheduledDate: scheduledDate,
      notes:         notes,
    );
    _receipts.insert(0, r);
    notifyListeners();
    return r;
  }

  void updateReceiptStatus(String id, OperationStatus s) {
    final idx = _receipts.indexWhere((r) => r.id == id);
    if (idx >= 0) { _receipts[idx].status = s; notifyListeners(); }
  }

  /// Validates a receipt: increases stock for each line and logs history.
  String? validateReceipt(String id, String performedBy) {
    final idx = _receipts.indexWhere((r) => r.id == id);
    if (idx < 0) return 'Receipt not found.';
    final r = _receipts[idx];
    if (r.status == OperationStatus.done)     return 'Already validated.';
    if (r.status == OperationStatus.canceled) return 'Operation is cancelled.';

    for (final line in r.lines) {
      final before = getStock(line.productId, r.warehouseId);
      final after  = before + line.doneQty;
      _setStock(line.productId, r.warehouseId, after);
      _logMove(
        type:       MoveType.receipt,
        reference:  r.reference,
        productId:  line.productId,
        productName:line.productName,
        toWhId:     r.warehouseId,
        toWhName:   r.warehouseName,
        qty:        line.doneQty,
        before:     before,
        after:      after,
        by:         performedBy,
        notes:      r.notes,
      );
    }
    r.status      = OperationStatus.done;
    r.validatedAt = DateTime.now();
    notifyListeners();
    return null;
  }

  // ─── Deliveries ───────────────────────────────────────────────────────────
  DeliveryModel createDelivery({
    required String customerName,
    required String warehouseId,
    required String warehouseName,
    required List<DeliveryLine> lines,
    required DateTime scheduledDate,
    String notes = '',
  }) {
    final d = DeliveryModel(
      id:            'dlvr${DateTime.now().millisecondsSinceEpoch}',
      reference:     'OUT/${DateTime.now().year}/${(_dlvrCnt++).toString().padLeft(4, '0')}',
      customerName:  customerName,
      warehouseId:   warehouseId,
      warehouseName: warehouseName,
      lines:         lines,
      scheduledDate: scheduledDate,
      notes:         notes,
    );
    _deliveries.insert(0, d);
    notifyListeners();
    return d;
  }

  void updateDeliveryStatus(String id, OperationStatus s) {
    final idx = _deliveries.indexWhere((d) => d.id == id);
    if (idx >= 0) { _deliveries[idx].status = s; notifyListeners(); }
  }

  /// Validates a delivery: decreases stock and logs history.
  String? validateDelivery(String id, String performedBy) {
    final idx = _deliveries.indexWhere((d) => d.id == id);
    if (idx < 0) return 'Delivery not found.';
    final d = _deliveries[idx];
    if (d.status == OperationStatus.done)     return 'Already validated.';
    if (d.status == OperationStatus.canceled) return 'Operation is cancelled.';

    // Pre-check stock
    for (final line in d.lines) {
      final avail = getStock(line.productId, d.warehouseId);
      if (avail < line.doneQty) {
        return 'Insufficient stock for "${line.productName}". '
            'Available: ${avail.toStringAsFixed(0)} ${_uom(line.productId)}';
      }
    }
    for (final line in d.lines) {
      final before = getStock(line.productId, d.warehouseId);
      final after  = before - line.doneQty;
      _setStock(line.productId, d.warehouseId, after);
      _logMove(
        type:        MoveType.delivery,
        reference:   d.reference,
        productId:   line.productId,
        productName: line.productName,
        fromWhId:    d.warehouseId,
        fromWhName:  d.warehouseName,
        qty:         line.doneQty,
        before:      before,
        after:       after,
        by:          performedBy,
        notes:       d.notes,
      );
    }
    d.status      = OperationStatus.done;
    d.validatedAt = DateTime.now();
    notifyListeners();
    return null;
  }

  // ─── Transfers ────────────────────────────────────────────────────────────
  TransferModel createTransfer({
    required String srcWhId,
    required String srcWhName,
    required String dstWhId,
    required String dstWhName,
    required List<TransferLine> lines,
    required DateTime scheduledDate,
    String notes = '',
  }) {
    final t = TransferModel(
      id:                   'trfr${DateTime.now().millisecondsSinceEpoch}',
      reference:            'TRF/${DateTime.now().year}/${(_trfCnt++).toString().padLeft(4, '0')}',
      sourceWarehouseId:    srcWhId,
      sourceWarehouseName:  srcWhName,
      destWarehouseId:      dstWhId,
      destWarehouseName:    dstWhName,
      lines:                lines,
      scheduledDate:        scheduledDate,
      notes:                notes,
    );
    _transfers.insert(0, t);
    notifyListeners();
    return t;
  }

  void updateTransferStatus(String id, OperationStatus s) {
    final idx = _transfers.indexWhere((t) => t.id == id);
    if (idx >= 0) { _transfers[idx].status = s; notifyListeners(); }
  }

  /// Validates a transfer: moves stock between warehouses without changing total.
  String? validateTransfer(String id, String performedBy) {
    final idx = _transfers.indexWhere((t) => t.id == id);
    if (idx < 0) return 'Transfer not found.';
    final t = _transfers[idx];
    if (t.status == OperationStatus.done)     return 'Already completed.';
    if (t.status == OperationStatus.canceled) return 'Operation is cancelled.';

    // Pre-check
    for (final line in t.lines) {
      final avail = getStock(line.productId, t.sourceWarehouseId);
      if (avail < line.qty) {
        return 'Insufficient stock at source for "${line.productName}". '
            'Available: ${avail.toStringAsFixed(0)}';
      }
    }
    for (final line in t.lines) {
      final srcBefore = getStock(line.productId, t.sourceWarehouseId);
      final dstBefore = getStock(line.productId, t.destWarehouseId);
      _setStock(line.productId, t.sourceWarehouseId, srcBefore - line.qty);
      _setStock(line.productId, t.destWarehouseId,   dstBefore + line.qty);
      _logMove(
        type:        MoveType.transfer,
        reference:   t.reference,
        productId:   line.productId,
        productName: line.productName,
        fromWhId:    t.sourceWarehouseId,
        fromWhName:  t.sourceWarehouseName,
        toWhId:      t.destWarehouseId,
        toWhName:    t.destWarehouseName,
        qty:         line.qty,
        before:      srcBefore,
        after:       srcBefore - line.qty,
        by:          performedBy,
        notes:       t.notes,
      );
    }
    t.status      = OperationStatus.done;
    t.completedAt = DateTime.now();
    notifyListeners();
    return null;
  }

  // ─── Adjustments ──────────────────────────────────────────────────────────
  AdjustmentModel createAdjustment({
    required String warehouseId,
    required String warehouseName,
    required List<AdjustmentLine> lines,
    String notes = '',
  }) {
    final a = AdjustmentModel(
      id:            'adj${DateTime.now().millisecondsSinceEpoch}',
      reference:     'ADJ/${DateTime.now().year}/${(_adjCnt++).toString().padLeft(4, '0')}',
      warehouseId:   warehouseId,
      warehouseName: warehouseName,
      lines:         lines,
      date:          DateTime.now(),
      notes:         notes,
    );
    _adjustments.insert(0, a);
    notifyListeners();
    return a;
  }

  void updateAdjustmentStatus(String id, OperationStatus s) {
    final idx = _adjustments.indexWhere((a) => a.id == id);
    if (idx >= 0) { _adjustments[idx].status = s; notifyListeners(); }
  }

  /// Validates adjustment: sets stock to physical count.
  String? validateAdjustment(String id, String performedBy) {
    final idx = _adjustments.indexWhere((a) => a.id == id);
    if (idx < 0) return 'Adjustment not found.';
    final a = _adjustments[idx];
    if (a.status == OperationStatus.done)     return 'Already validated.';
    if (a.status == OperationStatus.canceled) return 'Operation is cancelled.';

    for (final line in a.lines) {
      final before = getStock(line.productId, a.warehouseId);
      _setStock(line.productId, a.warehouseId, line.physicalCount);
      _logMove(
        type:        MoveType.adjustment,
        reference:   a.reference,
        productId:   line.productId,
        productName: line.productName,
        toWhId:      a.warehouseId,
        toWhName:    a.warehouseName,
        qty:         line.difference,
        before:      before,
        after:       line.physicalCount,
        by:          performedBy,
        notes:       a.notes,
      );
    }
    a.status = OperationStatus.done;
    notifyListeners();
    return null;
  }

  // ─── Private Helpers ──────────────────────────────────────────────────────
  String _uom(String productId) =>
      getProduct(productId)?.unitOfMeasure ?? '';

  void _logMove({
    required MoveType   type,
    required String     reference,
    required String     productId,
    required String     productName,
    String?             fromWhId,
    String?             fromWhName,
    String?             toWhId,
    String?             toWhName,
    required double     qty,
    required double     before,
    required double     after,
    required String     by,
    String              notes = '',
  }) {
    _moveHistory.insert(0, MoveHistoryEntry(
      id:               'mh${DateTime.now().microsecondsSinceEpoch}',
      type:             type,
      reference:        reference,
      productId:        productId,
      productName:      productName,
      fromWarehouseId:  fromWhId,
      fromWarehouseName:fromWhName,
      toWarehouseId:    toWhId,
      toWarehouseName:  toWhName,
      quantity:         qty,
      stockBefore:      before,
      stockAfter:       after,
      date:             DateTime.now(),
      performedBy:      by,
      notes:            notes,
    ));
  }
}
