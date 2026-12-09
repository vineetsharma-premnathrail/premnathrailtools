import 'dart:async';
import 'dart:io' show Platform;

import 'package:flutter/material.dart';

import '../api/api.dart';
import '../theme.dart';
import 'format.dart';
import 'ph_icons.dart';
import 'web_controls.dart';
import 'web_kit.dart' show GlassBox;
import 'web_table.dart';

// New portal controls are re-exported so one import covers them. The shared
// FilterButton is NOT re-exported: the Store module still declares its own
// FilterButton; import 'web_controls.dart' directly to use the shared one.
export 'web_controls.dart' hide FilterButton;
export 'web_table.dart';

/// "Click" on Windows, "Tap" on the phone - for any instruction text
/// ("Tap a row to open it"). Use `tapWord.toLowerCase()` mid-sentence.
String get tapWord => Platform.isWindows ? 'Click' : 'Tap';

// ── States ───────────────────────────────────────────────────────────────────

/// "Loading…" (13, muted) with a small spinner - the portal has no big
/// spinners. [bar] adds a thin progress line above (reloads over old content).
class LoadingView extends StatelessWidget {
  const LoadingView({super.key, this.message, this.bar = false});

  /// Replaces the default "Loading…" ("Loading requisitions…").
  final String? message;

  /// Thin LinearProgressIndicator on top.
  final bool bar;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (bar) ...[
                const SizedBox(width: 160, child: LinearProgressIndicator(minHeight: 2)),
                const SizedBox(height: 12),
              ],
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
                  const SizedBox(width: 8),
                  Flexible(
                    child: Text(
                      message != null && message!.isNotEmpty ? message! : 'Loading…',
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 13, color: Brand.muted),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      );
}

/// Real error text (reason + what to do) with "Try again".
class ErrorView extends StatelessWidget {
  const ErrorView(this.error, {super.key, this.onRetry});
  final Object error;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 24),
        child: ErrorBanner(error is String ? error as String : ApiClient.describe(error), onRetry: onRetry),
      ),
    );
  }
}

/// Inline error banner (portal SheetError / list error): soft red, 13 px
/// text, optional small "Try again".
class ErrorBanner extends StatelessWidget {
  const ErrorBanner(this.message, {super.key, this.onRetry});
  final String message;

  /// Shows a small "Try again" button on the right.
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: const Color.fromRGBO(220, 38, 38, .08),
        borderRadius: BorderRadius.circular(Control.radius),
        border: Border.all(color: const Color.fromRGBO(220, 38, 38, .2)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          const Padding(
            padding: EdgeInsets.only(top: 1),
            child: Icon(Ph.warningCircle, size: 15, color: Color(0xFFB91C1C)),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(message,
                style: const TextStyle(color: Color(0xFFB91C1C), fontSize: 13, height: 1.35)),
          ),
          if (onRetry != null) ...[
            const SizedBox(width: 10),
            WebButton('Try again', small: true, onPressed: onRetry),
          ],
        ],
      ),
    );
  }
}

/// Empty list / section: a centred sentence (13, muted) in a glass box that
/// says why it is empty and what to do. [icon] is an optional small glyph.
class EmptyView extends StatelessWidget {
  const EmptyView(this.message, {super.key, this.icon, this.title, this.action});
  final String message;
  final IconData? icon;

  /// Optional bold line above [message] ("No requisitions yet").
  final String? title;

  /// Optional button under the text ("+ New requisition", "Show all").
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: GlassBox(
        radius: 16,
        color: const Color.fromRGBO(255, 255, 255, .55),
        padding: const EdgeInsets.all(24),
        child: SizedBox(
          width: double.infinity,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (icon != null) ...[
                Icon(icon, size: 22, color: Web.stone400),
                const SizedBox(height: 8),
              ],
              if (title != null && title!.isNotEmpty) ...[
                Text(title!,
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: Brand.heading)),
                const SizedBox(height: 4),
              ],
              Text(message,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 13, height: 1.4, color: Brand.muted)),
              if (action != null) ...[const SizedBox(height: 14), action!],
            ],
          ),
        ),
      ),
    );
  }
}

// ── Text bits ────────────────────────────────────────────────────────────────

/// Small caps section label ("YOUR APPLICATIONS").
class Caps extends StatelessWidget {
  const Caps(this.text, {super.key, this.color = Brand.muted});
  final String text;
  final Color color;

  @override
  // "Files *" = required: the star red (labelWithStar, theme.dart).
  Widget build(BuildContext context) => labelWithStar(text,
      TextStyle(fontSize: 11, fontWeight: FontWeight.w600, letterSpacing: 0.9, color: color), upper: true);
}

/// Page title block (portal store/page.tsx:135-154): optional eyebrow, title
/// 24 / 700 (22 when [dense], detail pages), subtitle, count [chips] under the
/// title, and [actions] at the right of the title row. On a phone (<= 640)
/// the actions wrap under the title. No side padding - the shell pads.
///
///     PageHeader('Item Master',
///         chips: [StatChip('All', 312, active: true)],
///         actions: [
///           HeaderButton('Export', primary: false, onPressed: _export),
///           HeaderButton('+ Add Item', onPressed: _add),
///         ])
///
/// Detail page: `PageHeader('PR-2026-0012', eyebrow: 'Purchase requisition',
/// dense: true, actions: [HeaderButton('← Back', primary: false, onPressed: ...)])`.
class PageHeader extends StatelessWidget {
  const PageHeader(
    this.title, {
    super.key,
    this.subtitle,
    this.actions = const [],
    this.eyebrow,
    this.dense = false,
    this.chips = const [],
    this.bottomGap = 16,
  });
  final String title;
  final String? subtitle;
  final List<Widget> actions;

