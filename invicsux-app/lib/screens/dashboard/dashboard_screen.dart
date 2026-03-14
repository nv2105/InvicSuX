/// Dashboard: KPI cards + recent-operations list with dynamic filters.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/inventory_provider.dart';
import '../../models/operation_models.dart';
import '../../theme/app_theme.dart';
import '../../widgets/app_drawer.dart';
import '../../widgets/kpi_card.dart';
import '../../widgets/status_badge.dart';
import 'package:intl/intl.dart';

class DashboardScreen extends StatefulWidget {
  final ValueChanged<DrawerDestination> onNavigate;
  const DashboardScreen({super.key, required this.onNavigate});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  // ── Filter state ──
  String? _typeFilter; // null = all
  OperationStatus? _statusFilter; // null = all
  String? _warehouseFilter;

  static const _docTypes = [
    'Receipts',
    'Deliveries',
    'Transfers',
    'Adjustments'
  ];

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: _buildAppBar(context),
      body: RefreshIndicator(
        onRefresh: () async {},
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _buildKpiGrid(inv),
            const SizedBox(height: 24),
            _buildFilterRow(inv),
            const SizedBox(height: 12),
            _buildOperationsList(inv),
          ],
        ),
      ),
    );
  }

  // ─── AppBar ───────────────────────────────────────────────────────────────
  AppBar _buildAppBar(BuildContext context) => AppBar(
        leading: Builder(
            builder: (ctx) => IconButton(
                  icon: const Icon(Icons.menu_rounded),
                  onPressed: () => Scaffold.of(ctx).openDrawer(),
                )),
        title: const Text('Dashboard'),
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 12),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: AppTheme.accentGreen.withOpacity(0.1),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: AppTheme.accentGreen.withOpacity(0.3)),
            ),
            child: Row(children: const [
              Icon(Icons.circle, size: 7, color: AppTheme.accentGreen),
              SizedBox(width: 5),
              Text('Live',
                  style: TextStyle(
                      fontSize: 12,
                      color: AppTheme.accentGreen,
                      fontWeight: FontWeight.w600)),
            ]),
          ),
        ],
      );

  // ─── KPI Grid ─────────────────────────────────────────────────────────────
  Widget _buildKpiGrid(InventoryProvider inv) => GridView.count(
        crossAxisCount: 2,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        mainAxisSpacing: 12,
        crossAxisSpacing: 12,
        childAspectRatio: 1.15,
        children: [
          KpiCard(
            label: 'Total Products',
            value: inv.totalProductsInStock.toString(),
            icon: Icons.inventory_2_rounded,
            iconColor: AppTheme.primaryBlue,
            iconBg: AppTheme.primaryBlue.withOpacity(0.1),
            onTap: () => widget.onNavigate(DrawerDestination.products),
          ),
          KpiCard(
            label: 'Low Stock Items',
            value: inv.lowStockCount.toString(),
            icon: Icons.warning_amber_rounded,
            iconColor: AppTheme.lowStockAmber,
            iconBg: AppTheme.lowStockAmber.withOpacity(0.1),
            onTap: () => widget.onNavigate(DrawerDestination.products),
          ),
          KpiCard(
            label: 'Pending Receipts',
            value: inv.pendingReceiptsCount.toString(),
            icon: Icons.move_to_inbox_rounded,
            iconColor: AppTheme.accentGreen,
            iconBg: AppTheme.accentGreen.withOpacity(0.1),
            onTap: () => widget.onNavigate(DrawerDestination.receipts),
          ),
          KpiCard(
            label: 'Pending Deliveries',
            value: inv.pendingDeliveriesCount.toString(),
            icon: Icons.outbox_rounded,
            iconColor: AppTheme.accentRed,
            iconBg: AppTheme.accentRed.withOpacity(0.1),
            onTap: () => widget.onNavigate(DrawerDestination.deliveries),
          ),
          KpiCard(
            label: 'Scheduled Transfers',
            value: inv.scheduledTransfersCount.toString(),
            icon: Icons.swap_horiz_rounded,
            iconColor: const Color(0xFF7C3AED),
            iconBg: const Color(0xFFF5F3FF),
            onTap: () => widget.onNavigate(DrawerDestination.transfers),
          ),
          KpiCard(
            label: 'Warehouses',
            value: inv.warehouses.length.toString(),
            icon: Icons.warehouse_rounded,
            iconColor: AppTheme.primaryNavy,
            iconBg: AppTheme.primaryNavy.withOpacity(0.08),
            onTap: () => widget.onNavigate(DrawerDestination.warehouses),
          ),
        ],
      );

  // ─── Filter Row ───────────────────────────────────────────────────────────
  Widget _buildFilterRow(InventoryProvider inv) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: const [
            Icon(Icons.filter_list_rounded,
                size: 16, color: AppTheme.textSecondary),
            SizedBox(width: 6),
            Text('Recent Operations',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
          ]),
          const SizedBox(height: 10),
          SizedBox(
            height: 36,
            child: ListView(
              scrollDirection: Axis.horizontal,
              children: [
                // Type chips
                ..._docTypes.map((t) => Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: FilterChip(
                        label: Text(t),
                        selected: _typeFilter == t,
                        onSelected: (v) =>
                            setState(() => _typeFilter = v ? t : null),
                        selectedColor: AppTheme.primaryBlue,
                        checkmarkColor: Colors.white,
                        labelStyle: TextStyle(
                          color: _typeFilter == t
                              ? Colors.white
                              : AppTheme.textSecondary,
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    )),
                const SizedBox(width: 4),
                // Status chips
                ...OperationStatus.values.map((s) => Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: FilterChip(
                        label: Text(s.label),
                        selected: _statusFilter == s,
                        onSelected: (v) =>
                            setState(() => _statusFilter = v ? s : null),
                        selectedColor: s.color,
                        checkmarkColor: Colors.white,
                        labelStyle: TextStyle(
                          color: _statusFilter == s
                              ? Colors.white
                              : AppTheme.textSecondary,
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    )),
              ],
            ),
          ),
        ],
      );

  // ─── Operations List ──────────────────────────────────────────────────────
  Widget _buildOperationsList(InventoryProvider inv) {
    final items = _buildMergedItems(inv);
    if (items.isEmpty) {
      return _emptyState();
    }
    return Column(
      children: items.map((item) => _OperationTile(item: item)).toList(),
    );
  }

  List<_OpItem> _buildMergedItems(InventoryProvider inv) {
    final List<_OpItem> all = [
      ...inv.receipts.map((r) => _OpItem(
            type: 'Receipts',
            ref: r.reference,
            status: r.status,
            partner: r.supplierName,
            warehouse: r.warehouseName,
            date: r.scheduledDate,
            lines: r.lines.length,
            icon: Icons.move_to_inbox_rounded,
            iconColor: AppTheme.accentGreen,
          )),
      ...inv.deliveries.map((d) => _OpItem(
            type: 'Deliveries',
            ref: d.reference,
            status: d.status,
            partner: d.customerName,
            warehouse: d.warehouseName,
            date: d.scheduledDate,
            lines: d.lines.length,
            icon: Icons.outbox_rounded,
            iconColor: AppTheme.accentRed,
          )),
      ...inv.transfers.map((t) => _OpItem(
            type: 'Transfers',
            ref: t.reference,
            status: t.status,
            partner: '${t.sourceWarehouseName} → ${t.destWarehouseName}',
            warehouse: t.sourceWarehouseName,
            date: t.scheduledDate,
            lines: t.lines.length,
            icon: Icons.swap_horiz_rounded,
            iconColor: const Color(0xFF7C3AED),
          )),
      ...inv.adjustments.map((a) => _OpItem(
            type: 'Adjustments',
            ref: a.reference,
            status: a.status,
            partner: a.warehouseName,
            warehouse: a.warehouseName,
            date: a.date,
            lines: a.lines.length,
            icon: Icons.tune_rounded,
            iconColor: AppTheme.accentOrange,
          )),
    ];

    // Apply filters
    var filtered = all.where((item) {
      if (_typeFilter != null && item.type != _typeFilter) return false;
      if (_statusFilter != null && item.status != _statusFilter) return false;
      return true;
    }).toList();

    // Sort by date descending
    filtered.sort((a, b) => b.date.compareTo(a.date));
    return filtered.take(30).toList();
  }

  Widget _emptyState() => Container(
        margin: const EdgeInsets.only(top: 16),
        padding: const EdgeInsets.all(32),
        decoration: BoxDecoration(
          color: AppTheme.surfaceWhite,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: AppTheme.borderColor),
        ),
        child: Column(children: const [
          Icon(Icons.inbox_rounded, size: 44, color: AppTheme.borderColor),
          SizedBox(height: 12),
          Text('No operations found',
              style: TextStyle(
                  fontWeight: FontWeight.w600, color: AppTheme.textSecondary)),
          SizedBox(height: 4),
          Text('Try adjusting your filters above.',
              style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
        ]),
      );
}

