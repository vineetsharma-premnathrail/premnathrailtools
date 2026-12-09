import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../api/api.dart';
import '../theme.dart';
import 'ph_icons.dart';

// Phosphor Regular glyphs used only by this file (declared locally so the
// shared Ph class stays untouched). Code points: phosphor_icons_regular.dart.
class _P {
  _P._();
  static const x = IconData(0xe4f6, fontFamily: 'PhosphorRegular');
  static const notePencil = IconData(0xe34c, fontFamily: 'PhosphorRegular');
  static const pencilSimple = IconData(0xe3b4, fontFamily: 'PhosphorRegular');
  static const calendarBlank = IconData(0xe10a, fontFamily: 'PhosphorRegular');
  static const check = IconData(0xe182, fontFamily: 'PhosphorRegular');
  static const magnifyingGlass = IconData(0xe30c, fontFamily: 'PhosphorRegular');
}

// Tokens of the portal's form controls (ui.tsx inputStyle, FormSheet.tsx,
// Select.tsx, globals.css). Spec: docs/web-design-parity.md 8.2 - 8.4.
const _disabledFill = Color(0xFFF5F5F4);
const _errorRed = Color(0xFFB91C1C);
const _requiredRed = Color(0xFFBE123C);
const _helperGrey = Color(0xFF64748B);
const _hoverRow = Color(0xFFFAF9F7);
const _selectedRow = Color.fromRGBO(244, 113, 59, .08);
const _fieldText = TextStyle(fontSize: 13, height: 16 / 13, color: Web.ink);

/// The portal's FormSheet (components/shared/FormSheet.tsx): a popup at the
/// top-centre of the screen with a header (icon tile, title, subtitle, X), a
/// scrolling body and a footer with Cancel and Save. On a phone it is the
/// same popup, full width minus 32. It never closes on a tap outside - only
/// through X, Cancel or Escape (never while saving), so typed text is safe.
///
///     final saved = await showFormSheet(context,
///       title: 'New requisition',
///       subtitle: 'Raise a purchase request',        // optional
///       saveLabel: 'Create',
///       builder: (ctx, setS) => [ AppTextField(...), AppSelect(...) ],
///       onSave: () async { await Api.post('/p2p/requisitions', data: {...}); },
///     );
///     if (saved) list.reload();
///
/// `onSave` throws a String for a local validation message, or lets the
/// API error through (its reason is shown in the banner at the top).
/// [width] overrides the panel's maximum width (default 560, the portal's
/// single-column form; pass 960 for a two-column layout built with [FormRow]).
Future<bool> showFormSheet(
  BuildContext context, {
  required String title,
  required List<Widget> Function(BuildContext context, StateSetter setState) builder,
  required Future<void> Function() onSave,
  String saveLabel = 'Save',
  String? subtitle,
  IconData? icon,
  double? width,
}) async {
  final ok = await showGeneralDialog<bool>(
    context: context,
    barrierDismissible: false,
    barrierLabel: title,
    barrierColor: const Color.fromRGBO(20, 14, 8, .35),
    transitionDuration: const Duration(milliseconds: 220),
    transitionBuilder: (ctx, anim, secondary, child) {
      final eased = CurveTween(curve: const Cubic(.22, 1, .36, 1)).animate(anim);
      return FadeTransition(
        opacity: anim,
        child: ScaleTransition(
          scale: Tween<double>(begin: .96, end: 1).animate(eased),
          alignment: Alignment.topCenter,
          child: child,
        ),
      );
    },
    pageBuilder: (ctx, a, s) => _FormSheet(
      title: title,
      subtitle: subtitle,
      icon: icon,
      width: width,
      builder: builder,
      onSave: onSave,
      saveLabel: saveLabel,
    ),
  );
  return ok == true;
}

/// Runs [onEscape] when Escape is pressed anywhere inside, even when no field
/// has the focus (the popup then takes the focus itself).
class _EscapeScope extends StatefulWidget {
  const _EscapeScope({required this.onEscape, required this.child});
  final VoidCallback onEscape;
  final Widget child;

  @override
  State<_EscapeScope> createState() => _EscapeScopeState();
}

class _EscapeScopeState extends State<_EscapeScope> {
  final _node = FocusNode(debugLabel: 'escape scope');

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      // Only when nothing inside took the focus (a field with autofocus wins).
      final f = FocusManager.instance.primaryFocus;
      if (f == null || f is FocusScopeNode) _node.requestFocus();
    });
  }

  @override
  void dispose() {
    _node.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => CallbackShortcuts(
        bindings: {const SingleActivator(LogicalKeyboardKey.escape): widget.onEscape},
        child: Focus(focusNode: _node, skipTraversal: true, child: widget.child),
      );
}

class _FormSheet extends StatefulWidget {
  const _FormSheet({
    required this.title,
    required this.builder,
    required this.onSave,
    required this.saveLabel,
    this.subtitle,
    this.icon,
    this.width,
  });
  final String title;
  final String? subtitle;
  final IconData? icon;
  final double? width;
  final List<Widget> Function(BuildContext, StateSetter) builder;
  final Future<void> Function() onSave;
  final String saveLabel;

  @override
  State<_FormSheet> createState() => _FormSheetState();
}

class _FormSheetState extends State<_FormSheet> {
  final _scroll = ScrollController();
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  void _cancel() {
    if (!_saving) Navigator.pop(context, false);
  }

