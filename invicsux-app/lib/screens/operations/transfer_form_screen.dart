/// Internal Transfer creation form: source → destination warehouse, product lines.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/inventory_provider.dart';
import '../../models/operation_models.dart';
import '../../theme/app_theme.dart';

class TransferFormScreen extends StatefulWidget {
  const TransferFormScreen({super.key});

  @override
  State<TransferFormScreen> createState() => _TransferFormScreenState();
}

class _TransferFormScreenState extends State<TransferFormScreen> {
  final _formKey  = GlobalKey<FormState>();
  final _notesCtrl = TextEditingController();

  String?  _srcWhId;
  String?  _dstWhId;
  DateTime _scheduledDate = DateTime.now();
  final List<_TLineEntry> _lines = [];
  bool     _loading = false;

  @override
  void dispose() { _notesCtrl.dispose(); super.dispose(); }

  Future<void> _pickDate() async {
    final d = await showDatePicker(
      context: context, initialDate: _scheduledDate,
      firstDate: DateTime(2020), lastDate: DateTime(2030),
    );
    if (d != null) setState(() => _scheduledDate = d);
  }

  void _addLine() {
    final inv = context.read<InventoryProvider>();
    if (inv.products.isEmpty) return;
    setState(() => _lines.add(_TLineEntry(productId: inv.products.first.id)));
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    if (_srcWhId == null || _dstWhId == null) { _snack('Select both source and destination warehouses.', error: true); return; }
    if (_srcWhId == _dstWhId)                  { _snack('Source and destination must differ.', error: true); return; }
    if (_lines.isEmpty)                        { _snack('Add at least one product line.', error: true); return; }

    setState(() => _loading = true);
    await Future.delayed(const Duration(milliseconds: 300));
    if (!mounted) return;

    final inv    = context.read<InventoryProvider>();
    final srcWh  = inv.getWarehouse(_srcWhId!)!;
    final dstWh  = inv.getWarehouse(_dstWhId!)!;

    inv.createTransfer(
      srcWhId:    _srcWhId!,
      srcWhName:  srcWh.name,
      dstWhId:    _dstWhId!,
      dstWhName:  dstWh.name,
      scheduledDate: _scheduledDate,
      notes:      _notesCtrl.text.trim(),
      lines: _lines.map((l) {
        final product = inv.getProduct(l.productId)!;
        return TransferLine(
          productId:   l.productId,
          productName: product.name,
          qty:         l.qty,
        );
      }).toList(),
    );

    setState(() => _loading = false);
    if (mounted) {
      _snack('Transfer created!');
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
      appBar: AppBar(title: const Text('New Internal Transfer')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _section('Route', [
              DropdownButtonFormField<String>(
                value: _srcWhId,
                decoration: const InputDecoration(
                  labelText: 'Source Warehouse *',
                  prefixIcon: Icon(Icons.output_rounded, size: 18),
                ),
                isExpanded: true,
                items: inv.warehouses.map((w) => DropdownMenuItem(
                  value: w.id,
                  child: Text(w.name, style: const TextStyle(fontSize: 14)),
                )).toList(),
                onChanged: (v) => setState(() => _srcWhId = v),
                validator: (v) => v == null ? 'Required.' : null,
              ),
              const SizedBox(height: 10),
              Center(child: Container(
                width: 32, height: 32,
                decoration: BoxDecoration(
                  color: AppTheme.primaryBlue.withOpacity(0.1),
                  shape: BoxShape.circle,
                ),
                child: const Icon(Icons.arrow_downward_rounded, size: 16, color: AppTheme.primaryBlue),
              )),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                value: _dstWhId,
                decoration: const InputDecoration(
                  labelText: 'Destination Warehouse *',
                  prefixIcon: Icon(Icons.input_rounded, size: 18),
                ),
                isExpanded: true,
                items: inv.warehouses.map((w) => DropdownMenuItem(
                  value: w.id,
                  child: Text(w.name, style: const TextStyle(fontSize: 14)),
                )).toList(),
                onChanged: (v) => setState(() => _dstWhId = v),
                validator: (v) => v == null ? 'Required.' : null,
              ),
              const SizedBox(height: 14),
              GestureDetector(
                onTap: _pickDate,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
                  decoration: BoxDecoration(
                    color: AppTheme.surfaceWhite,
                    border: Border.all(color: AppTheme.borderColor),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Row(children: [
                    const Icon(Icons.calendar_today_rounded, size: 18, color: AppTheme.textSecondary),
                    const SizedBox(width: 10),
                    Expanded(child: Text('Scheduled: ${DateFormat('MMM d, yyyy').format(_scheduledDate)}')),
                    const Icon(Icons.arrow_drop_down_rounded, color: AppTheme.textSecondary),
                  ]),
                ),
              ),
            ]),
            const SizedBox(height: 12),
            // Available stock hint
            if (_srcWhId != null) _StockHint(warehouseId: _srcWhId!, inv: inv),
            const SizedBox(height: 12),
            _section('Product Lines', [
              if (_lines.isEmpty) Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(color: AppTheme.backgroundGray, borderRadius: BorderRadius.circular(8)),
                child: const Center(child: Text('No lines added yet.', style: TextStyle(color: AppTheme.textSecondary, fontSize: 13))),
              ),
              ..._lines.asMap().entries.map((e) => _TLineWidget(
                key: ValueKey(e.key),
                entry: e.value,
                products: inv.products,
                sourceWhId: _srcWhId,
                inv: inv,
                onRemove: () => setState(() => _lines.removeAt(e.key)),
                onChanged: () => setState(() {}),
              )),
              const SizedBox(height: 10),
              OutlinedButton.icon(
                onPressed: inv.products.isEmpty ? null : _addLine,
                icon: const Icon(Icons.add_rounded, size: 16),
                label: const Text('Add Product Line'),
              ),
            ]),
            const SizedBox(height: 12),
            _section('Notes', [
              TextFormField(
                controller: _notesCtrl, maxLines: 3,
                decoration: const InputDecoration(hintText: 'Optional notes…', border: OutlineInputBorder()),
              ),
            ]),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _loading ? null : _save,
                style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF7C3AED)),
                child: _loading
                    ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                    : const Text('Create Transfer'),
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
      Text(title.toUpperCase(), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.textSecondary, letterSpacing: 0.8)),
      const SizedBox(height: 8),
      Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(color: AppTheme.surfaceWhite, borderRadius: BorderRadius.circular(12), border: Border.all(color: AppTheme.borderColor)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: children),
      ),
    ],
  );
}

