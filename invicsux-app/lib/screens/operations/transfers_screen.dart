/// Internal Transfers list screen.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/inventory_provider.dart';
import '../../providers/auth_provider.dart';
import '../../models/operation_models.dart';
import '../../theme/app_theme.dart';
import '../../widgets/status_badge.dart';
import 'transfer_form_screen.dart';

class TransfersScreen extends StatefulWidget {
  const TransfersScreen({super.key});

  @override
  State<TransfersScreen> createState() => _TransfersScreenState();
}

class _TransfersScreenState extends State<TransfersScreen> {
  final _searchCtrl    = TextEditingController();
  String           _q  = '';
  OperationStatus? _statusFilter;

  @override
  void dispose() { _searchCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final inv   = context.watch<InventoryProvider>();
    final items = _filter(inv.transfers);

    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(
        leading: Builder(builder: (ctx) => IconButton(icon: const Icon(Icons.menu_rounded), onPressed: () => Scaffold.of(ctx).openDrawer())),
        title: const Text('Internal Transfers'),
        actions: [IconButton(icon: const Icon(Icons.add_rounded), onPressed: () => _openForm(context))],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openForm(context),
        tooltip: 'New Transfer',
        child: const Icon(Icons.add_rounded),
      ),
      body: Column(children: [
        _searchAndFilter(),
        Expanded(child: items.isEmpty ? _empty() : ListView.builder(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 80),
          itemCount: items.length,
          itemBuilder: (_, i) => _TransferTile(
            transfer: items[i],
            onValidate: () => _validate(context, items[i].id),
            onStatusChange: (s) => context.read<InventoryProvider>().updateTransferStatus(items[i].id, s),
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
        onChanged: (v) => setState(() => _q = v.toLowerCase()),
        decoration: InputDecoration(
          hintText: 'Search transfers…',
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

  List<TransferModel> _filter(List<TransferModel> list) => list.where((t) {
    final matchQ = _q.isEmpty || t.reference.toLowerCase().contains(_q);
    final matchS = _statusFilter == null || t.status == _statusFilter;
    return matchQ && matchS;
  }).toList();

  void _openForm(BuildContext ctx) =>
      Navigator.push(ctx, MaterialPageRoute(builder: (_) => const TransferFormScreen()));

  void _validate(BuildContext context, String id) {
    final user = context.read<AuthProvider>().currentUser;
    final err  = context.read<InventoryProvider>().validateTransfer(id, user?.name ?? 'Unknown');
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(err ?? 'Transfer completed – stock moved!'),
      backgroundColor: err == null ? AppTheme.accentGreen : AppTheme.accentRed,
    ));
  }

  Widget _empty() => Center(child: Column(mainAxisAlignment: MainAxisAlignment.center, children: const [
    Icon(Icons.swap_horiz_outlined, size: 56, color: AppTheme.borderColor),
    SizedBox(height: 14),
    Text('No transfers yet', style: TextStyle(fontWeight: FontWeight.w600, color: AppTheme.textSecondary)),
    SizedBox(height: 4),
    Text('Tap + to create a new transfer.', style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
  ]));
}

// ─── Transfer Tile ────────────────────────────────────────────────────────────
class _TransferTile extends StatelessWidget {
  final TransferModel    transfer;
  final VoidCallback     onValidate;
  final ValueChanged<OperationStatus> onStatusChange;
  const _TransferTile({required this.transfer, required this.onValidate, required this.onStatusChange});

  @override
  Widget build(BuildContext context) {
    final canValidate = transfer.status != OperationStatus.done && transfer.status != OperationStatus.canceled;
    const purple = Color(0xFF7C3AED);
    const purpleBg = Color(0xFFF5F3FF);

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Padding(padding: const EdgeInsets.fromLTRB(14, 14, 14, 8), child: Row(children: [
          Container(width: 36, height: 36,
            decoration: const BoxDecoration(color: purpleBg, borderRadius: BorderRadius.all(Radius.circular(10))),
            child: const Icon(Icons.swap_horiz_rounded, color: purple, size: 18)),
          const SizedBox(width: 10),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(transfer.reference, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
            Row(children: [
              const Icon(Icons.arrow_right_alt_rounded, size: 14, color: AppTheme.textSecondary),
              const SizedBox(width: 2),
              Expanded(child: Text(
                '${transfer.sourceWarehouseName} → ${transfer.destWarehouseName}',
                style: const TextStyle(fontSize: 11, color: AppTheme.textSecondary),
                overflow: TextOverflow.ellipsis,
              )),
            ]),
          ])),
          StatusBadge(transfer.status),
        ])),
        Padding(padding: const EdgeInsets.symmetric(horizontal: 14), child: Wrap(spacing: 8, children: [
          _chip(Icons.calendar_today_rounded, DateFormat('MMM d, y').format(transfer.scheduledDate)),
          _chip(Icons.list_rounded, '${transfer.lines.length} lines'),
        ])),
        Padding(padding: const EdgeInsets.fromLTRB(14, 8, 14, 12), child: Row(children: [
          Expanded(child: DropdownButtonHideUnderline(child: Container(
            height: 32, padding: const EdgeInsets.symmetric(horizontal: 10),
            decoration: BoxDecoration(border: Border.all(color: AppTheme.borderColor), borderRadius: BorderRadius.circular(8)),
            child: DropdownButton<OperationStatus>(
              value: transfer.status, isDense: true, isExpanded: true,
              style: const TextStyle(fontSize: 12, color: AppTheme.textPrimary),
              items: OperationStatus.values.map((s) => DropdownMenuItem(
                value: s,
                child: Text(s.label, style: TextStyle(color: s.color, fontSize: 12, fontWeight: FontWeight.w600)),
              )).toList(),
              onChanged: canValidate ? (s) { if (s != null) onStatusChange(s); } : null,
            ),
          ))),
          const SizedBox(width: 8),
          if (canValidate)
            ElevatedButton.icon(
              onPressed: onValidate,
              icon: const Icon(Icons.check_rounded, size: 14),
              label: const Text('Complete'),
              style: ElevatedButton.styleFrom(
                backgroundColor: purple,
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
              ),
            ),
        ])),
      ]),
    );
  }

  Widget _chip(IconData icon, String label) => Row(mainAxisSize: MainAxisSize.min, children: [
    Icon(icon, size: 12, color: AppTheme.textSecondary),
    const SizedBox(width: 3),
    Text(label, style: const TextStyle(fontSize: 11, color: AppTheme.textSecondary)),
  ]);
}