  /// 11.5 / 600 capitals line above the title ("PURCHASE REQUISITION").
  final String? eyebrow;

  /// Detail-page title size (22 instead of 24).
  final bool dense;

  /// Count chips under the title (wrap onto more lines).
  final List<Widget> chips;

  /// Space under the header (16-20).
  final double bottomGap;

  @override
  Widget build(BuildContext context) {
    final narrow = webNarrow(context);
    final block = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        if (eyebrow != null && eyebrow!.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text(eyebrow!.toUpperCase(),
                style: const TextStyle(
                    fontSize: 11.5, fontWeight: FontWeight.w600, letterSpacing: .69, color: Brand.muted)),
          ),
        Text(title,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
                fontSize: dense ? 22 : 24, height: 1.25, fontWeight: FontWeight.w700, color: Brand.heading)),
        if (subtitle != null && subtitle!.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text(subtitle!, style: const TextStyle(fontSize: 13.5, height: 1.4, color: Brand.secondary)),
          ),
        if (chips.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 8), child: ChipWrap(children: chips)),
      ],
    );
    Widget actionWrap() => Wrap(
          spacing: 10,
          runSpacing: 8,
          alignment: narrow ? WrapAlignment.start : WrapAlignment.end,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: actions,
        );
    return Padding(
      padding: EdgeInsets.only(bottom: bottomGap),
      child: narrow || actions.isEmpty
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(width: double.infinity, child: block),
                if (actions.isNotEmpty) ...[const SizedBox(height: 10), actionWrap()],
              ],
            )
          : LayoutBuilder(
              builder: (context, box) => Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(child: block),
                  const SizedBox(width: 12),
                  ConstrainedBox(constraints: BoxConstraints(maxWidth: box.maxWidth * .62), child: actionWrap()),
                ],
              ),
            ),
    );
  }
}

// ── Status badge ─────────────────────────────────────────────────────────────

/// Coloured pill for a status value; colour picked from the word, like the
/// portal's badges (spec 8.6): draft / cancelled / closed grey, open blue,
/// short closed purple, returned orange, pending amber, approved / completed
/// green, rejected red. Pass [color] to override (explicit hex callers).
class StatusBadge extends StatelessWidget {
  const StatusBadge(this.status, {super.key, this.color});
  final Object? status;
  final Color? color;

  static Color colorFor(String s) {
    final v = s.toLowerCase();
    bool has(List<String> words) => words.any(v.contains);
    const grey = Color(0xFF64748B);
    if (has(['inactive', 'disabled', 'withdrawn'])) return grey;
    if (has(['reject', 'fail', 'overdue', 'lost', 'block', 'breakdown', 'expired'])) {
      return const Color(0xFFDC2626);
    }
    if (has(['short'])) return const Color(0xFF7C3AED); // short closed
    if (has(['return'])) return const Color(0xFFEA580C);
    if (has(['cancel', 'draft', 'closed', 'void', 'archived'])) return grey;
    if (has(['pending', 'await', 'submitted', 'review', 'hold', 'waiting', 'partial', 'in approval'])) {
      return const Color(0xFFF59E0B);
    }
    if (has(['approved', 'complete', 'done', 'won', 'paid', 'received', 'active', 'pass', 'accepted',
      'resolved', 'issued', 'posted', 'delivered'])) {
      return const Color(0xFF16A34A);
    }
    if (has(['open', 'new', 'progress', 'running', 'assigned', 'scheduled', 'sent', 'ordered'])) {
      return const Color(0xFF2563EB);
    }
    return grey;
  }

  @override
  Widget build(BuildContext context) {
    final text = humanize(status);
    final c = color ?? colorFor(text);
    return TintPill(text, c);
  }
}

