import 'package:flutter/material.dart';

import '../../ui/web_kit.dart' show AutoGrid, GlassBox;

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'quality_common.dart';
import 'quality_lots.dart';

enum _Tone { bad, warn, neutral }

class _Kpi {
  const _Kpi(this.key, this.label, this.tone, this.view, {this.pct = false});
  final String key;
  final String label;
  final _Tone tone;

  /// The Incoming Inspection list filter the card opens (portal ?view=).
  final String view;
  final bool pct;
}

// Live cards only (incoming inspection), the same six as the portal's
// quality/page.tsx. Cards for NCR, CAPA, complaints, gates, first articles,
// calls and vendors return when those parts of Quality go live.
const _cards = [
  _Kpi('lots_waiting', 'Lots waiting', _Tone.neutral, 'waiting'),
  _Kpi('lots_in_inspection', 'In inspection', _Tone.neutral, 'in_inspection'),
  _Kpi('lots_overdue', 'Lots waiting too long', _Tone.bad, 'overdue'),
  _Kpi('month_lots_decided', 'Decided this month', _Tone.neutral, 'decided_month'),
  _Kpi('month_rejected_qty', 'Rejected qty (this month)', _Tone.warn, 'rejected_month'),
  _Kpi('month_rejection_rate', 'Rejection rate (this month)', _Tone.neutral, 'rejected_month', pct: true),
];

/// Quality dashboard (portal quality/page.tsx).
class QualityDashboardTab extends StatelessWidget {
  const QualityDashboardTab({super.key});

  @override
  Widget build(BuildContext context) {
    final see = Perm.can('quality', 'dashboard', 'view');
    final dept = str(Perm.user['department']);
    final header = PageHeader('Quality',
        eyebrow: 'Quality Module',
        subtitle: '${dept.isNotEmpty ? '$dept — ' : ''}Incoming inspection of purchased items: lots waiting, in inspection and decided.');
    if (!see) {
      return ListView(children: [
        header,
        const Hint('The Quality dashboard needs \'View\' on Quality › Dashboard — ask an admin to add it to one of your roles '
            'in Organization › Role & Permissions. Your other Quality tabs are in the bar above.'),
      ]);
    }
    return ApiLoader<Json>(
      load: () async {
        final r = await Api.get('/quality/dashboard');
        return r is Map && r['kpis'] is Map ? Map<String, dynamic>.from(r['kpis'] as Map) : <String, dynamic>{};
      },
      builder: (ctx, kpis, reload) => ListView(
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          header,
          AutoGrid(
            // Portal grid auto-fill minmax(180px, 1fr), gap 14.
            minWidth: (_) => 180,
            gap: 14,
            children: [for (final c in _cards) _card(ctx, c, kpis[c.key])],
          ),
        ],
      ),
    );
  }

  Widget _card(BuildContext context, _Kpi c, Object? value) {
    final (bg, border, fg) = switch (c.tone) {
      _Tone.bad => (Brand.danger.withValues(alpha: 0.08), Brand.danger.withValues(alpha: 0.2), Brand.danger),
      _Tone.warn => (Brand.warning.withValues(alpha: 0.08), Brand.warning.withValues(alpha: 0.2), const Color(0xFFD97706)),
      _Tone.neutral => (Web.glassCard, Web.glassBorder, Brand.heading),
    };
    // Every card opens the Incoming Inspection list already filtered (portal lots?view=).
    final canOpen = qualityTabVisible('inspection_lots');
    final body = GlassBox(
      radius: 18,
      color: bg,
      borderColor: border,
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(c.label.toUpperCase(),
              style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, letterSpacing: .44, color: Brand.muted)),
          const SizedBox(height: 8),
          Text(value == null ? '—' : (c.pct ? '$value%' : '$value'),
              style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700, color: fg)),
        ],
      ),
    );
    if (!canOpen) return body;
    return WebTap(
      radius: 18,
      tooltip: 'Show these lots',
      onTap: () => openScreen(context, SubPage(title: 'Incoming Inspection', body: LotsTab(initialView: c.view, embedded: true))),
      builder: (_, _) => body,
    );
  }
}
