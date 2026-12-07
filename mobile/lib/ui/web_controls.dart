import 'package:flutter/material.dart';

import '../theme.dart';
import 'format.dart';
import 'ph_icons.dart';

/// Portal controls shared by every module: buttons, count chips, tabs,
/// segment pills and the Filter button. Portal references (frontend/src):
/// components/shared/ui.tsx (buttons, StatChip, pills), FilterMenu.tsx,
/// P2PRequestSidePanel.tsx:113 (in-record tabs). Spec: docs/web-design-parity.md
/// sections 7.3, 7.4, 8.1, 8.7.

/// True when the window is 640 px wide or narrower - the portal's phone
/// layout (toolbars stack, tables stay tables, labels go above values).
bool webNarrow(BuildContext context) => MediaQuery.sizeOf(context).width <= Web.narrow;

// ── Press / hover / keyboard-focus plumbing ─────────────────────────────────

class WebTapState {
  const WebTapState({required this.hovered, required this.pressed, required this.focused});
  final bool hovered;
  final bool pressed;

  /// Keyboard focus only (the portal's 2px #c2410c ring; a mouse click does not show it).
  final bool focused;
}

/// Tappable area without the Material ripple: the portal's hover ring,
/// press scale (.97) and keyboard focus ring are drawn by [builder].
class WebTap extends StatefulWidget {
  const WebTap({
    super.key,
    required this.builder,
    this.onTap,
    this.radius = 10,
    this.autofocus = false,
    this.scaleOnPress = true,
    this.tooltip,
  });

  final Widget Function(BuildContext context, WebTapState state) builder;
  final VoidCallback? onTap;
  final double radius;
  final bool autofocus;
  final bool scaleOnPress;
  final String? tooltip;

  @override
  State<WebTap> createState() => _WebTapState();
}

class _WebTapState extends State<WebTap> {
  bool _hovered = false, _pressed = false, _focused = false;

  @override
  Widget build(BuildContext context) {
    final enabled = widget.onTap != null;
    Widget w = Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: widget.onTap,
        autofocus: widget.autofocus,
        borderRadius: BorderRadius.circular(widget.radius),
        splashFactory: NoSplash.splashFactory,
        overlayColor: const WidgetStatePropertyAll(Colors.transparent),
        onHover: (v) => setState(() => _hovered = v),
        onHighlightChanged: (v) => setState(() => _pressed = v),
        onFocusChange: (v) => setState(() =>
            _focused = v && FocusManager.instance.highlightMode == FocusHighlightMode.traditional),
        child: AnimatedScale(
          scale: widget.scaleOnPress && _pressed && enabled ? .97 : 1,
          duration: const Duration(milliseconds: 120),
          child: widget.builder(
              context, WebTapState(hovered: _hovered && enabled, pressed: _pressed && enabled, focused: _focused)),
        ),
      ),
    );
    if (widget.tooltip != null) w = Tooltip(message: widget.tooltip!, child: w);
    return w;
  }
}

// ── Buttons ─────────────────────────────────────────────────────────────────

enum WebButtonKind {
  /// Orange gradient, white text (primaryBtnStyle).
  primary,

  /// White, thin border, stone text (secondaryBtnStyle).
  secondary,

  /// Soft red with red text (dangerBtnStyle, e.g. Delete).
  danger,

  /// Solid red, white text (destructive confirm in a dialog).
  dangerSolid,

  /// No box, orange link text (ghost / text link).
  ghost,
}

/// The portal button (ui.tsx:31-113): 13 / 600, 34 high (28 small), radius 10,
/// resting shadow, hover ring, press scale. Not full width unless [expand].
///
///     WebButton('Save changes', kind: WebButtonKind.primary, onPressed: _save)
class WebButton extends StatelessWidget {
  const WebButton(
    this.label, {
    super.key,
    this.icon,
    this.onPressed,
    this.kind = WebButtonKind.secondary,
    this.small = false,
    this.active = false,
    this.badge,
    this.busy = false,
    this.autofocus = false,
    this.expand = false,
    this.plus = false,
    this.tooltip,
  });

