import 'package:flutter/material.dart';

import 'ui/web_kit.dart' show WebPageTransitionsBuilder;

// Same palette as the web portal (frontend/src/lib/theme.ts).
class Brand {
  static const primary = Color(0xFFFF7A45);
  static const primaryActive = Color(0xFFE85A1F);
  static const primarySoft = Color(0xFFFFF2EB);
  static const heading = Color(0xFF0F172A);
  static const body = Color(0xFF1E293B);
  static const muted = Color(0xFF64748B);
  static const background = Color(0xFFF8FAFC);
  static const border = Color(0x2E0F172A);
  static const success = Color(0xFF16A34A);
  static const danger = Color(0xFFDC2626);
  static const dangerSoft = Color(0xFFFEF2F2);
  static const warning = Color(0xFFF59E0B);
  static const info = Color(0xFF2563EB);
  static const purple = Color(0xFF7C3AED);

  /// Secondary text (portal TEXT.secondary) - labels on white.
  static const secondary = Color(0xFF334155);

  /// Hairline divider inside cards (portal #e2e8f0).
  static const divider = Color(0xFFE2E8F0);
}

/// The portal's CONTROL scale (frontend/src/lib/theme.ts:89-100), used
/// unchanged on the phone and on Windows (owner 2026-12-05: the apps look
/// like the website at the same width): one height for every input,
/// dropdown, date field and button so controls in one row line up.
class Control {
  Control._();

  /// Inputs, dropdowns, date fields, primary / secondary buttons (34 px).
  static const double height = 34;

  /// Compact buttons (row actions, dialog extras) (28 px).
  static const double heightSm = 28;

  /// Field / button corner radius.
  static const double radius = 10;

  /// Card / sheet corner radius (portal glass cards and tables: 18).
  static const double cardRadius = 18;

  /// Smallest tap area for anything tappable.
  static const double minTap = 34;

  /// Page side padding.
  static const double pagePad = 16;
}

/// The portal's glass look and the warm neutrals its components hard-code
/// (frontend/src/lib/theme.ts GLASS / SHADOWS / GRADIENTS; spec:
/// mobile/docs/web-design-parity.md section 1).
class Web {
  Web._();

  // GLASS
  static const glassWhite = Color.fromRGBO(255, 255, 255, .08);
  static const glassSurface = Color.fromRGBO(255, 255, 255, .12);
  static const glassCard = Color.fromRGBO(255, 255, 255, .16);
  static const glassStrong = Color.fromRGBO(255, 255, 255, .22);
  static const glassBorder = Color.fromRGBO(255, 255, 255, .24);
  static const glassHighlight = Color.fromRGBO(255, 255, 255, .45);
  static const blur = 12.0;
  static const blurStrong = 16.0;
  static const blurLight = 8.0;

  // BORDER
  static const borderLight = Color.fromRGBO(15, 23, 42, .10);
  static const borderNormal = Color.fromRGBO(15, 23, 42, .18);
  static const borderStrong = Color.fromRGBO(15, 23, 42, .28);
  static const panelBorder = Color.fromRGBO(15, 23, 42, .12);

  // Brand extras
  static const primaryHover = Color(0xFFFF6A2A);
  static const primaryGlow = Color(0xFFFFD8C7);
  static const primaryBorder = Color(0xFFFFC3A8);
  /// Accessible dark orange: active chip fill, focus ring, selected option.
  static const orangeInk = Color(0xFFC2410C);

  // Warm "stone" neutrals
  static const stone600 = Color(0xFF57534E);
  static const stone500 = Color(0xFF78716C);
  static const stone400 = Color(0xFFA8A29E);
  static const stone700 = Color(0xFF44403C);
  static const ink = Color(0xFF1F1108);
  static const line = Color(0xFFE2E8F0);
  static const sheetSide = Color(0xFFFCFCFD);
  static const tableHead = Color(0xFFFDF1E6);
  static const rowHover = Color.fromRGBO(244, 113, 59, .04);
  static const rowSelected = Color.fromRGBO(255, 122, 69, .10);

