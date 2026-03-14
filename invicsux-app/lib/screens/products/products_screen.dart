/// Products list: search, category filter, low-stock badges, stock per warehouse.
import 'package:flutter/material.dart';
import 'package:invicsux/screens/dashboard/dashboard_screen.dart';
import 'package:invicsux/screens/main_scaffold.dart';
import 'package:provider/provider.dart';
import '../../providers/inventory_provider.dart';
import '../../models/product_model.dart';
import '../../theme/app_theme.dart';
import '../../widgets/status_badge.dart';
import 'product_form_screen.dart';

class ProductsScreen extends StatefulWidget {
  const ProductsScreen({super.key});

  @override
  State<ProductsScreen> createState() => _ProductsScreenState();
}

class _ProductsScreenState extends State<ProductsScreen> {
  final _searchCtrl = TextEditingController();
  String _search = '';
  String? _catFilter;

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final inv = context.watch<InventoryProvider>();
    final filtered = _filterProducts(inv.products);

    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: _buildAppBar(context),
      floatingActionButton: FloatingActionButton(
        onPressed: () => _openForm(context),
        tooltip: 'Add Product',
        child: const Icon(Icons.add_rounded),
      ),
      body: Column(children: [
        _buildSearchAndFilter(inv),
        Expanded(
          child: filtered.isEmpty
              ? _emptyState()
              : ListView.builder(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 80),
                  itemCount: filtered.length,
                  itemBuilder: (_, i) => _ProductCard(
                    product: filtered[i],
                    inv: inv,
                    onEdit: () => _openForm(context, product: filtered[i]),
                  ),
                ),
        ),
      ]),
    );
  }

  AppBar _buildAppBar(BuildContext context) => AppBar(
        leading: Builder(
            builder: (ctx) => IconButton(
                  icon: const Icon(Icons.menu_rounded),
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) => const  MainScaffold(),
                      ),
                    );
                  },
                )),
        title: const Text('Products'),
        actions: [
          IconButton(
            icon: const Icon(Icons.add_rounded),
            onPressed: () => _openForm(context),
            tooltip: 'Add Product',
          ),
        ],
      );

  Widget _buildSearchAndFilter(InventoryProvider inv) {
    final categories = ['All', ...kProductCategories];
    return Container(
      color: AppTheme.surfaceWhite,
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
      child: Column(children: [
        // Search bar
        TextField(
          controller: _searchCtrl,
          onChanged: (v) => setState(() => _search = v.toLowerCase()),
          decoration: InputDecoration(
            hintText: 'Search products...',
            prefixIcon: const Icon(Icons.search_rounded, size: 18),
            suffixIcon: _search.isNotEmpty
                ? IconButton(
                    icon: const Icon(Icons.clear_rounded, size: 16),
                    onPressed: () {
                      _searchCtrl.clear();
                      setState(() => _search = '');
                    },
                  )
                : null,
          ),
        ),
        const SizedBox(height: 10),
        // Category chips
        SizedBox(
          height: 32,
          child: ListView(
            scrollDirection: Axis.horizontal,
            children: categories.map((c) {
              final selected =
                  (c == 'All' && _catFilter == null) || _catFilter == c;
              return Padding(
                padding: const EdgeInsets.only(right: 6),
                child: FilterChip(
                  label: Text(c),
                  selected: selected,
                  onSelected: (_) =>
                      setState(() => _catFilter = c == 'All' ? null : c),
                  selectedColor: AppTheme.primaryBlue,
                  checkmarkColor: Colors.white,
                  labelStyle: TextStyle(
                    fontSize: 11,
                    fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
                    color: selected ? Colors.white : AppTheme.textSecondary,
                  ),
                ),
              );
            }).toList(),
          ),
        ),
      ]),
    );
  }

  List<ProductModel> _filterProducts(List<ProductModel> products) {
    return products.where((p) {
      final matchSearch = _search.isEmpty ||
          p.name.toLowerCase().contains(_search) ||
          p.sku.toLowerCase().contains(_search);
      final matchCat = _catFilter == null || p.category == _catFilter;
      return matchSearch && matchCat;
    }).toList();
  }

  Widget _emptyState() => Center(
          child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: const [
          Icon(Icons.inventory_2_outlined,
              size: 56, color: AppTheme.borderColor),
          SizedBox(height: 14),
          Text('No products found',
              style: TextStyle(
                  fontWeight: FontWeight.w600, color: AppTheme.textSecondary)),
        ],
      ));

  void _openForm(BuildContext context, {ProductModel? product}) {
    Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ProductFormScreen(product: product),
        ));
  }
}