  /// A leading "+ " is drawn as the portal's 17 px plus glyph.
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final WebButtonKind kind;
  final bool small;

  /// Orange border + dark-orange text (a Filter button with filters set).
  final bool active;

  /// Count badge after the label (Filter button); null / 0 hides it.
  final int? badge;

  /// Shows a small spinner and ignores taps (saving).
  final bool busy;
  final bool autofocus;

  /// Fill the available width (stacked phone footers).
  final bool expand;

  /// Draw the "+" glyph before the label.
  final bool plus;
  final String? tooltip;

  @override
  Widget build(BuildContext context) {
    var text = label;
    var showPlus = plus;
    if (text.startsWith('+ ')) {
      text = text.substring(2);
      showPlus = true;
    }
    final disabled = onPressed == null || busy;
    final h = small ? Control.heightSm : Control.height;
    final fontSize = small ? 12.0 : 13.0;
    final hPad = small ? 10.0 : 12.0;

    Color fg;
    Color? bg;
    Gradient? gradient;
    Color borderColor;
    bool shadow = true;
    switch (kind) {
      case WebButtonKind.primary:
        fg = Colors.white;
        gradient = Web.primaryGradient;
        borderColor = Colors.transparent;
      case WebButtonKind.secondary:
        fg = active ? Web.orangeInk : Web.stone600;
        bg = Colors.white;
        borderColor = active ? Brand.primary : Web.borderNormal;
      case WebButtonKind.danger:
        fg = Brand.danger;
        bg = const Color.fromRGBO(220, 38, 38, .06);
        borderColor = const Color(0xFFFECACA);
      case WebButtonKind.dangerSolid:
        fg = Colors.white;
        bg = Brand.danger;
        borderColor = Colors.transparent;
      case WebButtonKind.ghost:
        fg = Brand.primaryActive;
        bg = Colors.transparent;
        borderColor = Colors.transparent;
        shadow = false;
    }

    return WebTap(
      onTap: disabled ? null : onPressed,
      autofocus: autofocus,
      tooltip: tooltip,
      builder: (context, st) {
        final ring = <BoxShadow>[
          if (shadow) ...Web.buttonShadow,
          if (st.hovered && shadow)
            const BoxShadow(color: Color.fromRGBO(255, 122, 69, .22), spreadRadius: 2, blurRadius: 0),
          if (st.focused) const BoxShadow(color: Web.orangeInk, spreadRadius: 2, blurRadius: 0),
        ];
        final content = Row(
          mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (busy) ...[
              SizedBox(
                width: 14,
                height: 14,
                child: CircularProgressIndicator(strokeWidth: 2, color: fg),
              ),
              const SizedBox(width: 6),
            ] else if (showPlus) ...[
              Text('+', style: TextStyle(fontSize: 17, height: 1, color: fg, fontWeight: FontWeight.w600)),
              const SizedBox(width: 6),
            ] else if (icon != null) ...[
              Icon(icon, size: small ? 14 : 15, color: fg),
              const SizedBox(width: 6),
            ],
            Flexible(
              child: Text(
                text,
                maxLines: 1,
                softWrap: false,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: fontSize,
                  height: 16 / 13,
                  fontWeight: FontWeight.w600,
                  color: kind == WebButtonKind.ghost && st.hovered ? fg.withValues(alpha: .85) : fg,
                ),
              ),
            ),
            if ((badge ?? 0) > 0) ...[
              const SizedBox(width: 6),
              Container(
                constraints: const BoxConstraints(minWidth: 18, minHeight: 18),
                padding: const EdgeInsets.symmetric(horizontal: 5),
                alignment: Alignment.center,
                decoration: BoxDecoration(color: Brand.primary, borderRadius: BorderRadius.circular(9)),
                child: Text('$badge',
                    style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700, height: 1.2)),
              ),
            ],
          ],
        );
        return Opacity(
          opacity: disabled && !busy ? .5 : 1,
          child: Container(
            constraints: BoxConstraints(minHeight: h),
            padding: EdgeInsets.symmetric(horizontal: hPad, vertical: small ? 5 : 8),
            decoration: BoxDecoration(
              color: bg,
              gradient: gradient,
              borderRadius: BorderRadius.circular(Control.radius),
              border: Border.all(color: borderColor),
              boxShadow: ring,
            ),
            child: content,
          ),
        );
      },
    );
  }
}

