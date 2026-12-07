import 'package:flutter/material.dart';

import '../../theme.dart';

export '../../ui/web_kit.dart' show AutoGrid;

/// Small building blocks of the Dashboard home (frontend/src/app/dashboard/
/// page.tsx + components/ModuleCard.tsx): a tappable surface with the
/// portal's hover lift / press feedback, the shimmer skeleton, and the
/// CSS-grid-like layouts. Spec: mobile/docs/web-design-parity.md section 6.

// ── Tappable surface ────────────────────────────────────────────────────────

/// A tappable card / row. [builder] paints the content (it gets `hover`, true
/// only while a mouse is over it, so touch never shows a stuck hover state).
/// Mouse hover lifts the surface by [lift] px, a press scales it to
/// [pressScale]; an ink ripple and the keyboard focus ring sit on top.
/// With no [onTap] the surface is inert (no cursor, no lift, no ripple).
class DashTap extends StatefulWidget {
  const DashTap({
    super.key,
    required this.builder,
    required this.radius,
    this.onTap,
    this.lift = 0,
    this.pressScale = 1,
    this.pressLift = 0,
    this.semanticLabel,
  });

  final Widget Function(BuildContext context, bool hover) builder;
  final double radius;
  final VoidCallback? onTap;

  /// translateY(-lift) while the mouse is over it.
  final double lift;

  /// Scale while pressed (the portal's `:active` scale(.97)).
  final double pressScale;

  /// Extra translateY(-pressLift) while pressed (`:active` translateY(-1px)).
  final double pressLift;
  final String? semanticLabel;

  @override
  State<DashTap> createState() => _DashTapState();
}

class _DashTapState extends State<DashTap> {
  bool _hover = false;
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final enabled = widget.onTap != null;
    final reduce = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    final hover = enabled && _hover;
    final pressed = enabled && _pressed;
    final dy = pressed ? -widget.pressLift : (hover ? -widget.lift : 0.0);
    final scale = pressed ? widget.pressScale : 1.0;
    Widget body = AnimatedContainer(
      duration: reduce ? Duration.zero : const Duration(milliseconds: 150),
      curve: Curves.easeOut,
      transformAlignment: Alignment.center,
      transform: Matrix4.translationValues(0, dy, 0)..scaleByDouble(scale, scale, 1, 1),
      // passthrough: the card fills its grid cell (width and row height)
      // instead of shrinking to its text.
      child: Stack(
        fit: StackFit.passthrough,
        children: [
          widget.builder(context, hover),
          if (enabled)
            Positioned.fill(
              child: Material(
                type: MaterialType.transparency,
                child: InkWell(
                  borderRadius: BorderRadius.circular(widget.radius),
                  onTap: widget.onTap,
                  onHover: (v) => setState(() => _hover = v),
                  onHighlightChanged: (v) => setState(() => _pressed = v),
                  mouseCursor: SystemMouseCursors.click,
                  // Hover is painted by the builder; the ripple and the
                  // keyboard focus ring come from here.
                  hoverColor: Colors.transparent,
                  highlightColor: Colors.transparent,
                  splashColor: Brand.primary.withValues(alpha: .14),
                  focusColor: Brand.primary.withValues(alpha: .14),
                ),
              ),
            ),
        ],
      ),
    );
    if (widget.semanticLabel != null) {
      body = Semantics(label: widget.semanticLabel, button: enabled, excludeSemantics: true, child: body);
    }
    return body;
  }
}

// ── Shimmer skeleton ────────────────────────────────────────────────────────

/// The portal's `.home-skel`: a rounded block with a sliding highlight
/// (rgba(15,23,42,.06) to .12, 200 % wide, 1.2 s linear loop). Static when the
/// system asks for reduced motion.
class Skel extends StatefulWidget {
  const Skel({super.key, this.width, this.widthFactor, required this.height});
  final double? width;
  final double? widthFactor;
  final double height;

  @override
  State<Skel> createState() => _SkelState();
}

class _SlideGradient extends GradientTransform {
  const _SlideGradient(this.dx);
  final double dx;

  @override
  Matrix4? transform(Rect bounds, {TextDirection? textDirection}) =>
      Matrix4.translationValues(dx * bounds.width, 0, 0);
}

class _SkelState extends State<Skel> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(vsync: this, duration: const Duration(milliseconds: 1200));
  bool _running = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final reduce = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (reduce && _running) {
      _c.stop();
      _running = false;
    } else if (!reduce && !_running) {
      _c.repeat();
      _running = true;
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    const lo = Color.fromRGBO(15, 23, 42, .06);
    const hi = Color.fromRGBO(15, 23, 42, .12);
    Widget block(double t) => DecoratedBox(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(6),
            gradient: LinearGradient(
              begin: const Alignment(-1, 0),
              end: const Alignment(3, 0),
              colors: const [lo, lo, hi, lo, lo],
              stops: const [0, .25, .5, .75, 1],
              tileMode: TileMode.repeated,
              transform: _SlideGradient(t * 4),
            ),
          ),
          child: SizedBox(width: widget.width, height: widget.height),
        );
    Widget child = _running ? AnimatedBuilder(animation: _c, builder: (_, _) => block(_c.value)) : block(.5);
    if (widget.widthFactor != null) {
      child = FractionallySizedBox(alignment: Alignment.centerLeft, widthFactor: widget.widthFactor, child: child);
    }
    return child;
  }
}

/// Placeholder rows while a block loads (SkeletonRows: 18 px bars, 92 %, 83 %, ...).
class SkeletonRows extends StatelessWidget {
  const SkeletonRows({super.key, required this.n});
  final int n;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: 'Loading',
      child: Padding(
        padding: const EdgeInsets.fromLTRB(10, 4, 10, 10),
        child: Column(
          children: [
            for (var i = 0; i < n; i++) ...[
              if (i > 0) const SizedBox(height: 8),
              Skel(widthFactor: (92 - i * 9) / 100, height: 18),
            ],
          ],
        ),
      ),
    );
  }
}

// ── CSS-grid-like layout ────────────────────────────────────────────────────
