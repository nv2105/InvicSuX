# InvicSuX

# InvicSuX App

InvicSuX is a Flutter-based Inventory Management System designed to help businesses manage products, monitor stock levels, and organize warehouse inventory efficiently. The application focuses on simplicity, speed, and modern UI design to make inventory management easier for warehouse staff and inventory managers.

## Installation

Make sure you have **Flutter installed** on your system.

Use Flutter to install dependencies and run the project.

```bash
flutter pub get
```

# Run the application:
```bash
flutter run
```

# Usage
```
Navigator.push(
  context,
  MaterialPageRoute(builder: (context) => DashboardScreen()),
);

final inventoryProvider = Provider.of<InventoryProvider>(context);

inventoryProvider.products;
```
# The application allows users to:

Manage products
Track inventory levels
Monitor warehouse stock
Identify low stock items

# Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

Please make sure to test the application and update relevant code before submitting changes.