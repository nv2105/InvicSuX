/// App-wide navigation drawer for InvicSuX.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';

/// Destinations exposed to the main scaffold.
enum DrawerDestination {
  dashboard,
  products,
  receipts,
  deliveries,
  transfers,
  adjustments,
  moveHistory,
  warehouses,
  profile,
}

extension DrawerDestinationExt on DrawerDestination {
  String get label {
    const map = {
      DrawerDestination.dashboard:   'Dashboard',
      DrawerDestination.products:    'Products',
      DrawerDestination.receipts:    'Receipts',
      DrawerDestination.deliveries:  'Delivery Orders',
      DrawerDestination.transfers:   'Internal Transfers',
      DrawerDestination.adjustments: 'Stock Adjustments',
      DrawerDestination.moveHistory: 'Move History',
      DrawerDestination.warehouses:  'Warehouses',
      DrawerDestination.profile:     'Profile',
    };
    return map[this]!;
  }

  IconData get icon {
    const map = {
      DrawerDestination.dashboard:   Icons.dashboard_rounded,
      DrawerDestination.products:    Icons.inventory_2_rounded,
      DrawerDestination.receipts:    Icons.move_to_inbox_rounded,
      DrawerDestination.deliveries:  Icons.outbox_rounded,
      DrawerDestination.transfers:   Icons.swap_horiz_rounded,
      DrawerDestination.adjustments: Icons.tune_rounded,
      DrawerDestination.moveHistory: Icons.history_rounded,
      DrawerDestination.warehouses:  Icons.warehouse_rounded,
      DrawerDestination.profile:     Icons.person_rounded,
    };
    return map[this]!;
  }
}

class AppDrawer extends StatelessWidget {
  final DrawerDestination current;
  final ValueChanged<DrawerDestination> onSelect;

  const AppDrawer({super.key, required this.current, required this.onSelect});

  @override
  Widget build(BuildContext context) {
    final auth = context.read<AuthProvider>();
    final user = auth.currentUser;

    return Drawer(
      backgroundColor: AppTheme.surfaceWhite,
      child: Column(
        children: [
          // ── Header ──
          _DrawerHeader(name: user?.name ?? '', email: user?.email ?? ''),

          // ── Nav Items ──
          Expanded(
            child: ListView(
              padding: const EdgeInsets.symmetric(vertical: 8),
              children: [
                _sectionLabel('Main'),
                _item(context, DrawerDestination.dashboard),
                _item(context, DrawerDestination.products),
                const SizedBox(height: 4),
                _sectionLabel('Operations'),
                _item(context, DrawerDestination.receipts),
                _item(context, DrawerDestination.deliveries),
                _item(context, DrawerDestination.transfers),
                _item(context, DrawerDestination.adjustments),
                _item(context, DrawerDestination.moveHistory),
                const SizedBox(height: 4),
                _sectionLabel('Settings'),
                _item(context, DrawerDestination.warehouses),
                _item(context, DrawerDestination.profile),
              ],
            ),
          ),

          // ── Logout ──
          const Divider(height: 1),
          ListTile(
            leading: const Icon(Icons.logout_rounded, color: AppTheme.accentRed, size: 20),
            title: const Text('Logout', style: TextStyle(color: AppTheme.accentRed, fontWeight: FontWeight.w600, fontSize: 14)),
            onTap: () {
              Navigator.of(context).pop();
              auth.logout();
            },
          ),
          const SizedBox(height: 8),
        ],
      ),
    );
  }

  Widget _sectionLabel(String label) => Padding(
    padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
    child: Text(
      label.toUpperCase(),
      style: const TextStyle(
        fontSize: 10, fontWeight: FontWeight.w700,
        color: AppTheme.textSecondary, letterSpacing: 1.2,
      ),
    ),
  );

  Widget _item(BuildContext context, DrawerDestination dest) {
    final selected = dest == current;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 1),
      child: ListTile(
        selected:    selected,
        selectedTileColor: AppTheme.primaryBlue.withOpacity(0.08),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        leading: Icon(
          dest.icon,
          size:  20,
          color: selected ? AppTheme.primaryBlue : AppTheme.textSecondary,
        ),
        title: Text(
          dest.label,
          style: TextStyle(
            fontSize: 14,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
            color: selected ? AppTheme.primaryBlue : AppTheme.textPrimary,
          ),
        ),
        onTap: () {
          Navigator.of(context).pop();
          onSelect(dest);
        },
      ),
    );
  }
}

// ─── Drawer Header ───────────────────────────────────────────────────────────
class _DrawerHeader extends StatelessWidget {
  final String name;
  final String email;
  const _DrawerHeader({required this.name, required this.email});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: EdgeInsets.fromLTRB(20, MediaQuery.of(context).padding.top + 20, 20, 20),
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [AppTheme.primaryNavy, AppTheme.primaryBlue],
          begin: Alignment.topLeft,
          end:   Alignment.bottomRight,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Logo
          Row(children: [
            Container(
              width: 36, height: 36,
              decoration: BoxDecoration(
                color: Colors.white.withOpacity(0.15),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(Icons.inventory_rounded, color: Colors.white, size: 20),
            ),
            const SizedBox(width: 10),
            const Text(
              'InvicSuX',
              style: TextStyle(
                color: Colors.white, fontSize: 18,
                fontWeight: FontWeight.w800, letterSpacing: -0.3,
              ),
            ),
          ]),
          const SizedBox(height: 20),
          // Avatar
          CircleAvatar(
            radius: 22,
            backgroundColor: Colors.white.withOpacity(0.2),
            child: Text(
              name.isNotEmpty ? name[0].toUpperCase() : 'U',
              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 18),
            ),
          ),
          const SizedBox(height: 8),
          Text(name, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 15)),
          Text(email, style: TextStyle(color: Colors.white.withOpacity(0.75), fontSize: 12)),
        ],
      ),
    );
  }
}