/// A page-header action: primary (orange, "+ Add Item" style) or secondary
/// (Export, Import, "← Back"). 34 high, radius 10, never full width.
///
///     HeaderButton('+ Add Item', onPressed: _add)                 // primary
///     HeaderButton('Export', primary: false, onPressed: _export)  // secondary
///     HeaderButton('← Back', primary: false, onPressed: () => Navigator.pop(context))
class HeaderButton extends StatelessWidget {
  const HeaderButton(
    this.label, {
    super.key,
    this.icon,
    required this.onPressed,
    this.primary = true,
    this.danger = false,
    this.busy = false,
    this.plus = false,
    this.tooltip,
  });

  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final bool primary;

  /// Red Delete style (only when [primary] is false).
  final bool danger;
  final bool busy;

  /// Draw the "+" glyph (or start [label] with "+ ").
  final bool plus;
  final String? tooltip;

  @override
  Widget build(BuildContext context) => WebButton(
        label,
        icon: icon,
        onPressed: onPressed,
        busy: busy,
        plus: plus,
        tooltip: tooltip,
        kind: primary
            ? WebButtonKind.primary
            : (danger ? WebButtonKind.danger : WebButtonKind.secondary),
      );
}

// ── Count chips ─────────────────────────────────────────────────────────────

/// Portal StatChip (ui.tsx:172-191): number first (15 / 700 in the chip
/// colour), then the label (12 / 600 stone). Idle = faint white with a
/// hairline border; active (filter on) = colour at 8 % with a 1 px colour
/// border. Tapping toggles the filter. Put chips in a [ChipWrap] - they wrap,
/// never scroll sideways.
///
///     ChipWrap(children: [
///       StatChip('All', 312, color: Color(0xFF3B82F6), active: _f == null, onTap: () => _toggle(null)),
///     ])
class StatChip extends StatelessWidget {
  const StatChip(
    this.label,
    this.value, {
    super.key,
    this.color = const Color(0xFF3B82F6),
    this.active = false,
    this.onTap,
  });

  final String label;