/// Text colour that stays readable (WCAG AA 4.5:1) on a 10-12% tint of
/// [c] - the portal's readableOnTint(): the pill keeps its status colour,
/// only the text is darkened (amber text on an amber tint is unreadable).
Color readableOnTint(Color c) {
  const known = <int, Color>{
    0xFF16A34A: Color(0xFF166534), 0xFF22C55E: Color(0xFF166534), 0xFF10B981: Color(0xFF166534),
    0xFF15803D: Color(0xFF166534),
    0xFFD97706: Color(0xFF92400E), 0xFFF59E0B: Color(0xFF92400E), 0xFFEAB308: Color(0xFF854D0E),
    0xFF94A3B8: Color(0xFF475569), 0xFF64748B: Color(0xFF475569), 0xFFA8A29E: Color(0xFF57534E),
    0xFF78716C: Color(0xFF57534E),
    0xFF2563EB: Color(0xFF1D4ED8), 0xFF3B82F6: Color(0xFF1D4ED8),
    0xFFFF7A45: Color(0xFFC2410C), 0xFFF4713B: Color(0xFFC2410C), 0xFFE85A1F: Color(0xFFC2410C),
    0xFFDC2626: Color(0xFFB91C1C), 0xFFE11D48: Color(0xFFBE123C),
  };
  final argb = c.toARGB32() | 0xFF000000;
  final mapped = known[argb];
  if (mapped != null) return mapped;
  final opaque = Color(argb);
  final tint = Color.alphaBlend(opaque.withValues(alpha: 0.1), Colors.white);
  double ratio(Color a, Color b) {
    final x = a.computeLuminance(), y = b.computeLuminance();
    return (x > y ? x + 0.05 : y + 0.05) / (x > y ? y + 0.05 : x + 0.05);
  }

  var out = opaque;
  for (var k = 1; k <= 20 && ratio(out, tint) < 4.5; k++) {
    final f = 1 - k * 0.05;
    out = Color.fromARGB(255, (opaque.r * 255 * f).round(), (opaque.g * 255 * f).round(), (opaque.b * 255 * f).round());
  }
  return out;
}

/// The one status / priority pill (portal Pill / pillStyle, ui.tsx:338-346):
/// colour at 10 % behind readable coloured text, 11 / 700, padding 10 x 2,
/// fully rounded, no border, one line - long text ellipsizes when the pill is
/// given a max width.
class TintPill extends StatelessWidget {
  const TintPill(this.text, this.color, {super.key, this.icon});
  final String text;
  final Color color;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final fg = readableOnTint(color);
    final label = Text(text,
        maxLines: 1,
        softWrap: false,
        overflow: TextOverflow.ellipsis,
        style: TextStyle(color: fg, fontSize: 11, height: 16 / 11, fontWeight: FontWeight.w700));
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
      decoration: BoxDecoration(color: color.withValues(alpha: 0.10), borderRadius: BorderRadius.circular(999)),
      child: icon == null
          ? label
          : Row(mainAxisSize: MainAxisSize.min, children: [
              Icon(icon, size: 12, color: fg),
              const SizedBox(width: 4),
              Flexible(child: label),
            ]),
    );
  }
}

// ── Cards and detail sections ────────────────────────────────────────────────

/// One record in a list - the phone version of a portal table row.
class RecordCard extends StatelessWidget {
  const RecordCard({
    super.key,
    required this.title,
    this.code,
    this.subtitle,
    this.status,
    this.meta = const [],
    this.trailing,
    this.onTap,
    this.titleMaxLines,
  });

  final String title;

  /// Lines of [title] before it ellipsizes; null = wrap fully.
  final int? titleMaxLines;

  /// Record number (PR-2026-0012, SR-…) shown above the title.
  final String? code;
  final String? subtitle;
  final Object? status;

  /// Label → value pairs shown in a compact grid.
  final List<(String, String)> meta;
  final Widget? trailing;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    // Long statuses ("PO created - with Accounts") were cut to "PO created -
    // wit…" in the corner; they get their own line under the title instead.
    final longStatus = status != null && humanize(status).length > 16;
    return Padding(
      // The shell already pads the page: no side padding here.
      padding: const EdgeInsets.only(bottom: 10),
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (code != null && code!.isNotEmpty)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 1),
                              child: Text(code!,
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                      fontSize: 12, fontWeight: FontWeight.w700, color: Web.orangeInk)),
                            ),
                          Text(title,
                              maxLines: titleMaxLines,
                              overflow: titleMaxLines == null ? null : TextOverflow.ellipsis,
                              style: const TextStyle(
                                  fontSize: 15, height: 1.3, fontWeight: FontWeight.w600, color: Brand.heading)),
                          if (subtitle != null && subtitle!.isNotEmpty)
                            Padding(
                              padding: const EdgeInsets.only(top: 2),
                              child: Text(subtitle!,
                                  maxLines: 3,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(fontSize: 13, height: 1.35, color: Brand.muted)),
                            ),
                          if (longStatus)
                            Padding(padding: const EdgeInsets.only(top: 6), child: StatusBadge(status)),
                        ],
                      ),
                    ),
                    // Badge / trailing never push the title off screen: each
                    // gets at most ~40% of the card and ellipsizes inside.
                    if (status != null && !longStatus) ...[
                      const SizedBox(width: 8),
                      ConstrainedBox(
                        constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.4),
                        child: StatusBadge(status),
                      ),
                    ],
                    if (trailing != null)
                      ConstrainedBox(
                        constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.45),
                        child: trailing,
                      ),
                  ],
                ),
                if (meta.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 16,
                    runSpacing: 6,
                    children: [
                      for (final (label, value) in meta)
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(label, style: const TextStyle(fontSize: 11, color: Brand.muted)),
                            Text(value,
                                style: const TextStyle(
                                    fontSize: 13, fontWeight: FontWeight.w500, color: Brand.body)),
                          ],
                        ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// A titled group of fields on a detail screen - the portal DetailCard
/// (ui.tsx:354-398): white, radius 18, #E2E8F0 border, soft shadow, padding
/// 22 x 26 (16 on a phone), group title in 11.5 / 700 capitals.
class DetailSection extends StatelessWidget {
  const DetailSection(this.title, {super.key, required this.children, this.action});
  final String title;
  final List<Widget> children;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final narrow = webNarrow(context);
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 20),
      padding: narrow ? const EdgeInsets.all(16) : const EdgeInsets.symmetric(horizontal: 26, vertical: 22),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(Control.cardRadius),
        border: Border.all(color: Web.line),
        boxShadow: const [
          BoxShadow(offset: Offset(0, 4), blurRadius: 16, color: Color.fromRGBO(15, 23, 42, .06)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (title.isNotEmpty || action != null) ...[
            Row(
              children: [
                Expanded(
                  child: Text(title.toUpperCase(),
                      style: const TextStyle(
                          fontSize: 11.5, fontWeight: FontWeight.w700, letterSpacing: .58, color: Brand.muted)),
                ),
                ?action,
              ],
            ),
            const SizedBox(height: 8),
          ],
          ...children,
        ],
      ),
    );
  }
}