// ─── Product Card ─────────────────────────────────────────────────────────────
class _ProductCard extends StatelessWidget {
  final ProductModel product;
  final InventoryProvider inv;
  final VoidCallback onEdit;

  const _ProductCard(
      {required this.product, required this.inv, required this.onEdit});

  @override
  Widget build(BuildContext context) {
    final status = inv.getStockStatus(product.id);
    final totalStock = inv.getTotalStock(product.id);

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: AppTheme.surfaceWhite,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: status == StockStatus.outOfStock
              ? AppTheme.outStockRed.withOpacity(0.3)
              : status == StockStatus.lowStock
                  ? AppTheme.lowStockAmber.withOpacity(0.3)
                  : AppTheme.borderColor,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // ── Header ──
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 14, 8, 0),
            child: Row(children: [
              // Category icon
              Container(
                width: 38,
                height: 38,
                decoration: BoxDecoration(
                  color: AppTheme.primaryBlue.withOpacity(0.08),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.inventory_rounded,
                    color: AppTheme.primaryBlue, size: 18),
              ),
              const SizedBox(width: 10),
              Expanded(
                  child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(children: [
                    Expanded(
                        child: Text(product.name,
                            style: const TextStyle(
                                fontWeight: FontWeight.w600, fontSize: 14))),
                    StockHealthBadge(status),
                  ]),
                  Text('${product.sku}  ·  ${product.category}',
                      style: const TextStyle(
                          fontSize: 11, color: AppTheme.textSecondary)),
                ],
              )),
              IconButton(
                icon: const Icon(Icons.edit_rounded,
                    size: 18, color: AppTheme.textSecondary),
                onPressed: onEdit,
              ),
            ]),
          ),
          const SizedBox(height: 8),
          // ── Stock summary ──
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 0, 14, 6),
            child: Row(children: [
              _infoChip(
                  Icons.scale_rounded,
                  '${totalStock.toStringAsFixed(0)} ${product.unitOfMeasure}',
                  AppTheme.primaryBlue),
              const SizedBox(width: 8),
              _infoChip(Icons.warning_amber_rounded,
                  'Min: ${product.lowStockThreshold}', AppTheme.accentOrange),
            ]),
          ),
          // ── Per-warehouse breakdown ──
          _WarehouseBreakdown(product: product, inv: inv),
        ],
      ),
    );
  }

  Widget _infoChip(IconData icon, String label, Color color) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(
          color: color.withOpacity(0.08),
          borderRadius: BorderRadius.circular(6),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 11, color: color),
          const SizedBox(width: 4),
          Text(label,
              style: TextStyle(
                  fontSize: 11, fontWeight: FontWeight.w600, color: color)),
        ]),
      );
}

// ─── Warehouse Breakdown ──────────────────────────────────────────────────────
class _WarehouseBreakdown extends StatelessWidget {
  final ProductModel product;
  final InventoryProvider inv;
  const _WarehouseBreakdown({required this.product, required this.inv});

  @override
  Widget build(BuildContext context) {
    final entries = inv.warehouses
        .map((w) {
          final qty = inv.getStock(product.id, w.id);
          return (warehouse: w, qty: qty);
        })
        .where((e) => e.qty > 0 || inv.warehouses.length <= 3)
        .toList();

    if (entries.isEmpty) return const SizedBox.shrink();

    return Container(
      margin: const EdgeInsets.fromLTRB(14, 0, 14, 14),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: AppTheme.backgroundGray,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        children: entries
            .map((e) => Padding(
                  padding: const EdgeInsets.symmetric(vertical: 2),
                  child: Row(children: [
                    const Icon(Icons.warehouse_rounded,
                        size: 12, color: AppTheme.textSecondary),
                    const SizedBox(width: 6),
                    Expanded(
                        child: Text(e.warehouse.name,
                            style: const TextStyle(
                                fontSize: 11, color: AppTheme.textSecondary))),
                    Text(
                      '${e.qty.toStringAsFixed(0)} ${product.unitOfMeasure}',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: e.qty == 0
                            ? AppTheme.accentRed
                            : AppTheme.textPrimary,
                      ),
                    ),
                  ]),
                ))
            .toList(),
      ),
    );
  }
}
