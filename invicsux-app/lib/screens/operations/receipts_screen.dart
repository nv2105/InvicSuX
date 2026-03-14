/// Receipts (Incoming) list screen with search, status filter, and validate action.
import 'package:flutter/material.dart';
import 'package:invicsux/screens/main_scaffold.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/inventory_provider.dart';
import '../../providers/auth_provider.dart';
import '../../models/operation_models.dart';
import '../../theme/app_theme.dart';
import '../../widgets/status_badge.dart';
import 'receipt_form_screen.dart';

class ReceiptsScreen extends StatefulWidget {
  const ReceiptsScreen({super.key});

  @override
  State<ReceiptsScreen> createState() => _ReceiptsScreenState();
}

class _ReceiptsScreenState extends State<ReceiptsScreen> {
  final _searchCtrl = TextEditingController();
  String _q = '';
  OperationStatus? _statusFilter;

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
    final items = _filter(inv.receipts);

    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: _appBar(context),
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openForm(context),
        tooltip: 'New Receipt',
        child: const Icon(Icons.add_rounded),
      ),
      body: Column(children: [
        _searchBar(inv),
        Expanded(
            child: items.isEmpty
                ? _empty()
                : ListView.builder(
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 80),
                    itemCount: items.length,
                    itemBuilder: (_, i) => _ReceiptTile(
                      receipt: items[i],
                      onValidate: () => _validate(context, items[i].id),
                      onStatusChange: (s) => context
                          .read<InventoryProvider>()
                          .updateReceiptStatus(items[i].id, s),
                    ),
                  )),
      ]),
    );
  }

  AppBar _appBar(BuildContext context) => AppBar(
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
        title: const Text('Receipts'),
        actions: [
          IconButton(
              icon: const Icon(Icons.add_rounded),
              onPressed: () => _openForm(context)),
        ],
      );

  Widget _searchBar(InventoryProvider inv) => Container(
        color: AppTheme.surfaceWhite,
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
        child: Column(children: [
          TextField(
            controller: _searchCtrl,
            onChanged: (v) => setState(() => _q = v.toLowerCase()),
            decoration: InputDecoration(
              hintText: 'Search by reference or supplier…',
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
          _statusChips(),
        ]),
      );

  Widget _statusChips() => SizedBox(
        height: 30,
        child: ListView(scrollDirection: Axis.horizontal, children: [
          Padding(
            padding: const EdgeInsets.only(right: 6),
            child: FilterChip(
              label: const Text('All'),
              selected: _statusFilter == null,
              onSelected: (_) => setState(() => _statusFilter = null),
              selectedColor: AppTheme.primaryBlue,
              checkmarkColor: Colors.white,
              labelStyle: TextStyle(
                fontSize: 11,
                color: _statusFilter == null
                    ? Colors.white
                    : AppTheme.textSecondary,
              ),
            ),
          ),
          ...OperationStatus.values.map((s) => Padding(
                padding: const EdgeInsets.only(right: 6),
                child: FilterChip(
                  label: Text(s.label),
                  selected: _statusFilter == s,
                  onSelected: (_) => setState(
                      () => _statusFilter = _statusFilter == s ? null : s),
                  selectedColor: s.color,
                  checkmarkColor: Colors.white,
                  labelStyle: TextStyle(
                    fontSize: 11,
                    color: _statusFilter == s
                        ? Colors.white
                        : AppTheme.textSecondary,
                  ),
                ),
              )),
        ]),
      );

  List<ReceiptModel> _filter(List<ReceiptModel> list) => list.where((r) {
        final matchQ = _q.isEmpty ||
            r.reference.toLowerCase().contains(_q) ||
            r.supplierName.toLowerCase().contains(_q);
        final matchS = _statusFilter == null || r.status == _statusFilter;
        return matchQ && matchS;
      }).toList();

  void _openForm(BuildContext context) => Navigator.push(
      context, MaterialPageRoute(builder: (_) => const ReceiptFormScreen()));

  void _validate(BuildContext context, String id) {
    final user = context.read<AuthProvider>().currentUser;
    final err = context
        .read<InventoryProvider>()
        .validateReceipt(id, user?.name ?? 'Unknown');
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(err ?? 'Receipt validated – stock updated!'),
      backgroundColor: err == null ? AppTheme.accentGreen : AppTheme.accentRed,
    ));
  }

  Widget _empty() => Center(
          child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: const [
          Icon(Icons.move_to_inbox_outlined,
              size: 56, color: AppTheme.borderColor),
          SizedBox(height: 14),
          Text('No receipts yet',
              style: TextStyle(
                  fontWeight: FontWeight.w600, color: AppTheme.textSecondary)),
          SizedBox(height: 4),
          Text('Tap + to create a new receipt.',
              style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
        ],
      ));
}

