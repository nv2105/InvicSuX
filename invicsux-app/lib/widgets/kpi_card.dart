/// Dashboard KPI card widget.
import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

class KpiCard extends StatelessWidget {
  final String  label;
  final String  value;
  final IconData icon;
  final Color   iconColor;
  final Color   iconBg;
  final String? subtitle;
  final VoidCallback? onTap;

  const KpiCard({
    super.key,
    required this.label,
    required this.value,
    required this.icon,
    required this.iconColor,
    required this.iconBg,
    this.subtitle,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        decoration: BoxDecoration(
          color:        AppTheme.surfaceWhite,
          borderRadius: BorderRadius.circular(14),
          border:       Border.all(color: AppTheme.borderColor),
        ),
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Icon circle
            Container(
              width: 40, height: 40,
              decoration: BoxDecoration(color: iconBg, shape: BoxShape.circle),
              child: Icon(icon, color: iconColor, size: 20),
            ),
            const SizedBox(height: 12),
            // Big number
            Text(
              value,
              style: const TextStyle(
                fontSize: 26, fontWeight: FontWeight.w800,
                color: AppTheme.textPrimary, letterSpacing: -0.5,
              ),
            ),
            const SizedBox(height: 2),
            // Label
            Text(
              label,
              style: const TextStyle(
                fontSize: 12, fontWeight: FontWeight.w500,
                color: AppTheme.textSecondary,
              ),
              maxLines: 2,
            ),
            if (subtitle != null) ...[
              const SizedBox(height: 4),
              Text(
                subtitle!,
                style: TextStyle(fontSize: 11, color: iconColor, fontWeight: FontWeight.w600),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
