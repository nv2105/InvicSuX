/// Warehouse / Settings screen: list warehouses, add new, edit existing.
import 'package:flutter/material.dart';
import 'package:invicsux/screens/main_scaffold.dart';
import 'package:provider/provider.dart';
import 'package:uuid/uuid.dart';
import '../../providers/inventory_provider.dart';
import '../../models/warehouse_model.dart';
import '../../theme/app_theme.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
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
        title: const Text('Warehouses'),
        actions: [
          IconButton(
            icon: const Icon(Icons.add_rounded),
            onPressed: () => _openForm(context),
            tooltip: 'Add Warehouse',
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openForm(context),
        tooltip: 'Add Warehouse',
        child: const Icon(Icons.add_rounded),
      ),
      body: inv.warehouses.isEmpty
          ? _empty()
          : ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: inv.warehouses.length + 1,
              itemBuilder: (_, i) {
                if (i == 0) return _header(inv.warehouses.length);
                final wh = inv.warehouses[i - 1];
                return _WarehouseCard(
                  warehouse: wh,
                  stockCount: inv.stockEntries
                      .where((e) => e.warehouseId == wh.id && e.quantity > 0)
                      .length,
                  onEdit: () => _openForm(context, warehouse: wh),
                );
              },
            ),
    );
  }

  Widget _header(int count) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Row(children: [
          const Icon(Icons.warehouse_rounded,
              size: 16, color: AppTheme.textSecondary),
          const SizedBox(width: 6),
          Text('$count warehouse${count != 1 ? 's' : ''}',
              style: const TextStyle(
                  fontSize: 13,
                  color: AppTheme.textSecondary,
                  fontWeight: FontWeight.w500)),
        ]),
      );

  void _openForm(BuildContext context, {WarehouseModel? warehouse}) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.surfaceWhite,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => ChangeNotifierProvider.value(
        value: context.read<InventoryProvider>(),
        child: _WarehouseFormSheet(warehouse: warehouse),
      ),
    );
  }

  Widget _empty() => Center(
          child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: const [
            Icon(Icons.warehouse_outlined,
                size: 56, color: AppTheme.borderColor),
            SizedBox(height: 14),
            Text('No warehouses yet',
                style: TextStyle(
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textSecondary)),
          ]));
}

// ─── Warehouse Card ───────────────────────────────────────────────────────────
class _WarehouseCard extends StatelessWidget {
  final WarehouseModel warehouse;
  final int stockCount;
  final VoidCallback onEdit;

  const _WarehouseCard(
      {required this.warehouse,
      required this.stockCount,
      required this.onEdit});

  @override
  Widget build(BuildContext context) {
    final typeColors = {
      'Main': (AppTheme.primaryBlue, const Color(0xFFEFF6FF)),
      'Secondary': (AppTheme.accentGreen, const Color(0xFFECFDF5)),
      'Transit': (AppTheme.accentOrange, const Color(0xFFFEF3C7)),
      'Virtual': (AppTheme.textSecondary, AppTheme.backgroundGray),
    };
    final colors = typeColors[warehouse.type] ??
        (AppTheme.textSecondary, AppTheme.backgroundGray);

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Row(children: [
        // Icon
        Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
              color: colors.$2, borderRadius: BorderRadius.circular(12)),
          child: Icon(Icons.warehouse_rounded, color: colors.$1, size: 22),
        ),
        const SizedBox(width: 14),
        // Info
        Expanded(
            child:
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Text(warehouse.name,
                style:
                    const TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
            const SizedBox(width: 8),
            _typeBadge(warehouse.type, colors.$1, colors.$2),
          ]),
          const SizedBox(height: 2),
          Text(warehouse.code,
              style: const TextStyle(
                  fontSize: 12,
                  color: AppTheme.textSecondary,
                  fontWeight: FontWeight.w600)),
          if (warehouse.address.isNotEmpty)
            Text(warehouse.address,
                style: const TextStyle(
                    fontSize: 12, color: AppTheme.textSecondary)),
          const SizedBox(height: 4),
          Row(children: [
            const Icon(Icons.inventory_2_rounded,
                size: 12, color: AppTheme.textSecondary),
            const SizedBox(width: 4),
            Text('$stockCount active product${stockCount != 1 ? 's' : ''}',
                style: const TextStyle(
                    fontSize: 12, color: AppTheme.textSecondary)),
          ]),
        ])),
        IconButton(
          icon: const Icon(Icons.edit_rounded,
              size: 18, color: AppTheme.textSecondary),
          onPressed: onEdit,
        ),
      ]),
    );
  }

  Widget _typeBadge(String type, Color color, Color bg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
        decoration:
            BoxDecoration(color: bg, borderRadius: BorderRadius.circular(5)),
        child: Text(type,
            style: TextStyle(
                fontSize: 10, fontWeight: FontWeight.w700, color: color)),
      );
}

