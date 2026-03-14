/// InvicSuX custom theme – light, minimal, professional.
/// Override Material 3 defaults with navy/blue primary palette.
import 'package:flutter/material.dart';

class AppTheme {
  // ─── Colour Tokens ────────────────────────────────────────────────────────
  static const Color primaryNavy   = Color(0xFF1E3A5F);
  static const Color primaryBlue   = Color(0xFF2563EB);
  static const Color accentGreen   = Color(0xFF059669);
  static const Color accentOrange  = Color(0xFFF59E0B);
  static const Color accentRed     = Color(0xFFDC2626);
  static const Color backgroundGray= Color(0xFFF1F5F9);
  static const Color surfaceWhite  = Color(0xFFFFFFFF);
  static const Color textPrimary   = Color(0xFF1E293B);
  static const Color textSecondary = Color(0xFF64748B);
  static const Color borderColor   = Color(0xFFE2E8F0);
  static const Color lowStockAmber = Color(0xFFF97316);
  static const Color outStockRed   = Color(0xFFDC2626);
  static const Color cardShadow    = Color(0x0A000000);

  // ─── Light ThemeData ──────────────────────────────────────────────────────
  static ThemeData get lightTheme => ThemeData(
    useMaterial3: true,
    fontFamily: 'Roboto',
    colorScheme: const ColorScheme.light(
      primary:    primaryBlue,
      onPrimary:  Colors.white,
      secondary:  accentGreen,
      onSecondary:Colors.white,
      error:      accentRed,
      surface:    surfaceWhite,
      onSurface:  textPrimary,
      outline:    borderColor,
    ),
    scaffoldBackgroundColor: backgroundGray,

    // ── AppBar ──
    appBarTheme: const AppBarTheme(
      backgroundColor:  surfaceWhite,
      foregroundColor:  textPrimary,
      elevation:        0,
      scrolledUnderElevation: 1,
      shadowColor:      cardShadow,
      centerTitle:      false,
      titleTextStyle: TextStyle(
        color:       textPrimary,
        fontSize:    19,
        fontWeight:  FontWeight.w700,
        letterSpacing: -0.4,
      ),
      iconTheme: IconThemeData(color: textPrimary, size: 22),
    ),

    // ── Cards ──
    cardTheme: CardThemeData(
      color:     surfaceWhite,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: const BorderSide(color: borderColor, width: 1),
      ),
      margin: EdgeInsets.zero,
    ),

    // ── Buttons ──
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: primaryBlue,
        foregroundColor: Colors.white,
        elevation: 0,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        textStyle: const TextStyle(
          fontSize: 14, fontWeight: FontWeight.w600, letterSpacing: 0.3,
        ),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: primaryBlue,
        side: const BorderSide(color: primaryBlue, width: 1.5),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        textStyle: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: primaryBlue,
        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
      ),
    ),

    // ── Inputs ──
    inputDecorationTheme: InputDecorationTheme(
      filled:       true,
      fillColor:    surfaceWhite,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: borderColor),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: borderColor),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: primaryBlue, width: 1.8),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: accentRed),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: accentRed, width: 1.8),
      ),
      hintStyle:  const TextStyle(color: textSecondary, fontSize: 13),
      labelStyle: const TextStyle(color: textSecondary, fontSize: 13),
      errorStyle: const TextStyle(color: accentRed, fontSize: 12),
    ),

    // ── Chips ──
    chipTheme: ChipThemeData(
      backgroundColor:    backgroundGray,
      selectedColor:      primaryBlue,
      secondarySelectedColor: primaryBlue,
      labelStyle: const TextStyle(
        fontSize: 12, color: textSecondary, fontWeight: FontWeight.w500,
      ),
      secondaryLabelStyle: const TextStyle(
        fontSize: 12, color: Colors.white, fontWeight: FontWeight.w600,
      ),
      side:    const BorderSide(color: borderColor),
      shape:   RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
    ),

    // ── Divider ──
    dividerTheme: const DividerThemeData(
      color: borderColor, thickness: 1, space: 0,
    ),

    // ── FAB ──
    floatingActionButtonTheme: const FloatingActionButtonThemeData(
      backgroundColor: primaryBlue,
      foregroundColor: Colors.white,
      elevation: 2,
      shape: CircleBorder(),
    ),

    // ── ListTile ──
    listTileTheme: const ListTileThemeData(
      contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 2),
      minLeadingWidth: 0,
    ),

    // ── Typography ──
    textTheme: const TextTheme(
      headlineLarge:  TextStyle(fontSize: 26, fontWeight: FontWeight.w800, color: textPrimary, letterSpacing: -0.5),
      headlineMedium: TextStyle(fontSize: 21, fontWeight: FontWeight.w700, color: textPrimary, letterSpacing: -0.3),
      headlineSmall:  TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: textPrimary),
      titleLarge:     TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: textPrimary),
      titleMedium:    TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: textPrimary),
      titleSmall:     TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: textPrimary),
      bodyLarge:      TextStyle(fontSize: 15, fontWeight: FontWeight.w400, color: textPrimary),
      bodyMedium:     TextStyle(fontSize: 14, fontWeight: FontWeight.w400, color: textPrimary),
      bodySmall:      TextStyle(fontSize: 12, fontWeight: FontWeight.w400, color: textSecondary),
      labelLarge:     TextStyle(fontSize: 13, fontWeight: FontWeight.w500, color: textPrimary),
      labelMedium:    TextStyle(fontSize: 11, fontWeight: FontWeight.w500, color: textSecondary, letterSpacing: 0.4),
    ),
  );
}
