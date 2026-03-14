/// Move History (Ledger) – searchable DataTable + filter chips for every stock movement.
import 'package:flutter/material.dart';
import 'package:invicsux/screens/main_scaffold.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/inventory_provider.dart';
import '../../models/move_history_model.dart';
import '../../theme/app_theme.dart';

class MoveHistoryScreen extends StatefulWidget {
  const MoveHistoryScreen({super.key});

  @override
  State<MoveHistoryScreen> createState() => _MoveHistoryScreenState();
}

class _MoveHistoryScreenState extends State<MoveHistoryScreen> {
  final _searchCtrl = TextEditingController();
  String _q = '';
  MoveType? _typeFilter;

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
    final items = _filter(inv.moveHistory);

    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(
        leading: Builder(
            builder: (ctx) => IconButton(
                  icon: const Icon(Icons.menu_rounded),
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) => const MainScaffold(),
                      ),
                    );
                  },
                )),
        title: const Text('Move History'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Center(
                child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: AppTheme.primaryBlue.withOpacity(0.08),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text('${items.length} entries',
                  style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: AppTheme.primaryBlue)),
            )),
          ),
        ],
      ),
      body: Column(children: [
        _buildFilters(),
        Expanded(child: items.isEmpty ? _empty() : _buildList(items)),
      ]),
    );
  }

  Widget _buildFilters() => Container(
        color: AppTheme.surfaceWhite,
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
        child: Column(children: [
          TextField(
            controller: _searchCtrl,
            onChanged: (v) => setState(() => _q = v.toLowerCase()),
            decoration: InputDecoration(
              hintText: 'Search by product, reference…',
              prefixIcon: const Icon(Icons.search_rounded, size: 18),
              suffixIcon: _q.isNotEmpty
                  ? IconButton(
                      icon: const Icon(Icons.clear_rounded, size: 16),
                      onPressed: () {
                        _searchCtrl.clear();
                        setState(() => _q = '');
                      })
                  : null,
            ),
          ),
          const SizedBox(height: 8),
          SizedBox(
              height: 30,
              child: ListView(scrollDirection: Axis.horizontal, children: [
                Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: FilterChip(
                      label: const Text('All'),
                      selected: _typeFilter == null,
                      onSelected: (_) => setState(() => _typeFilter = null),
                      selectedColor: AppTheme.primaryBlue,
                      checkmarkColor: Colors.white,
                      labelStyle: TextStyle(
                          fontSize: 11,
                          color: _typeFilter == null
                              ? Colors.white
                              : AppTheme.textSecondary),
                    )),
                ...MoveType.values.map((t) => Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: FilterChip(
                      label: Text(t.label),
                      selected: _typeFilter == t,
                      avatar: Icon(t.icon,
                          size: 12,
                          color: _typeFilter == t ? Colors.white : t.color),
                      onSelected: (_) => setState(
                          () => _typeFilter = _typeFilter == t ? null : t),
                      selectedColor: t.color,
                      checkmarkColor: Colors.white,
                      labelStyle: TextStyle(
                          fontSize: 11,
                          color: _typeFilter == t
                              ? Colors.white
                              : AppTheme.textSecondary),
                    ))),
              ])),
        ]),
      );

  Widget _buildList(List<MoveHistoryEntry> items) => ListView.builder(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        itemCount: items.length,
        itemBuilder: (_, i) => _HistoryTile(entry: items[i]),
      );

  List<MoveHistoryEntry> _filter(List<MoveHistoryEntry> list) =>
      list.where((e) {
        final matchQ = _q.isEmpty ||
            e.productName.toLowerCase().contains(_q) ||
            e.reference.toLowerCase().contains(_q) ||
            e.performedBy.toLowerCase().contains(_q);
        final matchT = _typeFilter == null || e.type == _typeFilter;
        return matchQ && matchT;
      }).toList();

  Widget _empty() => Center(
          child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: const [
            Icon(Icons.history_outlined, size: 56, color: AppTheme.borderColor),
            SizedBox(height: 14),
            Text('No stock movements yet',
                style: TextStyle(
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textSecondary)),
            SizedBox(height: 4),
            Text('Validate an operation to create history.',
                style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
          ]));
}

// ─── History Tile ─────────────────────────────────────────────────────────────
class _HistoryTile extends StatelessWidget {
  final MoveHistoryEntry entry;
  const _HistoryTile({required this.entry});

