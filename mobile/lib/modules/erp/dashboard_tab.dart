import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/web_kit.dart';
import '../../ui/widgets.dart';
import 'erp_common.dart';
import 'sr_detail.dart';

const _closed = ['closed', 'cancelled'];

/// Service › Dashboard (portal: app/dashboard/erp/page.tsx) - stat chips,
/// tickets by status, active tickets by priority and the recent tickets;
/// every count / bar filters the recent tickets (tap again to show all).
class ServiceDashboardTab extends StatefulWidget {
  const ServiceDashboardTab({super.key, required this.onViewAll});

  /// "View all →" - switches to the Service Requests tab.
  final VoidCallback onViewAll;

  @override
  State<ServiceDashboardTab> createState() => _ServiceDashboardTabState();
}

class _Filter {
  const _Filter({this.active = false, this.status = '', this.priority = ''});
  final bool active;
  final String status;
  final String priority;

  bool same(_Filter o) => active == o.active && status == o.status && priority == o.priority;
  bool get isNone => !active && status.isEmpty && priority.isEmpty;
}

class _ServiceDashboardTabState extends State<ServiceDashboardTab> {
  List<Json> _srs = [];
  bool _loading = true;
  String? _error;
  _Filter _filter = const _Filter();

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final p = await Api.list('/erp/service-requests', query: {'limit': 1000});
      if (mounted) setState(() => _srs = p.rows);
    } catch (e) {
      if (mounted) setState(() => _error = 'Service requests: ${ApiClient.describe(e)}');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _apply(_Filter next) => setState(() => _filter = _filter.same(next) ? const _Filter() : next);

  @override
  Widget build(BuildContext context) {
    final srs = _srs;
    String st(Json s) => (s['status'] ?? '').toString();
    final total = srs.length;
    final active = srs.where((s) => !_closed.contains(st(s))).length;
    final inProgress = srs.where((s) => st(s) == 'in_progress').length;
    final closed = srs.where((s) => st(s) == 'closed').length;

    final byStatus = <String, int>{};
    for (final s in srs) {
      byStatus[st(s)] = (byStatus[st(s)] ?? 0) + 1;
    }
    final statusRows = byStatus.entries.map((e) => (e.key, e.value as num)).toList()..sort((a, b) => b.$2.compareTo(a.$2));
    final byPriority = <String, int>{};
    for (final s in srs.where((s) => !_closed.contains(st(s)))) {
      final p = (s['priority'] ?? '').toString();
      byPriority[p] = (byPriority[p] ?? 0) + 1;
    }
    final priorityRows = byPriority.entries.map((e) => (e.key, e.value as num)).toList();

    final f = _filter;
    final recent = srs
        .where((s) =>
            (!f.active || !_closed.contains(st(s))) &&
            (f.status.isEmpty || st(s) == f.status) &&
            (f.priority.isEmpty || s['priority'] == f.priority))
        .toList()
      ..sort((a, b) => (b['created_at'] ?? '').toString().compareTo((a['created_at'] ?? '').toString()));
    final shown = recent.take(50).toList();
    final name = (Perm.user['name'] as String?) ?? 'there';
    // First load: no counts, no "no data" text - only the loading line.
    final firstLoad = _loading && srs.isEmpty;
    // A failed load: the error banner says why; no empty texts that would
    // contradict it.
    final failed = _error != null && srs.isEmpty;
    final filterWords = [
      if (f.active) 'active',
      if (f.status.isNotEmpty) f.status.replaceAll('_', ' '),
      if (f.priority.isNotEmpty) f.priority
    ].join(' · ');

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 32),
        children: [
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: ErrorBanner('Some figures below are incomplete. $_error', onRetry: _load),
            ),
          PageHeader(
            'Dashboard Panel',
            subtitle: 'Welcome back, $name. Here is the current state of your service requests.',
            chips: firstLoad || failed
                ? const []
                : [
                    CountChip('Service requests', total,
                        rightGap: 0,
                        color: const Color(0xFFEA580C),
                        selected: f.isNone,
                        onTap: () => setState(() => _filter = const _Filter())),
                    CountChip('Active tickets', active,
                        rightGap: 0,
                        color: const Color(0xFFCA8A04),
                        selected: f.same(const _Filter(active: true)),
                        onTap: () => _apply(const _Filter(active: true))),
                    CountChip('In progress', inProgress,
                        rightGap: 0,
                        color: const Color(0xFF2563EB),
                        selected: f.same(const _Filter(status: 'in_progress')),
                        onTap: () => _apply(const _Filter(status: 'in_progress'))),
                    CountChip('Closed', closed,
                        rightGap: 0,
                        color: const Color(0xFF78716C),
                        selected: f.same(const _Filter(status: 'closed')),
                        onTap: () => _apply(const _Filter(status: 'closed'))),
                  ],
          ),
          if (!firstLoad && !failed)
            AutoGrid(
              minWidth: (_) => 340,
              children: [
                DetailSection('Tickets by Status', children: [
                  if (statusRows.isEmpty)
                    const Text('No service requests yet. Create the first one from the Service Requests tab.',
                        style: TextStyle(fontSize: 13, color: Brand.muted))
                  else
                    BarList(
                      rows: statusRows,
                      labelFor: (k) => srStatusLabels[k] ?? humanize(k),
                      colorFor: (k) => dashStatusHex[k] ?? Brand.muted,
                      isActive: (k) => f.same(_Filter(status: k)),
                      onTap: (k) => _apply(_Filter(status: k)),
                    ),
                ]),
                DetailSection('Active Tickets Breakdown', children: [
                  if (priorityRows.isEmpty)
                    const Text('No open tickets.', style: TextStyle(fontSize: 13, color: Brand.muted))
                  else
                    _Donut(
                      rows: priorityRows,
                      labelFor: priorityLabel,
                      colorFor: (k) => priorityHex[k] ?? Brand.muted,
                      isActive: (k) => f.same(_Filter(active: true, priority: k)),
                      onTap: (k) => _apply(_Filter(active: true, priority: k)),
                    ),
                ]),
              ],
            ),
          Padding(
            padding: const EdgeInsets.only(top: 4, bottom: 8),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    f.isNone
                        ? 'Recent Service Tickets'
                        : 'Recent Service Tickets (filtered: $filterWords, ${tapWord.toLowerCase()} the count again to show all)',
                    style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: Brand.heading),
                  ),
                ),
                WebButton('View all →', kind: WebButtonKind.ghost, small: true, onPressed: widget.onViewAll),
              ],
            ),
          ),
          if (!failed)
            WebTable<Json>(
              loading: firstLoad,
              rows: shown,
              emptyText: f.isNone
                  ? 'No service requests yet.'
                  : 'No service tickets match this count. $tapWord the highlighted count again to show all.',
              columns: [
                WebColumn<Json>('SR Number', cell: (sr) => sr['request_number'], width: 130, link: true),
                WebColumn<Json>('Issue Summary', cell: (sr) => sr['issue_title'], minWidth: 200, flex: 2),
                WebColumn<Json>('Type', cell: (sr) => sr['service_type'] == null ? null : humanize(sr['service_type']),
                    minWidth: 140),
                WebColumn<Json>('Priority',
                    cell: (sr) => Text(priorityLabel(sr['priority']).toUpperCase(),
                        style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                            letterSpacing: .3,
                            color: priorityHex[sr['priority']] ?? priorityHex['standard'])),
                    width: 100),
                WebColumn<Json>('Status',
                    cell: (sr) => srStatusLabels[sr['status']] ?? humanize(sr['status']), width: 140),
                WebColumn<Json>('Assigned To', cell: (sr) => sr['assigned_to_name'], minWidth: 140),
                WebColumn<Json>('Target Date', cell: (sr) => fmtDate(sr['expected_completion_date']), width: 120),
                WebColumn<Json>('Age', cell: (sr) {
                  final age = daysBetween(sr['opened_at'] ?? sr['created_at']);
                  return age == null ? null : '${age}d';
                }, width: 80, numeric: true),
              ],
              onRowTap: (sr) async {
                await Navigator.of(context)
                    .push(MaterialPageRoute(builder: (_) => SrDetailScreen(srId: sr['id'] as int)));
                _load();
              },
            ),
        ],
      ),
    );
  }
}