/// Label and value inside a [DetailSection] (portal DetailRow): label column
/// 190 (13, #64748B) beside the value (13.5, #0F172A); on a phone (<= 640)
/// the label sits above the value. '—' when empty.
class FieldRow extends StatelessWidget {
  const FieldRow(this.label, this.value, {super.key});
  final String label;
  final Object? value;

  @override
  Widget build(BuildContext context) {
    const labelStyle = TextStyle(fontSize: 13, height: 20 / 13, color: Brand.muted);
    const valueStyle = TextStyle(fontSize: 13.5, height: 20 / 13.5, color: Brand.heading);
    final Widget val = value is Widget ? value as Widget : SelectableText(txt(value), style: valueStyle);
    if (webNarrow(context)) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [labelWithStar(label, labelStyle), const SizedBox(height: 2), val],
        ),
      );
    }
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 190, child: labelWithStar(label, labelStyle)),
          const SizedBox(width: 16),
          Expanded(child: val),
        ],
      ),
    );
  }
}

/// Clickable count chip that filters its list (memory: clickable counts).
/// Now drawn as the portal [StatChip] (number first, active = colour tint +
/// border). Keeps its 8 px right gap for rows / horizontal scrollers; pass
/// `rightGap: 0` inside a [ChipWrap] / Wrap - or use [StatChip] directly.
class CountChip extends StatelessWidget {
  const CountChip(this.label, this.count,
      {super.key, this.selected = false, this.onTap, this.color, this.rightGap = 8});
  final String label;
  final Object? count;
  final bool selected;
  final VoidCallback? onTap;
  final Color? color;
  final double rightGap;

  @override
  Widget build(BuildContext context) => Padding(
        padding: EdgeInsets.only(right: rightGap),
        child: StatChip(label, count, color: color ?? Brand.primary, active: selected, onTap: onTap),
      );
}

// ── Lists ────────────────────────────────────────────────────────────────────

/// Loads rows and shows them with pull-to-refresh, search, paging and the
/// loading / error / empty states. The phone version of a portal list page.
///
/// With [columns] the rows render in a portal [WebTable] (sticky header,
/// tappable rows, sideways scroll when they do not fit) instead of cards:
///
///     ApiListView(
///       load: (page, search) => Api.list('/p2p/requisitions',
///           query: {'page': page, 'page_size': 50, 'search': search}),
///       columns: [
///         WebColumn<Json>('PR No.', cell: (r) => r['pr_number'], width: 130, link: true, sortKey: 'pr_number'),
///         WebColumn<Json>('Status', cell: (r) => StatusBadge(r['status']), width: 140),
///       ],
///       onRowTap: (row, reload) => openScreen(context, PrDetail(row)).then((_) => reload()),
///       searchHint: 'Search PR number or project',
///       paged: true, pageSize: 50,
///       emptyText: 'No requisitions yet - use + New to create the first one.',
///     )
///
/// Card mode (no [columns]) is unchanged: `itemBuilder: (ctx, row, reload) => RecordCard(...)`.
/// With [paged], windows wider than 640 show "Showing 1-50 of N" and
/// Previous / Next buttons; phones keep infinite scroll and pull-to-refresh.
class ApiListView extends StatefulWidget {
  const ApiListView({
    super.key,
    required this.load,
    this.itemBuilder,
    this.emptyText = 'Nothing here yet.',
    this.searchHint,
    this.header,
    this.paged = false,
    this.pageSize = 30,
    this.columns,
    this.onRowTap,
    this.isSelected,
    this.rowEdge,
  }) : assert(itemBuilder != null || columns != null, 'Give itemBuilder (cards) or columns (table).');

  /// page is 1-based; search is '' when no search box or empty.
  final Future<ApiPage> Function(int page, String search) load;

  /// Card mode: one widget per row. Unused when [columns] is set.
  final Widget Function(BuildContext context, Json row, VoidCallback reload)? itemBuilder;
  final String emptyText;

  /// Shows a search box when set.
  final String? searchHint;

  /// Above the rows (page header, count chips) - scrolls with the list on a
  /// phone, stays fixed above the table on wide windows.
  final Widget? header;

  /// Pages the list: infinite scroll on a phone, Previous / Next on wide windows.
  final bool paged;
  final int pageSize;

