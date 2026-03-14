/// Stock Adjustments list screen.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/inventory_provider.dart';
import '../../providers/auth_provider.dart';
import '../../models/operation_models.dart';
import '../../theme/app_theme.dart';
import '../../widgets/status_badge.dart';
import 'adjustment_form_screen.dart';

class AdjustmentsScreen extends StatefulWidget {
  const AdjustmentsScreen({super.key});

  @override
  State<AdjustmentsScreen> createState() => _AdjustmentsScreenState();
}

class _AdjustmentsScreenState extends State<AdjustmentsScreen> {
  final _searchCtrl    = TextEditingController();
  String           _q  = '';
  OperationStatus? _statusFilter;

  @override
  void dispose() { _searchCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final inv   = context.watch<InventoryProvider>();
    final items = _filter(inv.adjustments);

    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(
        leading: Builder(builder: (ctx) => IconButton(icon: const Icon(Icons.menu_rounded), onPressed: () => Scaffold.of(ctx).openDrawer())),
        title: const Text('Stock Adjustments'),
        actions: [IconButton(icon: const Icon(Icons.add_rounded), onPressed: () => _openForm(context))],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openForm(context),
        tooltip: 'New Adjustment',
        child: const Icon(Icons.add_rounded),
      ),
      body: Column(children: [
        _searchAndFilter(),
        Expanded(child: items.isEmpty ? _empty() : ListView.builder(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 80),
          itemCount: items.length,
          itemBuilder: (_, i) => _AdjustmentTile(
            adjustment: items[i],
            onValidate: () => _validate(context, items[i].id),
            onStatusChange: (s) => context.read<InventoryProvider>().updateAdjustmentStatus(items[i].id, s),
          ),
        )),
      ]),
    );
  }

  Widget _searchAndFilter() => Container(
    color: AppTheme.surfaceWhite,
    padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
    child: Column(children: [
      TextField(
        controller: _searchCtrl,
        onChanged:  (v) => setState(() => _q = v.toLowerCase()),
        decoration: InputDecoration(
          hintText: 'Search adjustments…',
          prefixIcon: const Icon(Icons.search_rounded, size: 18),
          suffixIcon: _q.isNotEmpty
              ? IconButton(icon: const Icon(Icons.clear_rounded, size: 16), onPressed: () { _searchCtrl.clear(); setState(() => _q = ''); })
              : null,
        ),
      ),
      const SizedBox(height: 8),
      SizedBox(height: 30, child: ListView(scrollDirection: Axis.horizontal, children: [
        Padding(padding: const EdgeInsets.only(right: 6), child: FilterChip(
          label: const Text('All'), selected: _statusFilter == null,
          onSelected: (_) => setState(() => _statusFilter = null),
          selectedColor: AppTheme.primaryBlue, checkmarkColor: Colors.white,
          labelStyle: TextStyle(fontSize: 11, color: _statusFilter == null ? Colors.white : AppTheme.textSecondary),
        )),
        ...OperationStatus.values.map((s) => Padding(padding: const EdgeInsets.only(right: 6), child: FilterChip(
          label: Text(s.label), selected: _statusFilter == s,
          onSelected: (_) => setState(() => _statusFilter = _statusFilter == s ? null : s),
          selectedColor: s.color, checkmarkColor: Colors.white,
          labelStyle: TextStyle(fontSize: 11, color: _statusFilter == s ? Colors.white : AppTheme.textSecondary),
        ))),
      ])),
    ]),
  );

  List<AdjustmentModel> _filter(List<AdjustmentModel> list) => list.where((a) {
    final matchQ = _q.isEmpty || a.reference.toLowerCase().contains(_q) || a.warehouseName.toLowerCase().contains(_q);
    final matchS = _statusFilter == null || a.status == _statusFilter;
    return matchQ && matchS;
  }).toList();

  void _openForm(BuildContext ctx) =>
      Navigator.push(ctx, MaterialPageRoute(builder: (_) => const AdjustmentFormScreen()));

  void _validate(BuildContext context, String id) {
    final user = context.read<AuthProvider>().currentUser;
    final err  = context.read<InventoryProvider>().validateAdjustment(id, user?.name ?? 'Unknown');
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(err ?? 'Adjustment applied – stock updated!'),
      backgroundColor: err == null ? AppTheme.accentGreen : AppTheme.accentRed,
    ));
  }

  Widget _empty() => Center(child: Column(mainAxisAlignment: MainAxisAlignment.center, children: const [
    Icon(Icons.tune_outlined, size: 56, color: AppTheme.borderColor),
    SizedBox(height: 14),
    Text('No adjustments yet', style: TextStyle(fontWeight: FontWeight.w600, color: AppTheme.textSecondary)),
    SizedBox(height: 4),
    Text('Tap + to fix a stock mismatch.', style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
  ]));
}

