/// InvicSuX – Inventory Management System
/// Entry point: wires up Providers and routes between Auth and App shells.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'providers/auth_provider.dart';
import 'providers/inventory_provider.dart';
import 'screens/auth/login_screen.dart';
import 'screens/main_scaffold.dart';
import 'theme/app_theme.dart';

void main() {
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => InventoryProvider()),
      ],
      child: const InvicSuXApp(),
    ),
  );
}

class InvicSuXApp extends StatelessWidget {
  const InvicSuXApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'InvicSuX',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      // Reactively switch between auth and main shell
      home: Consumer<AuthProvider>(
        builder: (_, auth, __) =>
            auth.isAuthenticated ? const MainScaffold() : const LoginScreen(),
      ),
    );
  }
}