  /// Table mode: render rows in a [WebTable]. Header taps on columns with a
  /// sortKey sort the loaded page by that field.
  final List<WebColumn<Json>>? columns;

  /// Table mode: a row was tapped; [reload] refreshes the list afterwards.
  final void Function(Json row, VoidCallback reload)? onRowTap;

  /// Table mode: highlight the open record (split view).
  final bool Function(Json row)? isSelected;

  /// Table mode: left edge colour per row (overdue / due soon).
  final Color? Function(Json row)? rowEdge;

  @override
  State<ApiListView> createState() => ApiListViewState();
}

class ApiListViewState extends State<ApiListView> {
  final _rows = <Json>[];
  Object? _error;
  bool _loading = true;
  bool _more = false;
  int _page = 1;
  int? _total;
  bool _hasNext = false;
  String _search = '';
  Timer? _debounce;
  int _token = 0;
  Object? _moreError;
  final _searchKey = GlobalKey();
  final _searchCtrl = TextEditingController();
  bool _started = false;
  bool _pager = false;
  String? _sortKey;
  bool _sortAsc = true;

  bool _wantPager(BuildContext context) => widget.paged && !webNarrow(context);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final pager = _wantPager(context);
    if (!_started) {
      _started = true;
      _pager = pager;
      reload();
    } else if (pager != _pager) {
      // Window resized across 640 px: switch between infinite scroll and pages.
      _pager = pager;
      _page = 1;
      reload();
    }
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    super.dispose();
  }

  /// Reload (call after a create/edit). Infinite scroll restarts at page 1;
  /// the pager stays on the current page.
  Future<void> reload() async {
    final t = ++_token;
    var page = _pager ? _page : 1;
    setState(() {
      _loading = true;
      _error = null;
      _moreError = null;
    });
    try {
      var p = await widget.load(page, _search);
      if (_pager && page > 1 && p.rows.isEmpty) {
        // The last row of this page was deleted: fall back to page 1.
        page = 1;
        p = await widget.load(1, _search);
      }
      if (!mounted || t != _token) return;
      setState(() {
        _page = page;
        _total = p.total;
        _rows
          ..clear()
          ..addAll(p.rows);
        if (_pager) {
          _more = false;
          _hasNext = p.rows.length >= widget.pageSize && (p.total == null || page * widget.pageSize < p.total!);
        } else {
          _hasNext = false;
          _more = widget.paged && p.rows.length >= widget.pageSize &&
              (p.total == null || _rows.length < p.total!);
        }
        _loading = false;
      });
    } catch (e) {
      if (!mounted || t != _token) return;
      setState(() {
        _error = e;
        _loading = false;
      });
    }
  }

  Future<void> _loadMore() async {
    if (!_more || _loading) return;
    final t = _token;
    _more = false;
    try {
      final p = await widget.load(_page + 1, _search);
      if (!mounted || t != _token) return;
      setState(() {
        _page++;
        _rows.addAll(p.rows);
        _more = p.rows.length >= widget.pageSize && (p.total == null || _rows.length < p.total!);
      });
    } catch (e) {
      if (mounted && t == _token) setState(() => _moreError = e);
    }
  }

  void _goPage(int page) {
    if (_loading || page < 1) return;
    _page = page;
    reload();
  }

  void _onSearch(String v) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () {
      _search = v.trim();
      _page = 1;
      reload();
    });
  }

  List<Json> _sortedRows() {
    final key = _sortKey;
    if (key == null) return _rows;
    int cmp(Json a, Json b) {
      final x = pick(a, key), y = pick(b, key);
      if (x == null && y == null) return 0;
      if (x == null) return 1;
      if (y == null) return -1;
      if (x is num && y is num) return x.compareTo(y);
      final nx = num.tryParse('$x'), ny = num.tryParse('$y');
      if (nx != null && ny != null) return nx.compareTo(ny);
      return '$x'.toLowerCase().compareTo('$y'.toLowerCase());
    }

    final out = [..._rows]..sort(cmp);
    return _sortAsc ? out : out.reversed.toList();
  }

  Widget _searchRow(bool wide) => Padding(
        // Global key: the box keeps its text and keyboard focus when the
        // list below switches between rows / empty / error.
        key: _searchKey,
        padding: const EdgeInsets.only(bottom: 16),
        child: Align(
          alignment: Alignment.centerLeft,
          child: SearchField(
            hint: widget.searchHint!,
            onChanged: _onSearch,
            controller: _searchCtrl,
            maxWidth: wide ? 520 : null,
          ),
        ),
      );

  Widget _pagerBar() {
    final size = widget.pageSize;
    final from = _rows.isEmpty ? 0 : (_page - 1) * size + 1;
    final to = _rows.isEmpty ? 0 : from + _rows.length - 1;
    final label = _rows.isEmpty
        ? ''
        : (_total != null ? 'Showing $from–$to of ${fmtNumber(_total)}' : 'Showing $from–$to');
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Row(
        children: [
          Expanded(child: Text(label, style: const TextStyle(fontSize: 12.5, color: Brand.muted))),
          _PageBtn('← Previous', _page > 1 && !_loading ? () => _goPage(_page - 1) : null),
          const SizedBox(width: 8),
          _PageBtn('Next →', _hasNext && !_loading ? () => _goPage(_page + 1) : null),
        ],
      ),
    );
  }

  Widget _table() {
    final rows = _sortedRows();
    return WebTable<Json>(
      columns: widget.columns!,
      rows: rows,
      loading: _loading,
      emptyText: widget.emptyText,
      sortKey: _sortKey,
      sortAscending: _sortAsc,
      onSort: widget.columns!.any((c) => c.sortKey != null)
          ? (k, asc) => setState(() {
                _sortKey = k;
                _sortAsc = asc;
              })
          : null,
      onRowTap: widget.onRowTap == null ? null : (r) => widget.onRowTap!(r, reload),
      isSelected: widget.isSelected,
      rowEdge: widget.rowEdge,
    );
  }

  @override
  Widget build(BuildContext context) {
    final wide = !webNarrow(context);
    final tableMode = widget.columns != null;
    final refreshing = _loading && _rows.isNotEmpty;
    final failedOverRows = !_loading && _error != null && _rows.isNotEmpty;

    final toolbar = <Widget>[
      if (widget.searchHint != null) _searchRow(wide),
      // A reload (search, pull-down) while rows are shown: thin bar, and the
      // reason when it failed - the old rows stay visible underneath.
      if (refreshing) const Padding(padding: EdgeInsets.only(bottom: 8), child: LinearProgressIndicator(minHeight: 2)),
      if (failedOverRows)
        Padding(padding: const EdgeInsets.only(bottom: 12), child: ErrorBanner(ApiClient.describe(_error!), onRetry: reload)),
    ];

    // ── Wide table: header + search fixed, the table card scrolls inside ──
    if (tableMode && wide) {
      return LayoutBuilder(builder: (context, box) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            ConstrainedBox(
              constraints: BoxConstraints(maxHeight: box.maxHeight * .5),
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [?widget.header, ...toolbar],
                ),
              ),
            ),
            if (_error != null && _rows.isEmpty && !_loading)
              ErrorView(_error!, onRetry: reload)
            else
              Flexible(child: _table()),
            if (widget.paged) _pagerBar(),
            const SizedBox(height: 8),
          ],
        );
      });
    }

    // ── Everything else: one scrolling list ──
    final top = <Widget>[?widget.header, ...toolbar];
    Widget body;
    if (!tableMode && _loading && _rows.isEmpty) {
      body = ListView(children: [...top, const LoadingView()]);
    } else if (_error != null && _rows.isEmpty && !_loading) {
      body = ListView(children: [...top, ErrorView(_error!, onRetry: reload)]);
    } else if (tableMode) {
      body = NotificationListener<ScrollNotification>(
        onNotification: (n) {
          if (!_pager && n.depth == 0 && n.metrics.axis == Axis.vertical && n.metrics.pixels > n.metrics.maxScrollExtent - 300) {
            _loadMore();
          }
          return false;
        },
        child: ListView(
          padding: EdgeInsets.only(bottom: 104 + MediaQuery.viewPaddingOf(context).bottom),
          children: [
            ...top,
            _table(),
            if (_more) const LoadingView(),
            if (_moreError != null && !_more) _moreErrorBox(),
          ],
        ),
      );
    } else if (_rows.isEmpty) {
      body = ListView(children: [...top, EmptyView(widget.emptyText)]);
    } else {
      final footer = _pager ? 1 : (_more || _moreError != null ? 1 : 0);
      body = NotificationListener<ScrollNotification>(
        onNotification: (n) {
          if (!_pager && n.metrics.pixels > n.metrics.maxScrollExtent - 300) _loadMore();
          return false;
        },
        child: ListView.builder(
          // Room for the "+ New …" button and the gesture bar, so the last
          // card is never hidden under them.
          padding: EdgeInsets.only(bottom: 104 + MediaQuery.viewPaddingOf(context).bottom),
          // + 1 row at the end: the pager, the next page loading, or why it failed.
          itemCount: top.length + _rows.length + footer,
          itemBuilder: (ctx, i) {
            if (i < top.length) return top[i];
            final r = i - top.length;
            if (r >= _rows.length) {
              if (_pager) return _pagerBar();
              if (_moreError != null && !_more) return _moreErrorBox();
              return const LoadingView();
            }
            return widget.itemBuilder!(ctx, _rows[r], reload);
          },
        ),
      );
    }
    return RefreshIndicator(onRefresh: reload, child: body);
  }

  Widget _moreErrorBox() => Padding(
        padding: const EdgeInsets.only(top: 4, bottom: 8),
        child: Column(children: [
          ErrorBanner(ApiClient.describe(_moreError!)),
          const SizedBox(height: 6),
          WebButton('Load more again', icon: Ph.arrowClockwise, small: true, onPressed: () {
            setState(() {
              _moreError = null;
              _more = true;
            });
            _loadMore();
          }),
        ]),
      );
}

