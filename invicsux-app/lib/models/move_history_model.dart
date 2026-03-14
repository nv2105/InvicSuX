/// Stock movement ledger entry.
import 'package:flutter/material.dart';

enum MoveType { receipt, delivery, transfer, adjustment }

extension MoveTypeExt on MoveType {
  String get label => const ['Receipt', 'Delivery', 'Transfer', 'Adjustment'][index];

  IconData get icon {
    switch (this) {
      case MoveType.receipt:    return Icons.move_to_inbox_rounded;
      case MoveType.delivery:   return Icons.outbox_rounded;
      case MoveType.transfer:   return Icons.swap_horiz_rounded;
      case MoveType.adjustment: return Icons.tune_rounded;
    }
  }

  Color get color {
    switch (this) {
      case MoveType.receipt:    return const Color(0xFF059669); // green
      case MoveType.delivery:   return const Color(0xFFDC2626); // red
      case MoveType.transfer:   return const Color(0xFF2563EB); // blue
      case MoveType.adjustment: return const Color(0xFFF59E0B); // amber
    }
  }

  Color get bgColor {
    switch (this) {
      case MoveType.receipt:    return const Color(0xFFECFDF5);
      case MoveType.delivery:   return const Color(0xFFFEF2F2);
      case MoveType.transfer:   return const Color(0xFFEFF6FF);
      case MoveType.adjustment: return const Color(0xFFFEF3C7);
    }
  }
}

class MoveHistoryEntry {
  final String id;
  final MoveType type;
  final String reference;
  final String productId;
  final String productName;
  final String? fromWarehouseId;
  final String? fromWarehouseName;
  final String? toWarehouseId;
  final String? toWarehouseName;
  final double quantity;
  final double stockBefore;
  final double stockAfter;
  final DateTime date;
  final String performedBy;
  final String notes;

  const MoveHistoryEntry({
    required this.id,
    required this.type,
    required this.reference,
    required this.productId,
    required this.productName,
    this.fromWarehouseId,
    this.fromWarehouseName,
    this.toWarehouseId,
    this.toWarehouseName,
    required this.quantity,
    required this.stockBefore,
    required this.stockAfter,
    required this.date,
    required this.performedBy,
    this.notes = '',
  });
}
