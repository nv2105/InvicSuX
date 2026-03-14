/// Reusable pill badge for OperationStatus and stock health indicators.
import 'package:flutter/material.dart';
import '../models/operation_models.dart';
import '../providers/inventory_provider.dart';
import '../theme/app_theme.dart';

// ─── Operation Status Badge ─────────────────────────────────────────────────
class StatusBadge extends StatelessWidget {
  final OperationStatus status;
  const StatusBadge(this.status, {super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color:        status.bgColor,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: status.color.withOpacity(0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(status.icon, size: 11, color: status.color),
          const SizedBox(width: 4),
          Text(
            status.label,
            style: TextStyle(
              fontSize: 11, fontWeight: FontWeight.w600, color: status.color,
            ),
          ),
        ],
      ),
    );
  }
}

// ─── Stock Health Badge ──────────────────────────────────────────────────────
class StockHealthBadge extends StatelessWidget {
  final StockStatus status;
  const StockHealthBadge(this.status, {super.key});

  @override
  Widget build(BuildContext context) {
    if (status == StockStatus.normal) return const SizedBox.shrink();

    final color = status == StockStatus.outOfStock
        ? AppTheme.outStockRed
        : AppTheme.lowStockAmber;
    final bg = status == StockStatus.outOfStock
        ? const Color(0xFFFEF2F2)
        : const Color(0xFFFFF7ED);
    final label = status == StockStatus.outOfStock ? 'Out of Stock' : 'Low Stock';
    final icon  = status == StockStatus.outOfStock
        ? Icons.remove_circle_outline
        : Icons.warning_amber_rounded;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 11, color: color),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              fontSize: 10, fontWeight: FontWeight.w700, color: color,
            ),
          ),
        ],
      ),
    );
  }
}