/// Previous / Next pager button (portal pageBtnStyle, ui.tsx:292-304).
class _PageBtn extends StatelessWidget {
  const _PageBtn(this.label, this.onTap);
  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => WebTap(
        onTap: onTap,
        radius: 12,
        builder: (context, st) => Opacity(
          opacity: onTap == null ? .5 : 1,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: st.hovered ? Web.primaryBorder : Web.borderNormal),
            ),
            child: Text(label,
                style: const TextStyle(fontSize: 12.5, height: 1.3, fontWeight: FontWeight.w600, color: Web.stone600)),
          ),
        ),
      );
}

/// Search box (portal toolbar input): 34 high, 13 px, 70 % white fill,
/// magnifier icon. [maxWidth] (520 on wide windows) stops it spanning the page.
class SearchField extends StatelessWidget {
  const SearchField({
    super.key,
    required this.hint,
    required this.onChanged,
    this.controller,
    this.autofocus = false,
    this.onSubmitted,
    this.maxWidth,
  });
  final String hint;
  final ValueChanged<String> onChanged;
  final TextEditingController? controller;
  final bool autofocus;
  final ValueChanged<String>? onSubmitted;
  final double? maxWidth;

  @override
  Widget build(BuildContext context) {
    OutlineInputBorder border(Color c, [double w = 1]) => OutlineInputBorder(
        borderRadius: BorderRadius.circular(Control.radius), borderSide: BorderSide(color: c, width: w));
    final field = TextField(
      controller: controller,
      autofocus: autofocus,
      onChanged: onChanged,
      onSubmitted: onSubmitted,
      textInputAction: TextInputAction.search,
      textAlignVertical: TextAlignVertical.center,
      style: const TextStyle(fontSize: 13, color: Brand.body),
      decoration: InputDecoration(
        hintText: hint,
        hintMaxLines: 1,
        prefixIcon: const Icon(Ph.magnifyingGlass, size: 15, color: Web.stone500),
        prefixIconConstraints: const BoxConstraints(minWidth: 36, minHeight: Control.height),
        isDense: true,
        constraints: const BoxConstraints(minHeight: Control.height),
        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
        filled: true,
        fillColor: const Color.fromRGBO(255, 255, 255, .7),
        border: border(Web.borderNormal),
        enabledBorder: border(Web.borderNormal),
        focusedBorder: border(Brand.primary, 1.5),
      ),
    );
    return maxWidth == null ? field : ConstrainedBox(constraints: BoxConstraints(maxWidth: maxWidth!), child: field);
  }
}

