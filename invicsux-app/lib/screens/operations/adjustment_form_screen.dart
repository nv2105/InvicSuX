/// Stock Adjustment creation form: warehouse + physical count per product.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/inventory_provider.dart';
import '../../models/operation_models.dart';
import '../../models/product_model.dart';
import '../../theme/app_theme.dart';

class AdjustmentFormScreen extends StatefulWidget {
  const AdjustmentFormScreen({super.key});

  @override
  State<AdjustmentFormScreen> createState() => _AdjustmentFormScreenState();
}

class _AdjustmentFormScreenState extends State<AdjustmentFormScreen> {
  final _formKey   = GlobalKey<FormState>();
  final _notesCtrl = TextEditingController();
  String? _warehouseId;
  bool    _loading = false;

  /// productId → TextEditingController for physical count
  final Map<String, TextEditingController> _countCtrls = {};

  @override
  void dispose() {
    _notesCtrl.dispose();
    for (final c in _countCtrls.values) { c.dispose(); }
    super.dispose();
  }

  void _onWarehouseChanged(String? id, InventoryProvider inv) {
    if (id == null) return;
    for (final c in _countCtrls.values) { c.dispose(); }
    _countCtrls.clear();
    for (final p in inv.products) {
      final sysQty = inv.getStock(p.id, id);
      _countCtrls[p.id] = TextEditingController(text: sysQty.toStringAsFixed(0));
    }
    setState(() => _warehouseId = id);
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    if (_warehouseId == null) { _snack('Select a warehouse.', error: true); return; }

    setState(() => _loading = true);
    await Future.delayed(const Duration(milliseconds: 300));
    if (!mounted) return;

    final inv = context.read<InventoryProvider>();
    final wh  = inv.getWarehouse(_warehouseId!)!;

    // Build AdjustmentLine list – include all products for a full count sheet
    final lines = inv.products.map((p) {
      final sysQty  = inv.getStock(p.id, _warehouseId!);
      final physQty = double.tryParse(_countCtrls[p.id]?.text ?? '') ?? sysQty;
      return AdjustmentLine(
        productId:     p.id,
        productName:   p.name,
        systemQty:     sysQty,
        physicalCount: physQty,
      );
    }).toList();

    inv.createAdjustment(
      warehouseId:   _warehouseId!,
      warehouseName: wh.name,
      lines:         lines,
      notes:         _notesCtrl.text.trim(),
    );

    setState(() => _loading = false);
    if (mounted) {
      _snack('Adjustment created! Validate it to apply the counts.');
      Navigator.of(context).pop();
    }
  }

  void _snack(String msg, {bool error = false}) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(msg),
        backgroundColor: error ? AppTheme.accentRed : AppTheme.accentGreen,
      ));

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(title: const Text('New Stock Adjustment')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _section('Warehouse', [
              DropdownButtonFormField<String>(
                value: _warehouseId,
                decoration: const InputDecoration(
                  labelText: 'Warehouse *',
                  prefixIcon: Icon(Icons.warehouse_rounded, size: 18),
                ),
                isExpanded: true,
                items: inv.warehouses.map((w) => DropdownMenuItem(
                  value: w.id,
                  child: Text(w.name, style: const TextStyle(fontSize: 14)),
                )).toList(),
                onChanged: (v) => _onWarehouseChanged(v, inv),
                validator: (v) => v == null ? 'Required.' : null,
              ),
            ]),

            if (_warehouseId != null) ...[
              const SizedBox(height: 12),
              _section('Physical Count Sheet', [
                // Info banner
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.accentOrange.withOpacity(0.05),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppTheme.accentOrange.withOpacity(0.2)),
                  ),
                  child: Row(children: [
                    const Icon(Icons.info_outline_rounded, size: 14, color: AppTheme.accentOrange),
                    const SizedBox(width: 8),
                    const Expanded(child: Text(
                      'Enter the actual physical count. Differences auto-calculate.',
                      style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                    )),
                  ]),
                ),
                const SizedBox(height: 12),
                // Header row
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 4, vertical: 4),
                  child: Row(children: [
                    Expanded(flex: 3, child: Text('Product', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.textSecondary))),
                    Expanded(child: Text('System', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.textSecondary), textAlign: TextAlign.center)),
                    Expanded(child: Text('Physical', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.textSecondary), textAlign: TextAlign.center)),
                    Expanded(child: Text('Diff', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.textSecondary), textAlign: TextAlign.center)),
                  ]),
                ),
                const Divider(),
                ...inv.products.map((p) => _ProductCountRow(
                  product:    p,
                  systemQty:  inv.getStock(p.id, _warehouseId!),
                  controller: _countCtrls[p.id]!,
                  onChanged:  () => setState(() {}),
                )),
              ]),
            ],

            const SizedBox(height: 12),
            _section('Notes', [
              TextFormField(
                controller: _notesCtrl,
                maxLines:   3,
                decoration: const InputDecoration(
                  hintText: 'Reason for adjustment (e.g., "Physical stocktake Q1")…',
                  border: OutlineInputBorder(),
                ),
              ),
            ]),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _loading ? null : _save,
                style: ElevatedButton.styleFrom(backgroundColor: AppTheme.accentOrange),
                child: _loading
                    ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                    : const Text('Create Adjustment'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _section(String title, List<Widget> children) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title.toUpperCase(),
          style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.textSecondary, letterSpacing: 0.8)),
      const SizedBox(height: 8),
      Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: AppTheme.surfaceWhite,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: AppTheme.borderColor),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: children),
      ),
    ],
  );
}

// ─── Count Row ────────────────────────────────────────────────────────────────
class _ProductCountRow extends StatefulWidget {
  final ProductModel          product;
  final double                systemQty;
  final TextEditingController controller;
  final VoidCallback          onChanged;

  const _ProductCountRow({
    required this.product, required this.systemQty,
    required this.controller, required this.onChanged,
  });

  @override
  State<_ProductCountRow> createState() => _ProductCountRowState();
}

class _ProductCountRowState extends State<_ProductCountRow> {
  double get _physical => double.tryParse(widget.controller.text) ?? widget.systemQty;
  double get _diff     => _physical - widget.systemQty;

  @override
  Widget build(BuildContext context) {
    final diff      = _diff;
    final diffColor = diff > 0 ? AppTheme.accentGreen : diff < 0 ? AppTheme.accentRed : AppTheme.textSecondary;
    final sign      = diff > 0 ? '+' : '';

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(children: [
        // Product name
        Expanded(flex: 3, child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(widget.product.name,
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600), overflow: TextOverflow.ellipsis),
          Text(widget.product.sku,
              style: const TextStyle(fontSize: 10, color: AppTheme.textSecondary)),
        ])),
        // System qty
        Expanded(child: Text(widget.systemQty.toStringAsFixed(0),
            style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
            textAlign: TextAlign.center)),
        // Physical count input
        Expanded(child: TextFormField(
          controller:   widget.controller,
          keyboardType: TextInputType.number,
          textAlign:    TextAlign.center,
          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
          decoration: const InputDecoration(
            isDense: true,
            contentPadding: EdgeInsets.symmetric(horizontal: 6, vertical: 8),
          ),
          onChanged: (_) { setState(() {}); widget.onChanged(); },
        )),
        // Diff
        Expanded(child: Text(
          '$sign${diff.toStringAsFixed(0)}',
          style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: diffColor),
          textAlign: TextAlign.center,
        )),
      ]),
    );
  }
}