  Future<void> _save() async {
    if (_saving) return;
    FocusScope.of(context).unfocus();
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await widget.onSave();
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      if (mounted) {
        setState(() {
          _saving = false;
          _error = e is String ? e : ApiClient.describe(e);
        });
        // The banner sits at the top of the body: bring it into view.
        if (_scroll.hasClients) _scroll.animateTo(0, duration: const Duration(milliseconds: 180), curve: Curves.easeOut);
      }
    }
  }

  IconData get _icon {
    if (widget.icon != null) return widget.icon!;
    final t = widget.title.toLowerCase();
    return t.startsWith('edit') || t.startsWith('update') || t.startsWith('change') ? _P.pencilSimple : _P.notePencil;
  }

  @override
  Widget build(BuildContext context) {
    final mq = MediaQuery.of(context);
    final fields = widget.builder;
    return PopScope(
      canPop: !_saving,
      child: _EscapeScope(
        onEscape: _cancel,
        child: SafeArea(
          child: Padding(
            // Overlay padding 24 x 16; the keyboard shrinks the room.
            padding: EdgeInsets.fromLTRB(16, 24, 16, 24 + mq.viewInsets.bottom),
            child: Align(
              alignment: Alignment.topCenter,
              child: ConstrainedBox(
                constraints: BoxConstraints(maxWidth: widget.width ?? 560),
                child: Material(
                  color: Colors.white,
                  clipBehavior: Clip.antiAlias,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(Control.cardRadius)),
                  elevation: 0,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(Control.cardRadius),
                      boxShadow: Web.dialogShadow,
                    ),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        _header(),
                        Flexible(
                          child: Scrollbar(
                            controller: _scroll,
                            child: SingleChildScrollView(
                              controller: _scroll,
                              keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
                              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
                              child: StatefulBuilder(
                                builder: (ctx, setS) {
                                  final items = fields(ctx, setS);
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      if (_error != null) Padding(padding: const EdgeInsets.only(bottom: 14), child: _SheetError(_error!)),
                                      for (var i = 0; i < items.length; i++)
                                        Padding(
                                          padding: EdgeInsets.only(bottom: i == items.length - 1 ? 0 : 14),
                                          child: items[i],
                                        ),
                                    ],
                                  );
                                },
                              ),
                            ),
                          ),
                        ),
                        _footer(),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _header() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
        decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: Web.line))),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Container(
              width: 42,
              height: 42,
              decoration: BoxDecoration(
                color: const Color.fromRGBO(255, 122, 69, .10),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(_icon, size: 22, color: Web.orangeInk),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(widget.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 20, height: 1.25, fontWeight: FontWeight.w700, color: Web.ink)),
                  if (widget.subtitle != null && widget.subtitle!.isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.only(top: 2),
                      child: Text(widget.subtitle!,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 13, height: 1.35, color: _helperGrey)),
                    ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              tooltip: 'Cancel',
              icon: const Icon(_P.x, size: 20),
              color: _helperGrey,
              onPressed: _saving ? null : _cancel,
            ),
          ],
        ),
      );

  Widget _footer() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        decoration: const BoxDecoration(border: Border(top: BorderSide(color: Web.line))),
        child: Align(
          alignment: Alignment.centerRight,
          child: Wrap(
            alignment: WrapAlignment.end,
            spacing: 10,
            runSpacing: 10,
            children: [
              OutlinedButton(
                onPressed: _saving ? null : _cancel,
                child: const Text('Cancel'),
              ),
              _GradientButton(
                label: _saving ? 'Saving…' : widget.saveLabel,
                busy: _saving,
                onPressed: _saving ? null : _save,
              ),
            ],
          ),
        ),
      );
}

/// Inline error banner of the sheet (FormSheet.tsx SheetError).
class _SheetError extends StatelessWidget {
  const _SheetError(this.message);
  final String message;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        decoration: BoxDecoration(
          color: const Color.fromRGBO(220, 38, 38, .08),
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: const Color.fromRGBO(220, 38, 38, .2)),
        ),
        child: Text(message, style: const TextStyle(fontSize: 13, height: 1.4, color: _errorRed)),
      );
}

/// Primary button: the portal's orange gradient, 34 high, white 13 / 600 text.
class _GradientButton extends StatelessWidget {
  const _GradientButton({required this.label, required this.onPressed, this.busy = false});
  final String label;
  final VoidCallback? onPressed;
  final bool busy;

