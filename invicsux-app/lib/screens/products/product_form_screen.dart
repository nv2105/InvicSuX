/// Create / Edit product form.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:uuid/uuid.dart';
import '../../providers/inventory_provider.dart';
import '../../models/product_model.dart';
import '../../theme/app_theme.dart';

class ProductFormScreen extends StatefulWidget {
  final ProductModel? product; // null → create mode
  const ProductFormScreen({super.key, this.product});

  @override
  State<ProductFormScreen> createState() => _ProductFormScreenState();
}

class _ProductFormScreenState extends State<ProductFormScreen> {
  final _formKey       = GlobalKey<FormState>();
  final _nameCtrl      = TextEditingController();
  final _skuCtrl       = TextEditingController();
  final _thresholdCtrl = TextEditingController();
  final _initStockCtrl = TextEditingController();

  String  _category = kProductCategories.first;
  String  _uom      = kUnitsOfMeasure.first;
  String? _initWarehouseId;
  bool    _loading  = false;

  bool get _isEdit => widget.product != null;

  @override
  void initState() {
    super.initState();
    if (_isEdit) {
      final p = widget.product!;
      _nameCtrl.text      = p.name;
      _skuCtrl.text       = p.sku;
      _thresholdCtrl.text = p.lowStockThreshold.toString();
      _category           = p.category;
      _uom                = p.unitOfMeasure;
    } else {
      _thresholdCtrl.text = '10';
    }
  }

  @override
  void dispose() {
    _nameCtrl.dispose(); _skuCtrl.dispose();
    _thresholdCtrl.dispose(); _initStockCtrl.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    await Future.delayed(const Duration(milliseconds: 300));
    if (!mounted) return;

    final inv = context.read<InventoryProvider>();
    if (_isEdit) {
      final updated = widget.product!.copyWith(
        name:              _nameCtrl.text.trim(),
        sku:               _skuCtrl.text.trim().toUpperCase(),
        category:          _category,
        unitOfMeasure:     _uom,
        lowStockThreshold: int.tryParse(_thresholdCtrl.text) ?? 10,
      );
      inv.updateProduct(updated);
    } else {
      final product = ProductModel(
        id:               const Uuid().v4(),
        name:             _nameCtrl.text.trim(),
        sku:              _skuCtrl.text.trim().toUpperCase(),
        category:         _category,
        unitOfMeasure:    _uom,
        lowStockThreshold:int.tryParse(_thresholdCtrl.text) ?? 10,
        createdAt:        DateTime.now(),
      );
      final initStock = double.tryParse(_initStockCtrl.text) ?? 0;
      inv.addProduct(product, warehouseId: _initWarehouseId, initialStock: initStock);
    }

    setState(() => _loading = false);
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(_isEdit ? 'Product updated.' : 'Product created.'),
        backgroundColor: AppTheme.accentGreen,
      ));
      Navigator.of(context).pop();
    }
  }

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(
        title: Text(_isEdit ? 'Edit Product' : 'New Product'),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _card(title: 'Basic Information', children: [
              _formField(_nameCtrl, 'Product Name *', Icons.inventory_2_rounded,
                  validator: _required),
              const SizedBox(height: 14),
              _formField(_skuCtrl, 'SKU / Code *', Icons.qr_code_rounded,
                  validator: _required, hint: 'e.g. PROD-001', caps: true),
            ]),
            const SizedBox(height: 12),
            _card(title: 'Classification', children: [
              _dropdown<String>(
                label:    'Category',
                value:    _category,
                items:    kProductCategories,
                display:  (v) => v,
                onChanged:(v) => setState(() => _category = v!),
              ),
              const SizedBox(height: 14),
              _dropdown<String>(
                label:    'Unit of Measure',
                value:    _uom,
                items:    kUnitsOfMeasure,
                display:  (v) => v,
                onChanged:(v) => setState(() => _uom = v!),
              ),
              const SizedBox(height: 14),
              _formField(_thresholdCtrl, 'Low Stock Threshold', Icons.warning_amber_rounded,
                  keyboard: TextInputType.number,
                  hint: 'Quantity below which to alert',
                  validator: (v) => (int.tryParse(v ?? '') == null) ? 'Enter a number.' : null),
            ]),
            if (!_isEdit) ...[
              const SizedBox(height: 12),
              _card(title: 'Initial Stock (Optional)', children: [
                _dropdown<String>(
                  label:    'Warehouse',
                  value:    _initWarehouseId,
                  items:    inv.warehouses.map((w) => w.id).toList(),
                  display:  (v) => inv.getWarehouse(v!)?.name ?? v,
                  onChanged:(v) => setState(() => _initWarehouseId = v),
                  hint: 'Select warehouse (optional)',
                ),
                if (_initWarehouseId != null) ...[
                  const SizedBox(height: 14),
                  _formField(_initStockCtrl, 'Initial Quantity', Icons.add_box_rounded,
                      keyboard: TextInputType.number, hint: '0'),
                ],
              ]),
            ],
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _loading ? null : _save,
                child: _loading
                    ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                    : Text(_isEdit ? 'Save Changes' : 'Create Product'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ── Widget Helpers ────────────────────────────────────────────────────────

  Widget _card({required String title, required List<Widget> children}) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: AppTheme.textSecondary)),
      const SizedBox(height: 8),
      Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: AppTheme.surfaceWhite,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: AppTheme.borderColor),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: children),
      ),
    ],
  );

  Widget _formField(
    TextEditingController ctrl,
    String label,
    IconData icon, {
    TextInputType?         keyboard,
    String?                hint,
    bool                   caps = false,
    String? Function(String?)? validator,
  }) =>
      TextFormField(
        controller:      ctrl,
        keyboardType:    keyboard,
        textCapitalization: caps ? TextCapitalization.characters : TextCapitalization.words,
        decoration: InputDecoration(
          labelText:  label,
          hintText:   hint,
          prefixIcon: Icon(icon, size: 18),
        ),
        validator: validator,
      );

  Widget _dropdown<T>({
    required String  label,
    required T?      value,
    required List<T> items,
    required String  Function(T) display,
    required ValueChanged<T?> onChanged,
    String?          hint,
  }) =>
      DropdownButtonFormField<T>(
        value:     value,
        decoration: InputDecoration(labelText: label, hintText: hint),
        isExpanded: true,
        items: items.map((i) => DropdownMenuItem<T>(
          value: i,
          child: Text(display(i), style: const TextStyle(fontSize: 14)),
        )).toList(),
        onChanged: onChanged,
      );

  String? _required(String? v) =>
      (v == null || v.trim().isEmpty) ? 'This field is required.' : null;
}
