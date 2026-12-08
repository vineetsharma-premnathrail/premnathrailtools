import 'dart:ui' show ImageFilter;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart' show LogicalKeyboardKey;

import 'ph_icons.dart';

import '../theme.dart';

/// Building blocks of the portal's look (frontend/src/lib/theme.ts, the
/// dashboard shell and Sidebar). Spec: mobile/docs/web-design-parity.md.
/// Owner rule 2026-12-05: the Windows app looks like the website on a
/// desktop, the phone app like the website at phone width.

// ── Page background ─────────────────────────────────────────────────────────

/// The portal page behind every screen: the body gradient (160deg), five
/// soft colour blobs, then the shell's warm ivory gradient (287deg) on top
/// - opaque from its 30 % stop, so the blobs only tint the right/bottom
/// edge, exactly as in the portal (spec 3.2-3.3).
class WebBackground extends StatelessWidget {
  const WebBackground({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        const DecoratedBox(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              // 160deg ≈ from top-left-ish down to bottom-right-ish.
              begin: Alignment(-0.34, -1),
              end: Alignment(0.34, 1),
              colors: [Color(0xFFEEF2FF), Color(0xFFFFF7F2), Color(0xFFF8FAFC)],
              stops: [0, .55, 1],
            ),
          ),
        ),
        LayoutBuilder(
          builder: (context, box) {
            final w = box.maxWidth, h = box.maxHeight;
            Widget blob(double size, Color c, {double? left, double? right, double? top, double? bottom}) => Positioned(
              left: left,
              right: right,
              top: top,
              bottom: bottom,
              width: size,
              height: size,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  gradient: RadialGradient(colors: [c, c.withValues(alpha: 0)], stops: const [0, .7]),
                ),
              ),
            );
            return ClipRect(
              child: Stack(
                children: [
                  blob(460, const Color.fromRGBO(255, 122, 69, .48), top: -.10 * h, left: .15 * w),
                  blob(500, const Color.fromRGBO(232, 90, 31, .34), bottom: -.15 * h, left: .35 * w),
                  blob(400, const Color.fromRGBO(99, 102, 241, .28), top: .20 * h, right: .05 * w),
                  blob(360, const Color.fromRGBO(16, 185, 129, .30), top: .55 * h, left: .05 * w),
                  blob(320, const Color.fromRGBO(236, 72, 153, .26), top: .05 * h, right: .25 * w),
                ],
              ),
            );
          },
        ),
        const DecoratedBox(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              // 287deg: the near-transparent stop sits at the right / bottom-right.
              begin: Alignment(0.96, 0.29),
              end: Alignment(-0.96, -0.29),
              colors: [Color.fromRGBO(197, 10, 10, .02), Color(0xFFFAF6F0), Color(0xFFFDFCFA), Color(0xFFFFFFFF)],
              stops: [0, .30, .60, 1],
            ),
          ),
        ),
        child,
      ],
    );
  }
}

// ── Glass panel ─────────────────────────────────────────────────────────────

/// A portal glass surface: blurred backdrop, low white fill, thin border,
/// 1 px top highlight, layered soft shadow, large radius (theme.ts notes).
class GlassBox extends StatelessWidget {
  const GlassBox({
    super.key,
    required this.child,
    this.radius = 22,
    this.padding,
    this.color = Web.glassCard,
    this.blur = 0,
    this.borderColor = Web.glassBorder,
    this.shadow = Web.glassShadow,
    this.highlight = true,
  });

  final Widget child;
  final double radius;
  final EdgeInsetsGeometry? padding;
  final Color color;
  final double blur;
  final Color borderColor;
  final List<BoxShadow>? shadow;