/// Loads one record (detail screens) with loading / error / retry.
class ApiLoader<T> extends StatefulWidget {
  const ApiLoader({super.key, required this.load, required this.builder});
  final Future<T> Function() load;
  final Widget Function(BuildContext context, T data, VoidCallback reload) builder;

  @override
  State<ApiLoader<T>> createState() => _ApiLoaderState<T>();
}

class _ApiLoaderState<T> extends State<ApiLoader<T>> {
  late Future<T> _future = widget.load();

  void _reload() => setState(() => _future = widget.load());

  Future<void> _pullRefresh() async {
    _reload();
    try {
      await _future;
    } catch (_) {
      // Shown by the builder below.
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<T>(
      future: _future,
      builder: (ctx, s) {
        final waiting = s.connectionState != ConnectionState.done;
        // First load: spinner. A reload keeps the record on screen (no
        // blank flash) with a thin bar on top until the new copy arrives.
        if (waiting && !s.hasData) return const LoadingView();
        if (!waiting && s.hasError) return ErrorView(s.error!, onRetry: _reload);
        final content = RefreshIndicator(
          onRefresh: _pullRefresh,
          child: widget.builder(ctx, s.data as T, _reload),
        );
        // Same tree shape loading or not, so the scroll position survives.
        return Stack(children: [
          content,
          if (waiting) const Positioned(top: 0, left: 0, right: 0, child: LinearProgressIndicator(minHeight: 2)),
        ]);
      },
    );
  }
}

// ── Dialogs and messages ─────────────────────────────────────────────────────

/// The portal dialog frame (ConfirmDialog.tsx): white, radius 18, padding 24,
/// max width 400, 44 px icon circle, title 16 / 700, message 13.5, buttons
/// right-aligned. Never closes on a tap outside.
class _DialogFrame extends StatelessWidget {
  const _DialogFrame({
    required this.icon,
    required this.iconColor,
    required this.title,
    required this.buttons,
    this.message,
    this.body,
  });

  final IconData icon;
  final Color iconColor;
  final String title;
  final String? message;
  final Widget? body;
  final List<Widget> buttons;