  static const primaryGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Brand.primary, primaryHover],
  );

  /// SHADOWS.glass(): two soft layers (the inset highlight is drawn as a
  /// 1 px top line by GlassBox).
  static const glassShadow = [
    BoxShadow(offset: Offset(0, 12), blurRadius: 32, color: Color.fromRGBO(15, 23, 42, .16)),
    BoxShadow(offset: Offset(0, 2), blurRadius: 6, color: Color.fromRGBO(15, 23, 42, .08)),
  ];
  static const glassShadowHover = [
    BoxShadow(offset: Offset(0, 20), blurRadius: 44, color: Color.fromRGBO(15, 23, 42, .22)),
    BoxShadow(offset: Offset(0, 2), blurRadius: 6, color: Color.fromRGBO(15, 23, 42, .08)),
  ];

  /// Resting shadow of every button (globals.css:48).
  static const buttonShadow = [
    BoxShadow(offset: Offset(0, 1), blurRadius: 3, color: Color.fromRGBO(15, 23, 42, .08)),
    BoxShadow(offset: Offset(0, 1), blurRadius: 2, color: Color.fromRGBO(15, 23, 42, .04)),
  ];

  /// Popovers / dropdown lists.
  static const popoverShadow = [
    BoxShadow(offset: Offset(0, 12), blurRadius: 30, color: Color.fromRGBO(0, 0, 0, .12)),
  ];

  /// Dialogs and the form sheet.
  static const dialogShadow = [
    BoxShadow(offset: Offset(0, 24), blurRadius: 60, color: Color.fromRGBO(15, 23, 42, .25)),
  ];

  /// Portal breakpoint: wider = sidebar beside the page; narrower = top bar
  /// + slide-in menu (globals.css:611-650).
  static const shellBreakpoint = 900.0;

  /// 640 px and below: toolbars stack, module tabs icon-only.
  static const narrow = 640.0;
}