  @override
  Widget build(BuildContext context) {
    final type = entry.type;
    final isPos = entry.quantity >= 0;

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.borderColor),
        // Left accent border
        boxShadow: [
          BoxShadow(
            color: type.color.withOpacity(0.12),
            offset: const Offset(-3, 0),
            blurRadius: 0,
            spreadRadius: 0,
          )
        ],
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          // Type icon
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
                color: type.bgColor, borderRadius: BorderRadius.circular(8)),
            child: Icon(type.icon, size: 16, color: type.color),
          ),
          const SizedBox(width: 10),
          // Info
          Expanded(
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                Row(children: [
                  Text(entry.productName,
                      style: const TextStyle(
                          fontWeight: FontWeight.w600, fontSize: 13)),
                  const Spacer(),
                  _QuantityBadge(
                      qty: entry.quantity, isPositive: isPos, type: entry.type),
                ]),
                Text(entry.reference,
                    style: const TextStyle(
                        fontSize: 11, color: AppTheme.textSecondary)),
              ])),
        ]),
        const SizedBox(height: 8),
        // Route
        _buildRoute(),
        const SizedBox(height: 6),
        // Metadata row
        DefaultTextStyle(
          style: const TextStyle(fontSize: 11, color: AppTheme.textSecondary),
          child: Wrap(spacing: 12, runSpacing: 4, children: [
            Row(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.bar_chart_rounded,
                  size: 11, color: AppTheme.textSecondary),
              const SizedBox(width: 3),
              Text(
                  '${entry.stockBefore.toStringAsFixed(0)} → ${entry.stockAfter.toStringAsFixed(0)}'),
            ]),
            Row(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.person_outline_rounded,
                  size: 11, color: AppTheme.textSecondary),
              const SizedBox(width: 3),
              Text(entry.performedBy),
            ]),
            Row(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.access_time_rounded,
                  size: 11, color: AppTheme.textSecondary),
              const SizedBox(width: 3),
              Text(DateFormat('MMM d, y  HH:mm').format(entry.date)),
            ]),
          ]),
        ),
        if (entry.notes.isNotEmpty) ...[
          const SizedBox(height: 4),
          Text(entry.notes,
              style: const TextStyle(
                  fontSize: 11,
                  color: AppTheme.textSecondary,
                  fontStyle: FontStyle.italic)),
        ],
      ]),
    );
  }

  Widget _buildRoute() {
    final from = entry.fromWarehouseName;
    final to = entry.toWarehouseName;
    if (from == null && to == null) return const SizedBox.shrink();

    return Row(children: [
      if (from != null) ...[
        const Icon(Icons.warehouse_outlined,
            size: 11, color: AppTheme.textSecondary),
        const SizedBox(width: 3),
        Text(from,
            style:
                const TextStyle(fontSize: 11, color: AppTheme.textSecondary)),
      ],
      if (from != null && to != null) ...[
        const SizedBox(width: 6),
        const Icon(Icons.arrow_right_alt_rounded,
            size: 14, color: AppTheme.textSecondary),
        const SizedBox(width: 6),
      ],
      if (to != null) ...[
        const Icon(Icons.warehouse_rounded,
            size: 11, color: AppTheme.textSecondary),
        const SizedBox(width: 3),
        Text(to,
            style:
                const TextStyle(fontSize: 11, color: AppTheme.textSecondary)),
      ],
    ]);
  }
}

// ─── Quantity Badge ───────────────────────────────────────────────────────────
class _QuantityBadge extends StatelessWidget {
  final double qty;
  final bool isPositive;
  final MoveType type;

  const _QuantityBadge(
      {required this.qty, required this.isPositive, required this.type});

  @override
  Widget build(BuildContext context) {
    final isAdjustment = type == MoveType.adjustment;
    final color = isAdjustment
        ? (qty >= 0 ? AppTheme.accentGreen : AppTheme.accentRed)
        : type.color;
    final sign = (isAdjustment && qty > 0) ? '+' : '';
    final displayQty = isAdjustment
        ? '$sign${qty.toStringAsFixed(0)}'
        : qty.toStringAsFixed(0);

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(
          isPositive
              ? Icons.arrow_upward_rounded
              : Icons.arrow_downward_rounded,
          size: 10,
          color: color,
        ),
        const SizedBox(width: 3),
        Text(
          displayQty,
          style: TextStyle(
              fontSize: 12, fontWeight: FontWeight.w700, color: color),
        ),
      ]),
    );
  }
}