// ─── Receipt Tile ─────────────────────────────────────────────────────────────
class _ReceiptTile extends StatelessWidget {
  final ReceiptModel receipt;
  final VoidCallback onValidate;
  final ValueChanged<OperationStatus> onStatusChange;

  const _ReceiptTile(
      {required this.receipt,
      required this.onValidate,
      required this.onStatusChange});

  @override
  Widget build(BuildContext context) {
    final canValidate = receipt.status != OperationStatus.done &&
        receipt.status != OperationStatus.canceled;
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        // ── Header ──
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 14, 14, 8),
          child: Row(children: [
            Container(
              width: 36,
              height: 36,
              decoration: BoxDecoration(
                color: AppTheme.accentGreen.withOpacity(0.1),
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.move_to_inbox_rounded,
                  color: AppTheme.accentGreen, size: 18),
            ),
            const SizedBox(width: 10),
            Expanded(
                child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                  Text(receipt.reference,
                      style: const TextStyle(
                          fontWeight: FontWeight.w700, fontSize: 14)),
                  Text(receipt.supplierName,
                      style: const TextStyle(
                          fontSize: 12, color: AppTheme.textSecondary)),
                ])),
            StatusBadge(receipt.status),
          ]),
        ),
        // ── Details ──
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14),
          child: Row(children: [
            _chip(Icons.warehouse_rounded, receipt.warehouseName),
            const SizedBox(width: 8),
            _chip(Icons.calendar_today_rounded,
                DateFormat('MMM d, y').format(receipt.scheduledDate)),
            const SizedBox(width: 8),
            _chip(Icons.list_rounded, '${receipt.lines.length} lines'),
          ]),
        ),
        // ── Actions ──
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 12),
          child: Row(children: [
            // Status dropdown
            Expanded(
                child: DropdownButtonHideUnderline(
                    child: Container(
              height: 32,
              padding: const EdgeInsets.symmetric(horizontal: 10),
              decoration: BoxDecoration(
                border: Border.all(color: AppTheme.borderColor),
                borderRadius: BorderRadius.circular(8),
              ),
              child: DropdownButton<OperationStatus>(
                value: receipt.status,
                isDense: true,
                isExpanded: true,
                style: const TextStyle(
                    fontSize: 12,
                    color: AppTheme.textPrimary,
                    fontWeight: FontWeight.w500),
                items: OperationStatus.values
                    .map((s) => DropdownMenuItem(
                          value: s,
                          child: Text(s.label,
                              style: TextStyle(
                                  color: s.color,
                                  fontSize: 12,
                                  fontWeight: FontWeight.w600)),
                        ))
                    .toList(),
                onChanged: canValidate
                    ? (s) {
                        if (s != null) onStatusChange(s);
                      }
                    : null,
              ),
            ))),
            const SizedBox(width: 8),
            if (canValidate)
              ElevatedButton.icon(
                onPressed: onValidate,
                icon: const Icon(Icons.check_rounded, size: 14),
                label: const Text('Validate'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.accentGreen,
                  padding:
                      const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  textStyle: const TextStyle(
                      fontSize: 12, fontWeight: FontWeight.w600),
                ),
              ),
          ]),
        ),
      ]),
    );
  }

  Widget _chip(IconData icon, String label) =>
      Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(icon, size: 12, color: AppTheme.textSecondary),
        const SizedBox(width: 3),
        Text(label,
            style:
                const TextStyle(fontSize: 11, color: AppTheme.textSecondary)),
      ]);
}
