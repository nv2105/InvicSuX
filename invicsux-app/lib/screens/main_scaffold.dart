/// Root scaffold: houses the drawer, app bar, and all destination screens.
import 'package:flutter/material.dart';
import '../widgets/app_drawer.dart';
import '../theme/app_theme.dart';
import 'dashboard/dashboard_screen.dart';
import 'products/products_screen.dart';
import 'operations/receipts_screen.dart';
import 'operations/deliveries_screen.dart';
import 'operations/transfers_screen.dart';
import 'operations/adjustments_screen.dart';
import 'operations/move_history_screen.dart';
import 'settings/settings_screen.dart';
import 'profile/profile_screen.dart';

class MainScaffold extends StatefulWidget {
  const MainScaffold({super.key});

  @override
  State<MainScaffold> createState() => _MainScaffoldState();
}

class _MainScaffoldState extends State<MainScaffold> {
  DrawerDestination _dest = DrawerDestination.dashboard;

  void _navigate(DrawerDestination d) => setState(() => _dest = d);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      drawer: AppDrawer(current: _dest, onSelect: _navigate),
      // Each screen manages its own AppBar so we use a bare Scaffold body
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    switch (_dest) {
      case DrawerDestination.dashboard:
        return DashboardScreen(onNavigate: _navigate);
      case DrawerDestination.products:
        return const ProductsScreen();
      case DrawerDestination.receipts:
        return const ReceiptsScreen();
      case DrawerDestination.deliveries:
        return const DeliveriesScreen();
      case DrawerDestination.transfers:
        return const TransfersScreen();
      case DrawerDestination.adjustments:
        return const AdjustmentsScreen();
      case DrawerDestination.moveHistory:
        return const MoveHistoryScreen();
      case DrawerDestination.warehouses:
        return const SettingsScreen();
      case DrawerDestination.profile:
        return const ProfileScreen();
    }
  }
}