  @override
  Widget build(BuildContext context) {
    final disabled = onPressed == null;
    return Opacity(
      opacity: disabled && !busy ? .5 : (busy ? .8 : 1),
      child: Material(
        color: Colors.transparent,
        child: Ink(
          decoration: BoxDecoration(
            gradient: Web.primaryGradient,
            borderRadius: BorderRadius.circular(Control.radius),
            boxShadow: Web.buttonShadow,
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(Control.radius),
            onTap: onPressed,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: Control.height, minWidth: 72),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    if (busy) ...[
                      const SizedBox(
                          width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),
                      const SizedBox(width: 8),
                    ],
                    Text(label,
                        style: const TextStyle(
                            fontSize: 13, height: 16 / 13, fontWeight: FontWeight.w600, color: Colors.white)),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Label above a field (portal: 12.5 / 600 #334155, margin-bottom 6, a red
/// "*" when required).
class FieldLabel extends StatelessWidget {
  const FieldLabel(this.label, {super.key, this.required = false});
  final String label;
  final bool required;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Text.rich(
          TextSpan(
            // A label typed as "Name *" is required too: the star red, never grey (owner, 2026-12-09).
            text: label.endsWith(' *') ? label.substring(0, label.length - 2) : label,
            children: [if (required || label.endsWith(' *')) const TextSpan(text: ' *', style: TextStyle(color: _requiredRed))],
          ),
          style: const TextStyle(fontSize: 12.5, height: 1.3, fontWeight: FontWeight.w600, color: Brand.secondary),
        ),
      );
}

/// A label above, any control below, then the helper or error line (helper 12
/// #64748B, error 12 #B91C1C, margin-top 6). Wrap custom controls in this to
/// match [AppTextField] / [AppSelect] / [DateField].
class LabeledField extends StatelessWidget {
  const LabeledField({super.key, required this.label, required this.child, this.required = false, this.helperText, this.errorText});
  final String label;
  final Widget child;
  final bool required;
  final String? helperText;
  final String? errorText;

  @override
  Widget build(BuildContext context) {
    final hasError = errorText != null && errorText!.isNotEmpty;
    final note = hasError ? errorText! : helperText;
    return Column(
      // Stretch: the field box fills the width it is given.
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        if (label.isNotEmpty) FieldLabel(label, required: required),
        child,
        if (note != null && note.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(note,
                style: TextStyle(fontSize: 12, height: 1.35, color: hasError ? _errorRed : _helperGrey)),
          ),
      ],
    );
  }
}

/// Two or more fields side by side on a wide popup, stacked on a narrow one
/// (the portal's `Row`: auto-fit columns, gap 12).
class FormRow extends StatelessWidget {
  const FormRow({super.key, required this.children, this.gap = 12, this.minChildWidth = 220});
  final List<Widget> children;
  final double gap;
  final double minChildWidth;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
        builder: (context, box) {
          final n = children.length;
          final sideBySide = n > 1 && box.maxWidth >= minChildWidth * n + gap * (n - 1);
          if (sideBySide) {
            return Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (var i = 0; i < n; i++) ...[
                  if (i > 0) SizedBox(width: gap),
                  Expanded(child: children[i]),
                ],
              ],
            );
          }
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (var i = 0; i < n; i++) ...[
                if (i > 0) SizedBox(height: 14),
                children[i],
              ],
            ],
          );
        },
      );
}

/// The one field box (portal inputStyle): 34 high, white, radius 10, thin
/// border; hover = soft orange border, focus = orange border + 3 px ring,
/// disabled = grey fill. Text fields and select triggers both use it.
class _FieldShell extends StatefulWidget {
  const _FieldShell({
    required this.child,
    this.enabled = true,
    this.hasError = false,
    this.focused = false,
    this.onTap,
    this.activatable = false,
    this.padding = const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
  });
  final Widget child;
  final bool enabled;
  final bool hasError;
  final bool focused;
  final VoidCallback? onTap;

  /// Button-like (select, date): reachable by keyboard, Enter / Space opens.
  final bool activatable;
  final EdgeInsetsGeometry padding;

  @override
  State<_FieldShell> createState() => _FieldShellState();
}

class _FieldShellState extends State<_FieldShell> {
  bool _hover = false;
  bool _keyboardFocus = false;

  @override
  Widget build(BuildContext context) {
    final w = widget;
    final focused = w.focused || _keyboardFocus;
    final hover = _hover && w.enabled && !focused;
    final Color border = !w.enabled
        ? Web.borderLight
        : w.hasError
            ? _errorRed
            : focused
                ? Brand.primary
                : hover
                    ? Web.primaryBorder
                    : Web.borderNormal;
    final box = AnimatedContainer(
      duration: const Duration(milliseconds: 150),
      constraints: const BoxConstraints(minHeight: Control.height),
      padding: w.padding,
      decoration: BoxDecoration(
        color: w.enabled ? Colors.white : _disabledFill,
        borderRadius: BorderRadius.circular(Control.radius),
        border: Border.all(color: border),
        boxShadow: [
          if (focused && w.enabled)
            const BoxShadow(color: Color.fromRGBO(255, 122, 69, .18), spreadRadius: 3)
          else if (hover)
            const BoxShadow(color: Color.fromRGBO(255, 122, 69, .10), spreadRadius: 2),
        ],
      ),
      child: w.child,
    );
    Widget result = GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: w.enabled ? w.onTap : null,
      child: box,
    );
    if (w.activatable && w.enabled && w.onTap != null) {
      result = FocusableActionDetector(
        mouseCursor: SystemMouseCursors.click,
        onShowFocusHighlight: (v) => setState(() => _keyboardFocus = v),
        actions: {
          ActivateIntent: CallbackAction<ActivateIntent>(onInvoke: (_) {
            w.onTap!();
            return null;
          }),
        },
        child: result,
      );
    }
    return MouseRegion(
      cursor: w.enabled && w.activatable ? SystemMouseCursors.click : MouseCursor.defer,
      onEnter: (_) => setState(() => _hover = true),
      onExit: (_) => setState(() => _hover = false),
      child: result,
    );
  }
}

