import 'package:flutter/material.dart';

import '../theme.dart';

// How a purchase order's number is shown (owner, 2026-12-07: "Tally number everywhere").
// Once Accounts uploaded the Tally PO, its Tally number comes first and the portal number
// (PO-YYYY-NNNN) sits beside it in small muted text; before that only the portal number shows.
// Backend contract: next to every purchase-order `…po_number` key the API sends `…tally_po_number`
// (po_number -> tally_po_number, latest_po_number -> latest_tally_po_number), null when none.
// Only purchase orders - a customer's PO number on the sales side is a different document.
// Portal twin: frontend/src/components/p2p/PoNo.tsx.

String _s(Object? v) => v == null ? '' : '$v'.trim();

/// One-line text (dropdown options, titles, toasts, file names):
/// "1234 (PO-2026-0015)" or "PO-2026-0015".
String poLabel(Object? po, Object? tally) {
  final t = _s(tally);
  final n = _s(po);
  return t.isNotEmpty && n.isNotEmpty ? '$t ($n)' : (t.isNotEmpty ? t : n);
}

/// [poLabel] for a list of portal numbers (`po_numbers`) zipped with their Tally
/// numbers (`tally_po_numbers`, same order; missing or shorter = portal number only).
List<String> poLabels(Object? pos, Object? tallies) {
  final p = pos is List ? pos : const [];
  final t = tallies is List ? tallies : const [];
  return [for (var i = 0; i < p.length; i++) poLabel(p[i], i < t.length ? t[i] : null)].where((s) => s.isNotEmpty).toList();
}

/// The one number where only one fits: the Tally number, else the portal number.
String poDisplay(Object? po, Object? tally) {
  final t = _s(tally);
  return t.isNotEmpty ? t : _s(po);
}

/// A [WebTable] cell: stacked, in the table's 13 px text; [link] = the first-column
/// code style (dark orange, 600), [bold] = 600 in body colour.
Widget poCell(Object? po, Object? tally, {bool link = false, bool bold = false}) => PoNo(
      po: po,
      tally: tally,
      stacked: true,
      style: TextStyle(
        fontSize: 13,
        height: 1.35,
        fontWeight: link || bold ? FontWeight.w600 : FontWeight.w400,
        color: link ? Web.orangeInk : Brand.body,
      ),
    );

/// Tally number first, portal number small and muted beside it ([stacked]: on a
/// second line, for narrow table cells). Only the portal number before the Tally
/// PO is uploaded; [fallback] when neither is known. [style] is the main number's
/// style (defaults to the surrounding text style).
class PoNo extends StatelessWidget {
  const PoNo({super.key, this.po, this.tally, this.stacked = false, this.fallback = '—', this.style, this.maxLines});
  final Object? po;
  final Object? tally;
  final bool stacked;
  final String fallback;
  final TextStyle? style;
  final int? maxLines;

  @override
  Widget build(BuildContext context) {
    final t = _s(tally);
    final n = _s(po);
    if (t.isEmpty) {
      return Text(n.isEmpty ? fallback : n, style: style, maxLines: maxLines, overflow: maxLines == null ? null : TextOverflow.ellipsis);
    }
    final base = DefaultTextStyle.of(context).style.merge(style);
    final small = TextStyle(
      fontSize: (base.fontSize ?? 13) * 0.82,
      fontWeight: FontWeight.w400,
      color: Brand.muted,
    );
    return Tooltip(
      message: n.isEmpty ? 'Tally PO $t' : 'Tally PO $t · portal $n',
      child: Text.rich(
        TextSpan(style: style, children: [
          TextSpan(text: t),
          if (n.isNotEmpty) TextSpan(text: stacked ? '\n$n' : '  $n', style: small),
        ]),
        maxLines: maxLines,
        overflow: maxLines == null ? null : TextOverflow.ellipsis,
      ),
    );
  }
}
