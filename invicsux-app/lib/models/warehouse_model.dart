/// Warehouse / Location domain model.
class WarehouseModel {
  final String id;
  String name;
  String code;
  String address;
  String type; // Main | Secondary | Transit | Virtual

  WarehouseModel({
    required this.id,
    required this.name,
    required this.code,
    required this.address,
    required this.type,
  });

  WarehouseModel copyWith({
    String? name,
    String? code,
    String? address,
    String? type,
  }) =>
      WarehouseModel(
        id:      id,
        name:    name    ?? this.name,
        code:    code    ?? this.code,
        address: address ?? this.address,
        type:    type    ?? this.type,
      );
}

const List<String> kWarehouseTypes = ['Main', 'Secondary', 'Transit', 'Virtual'];