// ─── Warehouse Form Sheet ─────────────────────────────────────────────────────
class _WarehouseFormSheet extends StatefulWidget {
  final WarehouseModel? warehouse;
  const _WarehouseFormSheet({this.warehouse});

  @override
  State<_WarehouseFormSheet> createState() => _WarehouseFormSheetState();
}

class _WarehouseFormSheetState extends State<_WarehouseFormSheet> {
  final _nameCtrl = TextEditingController();
  final _codeCtrl = TextEditingController();
  final _addressCtrl = TextEditingController();
  String _type = 'Main';
  bool _loading = false;

  bool get _isEdit => widget.warehouse != null;

  @override
  void initState() {
    super.initState();
    if (_isEdit) {
      _nameCtrl.text = widget.warehouse!.name;
      _codeCtrl.text = widget.warehouse!.code;
      _addressCtrl.text = widget.warehouse!.address;
      _type = widget.warehouse!.type;
    }
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _codeCtrl.dispose();
    _addressCtrl.dispose();
    super.dispose();
  }

  void _save() {
    if (_nameCtrl.text.trim().isEmpty || _codeCtrl.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Name and code are required.'),
          backgroundColor: AppTheme.accentRed));
      return;
    }
    setState(() => _loading = true);
    final inv = context.read<InventoryProvider>();
    if (_isEdit) {
      inv.updateWarehouse(widget.warehouse!.copyWith(
        name: _nameCtrl.text.trim(),
        code: _codeCtrl.text.trim().toUpperCase(),
        address: _addressCtrl.text.trim(),
        type: _type,
      ));
    } else {
      inv.addWarehouse(WarehouseModel(
        id: const Uuid().v4(),
        name: _nameCtrl.text.trim(),
        code: _codeCtrl.text.trim().toUpperCase(),
        address: _addressCtrl.text.trim(),
        type: _type,
      ));
    }
    Navigator.of(context).pop();
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(_isEdit ? 'Warehouse updated.' : 'Warehouse added.'),
      backgroundColor: AppTheme.accentGreen,
    ));
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(
          24, 20, 24, MediaQuery.of(context).viewInsets.bottom + 24),
      child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Handle
            Center(
                child: Container(
                    width: 40,
                    height: 4,
                    decoration: BoxDecoration(
                        color: AppTheme.borderColor,
                        borderRadius: BorderRadius.circular(2)))),
            const SizedBox(height: 16),
            Text(_isEdit ? 'Edit Warehouse' : 'New Warehouse',
                style:
                    const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            const SizedBox(height: 20),
            TextField(
                controller: _nameCtrl,
                decoration: const InputDecoration(
                    labelText: 'Warehouse Name *',
                    prefixIcon: Icon(Icons.warehouse_rounded, size: 18))),
            const SizedBox(height: 12),
            Row(children: [
              Expanded(
                  child: TextField(
                      controller: _codeCtrl,
                      textCapitalization: TextCapitalization.characters,
                      decoration: const InputDecoration(
                          labelText: 'Code *',
                          prefixIcon: Icon(Icons.qr_code_rounded, size: 18)))),
              const SizedBox(width: 12),
              Expanded(
                  child: DropdownButtonFormField<String>(
                value: _type,
                decoration: const InputDecoration(labelText: 'Type'),
                isExpanded: true,
                items: kWarehouseTypes
                    .map((t) => DropdownMenuItem(
                        value: t,
                        child: Text(t, style: const TextStyle(fontSize: 14))))
                    .toList(),
                onChanged: (v) => setState(() => _type = v!),
              )),
            ]),
            const SizedBox(height: 12),
            TextField(
                controller: _addressCtrl,
                decoration: const InputDecoration(
                    labelText: 'Address',
                    prefixIcon: Icon(Icons.location_on_outlined, size: 18))),
            const SizedBox(height: 20),
            SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: _loading ? null : _save,
                  child: _loading
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(
                              color: Colors.white, strokeWidth: 2))
                      : Text(_isEdit ? 'Save Changes' : 'Add Warehouse'),
                )),
          ]),
    );
  }
}
