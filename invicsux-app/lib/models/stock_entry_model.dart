/// Represents the quantity of a specific product at a specific warehouse.
class StockEntry {
  final String productId;
  final String warehouseId;
  double quantity;

  StockEntry({
    required this.productId,
    required this.warehouseId,
    required this.quantity,
  });
}
