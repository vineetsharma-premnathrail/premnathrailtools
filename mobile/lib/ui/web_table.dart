import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme.dart';
import 'format.dart';
import 'web_controls.dart';
import 'web_kit.dart';

/// The portal list table (spec 7.5; frontend components/quality/LotList.tsx,
/// p2p/P2PRequestList.tsx): a glass card with a sticky peach header row,
/// 13 px cells, hairline row dividers, row hover / selection tint, numeric
/// columns right-aligned. On a phone the table stays a table: when the
/// columns do not fit, the card scrolls sideways.

/// Card fill of the list table: stronger than a plain glass panel so rows stay
/// readable over the page background (portal GLASS.card at table scale).
const webTableFill = Color.fromRGBO(255, 255, 255, .72);

/// One column of a [WebTable].
///
///     WebColumn<Json>('PR No.', cell: (r) => '${r['pr_number']}', width: 130, link: true, sortKey: 'pr_number')
///     WebColumn<Json>('Value', cell: (r) => fmtMoney(r['value']), numeric: true, width: 120)
///     WebColumn<Json>('Status', cell: (r) => StatusBadge(r['status']), width: 140)
class WebColumn<T> {
  const WebColumn(
    this.label, {
    required this.cell,
    this.width,
    this.flex = 1,
    this.minWidth = 110,
    this.numeric = false,
    this.sortKey,
    this.link = false,
    this.maxLines = 2,
  });

  /// Header text (shown in capitals).
  final String label;

  /// The cell: a [Widget], or any value shown as text ('—' when empty).
  final Object? Function(T row) cell;

  /// Fixed width. Null = flexible: [minWidth] at least, sharing spare room by [flex].
  final double? width;
  final double flex;
  final double minWidth;

  /// Right-aligned, tabular figures, one line.
  final bool numeric;

  /// Makes the header tappable (see [WebTable.onSort]).
  final String? sortKey;

  /// First-column code style: dark-orange link text instead of plain 600.
  final bool link;

  /// Text lines before "…" (text cells only).
  final int maxLines;
}

class WebTable<T> extends StatefulWidget {
  const WebTable({
    super.key,
    required this.columns,
    required this.rows,
    this.onRowTap,
    this.loading = false,
    this.emptyText = 'Nothing here yet.',
    this.sortKey,
    this.sortAscending = true,
    this.onSort,
    this.isSelected,
    this.rowEdge,
    this.fill = webTableFill,
  });

  final List<WebColumn<T>> columns;
  final List<T> rows;

  /// Whole-row tap (mouse cursor, hover tint, keyboard focus); null = rows are not clickable.
  final void Function(T row)? onRowTap;

  /// Shows "Loading…" when there are no rows yet.
  final bool loading;

  /// Say why it is empty and what to do ("No items yet - use + Add Item ...").
  final String emptyText;

  /// Current sort: the active column's [WebColumn.sortKey] and direction.
  final String? sortKey;
  final bool sortAscending;

  /// Header tapped: the column's sortKey and the NEW direction (same column
  /// flips, a new column starts ascending). The caller re-sorts / reloads.
  final void Function(String key, bool ascending)? onSort;

  /// Selected row (split view): orange tint.
  final bool Function(T row)? isSelected;

  /// Left edge colour of a row (overdue red, due-soon amber); also tints the row faintly.
  final Color? Function(T row)? rowEdge;

  /// Card fill.
  final Color fill;

  @override
  State<WebTable<T>> createState() => _WebTableState<T>();
}

class _WebTableState<T> extends State<WebTable<T>> {
  final _h = ScrollController();
  final _v = ScrollController();

  @override
  void dispose() {
    _h.dispose();
    _v.dispose();
    super.dispose();
  }

  List<double> _widths(double avail) {
    final cols = widget.columns;
    final mins = [for (final c in cols) c.width ?? c.minWidth];
    final totalMin = mins.fold<double>(0, (a, b) => a + b);
    if (totalMin >= avail) return mins;
    final flexSum = cols.fold<double>(0, (a, c) => a + (c.width == null ? c.flex : 0));
    if (flexSum <= 0) return mins;
    final extra = avail - totalMin;
    return [
      for (var i = 0; i < cols.length; i++)
        cols[i].width == null ? mins[i] + extra * cols[i].flex / flexSum : mins[i],
    ];
  }

  void _headerTap(WebColumn<T> c) {
    final k = c.sortKey;
    if (k == null || widget.onSort == null) return;
    widget.onSort!(k, widget.sortKey == k ? !widget.sortAscending : true);
  }

  Widget _header(List<double> widths, double tableW) {
    return Container(
      width: tableW,
      color: Web.tableHead,
      child: Row(
        children: [
          for (var i = 0; i < widget.columns.length; i++) _headerCell(widget.columns[i], widths[i]),
        ],
      ),
    );
  }

