import 'package:flutter/material.dart';

import '../../ui/web_kit.dart' show AutoGrid, GlassBox;

import '../../api/api.dart';
import '../../ui/app_frame.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'crm_common.dart';
import 'crm_inquiries_list.dart';
import 'crm_inquiry_detail.dart';
import 'crm_organizations.dart';
import 'crm_record_tabs.dart';

/// CRM Dashboard (crm/page.tsx).
class CrmDashboardTab extends StatelessWidget {
  const CrmDashboardTab({super.key});

  @override
  Widget build(BuildContext context) {
    return ApiLoader<Json>(
      load: () async => Map<String, dynamic>.from(await Api.get('/crm/dashboard') as Map),
      builder: (ctx, d, reload) {
        // The pushed list hides its own title: the SubPage shows it once.
        void push(String title, Widget w) => openScreen(ctx, SubPage(title: title, body: w));
        final cards = <(String, Object?, Color, VoidCallback)>[
          ('Organizations', d['total_organizations'], const Color(0xFF3B82F6), () => push('Customer Organizations', const OrganizationsTab(showTitle: false))),
          ('Inquiries', d['total_inquiries'], const Color(0xFFFF7A45), () => push('Inquiries & Tenders', const InquiriesTab(showTitle: false))),
          ('Tenders', d['total_tenders'], const Color(0xFF8B5CF6), () => push('Inquiries & Tenders', const InquiriesTab(initialType: 'tender', showTitle: false))),
          ('Open follow-ups', d['open_followups'], const Color(0xFF10B981), () => openScreen(ctx, const FollowUpsScreen(bucket: 'open'))),
          ('Overdue follow-ups', d['overdue_followups'], const Color(0xFFDC2626), () => openScreen(ctx, const FollowUpsScreen(bucket: 'overdue'))),
          ('Due today', d['today_activities'], const Color(0xFF06B6D4), () => openScreen(ctx, const FollowUpsScreen(bucket: 'today'))),
          ('Pending tenders', d['pending_tenders'], const Color(0xFFEAB308),
              () => push('Inquiries & Tenders', const InquiriesTab(initialType: 'tender', initialStat: InqStat.pending, showTitle: false))),
        ];
        return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
          PageHeader('CRM Dashboard',
              subtitle: 'Welcome back, ${str(Perm.user['name']).isEmpty ? 'there' : str(Perm.user['name'])}. Here is the state of your business development pipeline.'),
          Padding(
            padding: const EdgeInsets.only(bottom: 20),
            child: AutoGrid(
              // Portal grid auto-fit minmax(180px, 1fr), gap 14: equal columns, no stretched tiles.
              minWidth: (_) => 180,
              gap: 14,
              children: [
                for (final c in cards)
                  // crm/page.tsx:86-94: glass card radius 14, label 12/600 caps
                  // #57534e (min-height 30), value 24/700 in the card colour.
                  GlassBox(
                    radius: 14,
                    color: const Color.fromRGBO(255, 255, 255, .72),
                    child: Material(
                      type: MaterialType.transparency,
                      child: InkWell(
                        onTap: c.$4,
                        child: Padding(
                          padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            ConstrainedBox(
                              constraints: const BoxConstraints(minHeight: 30),
                              child: Text(c.$1.toUpperCase(),
                                  style: const TextStyle(
                                      fontSize: 12, fontWeight: FontWeight.w600, letterSpacing: .4, color: Color(0xFF57534E))),
                            ),
                            Text(fmtNumber(c.$2 ?? 0),
                                style: TextStyle(fontSize: 24, fontWeight: FontWeight.w700, height: 1.2, color: c.$3)),
                          ]),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          // Portal grid-3: the three panels side by side on wide windows
          // (3 columns from about 1000 px, 2 on medium, stacked on a phone).
          Padding(
            padding: const EdgeInsets.only(bottom: 20),
            child: AutoGrid(
              minWidth: (_) => 300,
              gap: 20,
              children: [
                _recent(ctx, 'Recently Viewed Customer Organizations', jsonList(d['recent_organizations']),
                    (o) => (str(o['name']), joinNonEmpty([o['city'] ?? o['org_type']])),
                    (o) => openScreen(ctx, OrganizationScreen(id: asInt(o['id'])!)),
                    () => push('Customer Organizations', const OrganizationsTab(showTitle: false))),
                _recent(ctx, 'Recently Viewed Inquiries', jsonList(d['recent_inquiries']), (i) => (str(i['universal_id']), str(i['status'])),
                    (i) => openCrmRecord(ctx, CrmKind.inquiry, asInt(i['id'])!),
                    () => push('Inquiries & Tenders', const InquiriesTab(showTitle: false))),
                _recent(ctx, 'Recently Viewed Tenders', jsonList(d['recent_tenders']), (t) => (str(t['universal_id']), str(t['status'])),
                    (t) => openCrmRecord(ctx, CrmKind.tender, asInt(t['id'])!),
                    () => push('Inquiries & Tenders', const InquiriesTab(initialType: 'tender', showTitle: false))),
              ],
            ),
          ),
          _panel(
            'Recent Follow Ups',
            null,
            [
              if (jsonList(d['recent_activities']).isEmpty) const Note('No records yet.'),
              for (final a in jsonList(d['recent_activities']))
                ListRow(
                  title: str(a['activity_type']).isEmpty ? 'Follow Up' : str(a['activity_type']),
                  sub: joinNonEmpty([stripHtml(a['remarks']), a['status']], ' · '),
                  onTap: _relatedOpener(ctx, a),
                ),
            ],
          ),
        ]);
      },
    );
  }

  /// Portal glass panel (crm/page.tsx panelStyle): radius 16, padding 16,
  /// 13.5 / 600 title and a 12 / 600 dark-orange "View all →" link.
  Widget _panel(String title, VoidCallback? viewAll, List<Widget> children) => GlassBox(
        radius: 16,
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, mainAxisSize: MainAxisSize.min, children: [
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Row(children: [
              Expanded(
                child: Text(title, style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: Color(0xFF1F1108))),
              ),
              if (viewAll != null)
                InkWell(
                  onTap: viewAll,
                  child: const Padding(
                    padding: EdgeInsets.symmetric(vertical: 2),
                    child: Text('View all →', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Color(0xFFC2410C))),
                  ),
                ),
            ]),
          ),
          ...children,
        ]),
      );

  Widget _recent(BuildContext context, String title, List<Json> rows, (String, String) Function(Json) text, void Function(Json) open,
      VoidCallback viewAll) {
    return _panel(title, viewAll, [
      if (rows.isEmpty) const Note('No records yet.'),
      for (final r in rows.take(5)) ListRow(title: text(r).$1, sub: text(r).$2, onTap: () => open(r)),
    ]);
  }
}

