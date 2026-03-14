/// All operation models: Receipt, Delivery, Transfer, Adjustment.
/// Shared OperationStatus enum with display helpers.
import 'package:flutter/material.dart';

// ─────────────────────────── Status Enum ────────────────────────────────────

enum OperationStatus { draft, waiting, ready, done, canceled }

extension OperationStatusExt on OperationStatus {
  String get label {
    const labels = ['Draft', 'Waiting', 'Ready', 'Done', 'Canceled'];
    return labels[index];
  }

  Color get color {
    switch (this) {
      case OperationStatus.draft:    return const Color(0xFF94A3B8);
      case OperationStatus.waiting:  return const Color(0xFFD97706);
      case OperationStatus.ready:    return const Color(0xFF2563EB);
      case OperationStatus.done:     return const Color(0xFF059669);
      case OperationStatus.canceled: return const Color(0xFFDC2626);
    }
  }

  Color get bgColor {
    switch (this) {
      case OperationStatus.draft:    return const Color(0xFFF1F5F9);
      case OperationStatus.waiting:  return const Color(0xFFFEF3C7);
      case OperationStatus.ready:    return const Color(0xFFEFF6FF);
      case OperationStatus.done:     return const Color(0xFFECFDF5);
      case OperationStatus.canceled: return const Color(0xFFFEF2F2);
    }
  }

  IconData get icon {
    switch (this) {
      case OperationStatus.draft:    return Icons.edit_note_rounded;
      case OperationStatus.waiting:  return Icons.hourglass_top_rounded;
      case OperationStatus.ready:    return Icons.check_circle_outline_rounded;
      case OperationStatus.done:     return Icons.task_alt_rounded;
      case OperationStatus.canceled: return Icons.cancel_outlined;
    }
  }
}

// ─────────────────────────── Receipt ────────────────────────────────────────

class ReceiptLine {
  final String productId;
  final String productName;
  double demandQty;
  double doneQty;

  ReceiptLine({
    required this.productId,
    required this.productName,
    required this.demandQty,
    this.doneQty = 0,
  });
}

class ReceiptModel {
  final String id;
  final String reference;
  String supplierName;
  final String warehouseId;
  final String warehouseName;
  List<ReceiptLine> lines;
  OperationStatus status;
  final DateTime scheduledDate;
  DateTime? validatedAt;
  String notes;

  ReceiptModel({
    required this.id,
    required this.reference,
    required this.supplierName,
    required this.warehouseId,
    required this.warehouseName,
    required this.lines,
    this.status = OperationStatus.draft,
    required this.scheduledDate,
    this.validatedAt,
    this.notes = '',
  });
}

// ─────────────────────────── Delivery ───────────────────────────────────────

class DeliveryLine {
  final String productId;
  final String productName;
  double demandQty;
  double doneQty;

  DeliveryLine({
    required this.productId,
    required this.productName,
    required this.demandQty,
    this.doneQty = 0,
  });
}

class DeliveryModel {
  final String id;
  final String reference;
  String customerName;
  final String warehouseId;
  final String warehouseName;
  List<DeliveryLine> lines;
  OperationStatus status;
  final DateTime scheduledDate;
  DateTime? validatedAt;
  String notes;

  DeliveryModel({
    required this.id,
    required this.reference,
    required this.customerName,
    required this.warehouseId,
    required this.warehouseName,
    required this.lines,
    this.status = OperationStatus.draft,
    required this.scheduledDate,
    this.validatedAt,
    this.notes = '',
  });
}

// ─────────────────────────── Internal Transfer ──────────────────────────────

class TransferLine {
  final String productId;
  final String productName;
  double qty;

  TransferLine({
    required this.productId,
    required this.productName,
    required this.qty,
  });
}

class TransferModel {
  final String id;
  final String reference;
  final String sourceWarehouseId;
  final String sourceWarehouseName;
  final String destWarehouseId;
  final String destWarehouseName;
  List<TransferLine> lines;
  OperationStatus status;
  final DateTime scheduledDate;
  DateTime? completedAt;
  String notes;

  TransferModel({
    required this.id,
    required this.reference,
    required this.sourceWarehouseId,
    required this.sourceWarehouseName,
    required this.destWarehouseId,
    required this.destWarehouseName,
    required this.lines,
    this.status = OperationStatus.draft,
    required this.scheduledDate,
    this.completedAt,
    this.notes = '',
  });
}

// ─────────────────────────── Stock Adjustment ───────────────────────────────

class AdjustmentLine {
  final String productId;
  final String productName;
  double systemQty;
  double physicalCount;

  double get difference => physicalCount - systemQty;

  AdjustmentLine({
    required this.productId,
    required this.productName,
    required this.systemQty,
    required this.physicalCount,
  });
}

class AdjustmentModel {
  final String id;
  final String reference;
  final String warehouseId;
  final String warehouseName;
  List<AdjustmentLine> lines;
  OperationStatus status;
  final DateTime date;
  String notes;

  AdjustmentModel({
    required this.id,
    required this.reference,
    required this.warehouseId,
    required this.warehouseName,
    required this.lines,
    this.status = OperationStatus.draft,
    required this.date,
    this.notes = '',
  });
}
