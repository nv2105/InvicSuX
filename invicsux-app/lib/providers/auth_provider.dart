/// Authentication state: sign-up, login, OTP reset, logout, profile update.
import 'dart:math';
import 'package:flutter/material.dart';
import '../models/user_model.dart';

class AuthProvider extends ChangeNotifier {
  // Simulated user "database"
  final List<UserModel> _users = [
    UserModel(
      id:        'u001',
      name:      'Admin User',
      email:     'admin@invicsux.com',
      password:  'admin123',
      role:      'Admin',
      createdAt: DateTime(2024, 1, 1),
    ),
  ];

  UserModel? _currentUser;
  String?   _pendingOtpEmail;
  String?   _generatedOtp;

  UserModel? get currentUser      => _currentUser;
  bool       get isAuthenticated  => _currentUser != null;
  String?    get pendingOtpEmail  => _pendingOtpEmail;

  // ─── Sign Up ─────────────────────────────────────────────────────────────
  /// Returns an error string or null on success.
  String? signUp(String name, String email, String password) {
    if (_users.any((u) => u.email.toLowerCase() == email.toLowerCase())) {
      return 'Email is already registered.';
    }
    final newUser = UserModel(
      id:        'u${DateTime.now().millisecondsSinceEpoch}',
      name:      name,
      email:     email,
      password:  password,
      role:      'Staff',
      createdAt: DateTime.now(),
    );
    _users.add(newUser);
    _currentUser = newUser;
    notifyListeners();
    return null;
  }

  // ─── Login ───────────────────────────────────────────────────────────────
  String? login(String email, String password) {
    try {
      final user = _users.firstWhere(
        (u) => u.email.toLowerCase() == email.toLowerCase(),
      );
      if (user.password != password) return 'Incorrect password.';
      _currentUser = user;
      notifyListeners();
      return null;
    } catch (_) {
      return 'No account found for that email.';
    }
  }

  // ─── Logout ──────────────────────────────────────────────────────────────
  void logout() {
    _currentUser = null;
    notifyListeners();
  }

  // ─── OTP Reset ───────────────────────────────────────────────────────────
  /// Generates a 4-digit OTP and returns it (displayed via SnackBar in UI).
  /// Returns null if email not found.
  String? generateOtp(String email) {
    final exists = _users.any((u) => u.email.toLowerCase() == email.toLowerCase());
    if (!exists) return null; // caller checks null
    _pendingOtpEmail = email;
    _generatedOtp = (1000 + Random().nextInt(9000)).toString();
    return _generatedOtp;
  }

  bool verifyOtp(String code) => code.trim() == _generatedOtp;

  String? resetPassword(String newPassword) {
    if (_pendingOtpEmail == null) return 'Session expired.';
    final idx = _users.indexWhere(
      (u) => u.email.toLowerCase() == _pendingOtpEmail!.toLowerCase(),
    );
    if (idx == -1) return 'User not found.';
    _users[idx] = _users[idx].copyWith(password: newPassword);
    _pendingOtpEmail = null;
    _generatedOtp    = null;
    notifyListeners();
    return null;
  }

  // ─── Profile Update ──────────────────────────────────────────────────────
  void updateProfile(String name) {
    if (_currentUser == null) return;
    final idx = _users.indexWhere((u) => u.id == _currentUser!.id);
    if (idx == -1) return;
    _users[idx]  = _users[idx].copyWith(name: name);
    _currentUser = _users[idx];
    notifyListeners();
  }
}