  /// The 1 px white sheen along the top edge (GLASS.innerHighlight).
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    final r = BorderRadius.circular(radius);
    // The shadow is painted only OUTSIDE the panel, like CSS box-shadow.
    // A Flutter BoxShadow is also drawn under the box, and the backdrop blur
    // then pulls it into the see-through fill: the panel turns grey.
    return CustomPaint(
      painter: shadow == null || shadow!.isEmpty ? null : _OuterShadowPainter(radius, shadow!),
      child: ClipRRect(
        borderRadius: r,
        child: _maybeBlur(
          Container(
            decoration: BoxDecoration(
              color: color,
              borderRadius: r,
              border: Border.all(color: borderColor),
            ),
            child: Stack(
              children: [
                Padding(padding: padding ?? EdgeInsets.zero, child: child),
                if (highlight)
                  Positioned(
                    top: 0,
                    left: radius,
                    right: radius,
                    height: 1,
                    child: const DecoratedBox(
                      decoration: BoxDecoration(
                        gradient: LinearGradient(colors: [Color(0x00FFFFFF), Web.glassHighlight, Color(0x00FFFFFF)]),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  /// The page background is a fixed soft gradient, so a backdrop blur adds
  /// almost nothing there and pulls the outside shadow in at the edges; it
  /// is applied only when a caller asks for it (over moving content).
  Widget _maybeBlur(Widget child) => blur <= 0
      ? child
      : BackdropFilter(
          filter: ImageFilter.blur(sigmaX: blur, sigmaY: blur),
          child: child,
        );
}

class _OuterShadowPainter extends CustomPainter {
  _OuterShadowPainter(this.radius, this.shadows);
  final double radius;
  final List<BoxShadow> shadows;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final rrect = RRect.fromRectAndRadius(rect, Radius.circular(radius.clamp(0, size.shortestSide / 2)));
    canvas.save();
    canvas.clipPath(
      Path.combine(PathOperation.difference, Path()..addRect(rect.inflate(200)), Path()..addRRect(rrect)),
    );
    for (final s in shadows) {
      canvas.drawRRect(rrect.shift(s.offset).inflate(s.spreadRadius), s.toPaint());
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_OuterShadowPainter old) => old.radius != radius || old.shadows != shadows;
}

// ── Module icons and accents ────────────────────────────────────────────────

/// Sidebar icons (components/Sidebar.tsx:17-38), keyed by module route key.
IconData webModuleIcon(String key) => switch (key) {
  'dashboard' => Ph.house,
  'approvals' => Ph.tray,
  'erp' => Ph.briefcase,
  'rnd' => Ph.flask,
  'crm' => Ph.users,
  'p2p' => Ph.fileText,
  'store' => Ph.storefront,
  'quality' => Ph.shieldCheck,
  'production' => Ph.factory,
  'products' => Ph.package,
  'maintenance' => Ph.wrench,
  'design' => Ph.penNib,
  'electrical' => Ph.lightning,
  'hydraulic' => Ph.drop,
  'projects' => Ph.kanban,
  'hr' => Ph.identificationCard,
  'finance' => Ph.currencyInr,
  'organization' => Ph.buildings,
  _ => Ph.squaresFour,
};

/// Dashboard card accent per module (app/dashboard/page.tsx:33-239):
/// icon colour; the icon tile is the same colour at 12 %.
Color webModuleAccent(String key) => switch (key) {
  'erp' => const Color(0xFFFF6A2A),
  'rnd' => const Color(0xFF2563EB),
  'crm' => const Color(0xFF059669),
  'p2p' => const Color(0xFF0284C7),
  'store' => const Color(0xFF9333EA),
  'quality' => const Color(0xFF0D9488),
  'production' => const Color(0xFF475569),
  'maintenance' => const Color(0xFFB45309),
  'design' => const Color(0xFF4F46E5),
  'electrical' => const Color(0xFFCA8A04),
  'hydraulic' => const Color(0xFF0369A1),
  'projects' => const Color(0xFF4F46E5),
  'finance' => const Color(0xFFD97706),
  'hr' => const Color(0xFFDB2777),
  'organization' => const Color(0xFF475569),
  _ => Brand.primary,
};

// ── Small round header buttons (gear / help / bell) ────────────────────────

/// The 34-36 px round buttons at the right end of a module's tab row
/// (NavSettingsGear / TourButton / NotificationBell).
class RoundNavButton extends StatelessWidget {
  const RoundNavButton({
    super.key,
    required this.icon,
    required this.tooltip,
    required this.onPressed,
    this.size = 34,
    this.iconSize = 15,
    this.white = false,
    this.active = false,
    this.badge,
  });

  final IconData icon;
  final String tooltip;
  final VoidCallback? onPressed;
  final double size;
  final double iconSize;

  /// Bell style: solid white instead of 70 % white.
  final bool white;

  /// Orange border + icon (gear on a settings page).
  final bool active;

  /// Unread count badge (bell); null/0 hides it.
  final int? badge;

  @override
  Widget build(BuildContext context) {
    final colour = active ? Brand.primary : (white ? Web.stone600 : Web.stone500);
    final button = Material(
      color: white ? Colors.white : const Color.fromRGBO(255, 255, 255, .7),
      shape: CircleBorder(side: BorderSide(color: active ? Brand.primary : const Color.fromRGBO(0, 0, 0, .10))),
      child: InkWell(
        customBorder: const CircleBorder(),
        onTap: onPressed,
        child: SizedBox(
          width: size,
          height: size,
          child: Icon(icon, size: iconSize, color: colour),
        ),
      ),
    );
    final n = badge ?? 0;
    return Tooltip(
      message: tooltip,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          button,
          if (n > 0)
            Positioned(
              top: -2,
              right: -2,
              child: Container(
                constraints: const BoxConstraints(minWidth: 16, minHeight: 16),
                padding: const EdgeInsets.symmetric(horizontal: 3),
                decoration: BoxDecoration(color: Brand.danger, borderRadius: BorderRadius.circular(8)),
                alignment: Alignment.center,
                child: Text(
                  n > 9 ? '9+' : '$n',
                  style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w700, height: 1.2),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

// ── Page transition ─────────────────────────────────────────────────────────

/// Page changes like the portal: near-instant. The new page fades in over
/// 160 ms on its own opaque portal background (screens are transparent, so
/// without it the old page would show through while the new one animates).
/// The sidebar is identical on both pages, so it appears to stay still.
class WebPageTransitionsBuilder extends PageTransitionsBuilder {
  const WebPageTransitionsBuilder();

  @override
  Duration get transitionDuration => const Duration(milliseconds: 160);

  @override
  Duration get reverseTransitionDuration => const Duration(milliseconds: 120);

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
    return FadeTransition(
      opacity: CurvedAnimation(parent: animation, curve: Curves.easeOut),
      child: WebBackground(child: child),
    );
  }
}

// ── Refresh ─────────────────────────────────────────────────────────────────

const _arrowClockwise = IconData(0xe036, fontFamily: 'PhosphorRegular');

/// Round "Refresh" button for the header cluster (next to the bell). A phone
/// can pull down to reload; a computer has no such gesture, so every page
/// header carries this button and F5 does the same. Spins while [onRefresh]
/// runs.
class RefreshButton extends StatefulWidget {
  const RefreshButton({super.key, required this.onRefresh, this.size = 34});
  final Future<void> Function() onRefresh;
  final double size;

  @override
  State<RefreshButton> createState() => _RefreshButtonState();
}

class _RefreshButtonState extends State<RefreshButton> with SingleTickerProviderStateMixin {
  late final _spin = AnimationController(vsync: this, duration: const Duration(milliseconds: 800));
  bool _busy = false;

  Future<void> _run() async {
    if (_busy) return;
    setState(() => _busy = true);
    _spin.repeat();
    try {
      await widget.onRefresh();
    } finally {
      if (mounted) {
        _spin.stop();
        _spin.reset();
        setState(() => _busy = false);
      }
    }
  }

  @override
  void dispose() {
    _spin.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RotationTransition(
      turns: _spin,
      child: RoundNavButton(
        icon: _arrowClockwise,
        tooltip: _busy ? 'Refreshing…' : 'Refresh (F5)',
        size: widget.size,
        onPressed: _busy ? null : _run,
      ),
    );
  }
}

/// F5 (and Ctrl+R) anywhere inside [child] calls [onRefresh].
class RefreshShortcut extends StatelessWidget {
  const RefreshShortcut({super.key, required this.onRefresh, required this.child});
  final VoidCallback onRefresh;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.f5): onRefresh,
        const SingleActivator(LogicalKeyboardKey.keyR, control: true): onRefresh,
      },
      child: Focus(autofocus: true, child: child),
    );
  }
}

// ── Responsive card grid ────────────────────────────────────────────────────

/// `display:grid; grid-template-columns: repeat(auto-fit|auto-fill,
/// minmax(min, 1fr)); gap` - equal columns, every row as tall as its tallest
/// card. [fit] = auto-fit (never more columns than items, so a short row
/// stretches); otherwise auto-fill (empty tracks keep their width).
class AutoGrid extends StatelessWidget {
  const AutoGrid({
    super.key,
    required this.minWidth,
    required this.children,
    this.gap = 12,
    this.fit = false,
  });

  /// Minimum column width for a given container width.
  final double Function(double width) minWidth;
  final List<Widget> children;
  final double gap;
  final bool fit;

  @override
  Widget build(BuildContext context) {
    if (children.isEmpty) return const SizedBox.shrink();
    return LayoutBuilder(builder: (context, box) {
      final w = box.maxWidth;
      var cols = ((w + gap) / (minWidth(w) + gap)).floor();
      if (cols < 1) cols = 1;
      if (fit && cols > children.length) cols = children.length;
      final tile = (w - gap * (cols - 1)) / cols;
      final rows = <Widget>[];
      for (var i = 0; i < children.length; i += cols) {
        final slice = children.skip(i).take(cols).toList();
        // Equal-height row without IntrinsicHeight: IntrinsicHeight throws on
        // any child that holds a LayoutBuilder (tables, responsive fields).
        rows.add(_EqualHeightRow(
          tile: tile,
          gap: gap,
          children: [for (var j = 0; j < cols; j++) j < slice.length ? slice[j] : const SizedBox.shrink()],
        ));
      }
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (var i = 0; i < rows.length; i++) ...[
            if (i > 0) SizedBox(height: gap),
            rows[i],
          ],
        ],
      );
    });
  }
}


/// Lays the tiles out at their natural height, then again at the tallest
/// one's height, so every card in a row ends level (CSS grid stretch).
class _EqualHeightRow extends MultiChildRenderObjectWidget {
  const _EqualHeightRow({required this.tile, required this.gap, required super.children});
  final double tile;
  final double gap;

  @override
  RenderObject createRenderObject(BuildContext context) => _RenderEqualHeightRow(tile, gap);

  @override
  void updateRenderObject(BuildContext context, _RenderEqualHeightRow renderObject) {
    renderObject
      ..tile = tile
      ..gap = gap;
  }
}

class _EqualRowData extends ContainerBoxParentData<RenderBox> {}

class _RenderEqualHeightRow extends RenderBox
    with ContainerRenderObjectMixin<RenderBox, _EqualRowData>, RenderBoxContainerDefaultsMixin<RenderBox, _EqualRowData> {
  _RenderEqualHeightRow(this._tile, this._gap);

  double _tile;
  set tile(double v) {
    if (v == _tile) return;
    _tile = v;
    markNeedsLayout();
  }

  double _gap;
  set gap(double v) {
    if (v == _gap) return;
    _gap = v;
    markNeedsLayout();
  }

  @override
  void setupParentData(RenderBox child) {
    if (child.parentData is! _EqualRowData) child.parentData = _EqualRowData();
  }

  @override
  void performLayout() {
    var tallest = 0.0;
    var child = firstChild;
    while (child != null) {
      child.layout(BoxConstraints(minWidth: _tile, maxWidth: _tile), parentUsesSize: true);
      if (child.size.height > tallest) tallest = child.size.height;
      child = childAfter(child);
    }
    var x = 0.0;
    child = firstChild;
    while (child != null) {
      child.layout(BoxConstraints.tight(Size(_tile, tallest)), parentUsesSize: true);
      (child.parentData! as _EqualRowData).offset = Offset(x, 0);
      x += _tile + _gap;
      child = childAfter(child);
    }
    final width = childCount == 0 ? 0.0 : childCount * _tile + (childCount - 1) * _gap;
    size = constraints.constrain(Size(width, tallest));
  }

  @override
  void paint(PaintingContext context, Offset offset) => defaultPaint(context, offset);

  @override
  bool hitTestChildren(BoxHitTestResult result, {required Offset position}) =>
      defaultHitTestChildren(result, position: position);
}

/// Scrollbars like a browser's: on a wide desktop window the vertical
/// scrollbar sits in its own 12 px gutter at the right edge, instead of being
/// painted on top of the cards (Flutter's default overlays the content).
class WebScrollBehavior extends MaterialScrollBehavior {
  const WebScrollBehavior();

  @override
  Widget buildScrollbar(BuildContext context, Widget child, ScrollableDetails details) {
    final desktop = switch (getPlatform(context)) {
      TargetPlatform.windows || TargetPlatform.macOS || TargetPlatform.linux => true,
      _ => false,
    };
    if (!desktop || axisDirectionToAxis(details.direction) != Axis.vertical) {
      return super.buildScrollbar(context, child, details);
    }
    // Only page-wide areas get the gutter: narrow panels (the sidebar menu,
    // dropdowns, popovers) keep their full width, so names are not cut.
    return LayoutBuilder(
      builder: (context, box) => Scrollbar(
        controller: details.controller,
        child: box.maxWidth >= 480 ? Padding(padding: const EdgeInsets.only(right: 12), child: child) : child,
      ),
    );
  }
}