VoidCallback? _relatedOpener(BuildContext context, Json a) {
  final id = asInt(a['related_id']);
  if (id == null) return null;
  if (a['related_module'] == 'inquiry') return () => openCrmRecord(context, CrmKind.inquiry, id);
  if (a['related_module'] == 'tender') return () => openCrmRecord(context, CrmKind.tender, id);
  return null;
}

/// Follow-ups (crm/followups/page.tsx): Open / Overdue / Today's.
class FollowUpsScreen extends StatefulWidget {
  const FollowUpsScreen({super.key, required this.bucket});
  final String bucket;

  @override
  State<FollowUpsScreen> createState() => _FollowUpsScreenState();
}

class _FollowUpsScreenState extends State<FollowUpsScreen> {
  late String _bucket = widget.bucket;
  static const _buckets = [('open', 'Open Follow-ups'), ('overdue', 'Overdue Follow-ups'), ('today', "Today's Follow-ups")];

  @override
  Widget build(BuildContext context) {
    return SubPage(
      title: 'Follow-ups',
      body: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        SubTabs(
          tabs: [for (final b in _buckets) b.$2],
          index: _buckets.indexWhere((b) => b.$1 == _bucket),
          onChanged: (i) => setState(() => _bucket = _buckets[i].$1),
        ),
        Expanded(
          child: ApiListView(
            key: ValueKey(_bucket),
            emptyText: 'No follow-ups found.',
            load: (page, search) async {
              final q = <String, dynamic>{
                'limit': 10000,
                if (_bucket == 'overdue') 'overdue': true,
                if (_bucket == 'today') 'due_today': true,
                if (_bucket == 'open') 'status': 'Open',
              };
              final rows = (await Api.list('/crm/activities', query: q)).rows
                ..sort((a, b) => str(a['next_followup']).compareTo(str(b['next_followup'])));
              return ApiPage(rows);
            },
            columns: webNarrow(context)
                ? null
                : [
                    WebColumn<Json>('Type', cell: (a) => str(a['activity_type']).isEmpty ? 'Follow Up' : str(a['activity_type']), minWidth: 130),
                    WebColumn<Json>('Related', cell: (a) => a['related_label'], width: 150, link: true),
                    WebColumn<Json>('Customer Organization', cell: (a) => a['org_name'], flex: 2, minWidth: 180),
                    WebColumn<Json>('Due Date',
                        cell: (a) => str(a['next_followup']).isEmpty ? 'To Be Decided' : fmtDate(a['next_followup']), width: 130),
                    WebColumn<Json>('Assigned To', cell: (a) => a['assigned_to'], minWidth: 140),
                    WebColumn<Json>('Remarks', cell: (a) => stripHtml(a['remarks']), flex: 2, minWidth: 180),
                    WebColumn<Json>('Status', cell: (a) => StatusBadge(a['status']), width: 110),
                  ],
            onRowTap: (a, reload) => (_relatedOpener(context, a) ??
                () => openScreen(context, ActivityScreen(activity: a, orgName: a['org_name'] as String?, onChanged: reload)))(),
            itemBuilder: (ctx, a, reload) => RecordCard(
              title: str(a['activity_type']).isEmpty ? 'Follow Up' : str(a['activity_type']),
              code: str(a['related_label']).isEmpty ? null : str(a['related_label']),
              subtitle: joinNonEmpty([a['org_name'], stripHtml(a['remarks'])], '\n'),
              status: a['status'],
              meta: [
                ('Due Date', str(a['next_followup']).isEmpty ? 'To Be Decided' : fmtDate(a['next_followup'])),
                if (str(a['assigned_to']).isNotEmpty) ('Assigned To', str(a['assigned_to'])),
              ],
              onTap: _relatedOpener(ctx, a) ??
                  () => openScreen(ctx, ActivityScreen(activity: a, orgName: a['org_name'] as String?, onChanged: reload)),
            ),
          ),
        ),
      ]),
    );
  }
}