ThemeData buildTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: Brand.primary,
    primary: Brand.primary,
    error: Brand.danger,
    surface: Colors.white,
  ).copyWith(
    // Set explicitly: fromSeed derives brown-grey tones from the orange.
    onSurface: Brand.body,
    onSurfaceVariant: Brand.muted,
    outline: Web.borderNormal,
    outlineVariant: Web.borderLight,
    surfaceTint: Colors.transparent,
  );
  final radius10 = BorderRadius.circular(Control.radius);
  const buttonText = TextStyle(fontFamily: 'Inter', fontSize: 13, height: 16 / 13, fontWeight: FontWeight.w600);
  // Inputs (portal inputStyle, globals.css:277-310): 34 px, 8/12 padding,
  // 13 px text, hover/focus orange ring.
  OutlineInputBorder border(Color c, [double w = 1]) =>
      OutlineInputBorder(borderRadius: radius10, borderSide: BorderSide(color: c, width: w));
  return ThemeData(
    useMaterial3: true,
    fontFamily: 'Inter',
    colorScheme: scheme,
    // The page background is painted once under every screen (WebBackground);
    // screens are transparent like the portal's <main>.
    scaffoldBackgroundColor: Colors.transparent,
    canvasColor: Colors.white,
    visualDensity: VisualDensity.standard,
    materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
    textTheme: const TextTheme(
      bodyMedium: TextStyle(fontSize: 13, color: Brand.body),
      bodyLarge: TextStyle(fontSize: 14, color: Brand.body),
      bodySmall: TextStyle(fontSize: 12, color: Brand.muted),
      titleLarge: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: Brand.heading),
      titleMedium: TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: Brand.heading),
      labelLarge: buttonText,
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: Web.glassStrong,
      foregroundColor: Brand.heading,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleSpacing: 4,
      titleTextStyle: TextStyle(fontFamily: 'Inter', color: Brand.heading, fontSize: 18, fontWeight: FontWeight.w700),
    ),
    // Primary = portal primaryBtnStyle (gradient drawn by WebButton; the
    // plain FilledButton uses the brand orange). Full width by default
    // (screens rely on it); in a Row pass a minimumSize or wrap in Expanded.
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: Brand.primary,
        foregroundColor: Colors.white,
        disabledBackgroundColor: Brand.primary.withValues(alpha: .5),
        disabledForegroundColor: Colors.white,
        minimumSize: const Size.fromHeight(Control.height),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        shape: RoundedRectangleBorder(borderRadius: radius10),
        textStyle: buttonText,
        elevation: 0,
      ),
    ),
    // Secondary = portal secondaryBtnStyle: white, stone text, thin border.
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: Web.stone600,
        backgroundColor: Colors.white,
        minimumSize: const Size(64, Control.height),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        side: const BorderSide(color: Web.borderNormal),
        shape: RoundedRectangleBorder(borderRadius: radius10),
        textStyle: buttonText,
      ),
    ),
    // Ghost / text link: the portal's link ink #C2410C (readable on ivory), 13 / 600.
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: Web.orangeInk,
        minimumSize: const Size(34, Control.minTap),
        padding: const EdgeInsets.symmetric(horizontal: 10),
        shape: RoundedRectangleBorder(borderRadius: radius10),
        textStyle: buttonText,
      ),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: IconButton.styleFrom(
        foregroundColor: Web.stone500,
        minimumSize: const Size(Control.height, Control.height),
        shape: RoundedRectangleBorder(borderRadius: radius10),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      isDense: true,
      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
      hintStyle: const TextStyle(color: Web.stone500, fontSize: 13),
      labelStyle: const TextStyle(color: Brand.secondary, fontSize: 13),
      floatingLabelStyle: const TextStyle(color: Web.orangeInk, fontSize: 13, fontWeight: FontWeight.w600),
      border: border(Web.borderNormal),
      enabledBorder: border(Web.borderNormal),
      hoverColor: Colors.white,
      focusedBorder: border(Brand.primary, 1.5),
      errorBorder: border(const Color(0xFFB91C1C)),
      focusedErrorBorder: border(const Color(0xFFB91C1C), 1.5),
      disabledBorder: border(Web.borderLight),
      errorStyle: const TextStyle(color: Color(0xFFB91C1C), fontSize: 12),
      errorMaxLines: 4,
      helperMaxLines: 3,
    ),
    // ConfirmDialog / MessageDialog (spec 8.5): white, radius 18, 400 wide.
    dialogTheme: DialogThemeData(
      backgroundColor: Colors.white,
      surfaceTintColor: Colors.transparent,
      barrierColor: const Color.fromRGBO(20, 14, 8, .35),
      insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
      titleTextStyle: const TextStyle(fontFamily: 'Inter', fontSize: 16, fontWeight: FontWeight.w700, color: Web.ink),
      contentTextStyle: const TextStyle(fontFamily: 'Inter', fontSize: 13.5, height: 1.6, color: Web.stone500),
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: Colors.white,
      surfaceTintColor: Colors.transparent,
      modalBackgroundColor: Colors.white,
      modalBarrierColor: Color.fromRGBO(15, 23, 42, .45),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(18))),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: Brand.heading,
      contentTextStyle: const TextStyle(fontFamily: 'Inter', fontSize: 13, color: Colors.white),
      shape: RoundedRectangleBorder(borderRadius: radius10),
    ),
    // In-record tabs (spec 8.7): sentence case 13 / 600, active dark orange
    // with a 2 px orange underline.
    tabBarTheme: const TabBarThemeData(
      labelColor: Web.orangeInk,
      unselectedLabelColor: Web.stone500,
      indicatorColor: Brand.primary,
      indicatorSize: TabBarIndicatorSize.label,
      dividerColor: Web.borderLight,
      labelPadding: EdgeInsets.symmetric(horizontal: 12),
      labelStyle: TextStyle(fontFamily: 'Inter', fontSize: 13, fontWeight: FontWeight.w600),
      unselectedLabelStyle: TextStyle(fontFamily: 'Inter', fontSize: 13, fontWeight: FontWeight.w600),
    ),
    // Choice / filter chips = portal sub-tab pills / segment buttons:
    // idle stone text on a faint fill, active white on orange.
    chipTheme: ChipThemeData(
      showCheckmark: false,
      backgroundColor: const Color.fromRGBO(0, 0, 0, .04),
      selectedColor: Web.primaryHover,
      surfaceTintColor: Colors.transparent,
      shape: const StadiumBorder(),
      side: WidgetStateBorderSide.resolveWith((s) => BorderSide(
            color: s.contains(WidgetState.selected) ? Web.primaryHover : const Color.fromRGBO(0, 0, 0, .08),
          )),
      labelStyle: TextStyle(
        fontFamily: 'Inter',
        fontSize: 12.5,
        fontWeight: FontWeight.w600,
        color: WidgetStateColor.resolveWith((s) => s.contains(WidgetState.selected) ? Colors.white : Web.stone600),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
    ),
    dividerTheme: const DividerThemeData(color: Web.line, space: 1),
    progressIndicatorTheme: const ProgressIndicatorThemeData(color: Brand.primary),
    checkboxTheme: CheckboxThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(7)),
      side: const BorderSide(color: Web.primaryBorder, width: 2),
      fillColor: WidgetStateColor.resolveWith((s) => s.contains(WidgetState.selected) ? Brand.primary : Colors.white),
    ),
    switchTheme: SwitchThemeData(
      trackColor: WidgetStateColor.resolveWith(
          (s) => s.contains(WidgetState.selected) ? Brand.primary : const Color(0xFFE2E8F0)),
    ),
    tooltipTheme: TooltipThemeData(
      decoration: BoxDecoration(color: Brand.heading, borderRadius: BorderRadius.circular(8)),
      textStyle: const TextStyle(fontFamily: 'Inter', fontSize: 12, color: Colors.white),
    ),
    popupMenuTheme: PopupMenuThemeData(
      color: Colors.white,
      surfaceTintColor: Colors.transparent,
      shape: RoundedRectangleBorder(
        borderRadius: radius10,
        side: const BorderSide(color: Color.fromRGBO(0, 0, 0, .08)),
      ),
      textStyle: const TextStyle(fontFamily: 'Inter', fontSize: 13, fontWeight: FontWeight.w500, color: Web.ink),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: Colors.white,
      indicatorColor: Brand.primarySoft,
      labelTextStyle: WidgetStateProperty.all(
        const TextStyle(fontFamily: 'Inter', fontSize: 12, fontWeight: FontWeight.w600),
      ),
    ),
    // Plain cards = the portal's white DetailCard (radius 18, #e2e8f0 line,
    // soft shadow); glass panels use GlassBox.
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shadowColor: const Color.fromRGBO(15, 23, 42, .06),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(Control.cardRadius),
        side: const BorderSide(color: Web.line),
      ),
    ),
    scrollbarTheme: ScrollbarThemeData(
      thickness: WidgetStateProperty.all(6),
      radius: const Radius.circular(10),
      thumbColor: WidgetStateColor.resolveWith((s) => s.contains(WidgetState.hovered)
          ? const Color.fromRGBO(100, 116, 139, .6)
          : const Color.fromRGBO(100, 116, 139, .35)),
    ),
    // Web navigation is instant; pages fade in quickly instead of sliding.
    pageTransitionsTheme: const PageTransitionsTheme(builders: {
      TargetPlatform.android: WebPageTransitionsBuilder(),
      TargetPlatform.windows: WebPageTransitionsBuilder(),
    }),
  );
}

/// Required-field star, red app-wide like the portal's `<Req />` (owner, 2026-12-09).
const requiredStarRed = Color(0xFFBE123C);

/// A label kept as text ending in " *": the star shown red. [upper] = caps labels (Caps / headings).
Widget labelWithStar(String text, TextStyle style, {bool upper = false, int? maxLines, TextOverflow? overflow}) {
  final req = text.endsWith(' *');
  final body = req ? text.substring(0, text.length - 2) : text;
  final shown = upper ? body.toUpperCase() : body;
  if (!req) return Text(shown, style: style, maxLines: maxLines, overflow: overflow);
  return Text.rich(
    TextSpan(text: shown, children: const [TextSpan(text: ' *', style: TextStyle(color: requiredStarRed))]),
    style: style, maxLines: maxLines, overflow: overflow,
    semanticsLabel: '$body (required)',
  );
}
