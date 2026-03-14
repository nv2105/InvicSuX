/// Receipt creation form: supplier, warehouse, product lines, scheduled date.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/inventory_provider.dart';
import '../../models/operation_models.dart';
import '../../theme/app_theme.dart';

class ReceiptFormScreen extends StatefulWidget {
  const ReceiptFormScreen({super.key});

  @override
  State<ReceiptFormScreen> createState() => _ReceiptFormScreenState();
}

class _ReceiptFormScreenState extends State<ReceiptFormScreen> {
  final _formKey      = GlobalKey<FormState>();
  final _supplierCtrl = TextEditingController();
  final _notesCtrl    = TextEditingController();

  String?   _warehouseId;
  DateTime  _scheduledDate = DateTime.now();
  final List<_LineEntry> _lines = [];
  bool      _loading = false;

  @override
  void dispose() { _supplierCtrl.dispose(); _notesCtrl.dispose(); super.dispose(); }

  Future<void> _pickDate() async {
    final d = await showDatePicker(
      context:     context,
      initialDate: _scheduledDate,
      firstDate:   DateTime(2020),
      lastDate:    DateTime(2030),
    );
    if (d != null) setState(() => _scheduledDate = d);
  }

  void _addLine() {
    final inv = context.read<InventoryProvider>();
    if (inv.products.isEmpty) return;
    setState(() => _lines.add(_LineEntry(productId: inv.products.first.id)));
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    if (_warehouseId == null) { _snack('Please select a warehouse.', error: true); return; }
    if (_lines.isEmpty)       { _snack('Add at least one product line.', error: true); return; }

    setState(() => _loading = true);
    await Future.delayed(const Duration(milliseconds: 300));
    if (!mounted) return;

    final inv   = context.read<InventoryProvider>();
    final wh    = inv.getWarehouse(_warehouseId!)!;

    final rcptLines = _lines.map((l) {
      final product = inv.getProduct(l.productId)!;
      return ReceiptLine(
        productId:   l.productId,
        productName: product.name,
        demandQty:   l.demandQty,
        doneQty:     l.doneQty,
      );
    }).toList();

    inv.createReceipt(
      supplierName:  _supplierCtrl.text.trim(),
      warehouseId:   _warehouseId!,
      warehouseName: wh.name,
      lines:         rcptLines,
      scheduledDate: _scheduledDate,
      notes:         _notesCtrl.text.trim(),
    );

    setState(() => _loading = false);
    if (mounted) {
      _snack('Receipt created successfully!');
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
      appBar: AppBar(title: const Text('New Receipt')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _section('Supplier & Warehouse', [
              TextFormField(
                controller: _supplierCtrl,
                decoration: const InputDecoration(
                  labelText: 'Supplier Name *',
                  prefixIcon: Icon(Icons.business_rounded, size: 18),
                ),
                validator: (v) => v == null || v.trim().isEmpty ? 'Required.' : null,
              ),
              const SizedBox(height: 14),
              DropdownButtonFormField<String>(
                value:       _warehouseId,
                decoration: const InputDecoration(
                  labelText:  'Destination Warehouse *',
                  prefixIcon: Icon(Icons.warehouse_rounded, size: 18),
                ),
                isExpanded: true,
                items: inv.warehouses.map((w) => DropdownMenuItem(
                  value: w.id,
                  child: Text(w.name, style: const TextStyle(fontSize: 14)),
                )).toList(),
                onChanged: (v) => setState(() => _warehouseId = v),
                validator: (v) => v == null ? 'Please select a warehouse.' : null,
              ),
              const SizedBox(height: 14),
              // Scheduled date picker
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
                    Expanded(child: Text(
                      'Scheduled: ${DateFormat('MMM d, yyyy').format(_scheduledDate)}',
                      style: const TextStyle(fontSize: 14, color: AppTheme.textPrimary),
                    )),
                    const Icon(Icons.arrow_drop_down_rounded, color: AppTheme.textSecondary),
                  ]),
                ),
              ),
            ]),
            const SizedBox(height: 12),
            _section('Product Lines', [
              if (_lines.isEmpty)
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: AppTheme.backgroundGray,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppTheme.borderColor),
                  ),
                  child: const Center(child: Text('No lines added yet.', style: TextStyle(color: AppTheme.textSecondary, fontSize: 13))),
                ),
              ..._lines.asMap().entries.map((e) => _LineWidget(
                key:       ValueKey(e.key),
                entry:     e.value,
                products:  inv.products,
                onRemove:  () => setState(() => _lines.removeAt(e.key)),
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
                controller: _notesCtrl,
                maxLines:   3,
                decoration: const InputDecoration(
                  hintText: 'Optional notes…',
                  border: OutlineInputBorder(),
                ),
              ),
            ]),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _loading ? null : _save,
                child: _loading
                    ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                    : const Text('Create Receipt'),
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

// ─── Line Entry Data ──────────────────────────────────────────────────────────
class _LineEntry {
  String productId;
  double demandQty;
  double doneQty;
  _LineEntry({required this.productId, this.demandQty = 1, this.doneQty = 1});
}

// ─── Line Widget ──────────────────────────────────────────────────────────────
class _LineWidget extends StatefulWidget {
  final _LineEntry   entry;
  final List<dynamic> products;
  final VoidCallback onRemove;
  final VoidCallback onChanged;

  const _LineWidget({super.key, required this.entry, required this.products, required this.onRemove, required this.onChanged});

  @override
  State<_LineWidget> createState() => _LineWidgetState();
}

class _LineWidgetState extends State<_LineWidget> {
  late TextEditingController _demandCtrl;
  late TextEditingController _doneCtrl;

  @override
  void initState() {
    super.initState();
    _demandCtrl = TextEditingController(text: widget.entry.demandQty.toStringAsFixed(0));
    _doneCtrl   = TextEditingController(text: widget.entry.doneQty.toStringAsFixed(0));
  }

  @override
  void dispose() { _demandCtrl.dispose(); _doneCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.backgroundGray,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppTheme.borderColor),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(
            child: DropdownButtonFormField<String>(
              value:      widget.entry.productId,
              decoration: const InputDecoration(
                labelText: 'Product',
                isDense:   true,
                contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 10),
              ),
              isExpanded: true,
              items: widget.products.map<DropdownMenuItem<String>>((p) => DropdownMenuItem(
                value: p.id as String,
                child: Text(p.name as String, style: const TextStyle(fontSize: 13), overflow: TextOverflow.ellipsis),
              )).toList(),
              onChanged: (v) { if (v != null) { setState(() => widget.entry.productId = v); widget.onChanged(); } },
            ),
          ),
          const SizedBox(width: 8),
          IconButton(
            icon: const Icon(Icons.delete_outline_rounded, color: AppTheme.accentRed, size: 20),
            onPressed: widget.onRemove,
            padding: EdgeInsets.zero, constraints: const BoxConstraints(),
          ),
        ]),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(child: TextFormField(
            controller:  _demandCtrl,
            keyboardType:TextInputType.number,
            decoration: const InputDecoration(labelText: 'Demand Qty', isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 10)),
            onChanged: (v) { widget.entry.demandQty = double.tryParse(v) ?? 0; widget.onChanged(); },
          )),
          const SizedBox(width: 8),
          Expanded(child: TextFormField(
            controller:  _doneCtrl,
            keyboardType:TextInputType.number,
            decoration: const InputDecoration(labelText: 'Done Qty', isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 10)),
            onChanged: (v) { widget.entry.doneQty = double.tryParse(v) ?? 0; widget.onChanged(); },
          )),
        ]),
      ]),
    );
  }
}
