/// OTP-based password reset — fully simulated via dialogs and SnackBars.
/// Flow: Enter email → OTP shown in SnackBar → Enter OTP → Set new password.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../theme/app_theme.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  // Step 0 = enter email, 1 = verify OTP, 2 = set new password
  int _step = 0;

  final _emailCtrl   = TextEditingController();
  final _otpCtrl     = TextEditingController();
  final _newPassCtrl = TextEditingController();
  final _confCtrl    = TextEditingController();
  bool _obscure1     = true;
  bool _obscure2     = true;

  @override
  void dispose() {
    _emailCtrl.dispose(); _otpCtrl.dispose();
    _newPassCtrl.dispose(); _confCtrl.dispose();
    super.dispose();
  }

  // ── Step 1: Send OTP ──────────────────────────────────────────────────────
  void _sendOtp() {
    final email = _emailCtrl.text.trim();
    if (email.isEmpty || !email.contains('@')) {
      _snack('Please enter a valid email address.', error: true);
      return;
    }
    final otp = context.read<AuthProvider>().generateOtp(email);
    if (otp == null) {
      _snack('No account found for that email.', error: true);
      return;
    }
    // Simulate OTP delivery by showing it in a highlighted SnackBar
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        duration: const Duration(seconds: 15),
        backgroundColor: AppTheme.primaryNavy,
        content: Row(children: [
          const Icon(Icons.sms_rounded, color: Colors.white, size: 18),
          const SizedBox(width: 10),
          Expanded(
            child: RichText(
              text: TextSpan(
                style: const TextStyle(color: Colors.white, fontSize: 13),
                children: [
                  const TextSpan(text: 'Your OTP code: '),
                  TextSpan(
                    text: otp,
                    style: const TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 18,
                      letterSpacing: 4,
                      color: Color(0xFFBFDBFE),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ]),
      ),
    );
    setState(() => _step = 1);
  }

  // ── Step 2: Verify OTP ────────────────────────────────────────────────────
  void _verifyOtp() {
    final code = _otpCtrl.text.trim();
    if (code.length != 4) {
      _snack('Please enter the 4-digit OTP.', error: true);
      return;
    }
    final valid = context.read<AuthProvider>().verifyOtp(code);
    if (!valid) {
      _snack('Incorrect OTP. Please try again.', error: true);
      return;
    }
    setState(() => _step = 2);
  }

  // ── Step 3: Reset password ────────────────────────────────────────────────
  void _resetPassword() {
    final pw = _newPassCtrl.text;
    final cf = _confCtrl.text;
    if (pw.length < 6) {
      _snack('Password must be at least 6 characters.', error: true);
      return;
    }
    if (pw != cf) {
      _snack('Passwords do not match.', error: true);
      return;
    }
    final err = context.read<AuthProvider>().resetPassword(pw);
    if (err != null) {
      _snack(err, error: true);
      return;
    }
    _snack('Password reset successfully! Please log in.');
    Navigator.of(context).popUntil((r) => r.isFirst);
  }

  void _snack(String msg, {bool error = false}) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(msg),
      backgroundColor: error ? AppTheme.accentRed : AppTheme.accentGreen,
    ));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundGray,
      appBar: AppBar(title: const Text('Reset Password')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Step indicator
              _StepIndicator(current: _step),
              const SizedBox(height: 32),
              AnimatedSwitcher(
                duration: const Duration(milliseconds: 300),
                child: _step == 0
                    ? _buildStep0()
                    : _step == 1
                        ? _buildStep1()
                        : _buildStep2(),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ── Step panels ───────────────────────────────────────────────────────────
  Widget _buildStep0() => Column(
    key: const ValueKey(0),
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Text('Find your account', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
      const SizedBox(height: 6),
      const Text('Enter your registered email to receive an OTP code.', style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
      const SizedBox(height: 24),
      TextFormField(
        controller:   _emailCtrl,
        keyboardType: TextInputType.emailAddress,
        decoration: const InputDecoration(
          labelText:  'Email address',
          prefixIcon: Icon(Icons.email_outlined, size: 18),
        ),
      ),
      const SizedBox(height: 24),
      SizedBox(width: double.infinity, child: ElevatedButton(onPressed: _sendOtp, child: const Text('Send OTP'))),
    ],
  );

  Widget _buildStep1() => Column(
    key: const ValueKey(1),
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Text('Enter OTP', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
      const SizedBox(height: 6),
      const Text('Check the SnackBar above for your 4-digit code.', style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
      const SizedBox(height: 24),
      TextFormField(
        controller:   _otpCtrl,
        keyboardType: TextInputType.number,
        maxLength:    4,
        textAlign:    TextAlign.center,
        style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700, letterSpacing: 8),
        decoration: const InputDecoration(
          labelText:   'OTP Code',
          counterText: '',
          prefixIcon:  Icon(Icons.pin_outlined, size: 18),
        ),
      ),
      const SizedBox(height: 24),
      SizedBox(width: double.infinity, child: ElevatedButton(onPressed: _verifyOtp, child: const Text('Verify OTP'))),
      const SizedBox(height: 10),
      SizedBox(width: double.infinity, child: TextButton(
        onPressed: () => setState(() { _step = 0; _otpCtrl.clear(); }),
        child: const Text('← Back'),
      )),
    ],
  );

  Widget _buildStep2() => Column(
    key: const ValueKey(2),
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Text('New Password', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
      const SizedBox(height: 6),
      const Text('Choose a strong new password.', style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
      const SizedBox(height: 24),
      TextFormField(
        controller:  _newPassCtrl,
        obscureText: _obscure1,
        decoration: InputDecoration(
          labelText:  'New Password',
          prefixIcon: const Icon(Icons.lock_outline_rounded, size: 18),
          suffixIcon: IconButton(
            icon: Icon(_obscure1 ? Icons.visibility_off_outlined : Icons.visibility_outlined, size: 18),
            onPressed: () => setState(() => _obscure1 = !_obscure1),
          ),
        ),
      ),
      const SizedBox(height: 14),
      TextFormField(
        controller:  _confCtrl,
        obscureText: _obscure2,
        decoration: InputDecoration(
          labelText:  'Confirm Password',
          prefixIcon: const Icon(Icons.lock_outline_rounded, size: 18),
          suffixIcon: IconButton(
            icon: Icon(_obscure2 ? Icons.visibility_off_outlined : Icons.visibility_outlined, size: 18),
            onPressed: () => setState(() => _obscure2 = !_obscure2),
          ),
        ),
      ),
      const SizedBox(height: 24),
      SizedBox(width: double.infinity, child: ElevatedButton(
        onPressed: _resetPassword,
        style: ElevatedButton.styleFrom(backgroundColor: AppTheme.accentGreen),
        child: const Text('Reset Password'),
      )),
    ],
  );
}

// ─── Step Indicator ──────────────────────────────────────────────────────────
class _StepIndicator extends StatelessWidget {
  final int current;
  const _StepIndicator({required this.current});

  @override
  Widget build(BuildContext context) {
    final labels = ['Email', 'Verify', 'Reset'];
    return Row(children: List.generate(3, (i) {
      final done    = i < current;
      final active  = i == current;
      final lineColor = done ? AppTheme.accentGreen : AppTheme.borderColor;
      return Expanded(
        child: Row(children: [
          // Circle
          Container(
            width: 28, height: 28,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: done || active ? (done ? AppTheme.accentGreen : AppTheme.primaryBlue) : AppTheme.borderColor,
            ),
            child: Center(
              child: done
                  ? const Icon(Icons.check, size: 14, color: Colors.white)
                  : Text('${i + 1}', style: TextStyle(
                      fontSize: 12, fontWeight: FontWeight.w700,
                      color: active ? Colors.white : AppTheme.textSecondary,
                    )),
            ),
          ),
          const SizedBox(width: 4),
          Text(labels[i], style: TextStyle(
            fontSize: 11, fontWeight: active ? FontWeight.w600 : FontWeight.w400,
            color: active ? AppTheme.primaryBlue : AppTheme.textSecondary,
          )),
          if (i < 2) ...[
            const SizedBox(width: 4),
            Expanded(child: Container(height: 1, color: lineColor)),
            const SizedBox(width: 4),
          ],
        ]),
      );
    }));
  }
}