/// Icons placed inside a field's right edge stay small enough to keep the
/// field at the portal's 34 px.
Widget _inField(Widget w) => IconButtonTheme(
      data: IconButtonThemeData(
        style: IconButton.styleFrom(
          minimumSize: const Size(24, 24),
          padding: EdgeInsets.zero,
          iconSize: 16,
          visualDensity: VisualDensity.compact,
          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        ),
      ),
      child: IconTheme.merge(data: const IconThemeData(size: 16, color: Web.stone500), child: w),
    );

/// The portal field look as a plain [InputDecoration], for the few screens
/// that still build a TextField / InputDecorator themselves: white, thin
/// border, radius 10, 34 high, the label inside the field. Prefer
/// [AppTextField] / [AppSelect] / [DateField] (label above the field, orange
/// focus ring) - or wrap a custom control in [LabeledField].
InputDecoration fieldDecoration(String label,
    {bool required = false, String? hint, Widget? suffix, String? errorText, String? helperText, Widget? prefix}) {
  OutlineInputBorder b(Color c, [double w = 1]) => OutlineInputBorder(
      borderRadius: BorderRadius.circular(Control.radius), borderSide: BorderSide(color: c, width: w));
  return InputDecoration(
    labelText: required ? '$label *' : label,
    hintText: hint,
    errorText: errorText,
    errorMaxLines: 4,
    helperText: helperText,
    helperMaxLines: 3,
    isDense: true,
    prefixIcon: prefix,
    suffixIcon: suffix == null ? null : _inField(suffix),
    // Icons in the field never make it taller than a plain field.
    suffixIconConstraints: const BoxConstraints(minWidth: 34, minHeight: 24),
    filled: true,
    // Read-only / locked fields read as greyed out, like the portal.
    fillColor: WidgetStateColor.resolveWith((s) => s.contains(WidgetState.disabled) ? _disabledFill : Colors.white),
    hoverColor: Colors.white,
    border: b(Web.borderNormal),
    enabledBorder: b(Web.borderNormal),
    focusedBorder: b(Brand.primary, 1.5),
    errorBorder: b(_errorRed),
    focusedErrorBorder: b(_errorRed, 1.5),
    disabledBorder: b(Web.borderLight),
  );
}

/// Text / number / multi-line field. The label sits above the box.
class AppTextField extends StatefulWidget {
  const AppTextField({
    super.key,
    required this.label,
    this.controller,
    this.initialValue,
    this.onChanged,
    this.required = false,
    this.maxLines = 1,
    this.keyboardType,
    this.hint,
    this.enabled = true,
    this.obscureText = false,
    this.errorText,
    this.helperText,
    this.textInputAction,
    this.onSubmitted,
    this.autofocus = false,
    this.maxLength,
    this.suffix,
    this.readOnly = false,
  });

  final String label;
  final TextEditingController? controller;
  final String? initialValue;
  final ValueChanged<String>? onChanged;
  final bool required;
  final int maxLines;
  final TextInputType? keyboardType;
  final String? hint;
  final bool enabled;

  /// Hides the typing (passwords, PINs); forces one line.
  final bool obscureText;

  /// Red message under the field (inline validation).
  final String? errorText;

  /// Grey help line under the field.
  final String? helperText;
  final TextInputAction? textInputAction;
  final ValueChanged<String>? onSubmitted;
  final bool autofocus;
  final int? maxLength;

  /// Icon / button inside the right edge (unit, clear, show password).
  final Widget? suffix;
  final bool readOnly;

  /// Numeric keyboard with decimals.
  static const number = TextInputType.numberWithOptions(decimal: true);

  @override
  State<AppTextField> createState() => _AppTextFieldState();
}

class _AppTextFieldState extends State<AppTextField> {
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    _focus.addListener(_onFocus);
  }

  void _onFocus() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _focus.removeListener(_onFocus);
    _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final w = widget;
    final lines = w.obscureText ? 1 : w.maxLines;
    final hasError = w.errorText != null && w.errorText!.isNotEmpty;
    final field = Semantics(
      label: w.label,
      textField: true,
      child: TextFormField(
        controller: w.controller,
        initialValue: w.controller == null ? w.initialValue : null,
        focusNode: _focus,
        onChanged: w.onChanged,
        maxLines: lines,
        minLines: lines > 1 ? math.min(lines, 3) : 1,
        enabled: w.enabled,
        readOnly: w.readOnly,
        obscureText: w.obscureText,
        enableSuggestions: !w.obscureText,
        autocorrect: !w.obscureText,
        autofocus: w.autofocus,
        maxLength: w.maxLength,
        textInputAction: w.textInputAction,
        onFieldSubmitted: w.onSubmitted,
        cursorColor: Brand.primary,
        style: _fieldText.copyWith(color: w.enabled ? Web.ink : Web.stone500),
        keyboardType: w.keyboardType ??
            (w.obscureText ? TextInputType.visiblePassword : (lines > 1 ? TextInputType.multiline : null)),
        decoration: InputDecoration(
          isCollapsed: true,
          filled: false,
          contentPadding: EdgeInsets.zero,
          border: InputBorder.none,
          enabledBorder: InputBorder.none,
          focusedBorder: InputBorder.none,
          disabledBorder: InputBorder.none,
          errorBorder: InputBorder.none,
          focusedErrorBorder: InputBorder.none,
          hoverColor: Colors.transparent,
          hintText: w.hint,
          hintStyle: const TextStyle(fontSize: 13, height: 16 / 13, color: Web.stone500),
          counterText: '',
        ),
      ),
    );
    return LabeledField(
      label: w.label,
      required: w.required,
      helperText: w.helperText,
      errorText: w.errorText,
      child: _FieldShell(
        enabled: w.enabled,
        hasError: hasError,
        focused: _focus.hasFocus,
        onTap: _focus.requestFocus,
        padding: w.suffix == null
            ? const EdgeInsets.symmetric(horizontal: 12, vertical: 8)
            : const EdgeInsets.fromLTRB(12, 4, 6, 4),
        child: w.suffix == null
            ? field
            : Row(
                crossAxisAlignment: lines > 1 ? CrossAxisAlignment.start : CrossAxisAlignment.center,
                children: [
                  Expanded(child: field),
                  const SizedBox(width: 6),
                  _inField(w.suffix!),
                ],
              ),
      ),
    );
  }
}