class _StockHint extends StatelessWidget {
  final String warehouseId;
  final InventoryProvider inv;
  const _StockHint({required this.warehouseId, required this.inv});

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: AppTheme.primaryBlue.withOpacity(0.05),
      borderRadius: BorderRadius.circular(10),
      border: Border.all(color: AppTheme.primaryBlue.withOpacity(0.15)),
    ),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text('Stock at ${inv.getWarehouse(warehouseId)?.name ?? "Source"}',
          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppTheme.primaryBlue)),
      const SizedBox(height: 6),
      Wrap(spacing: 8, runSpacing: 4, children: inv.products.map((p) {
        final qty = inv.getStock(p.id, warehouseId);
        if (qty == 0) return const SizedBox.shrink();
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
          decoration: BoxDecoration(color: AppTheme.surfaceWhite, borderRadius: BorderRadius.circular(6)),
          child: Text('${p.sku}: ${qty.toStringAsFixed(0)}',
              style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w500)),
        );
      }).toList()),
    ]),
  );
}

class _TLineEntry {
  String productId;
  double qty;
  _TLineEntry({required this.productId, this.qty = 1});
}

class _TLineWidget extends StatefulWidget {
  final _TLineEntry   entry;
  final List<dynamic> products;
  final String?       sourceWhId;
  final InventoryProvider inv;
  final VoidCallback  onRemove;
  final VoidCallback  onChanged;

  const _TLineWidget({super.key, required this.entry, required this.products,
      required this.sourceWhId, required this.inv, required this.onRemove, required this.onChanged});

  @override
  State<_TLineWidget> createState() => _TLineWidgetState();
}

class _TLineWidgetState extends State<_TLineWidget> {
  late TextEditingController _qtyCtrl;

  @override
  void initState() {
    super.initState();
    _qtyCtrl = TextEditingController(text: widget.entry.qty.toStringAsFixed(0));
  }

  @override
  void dispose() { _qtyCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final avail = widget.sourceWhId != null
        ? widget.inv.getStock(widget.entry.productId, widget.sourceWhId!)
        : null;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.backgroundGray, borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Row(children: [
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          DropdownButtonFormField<String>(
            value: widget.entry.productId,
            decoration: const InputDecoration(labelText: 'Product', isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 10)),
            isExpanded: true,
            items: widget.products.map<DropdownMenuItem<String>>((p) => DropdownMenuItem(
              value: p.id as String,
              child: Text(p.name as String, style: const TextStyle(fontSize: 13), overflow: TextOverflow.ellipsis),
            )).toList(),
            onChanged: (v) { if (v != null) { setState(() => widget.entry.productId = v); widget.onChanged(); } },
          ),
          if (avail != null)
            Padding(padding: const EdgeInsets.only(top: 4),
              child: Text('Available: ${avail.toStringAsFixed(0)}',
                  style: TextStyle(fontSize: 11, color: avail == 0 ? AppTheme.accentRed : AppTheme.accentGreen, fontWeight: FontWeight.w600))),
        ])),
        const SizedBox(width: 8),
        SizedBox(width: 90, child: TextFormField(
          controller: _qtyCtrl, keyboardType: TextInputType.number,
          decoration: const InputDecoration(labelText: 'Qty', isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 10)),
          onChanged: (v) { widget.entry.qty = double.tryParse(v) ?? 0; widget.onChanged(); },
        )),
        const SizedBox(width: 4),
        IconButton(
          icon: const Icon(Icons.delete_outline_rounded, color: AppTheme.accentRed, size: 20),
          onPressed: widget.onRemove, padding: EdgeInsets.zero, constraints: const BoxConstraints(),
        ),
      ]),
    );
  }
}