/// "Active Tickets Breakdown" as the portal PieChart: a donut and a legend;
/// tapping a slice's legend row filters the recent tickets (tap again = all).
class _Donut extends StatelessWidget {
  const _Donut({required this.rows, required this.labelFor, required this.colorFor, this.isActive, this.onTap});
  final List<(String, num)> rows;
  final String Function(String key) labelFor;
  final Color Function(String key) colorFor;
  final bool Function(String key)? isActive;
  final ValueChanged<String>? onTap;

  @override
  Widget build(BuildContext context) {
    final total = rows.fold<num>(0, (t, r) => t + r.$2);
    return Wrap(
      spacing: 20,
      runSpacing: 12,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        SizedBox(
          width: 140,
          height: 140,
          child: CustomPaint(
            painter: _DonutPainter([for (final (k, v) in rows) (v.toDouble(), colorFor(k), isActive?.call(k) ?? false)]),
            child: Center(
              child: Column(mainAxisSize: MainAxisSize.min, children: [
                Text(fmtNumber(total),
                    style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: Brand.heading)),
                const Text('open', style: TextStyle(fontSize: 11.5, color: Brand.muted)),
              ]),
            ),
          ),
        ),
        Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            for (final (k, v) in rows)
              WebTap(
                radius: 8,
                scaleOnPress: false,
                onTap: onTap == null ? null : () => onTap!(k),
                builder: (context, st) => Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
                  decoration: BoxDecoration(
                    color: (isActive?.call(k) ?? false) ? Brand.primarySoft : (st.hovered ? Web.rowHover : null),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: st.focused ? Web.orangeInk : Colors.transparent, width: 2),
                  ),
                  child: Row(mainAxisSize: MainAxisSize.min, children: [
                    Container(
                        width: 10,
                        height: 10,
                        decoration: BoxDecoration(color: colorFor(k), borderRadius: BorderRadius.circular(3))),
                    const SizedBox(width: 8),
                    Text(labelFor(k), style: const TextStyle(fontSize: 12.5, color: Brand.body)),
                    const SizedBox(width: 10),
                    Text(fmtNumber(v),
                        style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700, color: Brand.heading)),
                  ]),
                ),
              ),
          ],
        ),
      ],
    );
  }
}

class _DonutPainter extends CustomPainter {
  _DonutPainter(this.slices);
  final List<(double, Color, bool)> slices;

  @override
  void paint(Canvas canvas, Size size) {
    final total = slices.fold<double>(0, (t, s) => t + s.$1);
    if (total <= 0) return;
    const stroke = 22.0;
    final rect = Rect.fromCircle(center: size.center(Offset.zero), radius: size.shortestSide / 2 - stroke / 2 - 2);
    var start = -math.pi / 2;
    final anyActive = slices.any((s) => s.$3);
    for (final (v, c, active) in slices) {
      final sweep = v / total * 2 * math.pi;
      final paint = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = active ? stroke + 4 : stroke
        ..color = anyActive && !active ? c.withValues(alpha: .35) : c;
      canvas.drawArc(rect, start, sweep - (slices.length > 1 ? 0.03 : 0), false, paint);
      start += sweep;
    }
  }

  @override
  bool shouldRepaint(_DonutPainter old) => true;
}