// ─── Data Object ─────────────────────────────────────────────────────────────
class _OpItem {
  final String type;
  final String ref;
  final OperationStatus status;
  final String partner;
  final String warehouse;
  final DateTime date;
  final int lines;
  final IconData icon;
  final Color iconColor;

  const _OpItem({
    required this.type,
    required this.ref,
    required this.status,
    required this.partner,
    required this.warehouse,
    required this.date,
    required this.lines,
    required this.icon,
    required this.iconColor,
  });
}

// ─── Tile Widget ──────────────────────────────────────────────────────────────
class _OperationTile extends StatelessWidget {
  final _OpItem item;
  const _OperationTile({required this.item});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Row(children: [
        // Icon
        Container(
          width: 38,
          height: 38,
          decoration: BoxDecoration(
            color: item.iconColor.withOpacity(0.1),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Icon(item.icon, color: item.iconColor, size: 18),
        ),
        const SizedBox(width: 12),
        // Info
        Expanded(
            child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              Text(item.ref,
                  style: const TextStyle(
                      fontWeight: FontWeight.w600, fontSize: 13)),
              const SizedBox(width: 8),
              StatusBadge(item.status),
            ]),
            const SizedBox(height: 2),
            Text(item.partner,
                style: const TextStyle(
                    fontSize: 12, color: AppTheme.textSecondary)),
            Text(
              '${item.lines} item${item.lines != 1 ? 's' : ''}  ·  ${DateFormat('MMM d, y').format(item.date)}',
              style:
                  const TextStyle(fontSize: 11, color: AppTheme.textSecondary),
            ),
          ],
        )),
      ]),
    );
  }
}