  @override
  Widget build(BuildContext context) {
    return Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
      child: SizedBox(
        width: 400,
        child: DecoratedBox(
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(18),
            boxShadow: Web.dialogShadow,
          ),
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    margin: const EdgeInsets.only(bottom: 16),
                    decoration: BoxDecoration(color: iconColor.withValues(alpha: .1), shape: BoxShape.circle),
                    child: Icon(icon, size: 20, color: iconColor),
                  ),
                  Text(title,
                      style: const TextStyle(fontSize: 16, height: 1.3, fontWeight: FontWeight.w700, color: Web.ink)),
                  if (message != null && message!.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Text(message!, style: const TextStyle(fontSize: 13.5, height: 1.6, color: Web.stone500)),
                  ],
                  if (body != null) ...[const SizedBox(height: 14), body!],
                  const SizedBox(height: 22),
                  Align(
                    alignment: Alignment.centerRight,
                    child: Wrap(spacing: 10, runSpacing: 8, alignment: WrapAlignment.end, children: buttons),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Yes/No question (the portal's ConfirmDialog). True when confirmed.
Future<bool> confirmDialog(BuildContext context,
    {required String title, required String message, String confirmLabel = 'Confirm', bool danger = false}) async {
  // Popups close only through Cancel / the buttons (no tap-outside close).
  final ok = await showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => _DialogFrame(
      icon: Ph.warning,
      iconColor: danger ? Brand.danger : Web.orangeInk,
      title: title,
      message: message,
      buttons: [
        // Danger questions focus Cancel first (portal rule).
        WebButton('Cancel', autofocus: danger, onPressed: () => Navigator.pop(ctx, false)),
        WebButton(confirmLabel,
            kind: danger ? WebButtonKind.dangerSolid : WebButtonKind.primary,
            onPressed: () => Navigator.pop(ctx, true)),
      ],
    ),
  );
  return ok == true;
}

/// Asks for a reason/remark (the portal's PromptDialog / ReasonSheet).
/// Null when cancelled. [obscure] hides the typing (passwords);
/// [initialValue] pre-fills the box.
Future<String?> promptDialog(BuildContext context,
    {required String title,
    String? message,
    String label = 'Reason',
    bool required = true,
    String confirmLabel = 'Submit',
    bool obscure = false,
    String? initialValue,
    int? maxLines,
    TextInputType? keyboardType}) async {
  final ctrl = TextEditingController(text: initialValue ?? '');
  String? error;
  return showDialog<String>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setS) => _DialogFrame(
        icon: Ph.warning,
        iconColor: Web.orangeInk,
        title: title,
        message: message,
        body: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Web.stone600)),
            const SizedBox(height: 4),
            TextField(
              controller: ctrl,
              obscureText: obscure,
              maxLines: obscure ? 1 : (maxLines ?? 3),
              minLines: 1,
              autofocus: true,
              style: const TextStyle(fontSize: 13),
              keyboardType: keyboardType ?? (obscure ? TextInputType.visiblePassword : null),
              enableSuggestions: !obscure,
              autocorrect: !obscure,
              decoration: InputDecoration(errorText: error, errorMaxLines: 3),
            ),
          ],
        ),
        buttons: [
          WebButton('Cancel', onPressed: () => Navigator.pop(ctx)),
          WebButton(confirmLabel, kind: WebButtonKind.primary, onPressed: () {
            final v = obscure ? ctrl.text : ctrl.text.trim();
            if (required && v.trim().isEmpty) {
              setS(() => error = obscure
                  ? 'Enter the ${label.toLowerCase()}.'
                  : 'Enter the ${label.toLowerCase()} - it is saved with the record.');
              return;
            }
            Navigator.pop(ctx, v);
          }),
        ],
      ),
    ),
  );
}

/// The portal's MessageDialog: result or failure that needs reading (the
/// portal has no toasts). [danger] = red error with the real reason and how to
/// fix it; [success] = green tick; neither = a plain notice. Optional second
/// button ([actionLabel] / [onAction]) before OK.
///
///     await showMessage(context, 'Save failed', ApiClient.describe(e), danger: true);
Future<void> showMessage(BuildContext context, String title, String message,
    {bool danger = false,
    bool success = false,
    String okLabel = 'OK',
    String? actionLabel,
    VoidCallback? onAction}) {
  final colour = danger ? Brand.danger : (success ? Brand.success : Web.orangeInk);
  final icon = danger ? Ph.warningCircle : (success ? Ph.check : Ph.info);
  return showDialog<void>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => _DialogFrame(
      icon: icon,
      iconColor: colour,
      title: title,
      message: message,
      buttons: [
        if (actionLabel != null)
          WebButton(actionLabel, onPressed: () {
            Navigator.pop(ctx);
            onAction?.call();
          }),
        WebButton(okLabel,
            kind: danger ? WebButtonKind.dangerSolid : WebButtonKind.primary, autofocus: true, onPressed: () => Navigator.pop(ctx)),
      ],
    ),
  );
}

/// Short, passing information only ("Copied"). Failures and results that need
/// reading go through [showMessage] - the portal has no toasts.
void showSnack(BuildContext context, String message, {bool error = false}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(message, maxLines: 6, overflow: TextOverflow.ellipsis),
      backgroundColor: error ? Brand.danger : null,
      behavior: SnackBarBehavior.floating,
      // Error reasons are longer (reason + what to do): give time to read.
      duration: Duration(seconds: error ? 6 : 3),
      showCloseIcon: error,
    ));
}

/// Runs a server action; true when it worked. A short info snack for
/// [success], a message dialog with the server's real reason when it failed.
Future<bool> runAction(BuildContext context, Future<void> Function() action, {String? success}) async {
  try {
    await action();
    if (context.mounted && success != null) showSnack(context, success);
    return true;
  } catch (e) {
    if (context.mounted) showMessage(context, 'Action failed', ApiClient.describe(e), danger: true);
    return false;
  }
}

/// Opens a screen; the Future completes when it closes (reload lists then).
Future<T?> openScreen<T>(BuildContext context, Widget screen) =>
    Navigator.of(context).push<T>(MaterialPageRoute(builder: (_) => screen));