/// One choice for [AppSelect] / [ChoicePills]. [group] puts a small caps
/// header above the first option of each group (options must be in group order).
class Option<T> {
  const Option(this.value, this.label, {this.subtitle, this.group});
  final T value;
  final String label;
  final String? subtitle;
  final String? group;
}

/// The portal's shared Select: looks like a field, opens a searchable list
/// right under the field (wider than 640 px) or a bottom sheet (phone).
/// Give fixed [options], or [loadOptions] to fetch them (search text passed).
class AppSelect<T> extends StatefulWidget {
  const AppSelect({
    super.key,
    required this.label,
    required this.value,
    required this.onChanged,
    this.options,
    this.loadOptions,
    this.valueLabel,
    this.required = false,
    this.enabled = true,
    this.clearable = true,
    this.hint = 'Select…',
  });

  final String label;
  final T? value;
  final ValueChanged<Option<T>?> onChanged;
  final List<Option<T>>? options;
  final Future<List<Option<T>>> Function(String search)? loadOptions;

  /// Text for the current value when it is not in [options] (loaded lists).
  final String? valueLabel;
  final bool required;
  final bool enabled;
  final bool clearable;

  /// Grey text while nothing is chosen.
  final String hint;

  @override
  State<AppSelect<T>> createState() => _AppSelectState<T>();
}

class _AppSelectState<T> extends State<AppSelect<T>> {
  final _anchor = GlobalKey();
  bool _open = false;

  String get _display {
    final w = widget;
    if (w.value == null) return '';
    for (final o in w.options ?? <Option<T>>[]) {
      if (o.value == w.value) return o.label;
    }
    return w.valueLabel ?? w.value.toString();
  }