  Widget _headerCell(WebColumn<T> c, double w) {
    final sortable = c.sortKey != null && widget.onSort != null;
    final on = sortable && widget.sortKey == c.sortKey;
    final text = Text(
      '${c.label.toUpperCase()}${on ? (widget.sortAscending ? ' ↑' : ' ↓') : ''}',
      maxLines: 1,
      softWrap: false,
      overflow: TextOverflow.ellipsis,
      textAlign: c.numeric ? TextAlign.right : TextAlign.left,
      style: TextStyle(
        fontSize: 11,
        height: 1.3,
        fontWeight: FontWeight.w700,
        letterSpacing: .44,
        color: on ? Web.orangeInk : Brand.muted,
      ),
    );
    final padded = Padding(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12), child: text);
    return SizedBox(
      width: w,
      child: sortable
          ? Semantics(
              button: true,
              label: 'Sort by ${c.label}',
              child: WebTap(onTap: () => _headerTap(c), radius: 0, scaleOnPress: false, builder: (_, _) => padded),
            )
          : padded,
    );
  }

  Widget _message(String text, double viewW) => Align(
        alignment: Alignment.centerLeft,
        child: SizedBox(
          width: viewW,
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Text(text,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 13, height: 1.4, color: Brand.muted)),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, box) {
      final avail = box.maxWidth.isFinite ? box.maxWidth : MediaQuery.sizeOf(context).width;
      final inner = math.max(0.0, avail - 2); // card border
      final widths = _widths(inner);
      final tableW = widths.fold<double>(0, (a, b) => a + b);
      final bounded = box.hasBoundedHeight;
      final empty = widget.rows.isEmpty;

      Widget rowAt(int i) => _WebRow<T>(
            row: widget.rows[i],
            columns: widget.columns,
            widths: widths,
            width: tableW,
            onTap: widget.onRowTap,
            selected: widget.isSelected?.call(widget.rows[i]) ?? false,
            edge: widget.rowEdge?.call(widget.rows[i]),
          );

      final Widget body;
      if (empty) {
        body = _message(widget.loading ? 'Loading…' : widget.emptyText, inner);
      } else if (bounded) {
        body = Flexible(
          child: ListView.builder(
            controller: _v,
            primary: false,
            shrinkWrap: true,
            padding: EdgeInsets.zero,
            itemCount: widget.rows.length,
            itemBuilder: (_, i) => rowAt(i),
          ),
        );
      } else {
        body = Column(mainAxisSize: MainAxisSize.min, children: [for (var i = 0; i < widget.rows.length; i++) rowAt(i)]);
      }

      final table = SizedBox(
        width: math.max(tableW, empty ? inner : 0),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [_header(widths, tableW), body],
        ),
      );

      final scrolls = tableW > inner + .5;
      return SizedBox(
        width: avail,
        child: GlassBox(
          radius: Control.cardRadius,
          color: widget.fill,
          child: Material(
            type: MaterialType.transparency,
            child: scrolls
                ? SingleChildScrollView(controller: _h, scrollDirection: Axis.horizontal, child: table)
                : table,
          ),
        ),
      );
    });
  }
}

class _WebRow<T> extends StatelessWidget {
  const _WebRow({
    required this.row,
    required this.columns,
    required this.widths,
    required this.width,
    required this.onTap,
    required this.selected,
    required this.edge,
  });

  final T row;
  final List<WebColumn<T>> columns;
  final List<double> widths;
  final double width;
  final void Function(T row)? onTap;
  final bool selected;
  final Color? edge;

  Widget _cell(WebColumn<T> c, int i) {
    final v = c.cell(row);
    final Widget content;
    if (v is Widget) {
      content = v;
    } else {
      final s = txt(v);
      final first = i == 0;
      content = Text(
        s,
        // Numbers and the first (code) column never wrap, like the portal.
        maxLines: c.numeric || first ? 1 : c.maxLines,
        softWrap: !(c.numeric || first),
        overflow: TextOverflow.ellipsis,
        textAlign: c.numeric ? TextAlign.right : TextAlign.left,
        style: TextStyle(
          fontSize: 13,
          height: 1.35,
          fontWeight: first ? FontWeight.w600 : FontWeight.w400,
          color: first && c.link ? Web.orangeInk : Brand.body,
          fontFeatures: c.numeric ? const [FontFeature.tabularFigures()] : null,
        ),
      );
    }
    return SizedBox(
      width: widths[i],
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        child: Align(
          alignment: c.numeric ? Alignment.centerRight : Alignment.centerLeft,
          child: content,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    Widget line(WebTapState st) {
      Color? bg;
      if (selected) {
        bg = Web.rowSelected;
      } else if (st.hovered) {
        bg = Web.rowHover;
      } else if (edge != null) {
        bg = edge!.withValues(alpha: .045);
      }
      return Container(
        width: width,
        constraints: const BoxConstraints(minHeight: 40),
        decoration: BoxDecoration(
          color: bg,
          border: const Border(top: BorderSide(color: Color.fromRGBO(0, 0, 0, .05))),
        ),
        foregroundDecoration: st.focused
            ? BoxDecoration(border: Border.all(color: Web.orangeInk, width: 2))
            : null,
        // The edge bar is drawn over the row (a border would narrow the
        // cells and overflow the fixed column widths).
        child: Stack(
          alignment: AlignmentDirectional.centerStart,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [for (var i = 0; i < columns.length; i++) _cell(columns[i], i)],
            ),
            if (edge != null) Positioned(left: 0, top: 0, bottom: 0, width: 3, child: ColoredBox(color: edge!)),
          ],
        ),
      );
    }

    if (onTap == null) return line(const WebTapState(hovered: false, pressed: false, focused: false));
    return WebTap(
      onTap: () => onTap!(row),
      radius: 0,
      scaleOnPress: false,
      builder: (context, st) => Opacity(opacity: st.pressed ? .85 : 1, child: line(st)),
    );
  }
}
