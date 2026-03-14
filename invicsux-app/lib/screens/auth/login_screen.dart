/// Login screen with email/password + navigation to Sign Up and OTP Reset.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../theme/app_theme.dart';
import 'signup_screen.dart';
import 'forgot_password_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey  = GlobalKey<FormState>();
  final _emailCtrl= TextEditingController();
  final _passCtrl = TextEditingController();
  bool _obscure   = true;
  bool _loading   = false;

  @override
  void dispose() {
    _emailCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    await Future.delayed(const Duration(milliseconds: 500)); // simulate network
    if (!mounted) return;
    final err = context.read<AuthProvider>().login(
      _emailCtrl.text.trim(),
      _passCtrl.text,
    );
    setState(() => _loading = false);
    if (err != null && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(err), backgroundColor: AppTheme.accentRed),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 16),
              _buildLogo(),
              const SizedBox(height: 36),
              _buildHeadline(),
              const SizedBox(height: 32),
              _buildForm(),
              const SizedBox(height: 8),
              _buildForgotPassword(),
              const SizedBox(height: 24),
              _buildLoginButton(),
              const SizedBox(height: 24),
              _buildSignUpLink(),
              const SizedBox(height: 16),
              _buildDemoHint(),
            ],
          ),
        ),
      ),
    );
  }

  // ── Subwidgets ─────────────────────────────────────────────────────────────

  Widget _buildLogo() => Row(children: [
    Container(
      width: 44, height: 44,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [AppTheme.primaryNavy, AppTheme.primaryBlue],
          begin: Alignment.topLeft, end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(12),
      ),
      child: const Icon(Icons.inventory_rounded, color: Colors.white, size: 24),
    ),
    const SizedBox(width: 12),
    const Text(
      'InvicSuX',
      style: TextStyle(
        fontSize: 22, fontWeight: FontWeight.w800,
        color: AppTheme.primaryNavy, letterSpacing: -0.5,
      ),
    ),
  ]);

  Widget _buildHeadline() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: const [
      Text('Welcome back', style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800, color: AppTheme.textPrimary)),
      SizedBox(height: 6),
      Text('Sign in to manage your inventory', style: TextStyle(fontSize: 14, color: AppTheme.textSecondary)),
    ],
  );

  Widget _buildForm() => Form(
    key: _formKey,
    child: Column(children: [
      // Email
      TextFormField(
        controller:   _emailCtrl,
        keyboardType: TextInputType.emailAddress,
        textInputAction: TextInputAction.next,
        decoration: const InputDecoration(
          labelText: 'Email address',
          prefixIcon: Icon(Icons.email_outlined, size: 18),
        ),
        validator: (v) {
          if (v == null || v.trim().isEmpty) return 'Please enter your email.';
          if (!v.contains('@')) return 'Enter a valid email.';
          return null;
        },
      ),
      const SizedBox(height: 14),
      // Password
      TextFormField(
        controller:   _passCtrl,
        obscureText:  _obscure,
        textInputAction: TextInputAction.done,
        onFieldSubmitted: (_) => _submit(),
        decoration: InputDecoration(
          labelText: 'Password',
          prefixIcon: const Icon(Icons.lock_outline_rounded, size: 18),
          suffixIcon: IconButton(
            icon: Icon(_obscure ? Icons.visibility_off_outlined : Icons.visibility_outlined, size: 18),
            onPressed: () => setState(() => _obscure = !_obscure),
          ),
        ),
        validator: (v) {
          if (v == null || v.isEmpty) return 'Please enter your password.';
          return null;
        },
      ),
    ]),
  );

  Widget _buildForgotPassword() => Align(
    alignment: Alignment.centerRight,
    child: TextButton(
      onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ForgotPasswordScreen())),
      child: const Text('Forgot password?'),
    ),
  );

  Widget _buildLoginButton() => SizedBox(
    width: double.infinity,
    child: ElevatedButton(
      onPressed: _loading ? null : _submit,
      child: _loading
          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
          : const Text('Sign In'),
    ),
  );

  Widget _buildSignUpLink() => Row(
    mainAxisAlignment: MainAxisAlignment.center,
    children: [
      const Text("Don't have an account?", style: TextStyle(color: AppTheme.textSecondary, fontSize: 14)),
      TextButton(
        onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SignUpScreen())),
        child: const Text('Sign Up'),
      ),
    ],
  );

  Widget _buildDemoHint() => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(
      color: AppTheme.primaryBlue.withOpacity(0.06),
      borderRadius: BorderRadius.circular(10),
      border: Border.all(color: AppTheme.primaryBlue.withOpacity(0.15)),
    ),
    child: Row(children: [
      Icon(Icons.info_outline_rounded, size: 16, color: AppTheme.primaryBlue),
      const SizedBox(width: 8),
      Expanded(
        child: Text(
          'Demo: admin@invicsux.com / admin123',
          style: TextStyle(fontSize: 12, color: AppTheme.primaryBlue, fontWeight: FontWeight.w500),
        ),
      ),
    ]),
  );
}
