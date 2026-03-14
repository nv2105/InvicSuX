/// Sign-up screen.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../theme/app_theme.dart';

class SignUpScreen extends StatefulWidget {
  const SignUpScreen({super.key});

  @override
  State<SignUpScreen> createState() => _SignUpScreenState();
}

class _SignUpScreenState extends State<SignUpScreen> {
  final _formKey   = GlobalKey<FormState>();
  final _nameCtrl  = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passCtrl  = TextEditingController();
  final _confCtrl  = TextEditingController();
  bool _obscureP   = true;
  bool _obscureC   = true;
  bool _loading    = false;

  @override
  void dispose() {
    _nameCtrl.dispose(); _emailCtrl.dispose();
    _passCtrl.dispose(); _confCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    await Future.delayed(const Duration(milliseconds: 500));
    if (!mounted) return;
    final err = context.read<AuthProvider>().signUp(
      _nameCtrl.text.trim(),
      _emailCtrl.text.trim(),
      _passCtrl.text,
    );
    setState(() => _loading = false);
    if (err != null && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(err), backgroundColor: AppTheme.accentRed),
      );
    }
    // On success AuthProvider sets currentUser → Navigator pops automatically
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(
        title: const Text('Create Account'),
        leading: BackButton(onPressed: () => Navigator.of(context).pop()),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Get started', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
              const SizedBox(height: 4),
              const Text('Create your InvicSuX account', style: TextStyle(color: AppTheme.textSecondary, fontSize: 14)),
              const SizedBox(height: 28),
              Form(
                key: _formKey,
                child: Column(children: [
                  _field(_nameCtrl,  'Full Name',    Icons.person_outline_rounded,     TextInputAction.next),
                  const SizedBox(height: 14),
                  _field(_emailCtrl, 'Email Address',Icons.email_outlined,             TextInputAction.next, keyboard: TextInputType.emailAddress, validator: _emailValidator),
                  const SizedBox(height: 14),
                  _passField(_passCtrl, 'Password',         _obscureP, () => setState(() => _obscureP = !_obscureP), TextInputAction.next),
                  const SizedBox(height: 14),
                  _passField(_confCtrl, 'Confirm Password', _obscureC, () => setState(() => _obscureC = !_obscureC), TextInputAction.done,
                    validator: (v) => v != _passCtrl.text ? 'Passwords do not match.' : null,
                  ),
                ]),
              ),
              const SizedBox(height: 28),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: _loading ? null : _submit,
                  child: _loading
                      ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                      : const Text('Create Account'),
                ),
              ),
              const SizedBox(height: 16),
              Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                const Text('Already have an account?', style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
                TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Sign In')),
              ]),
            ],
          ),
        ),
      ),
    );
  }

  Widget _field(
    TextEditingController ctrl,
    String label,
    IconData icon,
    TextInputAction action, {
    TextInputType? keyboard,
    String? Function(String?)? validator,
  }) =>
      TextFormField(
        controller:     ctrl,
        keyboardType:   keyboard,
        textInputAction:action,
        decoration: InputDecoration(
          labelText:  label,
          prefixIcon: Icon(icon, size: 18),
        ),
        validator: validator ?? (v) => (v == null || v.trim().isEmpty) ? 'Required field.' : null,
      );

  Widget _passField(
    TextEditingController ctrl,
    String label,
    bool obscure,
    VoidCallback toggle,
    TextInputAction action, {
    String? Function(String?)? validator,
  }) =>
      TextFormField(
        controller:     ctrl,
        obscureText:    obscure,
        textInputAction:action,
        decoration: InputDecoration(
          labelText:  label,
          prefixIcon: const Icon(Icons.lock_outline_rounded, size: 18),
          suffixIcon: IconButton(
            icon: Icon(obscure ? Icons.visibility_off_outlined : Icons.visibility_outlined, size: 18),
            onPressed: toggle,
          ),
        ),
        validator: validator ?? (v) {
          if (v == null || v.isEmpty) return 'Required field.';
          if (v.length < 6) return 'Minimum 6 characters.';
          return null;
        },
      );

  String? _emailValidator(String? v) {
    if (v == null || v.trim().isEmpty) return 'Required field.';
    if (!v.contains('@')) return 'Enter a valid email.';
    return null;
  }
}