  Future<void> _pick() async {
    final w = widget;
    if (_open || !w.enabled) return;
    final box = _anchor.currentContext?.findRenderObject() as RenderBox?;
    if (box == null || !box.attached) return;
    final rect = box.localToGlobal(Offset.zero) & box.size;
    final wide = MediaQuery.sizeOf(context).width > Web.narrow;
    final canClear = w.clearable && !w.required;
    setState(() => _open = true);
    _Picked<T>? picked;
    try {
      if (wide) {
        picked = await Navigator.of(context).push<_Picked<T>>(_AnchoredRoute<T>(
          anchor: rect,
          child: Builder(
            builder: (ctx) => _Popover(
              child: _SelectList<T>(
                popover: true,
                options: w.options,
                loadOptions: w.loadOptions,
                current: w.value,
                clearable: canClear,
                onPick: (o) => Navigator.pop(ctx, _Picked<T>(o)),
              ),
              onEscape: () => Navigator.pop(ctx),
            ),
          ),
        ));
      } else {
        picked = await showModalBottomSheet<_Picked<T>>(
          context: context,
          isScrollControlled: true,
          useSafeArea: true,
          backgroundColor: Colors.white,
          shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(18))),
          builder: (_) => _SelectSheet<T>(
              title: w.label,
              options: w.options,
              loadOptions: w.loadOptions,
              current: w.value,
              clearable: canClear),
        );
      }
    } finally {
      if (mounted) setState(() => _open = false);
    }
    if (picked != null) w.onChanged(picked.option);
  }

  @override
  Widget build(BuildContext context) {
    final w = widget;
    final text = _display;
    final empty = text.isEmpty;
    return LabeledField(
      label: w.label,
      required: w.required,
      child: KeyedSubtree(
        key: _anchor,
        child: Semantics(
          button: true,
          enabled: w.enabled,
          label: w.label,
          value: text,
          child: _FieldShell(
            enabled: w.enabled,
            focused: _open,
            activatable: true,
            onTap: _pick,
            child: Row(
              children: [
                Expanded(
                  child: Text(empty ? w.hint : text,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: _fieldText.copyWith(color: empty || !w.enabled ? Web.stone500 : Web.ink)),
                ),
                const SizedBox(width: 8),
                AnimatedRotation(
                  turns: _open ? .5 : 0,
                  duration: const Duration(milliseconds: 150),
                  child: const Icon(Ph.caretDown, size: 14, color: Web.stone500),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Picked<T> {
  const _Picked(this.option);
  final Option<T>? option;
}

/// A transparent popup route that lets its [child] float under (or above) the
/// field it belongs to. A tap outside closes it (menus may, forms may not).
class _AnchoredRoute<T> extends PopupRoute<_Picked<T>> {
  _AnchoredRoute({required this.anchor, required this.child});
  final Rect anchor;
  final Widget child;

  @override
  Color? get barrierColor => null;
  @override
  bool get barrierDismissible => true;
  @override
  String? get barrierLabel => 'Close list';
  @override
  Duration get transitionDuration => const Duration(milliseconds: 120);

  @override
  Widget buildPage(BuildContext context, Animation<double> animation, Animation<double> secondaryAnimation) {
    final insets = MediaQuery.of(context).viewInsets.bottom;
    final top = MediaQuery.of(context).padding.top;
    return LayoutBuilder(
      builder: (context, box) {
        const gap = 4.0, edge = 8.0;
        final screen = box.biggest;
        final below = screen.height - insets - anchor.bottom - gap - edge;
        final above = anchor.top - gap - edge - top;
        // Flips above the field when there is little room below (portal rule).
        final openUp = below < 220 && above > below;
        final maxH = math.min(320.0, math.max(120.0, openUp ? above : below));
        final width = math.min(math.max(anchor.width, 200.0), screen.width - 2 * edge);
        final left = anchor.left.clamp(edge, math.max(edge, screen.width - edge - width)).toDouble();
        return FadeTransition(
          opacity: animation,
          child: Stack(
            fit: StackFit.expand,
            children: [
              Positioned(
                left: left,
                width: width,
                top: openUp ? null : anchor.bottom + gap,
                bottom: openUp ? screen.height - anchor.top + gap : null,
                child: ConstrainedBox(constraints: BoxConstraints(maxHeight: maxH), child: child),
              ),
            ],
          ),
        );
      },
    );
  }
}

/// The dropdown surface: white, radius 12, hairline border, soft deep shadow.
class _Popover extends StatelessWidget {
  const _Popover({required this.child, required this.onEscape});
  final Widget child;
  final VoidCallback onEscape;

  @override
  Widget build(BuildContext context) => DecoratedBox(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color.fromRGBO(0, 0, 0, .08)),
          boxShadow: const [BoxShadow(offset: Offset(0, 16), blurRadius: 36, color: Color.fromRGBO(0, 0, 0, .14))],
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(11),
          child: Material(color: Colors.white, child: _EscapeScope(onEscape: onEscape, child: child)),
        ),
      );
}

/// Phone: the same list in a bottom sheet with a title, Clear and close.
class _SelectSheet<T> extends StatelessWidget {
  const _SelectSheet({required this.title, this.options, this.loadOptions, this.current, required this.clearable});
  final String title;
  final List<Option<T>>? options;
  final Future<List<Option<T>>> Function(String)? loadOptions;
  final T? current;
  final bool clearable;

  @override
  Widget build(BuildContext context) {
    // Lifted above the keyboard so the matches stay visible while typing.
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: FractionallySizedBox(
        heightFactor: 0.8,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 8, 4),
              child: Row(
                children: [
                  Expanded(
                    child: Text(title,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: Web.ink)),
                  ),
                  if (clearable && current != null)
                    TextButton(onPressed: () => Navigator.pop(context, _Picked<T>(null)), child: const Text('Clear')),
                  IconButton(
                      tooltip: 'Close',
                      icon: const Icon(_P.x, size: 20),
                      color: _helperGrey,
                      onPressed: () => Navigator.pop(context)),
                ],
              ),
            ),
            Expanded(
              child: _SelectList<T>(
                popover: false,
                options: options,
                loadOptions: loadOptions,
                current: current,
                clearable: false,
                onPick: (o) => Navigator.pop(context, _Picked<T>(o)),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ListRow<T> {
  const _ListRow.header(String this.header)
      : option = null,
        clear = false;
  const _ListRow.option(Option<T> this.option)
      : header = null,
        clear = false;
  const _ListRow.clear()
      : header = null,
        option = null,
        clear = true;
  final String? header;
  final Option<T>? option;
  final bool clear;
}

/// The searchable option list shared by the popover and the phone sheet.
class _SelectList<T> extends StatefulWidget {
  const _SelectList({
    required this.popover,
    required this.onPick,
    required this.clearable,
    this.options,
    this.loadOptions,
    this.current,
  });
  final bool popover;
  final List<Option<T>>? options;
  final Future<List<Option<T>>> Function(String)? loadOptions;
  final T? current;
  final bool clearable;
  final ValueChanged<Option<T>?> onPick;

  @override
  State<_SelectList<T>> createState() => _SelectListState<T>();
}

class _SelectListState<T> extends State<_SelectList<T>> {
  String _search = '';
  List<Option<T>>? _loaded;
  Object? _error;
  int _token = 0;
  Timer? _debounce;

  @override
  void initState() {
    super.initState();
    if (widget.loadOptions != null) _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    final t = ++_token;
    setState(() => _error = null);
    try {
      final r = await widget.loadOptions!(_search);
      if (mounted && t == _token) setState(() => _loaded = r);
    } catch (e) {
      if (mounted && t == _token) setState(() => _error = e);
    }
  }

  List<_ListRow<T>>? _rows() {
    final all = widget.options ?? _loaded;
    if (all == null) return null;
    final q = _search.trim().toLowerCase();
    final shown = widget.loadOptions != null
        ? all
        : all.where((o) => q.isEmpty || o.label.toLowerCase().contains(q) || (o.subtitle ?? '').toLowerCase().contains(q)).toList();
    final rows = <_ListRow<T>>[];
    if (widget.clearable && widget.current != null && q.isEmpty) rows.add(const _ListRow.clear());
    String? group;
    for (final o in shown) {
      if (o.group != null && o.group != group) rows.add(_ListRow.header(o.group!));
      group = o.group;
      rows.add(_ListRow.option(o));
    }
    return rows;
  }

  @override
  Widget build(BuildContext context) {
    final rows = _rows();
    final optionCount = (widget.options ?? _loaded)?.length ?? 0;
    final showSearch = widget.loadOptions != null || optionCount > 8 || !widget.popover;
    final popover = widget.popover;

    Widget body;
    if (_error != null) {
      body = Padding(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(ApiClient.describe(_error!),
                style: const TextStyle(fontSize: 12.5, height: 1.4, color: _errorRed)),
            const SizedBox(height: 6),
            TextButton(onPressed: _load, child: const Text('Try again')),
          ],
        ),
      );
    } else if (rows == null) {
      body = const Padding(
        padding: EdgeInsets.all(14),
        child: Text('Loading…', style: TextStyle(fontSize: 12.5, color: Web.stone500)),
      );
    } else if (rows.isEmpty || (rows.length == 1 && rows.first.clear)) {
      body = Padding(
        padding: const EdgeInsets.all(14),
        child: Text('No matches — try another word.', style: const TextStyle(fontSize: 12.5, color: Web.stone500)),
      );
    } else {
      body = ListView.builder(
        shrinkWrap: popover,
        keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
        padding: EdgeInsets.only(top: 4, bottom: popover ? 4 : MediaQuery.paddingOf(context).bottom + 8),
        itemCount: rows.length,
        itemBuilder: (ctx, i) {
          final r = rows[i];
          if (r.header != null) {
            return Padding(
              padding: const EdgeInsets.fromLTRB(14, 8, 14, 4),
              child: Text(r.header!.toUpperCase(),
                  style: const TextStyle(
                      fontSize: 10.5, fontWeight: FontWeight.w700, letterSpacing: .5, color: Web.stone500)),
            );
          }
          if (r.clear) {
            return _OptionTile(
              label: 'Clear selection',
              picked: false,
              muted: true,
              onTap: () => widget.onPick(null),
            );
          }
          final o = r.option!;
          return _OptionTile(
            label: o.label,
            subtitle: o.subtitle,
            picked: o.value == widget.current,
            onTap: () => widget.onPick(o),
          );
        },
      );
    }

    return Column(
      mainAxisSize: popover ? MainAxisSize.min : MainAxisSize.max,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (showSearch)
          Padding(
            padding: EdgeInsets.fromLTRB(popover ? 8 : 16, popover ? 8 : 4, popover ? 8 : 16, 4),
            child: TextField(
              autofocus: popover,
              style: _fieldText,
              cursorColor: Brand.primary,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'Search',
                prefixIcon: const Icon(_P.magnifyingGlass, size: 14, color: Web.stone500),
                prefixIconConstraints: const BoxConstraints(minWidth: 34, minHeight: 16),
              ),
              onChanged: (v) {
                setState(() => _search = v);
                if (widget.loadOptions != null) {
                  _debounce?.cancel();
                  _debounce = Timer(const Duration(milliseconds: 250), _load);
                }
              },
              onSubmitted: (_) {
                // Enter takes the first match.
                final first = rows?.where((r) => r.option != null).firstOrNull;
                if (first != null) widget.onPick(first.option);
              },
            ),
          ),
        popover ? Flexible(child: body) : Expanded(child: body),
      ],
    );
  }
}

/// One option row: padding 9x14, 13 / 500; hover warm grey; the chosen row is
/// tinted orange with dark-orange bold text.
class _OptionTile extends StatelessWidget {
  const _OptionTile({required this.label, required this.picked, required this.onTap, this.subtitle, this.muted = false});
  final String label;
  final String? subtitle;
  final bool picked;
  final bool muted;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = picked ? Web.orangeInk : (muted ? Web.stone500 : Web.ink);
    return Material(
      color: picked ? _selectedRow : Colors.transparent,
      child: InkWell(
        hoverColor: _hoverRow,
        highlightColor: _hoverRow,
        splashColor: _selectedRow,
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(label,
                        style: TextStyle(
                            fontSize: 13,
                            height: 16 / 13,
                            fontWeight: picked ? FontWeight.w700 : FontWeight.w500,
                            color: color)),
                    if (subtitle != null && subtitle!.isNotEmpty)
                      Padding(
                        padding: const EdgeInsets.only(top: 2),
                        child: Text(subtitle!,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 11.5, height: 1.3, color: Web.stone500)),
                      ),
                  ],
                ),
              ),
              if (picked) const Padding(padding: EdgeInsets.only(left: 8), child: Icon(_P.check, size: 14, color: Web.orangeInk)),
            ],
          ),
        ),
      ),
    );
  }
}