// ─── Adjustment Tile ──────────────────────────────────────────────────────────
class _AdjustmentTile extends StatelessWidget {
  final AdjustmentModel  adjustment;
  final VoidCallback     onValidate;
  final ValueChanged<OperationStatus> onStatusChange;
  const _AdjustmentTile({required this.adjustment, required this.onValidate, required this.onStatusChange});

  @override
  Widget build(BuildContext context) {
    final canValidate = adjustment.status != OperationStatus.done && adjustment.status != OperationStatus.canceled;
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite, borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Padding(padding: const EdgeInsets.fromLTRB(14, 14, 14, 8), child: Row(children: [
          Container(width: 36, height: 36,
            decoration: BoxDecoration(color: AppTheme.accentOrange.withOpacity(0.1), borderRadius: BorderRadius.circular(10)),
            child: const Icon(Icons.tune_rounded, color: AppTheme.accentOrange, size: 18)),
          const SizedBox(width: 10),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(adjustment.reference, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
            Text(adjustment.warehouseName, style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
          ])),
          StatusBadge(adjustment.status),
        ])),
        // Lines summary
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14),
          child: Column(children: adjustment.lines.map((l) => Padding(
            padding: const EdgeInsets.symmetric(vertical: 2),
            child: Row(children: [
              Expanded(child: Text(l.productName, style: const TextStyle(fontSize: 12))),
              _diffChip(l.difference),
            ]),
          )).toList()),
        ),
        Padding(padding: const EdgeInsets.symmetric(horizontal: 14), child: Wrap(spacing: 8, children: [
          _chip(Icons.calendar_today_rounded, DateFormat('MMM d, y').format(adjustment.date)),
          _chip(Icons.list_rounded, '${adjustment.lines.length} lines'),
        ])),
        Padding(padding: const EdgeInsets.fromLTRB(14, 8, 14, 12), child: Row(children: [
          Expanded(child: DropdownButtonHideUnderline(child: Container(
            height: 32, padding: const EdgeInsets.symmetric(horizontal: 10),
            decoration: BoxDecoration(border: Border.all(color: AppTheme.borderColor), borderRadius: BorderRadius.circular(8)),
            child: DropdownButton<OperationStatus>(
              value: adjustment.status, isDense: true, isExpanded: true,
              style: const TextStyle(fontSize: 12, color: AppTheme.textPrimary),
              items: OperationStatus.values.map((s) => DropdownMenuItem(
                value: s, child: Text(s.label, style: TextStyle(color: s.color, fontSize: 12, fontWeight: FontWeight.w600)),
              )).toList(),
              onChanged: canValidate ? (s) { if (s != null) onStatusChange(s); } : null,
            ),
          ))),
          const SizedBox(width: 8),
          if (canValidate)
            ElevatedButton.icon(
              onPressed: onValidate,
              icon: const Icon(Icons.check_rounded, size: 14),
              label: const Text('Apply'),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.accentOrange,
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
              ),
            ),
        ])),
      ]),
    );
  }

  Widget _diffChip(double diff) {
    final color = diff > 0 ? AppTheme.accentGreen : diff < 0 ? AppTheme.accentRed : AppTheme.textSecondary;
    final sign  = diff > 0 ? '+' : '';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: BoxDecoration(color: color.withOpacity(0.1), borderRadius: BorderRadius.circular(4)),
      child: Text('$sign${diff.toStringAsFixed(0)}', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: color)),
    );
  }

  Widget _chip(IconData icon, String label) => Row(mainAxisSize: MainAxisSize.min, children: [
    Icon(icon, size: 12, color: AppTheme.textSecondary),
    const SizedBox(width: 3),
    Text(label, style: const TextStyle(fontSize: 11, color: AppTheme.textSecondary)),
  ]);
}
