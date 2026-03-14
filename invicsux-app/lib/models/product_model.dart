/// Product domain model + constant reference lists.
class ProductModel {
  final String id;
  String name;
  String sku;
  String category;
  String unitOfMeasure;
  int lowStockThreshold;
  final DateTime createdAt;

  ProductModel({
    required this.id,
    required this.name,
    required this.sku,
    required this.category,
    required this.unitOfMeasure,
    this.lowStockThreshold = 10,
    required this.createdAt,
  });

  ProductModel copyWith({
    String? name,
    String? sku,
    String? category,
    String? unitOfMeasure,
    int? lowStockThreshold,
  }) =>
      ProductModel(
        id:                id,
        name:              name              ?? this.name,
        sku:               sku               ?? this.sku,
        category:          category          ?? this.category,
        unitOfMeasure:     unitOfMeasure     ?? this.unitOfMeasure,
        lowStockThreshold: lowStockThreshold ?? this.lowStockThreshold,
        createdAt:         createdAt,
      );
}

const List<String> kProductCategories = [
  'Electronics',
  'Raw Materials',
  'Finished Goods',
  'Consumables',
  'Packaging',
  'Spare Parts',
  'Food & Beverage',
  'Chemicals',
  'Office Supplies',
  'Other',
];

const List<String> kUnitsOfMeasure = [
  'Units',
  'Kg',
  'Grams',
  'Liters',
  'Meters',
  'Boxes',
  'Pallets',
  'Dozens',
  'Pairs',
  'Sets',
];