final _dateField = DateFormat('dd/MM/yyyy');

/// Date field opening the date picker. Shows DD/MM/YYYY like the portal.
class DateField extends StatelessWidget {
  const DateField({
    super.key,
    required this.label,
    required this.value,
    required this.onChanged,
    this.required = false,
    this.firstDate,
    this.lastDate,
    this.enabled = true,
    this.hint = 'dd/mm/yyyy',
  });

  final String label;
  final DateTime? value;
  final ValueChanged<DateTime?> onChanged;
  final bool required;
  final DateTime? firstDate;
  final DateTime? lastDate;
  final bool enabled;

  /// Grey text while no date is chosen.
  final String hint;

  Future<void> _pick(BuildContext context) async {
    final now = DateTime.now();
    final first = firstDate ?? DateTime(now.year - 10);
    final last = lastDate ?? DateTime(now.year + 10);
    var initial = value ?? now;
    if (initial.isBefore(first)) initial = first;
    if (initial.isAfter(last)) initial = last;
    final d = await showDatePicker(context: context, initialDate: initial, firstDate: first, lastDate: last);
    if (d != null) onChanged(d);
  }

  @override
  Widget build(BuildContext context) {
    final empty = value == null;
    return LabeledField(
      label: label,
      required: required,
      child: Semantics(
        button: true,
        enabled: enabled,
        label: label,
        value: empty ? '' : _dateField.format(value!),
        child: _FieldShell(
          enabled: enabled,
          activatable: true,
          onTap: () => _pick(context),
          padding: const EdgeInsets.fromLTRB(12, 4, 6, 4),
          child: SizedBox(
            height: 24,
            child: Row(
              children: [
                Expanded(
                  child: Text(empty ? hint : _dateField.format(value!),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: _fieldText.copyWith(color: empty || !enabled ? Web.stone500 : Web.ink)),
                ),
                if (!empty && !required && enabled)
                  SizedBox(
                    width: 24,
                    height: 24,
                    child: IconButton(
                      tooltip: 'Clear date',
                      padding: EdgeInsets.zero,
                      iconSize: 16,
                      color: Web.stone500,
                      icon: const Icon(_P.x),
                      onPressed: () => onChanged(null),
                    ),
                  )
                else
                  const SizedBox(width: 24, height: 24, child: Icon(_P.calendarBlank, size: 16, color: Web.stone500)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Checkbox row (portal ios-checkbox): 22 x 22, radius 7, peach border,
/// orange fill and a white tick when on.
class CheckField extends StatelessWidget {
  const CheckField({super.key, required this.label, required this.value, required this.onChanged, this.enabled = true});
  final String label;
  final bool value;
  final ValueChanged<bool> onChanged;
  final bool enabled;

  @override
  Widget build(BuildContext context) => Semantics(
        checked: value,
        enabled: enabled,
        label: label,
        child: ExcludeSemantics(
          child: InkWell(
            borderRadius: BorderRadius.circular(8),
            onTap: enabled ? () => onChanged(!value) : null,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: Control.height),
              child: Row(
                children: [
                  AnimatedContainer(
                    duration: const Duration(milliseconds: 140),
                    width: 22,
                    height: 22,
                    decoration: BoxDecoration(
                      color: value ? Brand.primary : Colors.white,
                      borderRadius: BorderRadius.circular(7),
                      border: Border.all(color: value ? Brand.primary : Web.primaryBorder, width: 2),
                    ),
                    child: value ? CustomPaint(painter: _TickPainter()) : null,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(label,
                        style: TextStyle(
                            fontSize: 13, height: 1.35, color: enabled ? Brand.body : Web.stone500)),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
}

class _TickPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final p = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.2
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final w = size.width, h = size.height;
    canvas.drawPath(
      Path()
        ..moveTo(w * .24, h * .52)
        ..lineTo(w * .43, h * .70)
        ..lineTo(w * .77, h * .32),
      p,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Pill choices (the portal's segment / radio cards): idle white with a hair
/// border and stone text, the chosen one dark orange with white text. Up to
/// three choices share the row equally; more wrap.
///
///     ChoicePills<String>(label: 'Priority', required: true,
///       options: const [Option('standard', 'Standard'), Option('urgent', 'Urgent')],
///       value: priority, onChanged: (v) => setS(() => priority = v));
class ChoicePills<T> extends StatelessWidget {
  const ChoicePills({
    super.key,
    required this.label,
    required this.options,
    required this.value,
    required this.onChanged,
    this.required = false,
    this.colors = const {},
  });
  final String label;
  final List<Option<T>> options;
  final T? value;
  final ValueChanged<T> onChanged;
  final bool required;

  /// Fill of the chosen pill per value (default dark orange).
  final Map<T, Color> colors;

  Widget _pill(Option<T> o, {required bool stretch}) {
    final active = o.value == value;
    final fill = colors[o.value] ?? Web.orangeInk;
    return Material(
      color: active ? fill : Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(Control.radius),
        side: BorderSide(color: active ? fill : const Color.fromRGBO(0, 0, 0, .10)),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(Control.radius),
        hoverColor: active ? Colors.transparent : _hoverRow,
        onTap: () => onChanged(o.value),
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: Control.height),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            child: Center(
              widthFactor: stretch ? null : 1,
              child: Text(o.label,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                      fontSize: 13,
                      height: 16 / 13,
                      fontWeight: FontWeight.w600,
                      color: active ? Colors.white : Web.stone600)),
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final equal = options.length <= 3;
    return LabeledField(
      label: label,
      required: required,
      child: equal
          ? Row(
              children: [
                for (var i = 0; i < options.length; i++) ...[
                  if (i > 0) const SizedBox(width: 8),
                  Expanded(child: _pill(options[i], stretch: true)),
                ],
              ],
            )
          : Wrap(spacing: 8, runSpacing: 8, children: [for (final o in options) _pill(o, stretch: false)]),
    );
  }
}

/// Throws a readable message when a required value is missing.
void requireField(Object? value, String label) {
  if (value == null || (value is String && value.trim().isEmpty)) {
    throw '$label is required - fill it in and save again.';
  }
}