  /// A number (formatted en-IN) or ready text; null / empty hides the number.
  final Object? value;
  final Color color;
  final bool active;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final n = value is num ? fmtNumber(value) : '${value ?? ''}'.trim();
    return Semantics(
      button: onTap != null,
      selected: active,
      child: WebTap(
        onTap: onTap,
        radius: 999,
        scaleOnPress: false,
        builder: (context, st) => Opacity(
          opacity: st.pressed ? .85 : 1,
          child: Container(
            // 15 x 1.2 line + 5 + 5 padding = 28 high.
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: BoxDecoration(
              color: active ? color.withValues(alpha: .08) : const Color.fromRGBO(255, 255, 255, .7),
              borderRadius: BorderRadius.circular(999),
              border: Border.all(
                color: active
                    ? color
                    : (st.focused ? Web.orangeInk : const Color.fromRGBO(0, 0, 0, .08)),
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (n.isNotEmpty) ...[
                  Text(n,
                      style: TextStyle(
                        fontSize: 15,
                        height: 1.2,
                        fontWeight: FontWeight.w700,
                        color: color,
                        fontFeatures: const [FontFeature.tabularFigures()],
                      )),
                  const SizedBox(width: 6),
                ],
                Flexible(
                  child: Text(label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                          fontSize: 12, height: 1.3, fontWeight: FontWeight.w600, color: Web.stone600)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// A row of chips / small controls that wraps onto more lines (gap 8).
class ChipWrap extends StatelessWidget {
  const ChipWrap({super.key, required this.children, this.spacing = 8, this.runSpacing = 8});
  final List<Widget> children;
  final double spacing;
  final double runSpacing;

  @override
  Widget build(BuildContext context) => Wrap(
        spacing: spacing,
        runSpacing: runSpacing,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: children,
      );
}

// ── Tabs and segment pills ──────────────────────────────────────────────────

class UnderlineTab {
  const UnderlineTab(this.label, {this.count, this.icon});
  final String label;

  /// Small count pill after the label; null hides it.
  final int? count;
  final IconData? icon;
}

/// Record / inner tabs (portal P2PRequestSidePanel.tsx:113-119): 13 / 600,
/// idle stone, active dark orange with a 2 px orange underline, hairline
/// bottom border, scrolls sideways. [accent] recolours the active tab (PM
/// 0xFF6366F1, Finance 0xFF0F766E).
///
///     UnderlineTabs(tabs: const [UnderlineTab('Details'), UnderlineTab('Files', count: 3)],
///         index: _tab, onChanged: (i) => setState(() => _tab = i))
class UnderlineTabs extends StatelessWidget {
  const UnderlineTabs({
    super.key,
    required this.tabs,
    required this.index,
    required this.onChanged,
    this.accent,
  });

  /// Plain text tabs.
  UnderlineTabs.labels(List<String> labels,
      {Key? key, required int index, required ValueChanged<int> onChanged, Color? accent})
      : this(key: key, tabs: [for (final l in labels) UnderlineTab(l)], index: index, onChanged: onChanged, accent: accent);

  final List<UnderlineTab> tabs;
  final int index;
  final ValueChanged<int> onChanged;
  final Color? accent;

  @override
  Widget build(BuildContext context) {
    final activeText = accent ?? Web.orangeInk;
    final underline = accent ?? Brand.primary;
    return Stack(
      children: [
        const Positioned(
          left: 0,
          right: 0,
          bottom: 0,
          height: 1,
          child: ColoredBox(color: Color.fromRGBO(0, 0, 0, .08)),
        ),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (var i = 0; i < tabs.length; i++)
                Padding(
                  padding: const EdgeInsets.only(right: 2),
                  child: Semantics(
                    button: true,
                    selected: i == index,
                    child: WebTap(
                      onTap: () => onChanged(i),
                      radius: 6,
                      scaleOnPress: false,
                      builder: (context, st) {
                        final on = i == index;
                        final colour = on ? activeText : Web.stone500;
                        return Container(
                          padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
                          decoration: BoxDecoration(
                            border: Border(
                              bottom: BorderSide(color: on ? underline : Colors.transparent, width: 2),
                            ),
                            color: st.hovered && !on ? const Color.fromRGBO(217, 217, 217, .22) : null,
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              if (tabs[i].icon != null) ...[
                                Icon(tabs[i].icon, size: 15, color: colour),
                                const SizedBox(width: 6),
                              ],
                              Text(tabs[i].label,
                                  maxLines: 1,
                                  style: TextStyle(
                                      fontSize: 13, height: 16 / 13, fontWeight: FontWeight.w600, color: colour)),
                              if (tabs[i].count != null) ...[
                                const SizedBox(width: 6),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                  decoration: BoxDecoration(
                                    color: on ? underline.withValues(alpha: .12) : const Color.fromRGBO(0, 0, 0, .05),
                                    borderRadius: BorderRadius.circular(999),
                                  ),
                                  child: Text('${tabs[i].count}',
                                      style: TextStyle(
                                          fontSize: 11, height: 1.3, fontWeight: FontWeight.w700, color: colour)),
                                ),
                              ],
                            ],
                          ),
                        );
                      },
                    ),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

/// Filter-chip style choice (portal chipBtnStyle, ui.tsx:82-92): 30 high,
/// radius 999, idle white with stone text, active dark orange with white text.
/// Wraps onto several lines.
///
///     SegmentPills(labels: const ['All', 'Mine', 'Open'], index: _i, onChanged: (i) => ...)
class SegmentPills extends StatelessWidget {
  const SegmentPills({
    super.key,
    required this.labels,
    required this.index,
    required this.onChanged,
    this.counts,
  });

  final List<String> labels;
  final int index;
  final ValueChanged<int> onChanged;

  /// Optional count per label (same length), shown in brackets.
  final List<int?>? counts;

  @override
  Widget build(BuildContext context) => Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (var i = 0; i < labels.length; i++)
            Semantics(
              button: true,
              selected: i == index,
              child: WebTap(
                onTap: () => onChanged(i),
                radius: 999,
                builder: (context, st) {
                  final on = i == index;
                  final c = counts != null && i < counts!.length ? counts![i] : null;
                  // 12.5 x 1.3 line + 7 + 7 padding = 30 high (no alignment:
                  // it would stretch the pill to the full row width).
                  return Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
                    decoration: BoxDecoration(
                      color: on ? Web.orangeInk : Colors.white,
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(
                        color: on
                            ? (st.focused ? Colors.white : Web.orangeInk)
                            : (st.hovered ? Web.primaryBorder : const Color.fromRGBO(0, 0, 0, .10)),
                      ),
                    ),
                    child: Text(c == null ? labels[i] : '${labels[i]} ($c)',
                        maxLines: 1,
                        style: TextStyle(
                            fontSize: 12.5, height: 1.3, fontWeight: FontWeight.w600, color: on ? Colors.white : Web.stone600)),
                  );
                },
              ),
            ),
        ],
      );
}

// ── Filter button ───────────────────────────────────────────────────────────

/// The portal's one Filter button (FilterMenu.tsx:63-99). Wide windows open an
/// anchored popover (320 wide); phones a bottom sheet. Fields apply live -
/// there is no Apply step; "Clear filters" resets, "Done" closes. Menus may
/// close on an outside tap.
///
///     FilterButton(
///       active: countSet([_type, _status]),
///       onClear: () => setState(() { _type = null; _status = null; }),
///       builder: (ctx, setS) => [
///         AppSelect<String>(label: 'All Types', value: _type, options: opts,
///             onChanged: (o) { setState(() => _type = o?.value); setS(() {}); }),
///       ],
///     )
///
/// Same constructor as the older Store `FilterButton`, which it replaces.
class FilterButton extends StatefulWidget {
  const FilterButton({super.key, required this.active, required this.builder, required this.onClear});

  /// How many filters are set (badge; 0 = none).
  final int active;

  /// The filter fields; [setState] rebuilds the open panel after a change.
  final List<Widget> Function(BuildContext context, StateSetter setState) builder;
  final VoidCallback onClear;

  @override
  State<FilterButton> createState() => _FilterButtonState();
}

class _FilterButtonState extends State<FilterButton> {
  final _link = LayerLink();
  OverlayEntry? _entry;
  bool _open = false;

  @override
  void didUpdateWidget(FilterButton old) {
    super.didUpdateWidget(old);
    _entry?.markNeedsBuild();
  }

  @override
  void dispose() {
    _entry?.remove();
    _entry = null;
    super.dispose();
  }

  void _close() {
    _entry?.remove();
    _entry = null;
    if (mounted) setState(() => _open = false);
  }

  Widget _fields(BuildContext ctx, StateSetter setS, {required VoidCallback onDone}) {
    final active = widget.active;
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final w in widget.builder(ctx, setS)) Padding(padding: const EdgeInsets.only(bottom: 10), child: w),
        const SizedBox(height: 2),
        Row(
          children: [
            WebButton('Clear filters', kind: WebButtonKind.ghost, small: true, onPressed: active > 0
                ? () {
                    widget.onClear();
                    setS(() {});
                  }
                : null),
            const Spacer(),
            WebButton('Done', onPressed: onDone),
          ],
        ),
      ],
    );
  }

  void _openPopover() {
    final box = context.findRenderObject() as RenderBox;
    final origin = box.localToGlobal(Offset.zero);
    final screen = MediaQuery.sizeOf(context);
    const w = 320.0;
    final below = screen.height - (origin.dy + box.size.height) - 16;
    final above = origin.dy - 16;
    final flip = below < 300 && above > below;
    final maxH = (flip ? above : below).clamp(180.0, 520.0);
    // Right edge of the panel on the button's right edge, unless that would
    // push it off the left of the screen.
    final alignRight = origin.dx + box.size.width - w >= 8;
    _entry = OverlayEntry(
      builder: (ctx) => Stack(
        children: [
          Positioned.fill(
            child: GestureDetector(behavior: HitTestBehavior.translucent, onTap: _close),
          ),
          CompositedTransformFollower(
            link: _link,
            showWhenUnlinked: false,
            targetAnchor: flip
                ? (alignRight ? Alignment.topRight : Alignment.topLeft)
                : (alignRight ? Alignment.bottomRight : Alignment.bottomLeft),
            followerAnchor: flip
                ? (alignRight ? Alignment.bottomRight : Alignment.bottomLeft)
                : (alignRight ? Alignment.topRight : Alignment.topLeft),
            offset: Offset(0, flip ? -4 : 4),
            child: SizedBox(
              width: w,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: const [
                    BoxShadow(offset: Offset(0, 16), blurRadius: 36, color: Color.fromRGBO(0, 0, 0, .14)),
                  ],
                ),
                child: Material(
                  color: Colors.white,
                  clipBehavior: Clip.antiAlias,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: const BorderSide(color: Color.fromRGBO(0, 0, 0, .08)),
                  ),
                  child: ConstrainedBox(
                    constraints: BoxConstraints(maxHeight: maxH.toDouble()),
                    child: StatefulBuilder(
                      builder: (c, setS) => SingleChildScrollView(
                        padding: const EdgeInsets.all(14),
                        child: _fields(c, setS, onDone: _close),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
    Overlay.of(context).insert(_entry!);
    setState(() => _open = true);
  }

  Future<void> _openSheet() {
    setState(() => _open = true);
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(18))),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setS) => Padding(
          padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(ctx).bottom),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 14, 8, 6),
                child: Row(children: [
                  const Expanded(
                    child: Text('Filters',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: Web.ink)),
                  ),
                  WebButton('Clear filters', kind: WebButtonKind.ghost, small: true, onPressed: widget.active > 0
                      ? () {
                          widget.onClear();
                          setS(() {});
                        }
                      : null),
                  IconButton(
                    tooltip: 'Close',
                    icon: const Icon(Ph.x, size: 18),
                    onPressed: () => Navigator.pop(ctx),
                  ),
                ]),
              ),
              Flexible(
                child: ListView(
                  shrinkWrap: true,
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
                  children: [
                    for (final w in widget.builder(ctx, setS))
                      Padding(padding: const EdgeInsets.only(bottom: 12), child: w),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
                child: WebButton('Done', kind: WebButtonKind.primary, expand: true, onPressed: () => Navigator.pop(ctx)),
              ),
            ],
          ),
        ),
      ),
    ).whenComplete(() {
      if (mounted) setState(() => _open = false);
    });
  }

  @override
  Widget build(BuildContext context) {
    return CompositedTransformTarget(
      link: _link,
      child: WebButton(
        'Filter',
        icon: Ph.funnelSimple,
        active: widget.active > 0,
        badge: widget.active,
        onPressed: () {
          if (_open && _entry != null) {
            _close();
          } else if (webNarrow(context)) {
            _openSheet();
          } else {
            _openPopover();
          }
        },
      ),
    );
  }
}
