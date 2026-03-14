/// Profile screen: view/edit name, view account info, logout.
import 'package:flutter/material.dart';
import 'package:invicsux/screens/main_scaffold.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/auth_provider.dart';
import '../../providers/inventory_provider.dart';
import '../../theme/app_theme.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  bool _editing = false;
  final _nameCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    final user = context.read<AuthProvider>().currentUser;
    _nameCtrl.text = user?.name ?? '';
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final inv = context.watch<InventoryProvider>();
    final user = auth.currentUser;
    if (user == null) return const SizedBox.shrink();

    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(
        leading: Builder(
            builder: (ctx) => IconButton(
                  icon: const Icon(Icons.menu_rounded),
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) => const MainScaffold(),
                      ),
                    );
                  },
                )),
        title: const Text('Profile'),
        actions: [
          TextButton(
            onPressed: () {
              if (_editing) {
                if (_nameCtrl.text.trim().isNotEmpty) {
                  auth.updateProfile(_nameCtrl.text.trim());
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
                      content: Text('Profile updated.'),
                      backgroundColor: AppTheme.accentGreen));
                }
              }
              setState(() => _editing = !_editing);
            },
            child: Text(_editing ? 'Save' : 'Edit',
                style: const TextStyle(
                    fontWeight: FontWeight.w600, color: AppTheme.primaryBlue)),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildAvatarCard(user.name),
          const SizedBox(height: 16),
          _buildInfoCard(user),
          const SizedBox(height: 16),
          _buildStatsCard(inv),
          const SizedBox(height: 16),
          _buildAppCard(),
          const SizedBox(height: 24),
          _buildLogoutButton(context, auth),
          const SizedBox(height: 8),
        ],
      ),
    );
  }

  // ── Avatar ─────────────────────────────────────────────────────────────────
  Widget _buildAvatarCard(String name) => Container(
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            colors: [AppTheme.primaryNavy, AppTheme.primaryBlue],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Row(children: [
          CircleAvatar(
            radius: 32,
            backgroundColor: Colors.white.withOpacity(0.2),
            child: Text(
              name.isNotEmpty ? name[0].toUpperCase() : 'U',
              style: const TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.w800,
                  fontSize: 28),
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                if (_editing)
                  TextField(
                    controller: _nameCtrl,
                    style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w700,
                        fontSize: 18),
                    decoration: InputDecoration(
                      filled: true,
                      fillColor: Colors.white.withOpacity(0.15),
                      contentPadding: const EdgeInsets.symmetric(
                          horizontal: 12, vertical: 8),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(8),
                        borderSide:
                            BorderSide(color: Colors.white.withOpacity(0.3)),
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(8),
                        borderSide:
                            BorderSide(color: Colors.white.withOpacity(0.3)),
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(8),
                        borderSide: const BorderSide(color: Colors.white),
                      ),
                      hintStyle:
                          TextStyle(color: Colors.white.withOpacity(0.7)),
                    ),
                  )
                else
                  Text(name,
                      style: const TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.w700,
                          fontSize: 20)),
                const SizedBox(height: 4),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(5),
                  ),
                  child: Text('Admin',
                      style: TextStyle(
                          fontSize: 11,
                          color: Colors.white.withOpacity(0.9),
                          fontWeight: FontWeight.w600)),
                ),
              ])),
        ]),
      );

  // ── Info ───────────────────────────────────────────────────────────────────
  Widget _buildInfoCard(dynamic user) => _Card(
        title: 'Account Information',
        children: [
          _infoRow(Icons.email_outlined, 'Email', user.email),
          _infoRow(Icons.badge_outlined, 'Role', user.role),
          _infoRow(Icons.calendar_today_rounded, 'Member since',
              DateFormat('MMMM d, yyyy').format(user.createdAt)),
        ],
      );

  // ── Stats ──────────────────────────────────────────────────────────────────
  Widget _buildStatsCard(InventoryProvider inv) => _Card(
        title: 'Inventory Overview',
        children: [
          Row(children: [
            _statBox('Products', inv.totalProductsInStock.toString(),
                Icons.inventory_2_rounded, AppTheme.primaryBlue),
            const SizedBox(width: 10),
            _statBox('Warehouses', inv.warehouses.length.toString(),
                Icons.warehouse_rounded, AppTheme.accentGreen),
            const SizedBox(width: 10),
            _statBox('Movements', inv.moveHistory.length.toString(),
                Icons.history_rounded, AppTheme.accentOrange),
          ]),
        ],
      );

  // ── App Info ───────────────────────────────────────────────────────────────
  Widget _buildAppCard() => _Card(
        title: 'Application',
        children: [
          _infoRow(Icons.apps_rounded, 'App Name', 'InvicSuX'),
          _infoRow(Icons.tag_rounded, 'Version', '1.0.0 (Hackathon Build)'),
          _infoRow(
              Icons.storage_rounded, 'Data Mode', 'In-Memory (Frontend Only)'),
          _infoRow(Icons.color_lens_outlined, 'Theme', 'Light – Navy & Blue'),
        ],
      );

  // ── Logout ─────────────────────────────────────────────────────────────────
  Widget _buildLogoutButton(BuildContext context, AuthProvider auth) =>
      SizedBox(
        width: double.infinity,
        child: OutlinedButton.icon(
          onPressed: () {
            showDialog(
                context: context,
                builder: (_) => AlertDialog(
                      title: const Text('Sign Out'),
                      content: const Text('Are you sure you want to sign out?'),
                      actions: [
                        TextButton(
                            onPressed: () => Navigator.of(context).pop(),
                            child: const Text('Cancel')),
                        ElevatedButton(
                          onPressed: () {
                            Navigator.of(context).pop();
                            auth.logout();
                          },
                          style: ElevatedButton.styleFrom(
                              backgroundColor: AppTheme.accentRed),
                          child: const Text('Sign Out'),
                        ),
                      ],
                    ));
          },
          icon: const Icon(Icons.logout_rounded,
              color: AppTheme.accentRed, size: 18),
          label: const Text('Sign Out',
              style: TextStyle(
                  color: AppTheme.accentRed, fontWeight: FontWeight.w600)),
          style: OutlinedButton.styleFrom(
            side: const BorderSide(color: AppTheme.accentRed, width: 1.5),
            padding: const EdgeInsets.symmetric(vertical: 14),
          ),
        ),
      );

  // ── Helpers ────────────────────────────────────────────────────────────────
  Widget _infoRow(IconData icon, String label, String value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Row(children: [
          Icon(icon, size: 17, color: AppTheme.textSecondary),
          const SizedBox(width: 12),
          Expanded(
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                Text(label,
                    style: const TextStyle(
                        fontSize: 11,
                        color: AppTheme.textSecondary,
                        fontWeight: FontWeight.w500)),
                Text(value,
                    style: const TextStyle(
                        fontSize: 14, fontWeight: FontWeight.w600)),
              ])),
        ]),
      );

  Widget _statBox(String label, String value, IconData icon, Color color) =>
      Expanded(
        child: Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: color.withOpacity(0.07),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Column(children: [
            Icon(icon, size: 20, color: color),
            const SizedBox(height: 6),
            Text(value,
                style: TextStyle(
                    fontSize: 20, fontWeight: FontWeight.w800, color: color)),
            Text(label,
                style: const TextStyle(
                    fontSize: 11, color: AppTheme.textSecondary),
                textAlign: TextAlign.center),
          ]),
        ),
      );
}

// ─── Reusable Card ────────────────────────────────────────────────────────────
class _Card extends StatelessWidget {
  final String title;
  final List<Widget> children;
  const _Card({required this.title, required this.children});

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: AppTheme.surfaceWhite,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: AppTheme.borderColor),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title,
              style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textSecondary)),
          const SizedBox(height: 12),
          ...children,
        ]),
      );
}
