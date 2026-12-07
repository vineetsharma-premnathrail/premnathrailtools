import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/web_kit.dart' show AutoGrid, GlassBox;
import '../../ui/widgets.dart';
import 'rnd_common.dart';
import 'rnd_projects.dart';
import 'rnd_requirements.dart';
import 'rnd_tasks_tab.dart';

/// R&D › Dashboard (portal: app/dashboard/rnd/page.tsx).
class RndDashboard extends StatefulWidget {
  const RndDashboard({super.key});

  @override
  State<RndDashboard> createState() => _RndDashboardState();
}

class _RndDashboardState extends State<RndDashboard> {
  Json? _data;
  List<Json>? _reqs;
  List<Json>? _tasks;
  Object? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = jsonMap(await Api.get('/rnd/dashboard'));
      if (mounted) setState(() => _data = d);
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
    try {
      final r = jsonList(await Api.get('/rnd/requirements'));
      if (mounted) setState(() => _reqs = r);
    } catch (_) {
      if (mounted) setState(() => _reqs = null);
    }
    final mine = <Json>[];
    try {
      mine.addAll(jsonList(await Api.get('/rnd/requirement-work/tasks/mine')));
    } catch (_) {}
    try {
      mine.addAll(jsonList(await Api.get('/rnd/project-tasks/mine')));
    } catch (_) {}
    if (mounted) setState(() => _tasks = mine);
  }

  void _push(String title, Widget body) => openThen(context, SubPage(title: title, body: body), _load);

  @override
  Widget build(BuildContext context) {
    final reqs = _reqs;
    final data = _data;
    final tasks = _tasks;
    final awaiting = (reqs ?? []).where((r) => r['status'] == 'submitted').length;
    final today = todayIso();
    final overdue = (tasks ?? []).where((t) => t['status'] == 'open' && isoDay(t['due_date']).compareTo(today) < 0).length;
    final me = '${Perm.userId ?? ''}';
    final projects = jsonMap(data?['projects']);
    final recent = jsonList(data?['recent_projects']);
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 32),
        children: [
          const PageHeader(
            'Research & Development',
            subtitle: 'Requirements from the business team, ongoing projects and your tasks at a glance.',
          ),
          if (_error != null)
            Padding(padding: const EdgeInsets.only(bottom: 12), child: ErrorBanner(ApiClient.describe(_error!))),
          // Portal chip colours (rnd/page.tsx:116-125).
          ChipBar(
            children: [
              if (reqs != null) ...[
                CountChip(
                  'Requirements',
                  reqs.length,
                  color: const Color(0xFF3B82F6),
                  onTap: () => _push('Requirements', const RequirementsList(showTitle: false)),
                ),
                CountChip(
                  'Awaiting review',
                  awaiting,
                  color: const Color(0xFFEA580C),
                  onTap: () => _push('Requirements', const RequirementsList(initialStatus: 'submitted', showTitle: false)),
                ),
              ],
              if (data != null) ...[
                CountChip(
                  'Ongoing projects',
                  projects['ongoing'],
                  color: const Color(0xFF10B981),
                  onTap: () => _push('Prototype / Research', const ProjectsList(initialStatus: 'active')),
                ),
                CountChip(
                  'On hold',
                  projects['on_hold'],
                  color: const Color(0xFF78716C),
                  onTap: () => _push('Prototype / Research', const ProjectsList(initialStatus: 'on_hold')),
                ),
              ],
              if (tasks != null) ...[
                CountChip(
                  'My open tasks',
                  tasks.length,
                  color: const Color(0xFFCA8A04),
                  onTap: () => _push('R&D Tasks', RndTasksTab(initial: {'assigned_to_id': me, 'status': 'pending'}, showTitle: false)),
                ),
                CountChip(
                  'Overdue',
                  overdue,
                  color: const Color(0xFFDC2626),
                  onTap: () => _push('R&D Tasks', RndTasksTab(initial: {'assigned_to_id': me, 'status': 'overdue'}, showTitle: false)),
                ),
              ],
            ],
          ),
          const SizedBox(height: 8),
          // Portal: two glass cards side by side (flex 1 1 420px), stacked when narrow.
          AutoGrid(
            minWidth: (_) => 420,
            gap: 20,
            children: [
              if (reqs != null)
                _card(
                  'Recently Received Requirements',
                  () => _push('Requirements', const RequirementsList(showTitle: false)),
                  [
                    if (reqs.isEmpty)
                      const Text(
                        'No requirements yet — they arrive, with an R&D ID, when the business team sends a Technical Offer Request.',
                        style: TextStyle(fontSize: 13, color: Brand.muted),
                      ),
                    for (final r in reqs.take(6))
                      _row(
                        code: '${r['rd_number'] ?? r['universal_id'] ?? ''}',
                        title: [str(r, 'org_name'), str(r, 'product')].whereType<String>().join(' · '),
                        slot: r['last_sent_at'] == null ? '' : fmtDate(r['last_sent_at']),
                        slotWidth: 78,
                        pill: r['status'] != null
                            ? Pill(
                                revisionStatusLabel[r['status']] ?? txt(r['status']),
                                hexColor(revisionStatusHex[r['status']] ?? '#78716c'),
                              )
                            : const Pill('Not sent to R&D', Color(0xFF78716C)),
                        onTap: () => openThen(
                          context,
                          RequirementDetailScreen(source: str(r, 'source') ?? 'inquiry', recordId: intOf(r['record_id']) ?? 0),
                          _load,
                        ),
                      ),
                  ],
                ),
              if (data != null)
                _card(
                  'Ongoing Projects',
                  () => _push('Prototype / Research', const ProjectsList()),
                  [
                    if (recent.isEmpty)
                      const Text(
                        'No ongoing R&D projects — start one from Projects › + New Project.',
                        style: TextStyle(fontSize: 13, color: Brand.muted),
                      ),
                    for (final p in recent)
                      _row(
                        code: '${p['project_number'] ?? ''}',
                        title: str(p, 'title') ?? '',
                        slot: str(p, 'lead_name') ?? '',
                        slotWidth: 130,
                        pill: Pill(stageLabels[p['stage']] ?? txt(p['stage']), hexColor(stageHex[p['stage']] ?? '#78716c')),
                        onTap: () => openThen(context, ProjectDetailScreen(projectId: intOf(p['id']) ?? 0), _load),
                      ),
                  ],
                ),
            ],
          ),
        ],
      ),
    );
  }

  /// Portal glass card: radius 18, padding 20, 15 / 700 title, "View all" link.
  Widget _card(String title, VoidCallback viewAll, List<Widget> children) => GlassBox(
    radius: 18,
    padding: const EdgeInsets.all(20),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Row(children: [
            Expanded(
              child: Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: Brand.heading)),
            ),
            InkWell(
              onTap: viewAll,
              borderRadius: BorderRadius.circular(8),
              child: const Padding(
                padding: EdgeInsets.symmetric(horizontal: 6, vertical: 4),
                child: Text('View all', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Color(0xFFC2410C))),
              ),
            ),
          ]),
        ),
        ...children,
      ],
    ),
  );

  /// Portal row: [ID] [title] [date / lead] [pill]; on a phone the slot
  /// and pill drop under the title.
  Widget _row({
    required String code,
    required String title,
    required String slot,
    required double slotWidth,
    required Widget pill,
    required VoidCallback onTap,
  }) {
    final narrow = webNarrow(context);
    final idText = Text(code, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Brand.muted));
    final titleText = Text(title,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Brand.heading));
    final slotText = Text(slot, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: Brand.muted));
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Material(
        color: const Color.fromRGBO(255, 255, 255, .5),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(10),
          side: const BorderSide(color: Color(0xFFE7E5E4)),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(10),
          onTap: onTap,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 44),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              child: narrow
                  ? Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Row(children: [idText, const SizedBox(width: 10), Expanded(child: titleText)]),
                      const SizedBox(height: 4),
                      Row(children: [Expanded(child: slotText), pill]),
                    ])
                  : Row(children: [
                      idText,
                      const SizedBox(width: 12),
                      Expanded(child: titleText),
                      const SizedBox(width: 12),
                      SizedBox(width: slotWidth, child: Align(alignment: Alignment.centerRight, child: slotText)),
                      const SizedBox(width: 12),
                      pill,
                    ]),
            ),
          ),
        ),
      ),
    );
  }
}
