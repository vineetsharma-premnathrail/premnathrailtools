import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'machine_form.dart';
import 'pm_common.dart';
import 'project_workspace.dart';

/// A main project (program) - one customer program split into sub projects.
/// It carries no work of its own: no milestones, tasks, units or machine.
/// Tabs: Overview (roll-up of the sub projects + the sub list), Documents,
/// History. Header actions follow the main-project rules of the server.
class MainProjectScreen extends StatefulWidget {
  const MainProjectScreen({super.key, required this.projectId, this.title, this.initial});
  final int projectId;
  final String? title;

  /// The project as already loaded by the caller (skips the first fetch).
  final Json? initial;

  @override
  State<MainProjectScreen> createState() => _MainProjectScreenState();
}

class _MainProjectScreenState extends State<MainProjectScreen> {
  late Json? _p = widget.initial;
  Json? _subs;
  Object? _error;
  Object? _subsError;
  String _tab = 'Overview';
  bool _busy = false;
  bool _canCreate = false;
  int _reloadKey = 0;

  static const _all = ['Overview', 'Documents', 'History'];

  @override
  void initState() {
    super.initState();
    if (_p == null) _loadProject();
    _loadSubs();
    Api.get('/projects/meta').then((m) {
      if (mounted) setState(() => _canCreate = b(obj(m)?['can_create']));
    }).catchError((Object _) {});
  }

  Future<void> _loadProject() async {
    try {
      final d = obj(await Api.get('/projects/${widget.projectId}'));
      if (mounted) {
        setState(() {
          _p = d;
          _error = null;
          _reloadKey++;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _loadSubs() async {
    try {
      final d = obj(await Api.get('/projects/${widget.projectId}/subs')) ?? {};
      if (mounted) {
        setState(() {
          _subs = d;
          _subsError = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _subsError = e);
    }
  }

  Future<void> _reload() => Future.wait([_loadProject(), _loadSubs()]);

  List<String> get _visibleTabs => _all.where((t) {
        switch (t) {
          case 'Documents':
            return Perm.can('projects', 'documents', 'view');
          case 'History':
            return Perm.can('projects', 'project_history', 'view');
          default:
            return Perm.can('projects', 'overview', 'view');
        }
      }).toList();

  Future<void> _run(String action, {String? reason}) async {
    setState(() => _busy = true);
    await runAction(context,
        () => Api.post('/projects/${widget.projectId}/transition', data: {'action': action, 'reason': ?reason}));
    if (mounted) setState(() => _busy = false);
    _reload();
  }

  Future<void> _confirm(String action, String label, String message) async {
    final ok = await confirmDialog(context, title: label, message: message, confirmLabel: label);
    if (ok && mounted) _run(action);
  }

  Future<void> _withReason(String action, String title, String message, String label, String confirmLabel) async {
    final reason = await promptDialog(context, title: title, message: message, label: label, confirmLabel: confirmLabel);
    if (reason != null && mounted) _run(action, reason: reason);
  }

  Future<void> _delete(Json p) async {
    final ok = await confirmDialog(context,
        title: 'Delete this main project?',
        message: 'Delete ${p['project_code']}? It has no sub projects, so nothing else is lost.',
        confirmLabel: 'Delete',
        danger: true);
    if (!ok || !mounted) return;
    if (await runAction(context, () => Api.delete('/projects/${widget.projectId}'), success: 'Main project deleted.') && mounted) {
      Navigator.of(context).pop(true);
    }
  }

  Future<void> _addSub(Json p) async {
    final created = await openNewProjectForm(context, parent: p);
    if (created == null || !mounted) return;
    _reload();
    final id = i(created['id']);
    if (id != null) {
      await openScreen(context, ProjectWorkspaceScreen(projectId: id, title: s(created['project_code'])));
      if (mounted) _reload();
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = _p;
    return SubPage(
      title: p == null ? (widget.title ?? 'Main project') : txt(p['project_code']),
      eyebrow: 'Main project',
      onRefresh: _reload,
      actions: p == null ? const [] : _headerActions(p),
      body: p == null
          ? (_error == null ? const LoadingView() : ErrorView(_error!, onRetry: _loadProject))
          : RefreshIndicator(onRefresh: _reload, child: _body(p)),
    );
  }

  List<Widget> _headerActions(Json p) {
    final status = s(p['status']) ?? '';
    final canEdit = b(p['can_manage']) && Perm.can('projects', 'overview', 'edit');
    final code = txt(p['project_code']);
    final actions = <(String, VoidCallback)>[
      if (canEdit) ...[
        if (status == 'planning')
          ('Activate', () => _confirm('activate', 'Activate', 'Activate main project $code? Its sub projects are released one by one as usual.')),
        if (status == 'active')
          ('Put on hold', () => _withReason(
              'hold',
              'Put $code on hold?',
              'Every active sub project is put on hold with this reason. Sub projects that are already on hold stay as they are.',
              'Why is it on hold?',
              'Put on hold')),
        if (status == 'on_hold')
          ('Resume', () => _confirm('resume', 'Resume',
              'Resume main project $code? Sub projects that were put on hold by the main project become active again.')),
        if (status == 'active' || status == 'technically_complete')
          ('Close', () => _confirm('close', 'Close',
              'Close main project $code? This works only when every sub project is closed or cancelled.')),
        if (status == 'planning' || status == 'active' || status == 'on_hold')
          ('Cancel project', () => _withReason(
              'cancel',
              'Cancel $code?',
              'A main project can be cancelled only when none of its sub projects is still open. The reason is saved in its history.',
              'Why is it cancelled?',
              'Cancel project')),
      ],
    ];
    final showDelete = b(p['can_manage']) &&
        PmPerm.canDeleteOwn('projects', 'all_projects', p['created_by_id']) &&
        status == 'planning' &&
        (i(p['sub_count']) ?? 0) == 0;
    return [
      Pill.of(status, projectLabels, projectHex),
      for (var k = 0; k < actions.length; k++)
        HeaderButton(actions[k].$1, primary: k == 0, busy: _busy, onPressed: _busy ? null : actions[k].$2),
      if (showDelete) HeaderButton('Delete', primary: false, danger: true, onPressed: () => _delete(p)),
    ];
  }

  Widget _body(Json p) {
    final tabs = _visibleTabs;
    final tab = tabs.contains(_tab) ? _tab : (tabs.isEmpty ? null : tabs.first);
    final status = s(p['status']) ?? '';
    return ListView(padding: const EdgeInsets.only(bottom: 40), children: [
      if (tab != 'Overview')
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Text('${p['name']}${s(p['client_name']) != null ? ' · ${p['client_name']}' : ''}',
              style: const TextStyle(fontSize: 13, color: Brand.muted)),
        ),
      if (status == 'on_hold' && s(p['hold_reason']) != null) Notice('On hold: ${p['hold_reason']}', tone: 'warn'),
      if (status == 'cancelled' && s(p['cancel_reason']) != null) Notice('Cancelled: ${p['cancel_reason']}', tone: 'bad'),
      if (status == 'technically_complete')
        const Notice('Every sub project is finished. Close the main project once each sub project is closed or cancelled.'),
      if (tabs.isNotEmpty) PmTabChips(labels: tabs, index: tabs.indexOf(tab!), onChanged: (k) => setState(() => _tab = tabs[k])),
      const SizedBox(height: 6),
      if (tab == null)
        const Notice(
            "You can see this main project's header, but none of its tabs (Overview, Documents, History). "
            "Ask an admin to add 'View' on them to one of your roles in Organization › Role & Permissions.",
            tone: 'warn')
      else
        KeyedSubtree(key: ValueKey('$tab-$_reloadKey'), child: _tabBody(tab, p)),
    ]);
  }

  Widget _tabBody(String tab, Json p) {
    switch (tab) {
      case 'Documents':
        return ProjectDocumentsTab(projectId: widget.projectId);
      case 'History':
        return ProjectHistoryList(projectId: widget.projectId);
    }
    return _overview(p);
  }

  Widget _overview(Json p) {
    final d = _subs;
    final rollup = obj(d?['rollup']) ?? const <String, dynamic>{};
    final subs = rowsOf(d?['subs']);
    final hidden = i(d?['hidden_sub_count']) ?? 0;
    final status = s(p['status']) ?? '';
    final canAdd = _canCreate && b(p['can_manage']) && (status == 'planning' || status == 'active');
    final counts = obj(rollup['status_counts']) ?? const <String, dynamic>{};
    final countText = [
      for (final k in projectLabels.keys)
        if ((i(counts[k]) ?? 0) > 0) '${counts[k]} ${projectLabels[k]!.toLowerCase()}',
    ].join(' · ');
    final openCodes = strs(rollup['open_sub_codes']);

    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      DetailSection(txt(p['name']), children: [
        if (s(p['description']) != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(txt(p['description']), style: const TextStyle(fontSize: 13.5, color: Brand.body)),
          ),
        InfoLine('Customer', p['client_name']),
        InfoLine('Program manager', s(p['project_manager_name']) ?? s(p['created_by_name'])),
        InfoLine('Priority', Pill.of(normPriority(p['priority']), priorityLabels, priorityHex)),
        if (s(p['created_by_name']) != null)
          InfoLine('Created by', '${p['created_by_name']}${s(p['created_at']) != null ? ' on ${fmtDate(p['created_at'])}' : ''}'),
      ]),
      if (_subsError != null)
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: ErrorBanner(ApiClient.describe(_subsError!), onRetry: _loadSubs),
        )
      else if (d == null)
        const LoadingView()
      else ...[
        DetailSection('Roll-up of the sub projects', children: [
          InfoLine('Progress', ProgressBar(n(rollup['progress_percent'] ?? p['progress_percent']))),
          InfoLine('Dates',
              '${fmtDate(rollup['start_date'] ?? p['start_date'])} → ${fmtDate(rollup['target_handover_date'] ?? p['target_handover_date'])}'),
          InfoLine('Stage', s(rollup['stage_summary']) ?? s(p['lifecycle_stage_label']) ?? '—'),
          if (countText.isNotEmpty) InfoLine('Sub projects', countText),
          if (rollup['budget_hidden'] != true) ...[
            InfoLine('Budget', rollup['budget_total'] == null ? 'No Finance budget linked on the sub projects' : fmtMoney(rollup['budget_total'])),
            InfoLine('Spend', rollup['spend_total'] == null ? '—' : fmtMoney(rollup['spend_total'])),
            if (rollup['budget_partial'] == true) InfoLine('Note', 'Budget and spend cover only the sub projects you can open'),
          ],
          if (openCodes.isNotEmpty && (status == 'active' || status == 'technically_complete'))
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Hint('Still open: ${openCodes.join(', ')}. Close or cancel these before closing the main project.'),
            ),
        ]),
        DetailSection(
          'Sub projects (${subs.length + hidden})',
          action: canAdd ? SmallBtn('+ Add sub project', onPressed: () => _addSub(p)) : null,
          children: [
            WebTable<Json>(
              rows: subs,
              emptyText: hidden > 0
                  ? 'You cannot open any of the sub projects of this main project.'
                  : 'No sub projects yet${canAdd ? ' — use + Add sub project to create the first one.' : '.'}',
              onRowTap: (r) => openScreen(context, ProjectWorkspaceScreen(projectId: i(r['id'])!, title: s(r['project_code'])))
                  .then((_) => _reload()),
              columns: [
                WebColumn<Json>('Project No.', width: 110, link: true, cell: (r) => s(r['project_code'])),
                WebColumn<Json>('Project', minWidth: 170, flex: 2, cell: (r) => s(r['name'])),
                WebColumn<Json>('Project manager', minWidth: 140, cell: (r) => s(r['project_manager_name'])),
                WebColumn<Json>('Status', width: 130, cell: (r) => Pill.of(s(r['status']), projectLabels, projectHex)),
                WebColumn<Json>('Stage',
                    width: 150, cell: (r) => StagePills(stage: s(r['lifecycle_stage']), label: s(r['lifecycle_stage_label']))),
                WebColumn<Json>('Progress', width: 130, cell: (r) => ProgressBar(n(r['progress_percent']))),
                WebColumn<Json>('Closing date', width: 120, cell: (r) => s(r['target_handover_date']) == null ? null : fmtDate(r['target_handover_date'])),
              ],
            ),
            if (hidden > 0)
              MutedText('+$hidden sub project${hidden == 1 ? '' : 's'} you can\'t open',
                  padding: const EdgeInsets.only(top: 8)),
          ],
        ),
      ],
    ]);
  }
}

/// Create a main project (POST /projects/main). Returns the created project, or null.
Future<Json?> openNewMainProjectForm(BuildContext context) async {
  final f = <String, String>{
    for (final k in ['project_code', 'name', 'client_name', 'description', 'start_date', 'target_handover_date']) k: '',
  };
  int? pmId;
  String? pmName;
  var priority = 'standard';
  Json? created;
  final people = await PmPeople.directory().catchError((Object _) => <Json>[]);
  if (!context.mounted) return null;

  Widget text(String k, String label, {bool req = false, int lines = 1, String? hint, bool upper = false}) => AppTextField(
        key: ValueKey('mp-$k'),
        label: label,
        required: req,
        initialValue: f[k],
        maxLines: lines,
        hint: hint,
        onChanged: (v) => f[k] = upper ? v.toUpperCase() : v,
      );

  final saved = await showFormSheet(
    context,
    title: 'New Main Project',
    saveLabel: 'Create main project',
    builder: (ctx, setS) => [
      const Hint('A main project groups several sub projects of one customer program. It carries no work itself — '
          'milestones, tasks and purchases stay on the sub projects. Add the sub projects after saving.'),
      const SheetTitle('Basic Information', icon: Icons.list_alt_rounded),
      text('name', 'Main project name', req: true, hint: 'e.g. IRCON MAHSR-T2 program'),
      text('client_name', 'Customer', hint: 'e.g. IRCON International Limited'),
      const Hint('New sub projects take this customer; it can be changed on each sub project.'),
      text('project_code', 'Main project number', hint: 'Leave blank for the next number, e.g. MP-2026-01', upper: true),
      const SheetTitle('Ownership', icon: Icons.person_outline_rounded),
      AppSelect<int>(
        label: 'Program manager',
        value: pmId,
        valueLabel: pmName,
        hint: 'You, when left blank',
        options: [
          for (final u in people)
            if (i(u['id']) != null) Option(i(u['id'])!, '${u['name']}${s(u['designation']) != null ? ' — ${u['designation']}' : ''}'),
        ],
        onChanged: (o) => setS(() {
          pmId = o?.value;
          pmName = o?.label;
        }),
      ),
      AppSelect<String>(
        label: 'Priority',
        value: priority,
        clearable: false,
        options: [for (final e in priorityLabels.entries) Option(e.key, e.value)],
        onChanged: (o) => setS(() => priority = o?.value ?? 'standard'),
      ),
      text('description', 'Description / scope', lines: 3, hint: 'What the program delivers'),
      const SheetTitle('Timeline', icon: Icons.calendar_today_outlined, optional: true),
      const Hint('Optional — the main project shows the earliest start and the latest closing date of its sub projects.'),
      DateField(
          label: 'Start date',
          value: dateOnly(f['start_date']),
          onChanged: (d) => setS(() => f['start_date'] = d == null ? '' : apiDate(d))),
      DateField(
          label: 'Closing date',
          value: dateOnly(f['target_handover_date']),
          onChanged: (d) => setS(() => f['target_handover_date'] = d == null ? '' : apiDate(d))),
    ],
    onSave: () async {
      final code = f['project_code']!.trim();
      if (f['name']!.trim().isEmpty) throw 'Main project name is required.';
      if (code.isNotEmpty && !code.startsWith('MP-')) {
        throw 'Main project number "$code" must start with MP-, e.g. MP-2026-01. Leave it blank to get the next number.';
      }
      if (f['start_date']!.isNotEmpty &&
          f['target_handover_date']!.isNotEmpty &&
          f['target_handover_date']!.compareTo(f['start_date']!) < 0) {
        throw 'Closing date is before the start date.';
      }
      String? opt(String k) => f[k]!.trim().isEmpty ? null : f[k]!.trim();
      created = obj(await Api.post('/projects/main', data: {
        'project_code': opt('project_code'),
        'name': f['name']!.trim(),
        'client_name': opt('client_name'),
        'description': opt('description'),
        'project_manager_id': pmId,
        'priority': priority,
        'start_date': opt('start_date'),
        'target_handover_date': opt('target_handover_date'),
      }));
    },
  );
  return saved ? (created ?? <String, dynamic>{}) : null;
}

/// Picks a main project the user may attach to (GET /projects/main-options).
Future<List<Option<int>>> mainProjectOptions(String q) async {
  final rows = rowsOf(await Api.get('/projects/main-options', query: {if (q.trim().isNotEmpty) 'search': q.trim()}));
  return [
    for (final r in rows)
      if (i(r['id']) != null)
        Option(i(r['id'])!, '${r['project_code']} — ${r['name']}',
            subtitle: [s(r['client_name']), projectLabels[s(r['status'])]].whereType<String>().join(' · ')),
  ];
}

/// Sub project header strip: "Main: MP-2026-01 Name ›" (opens the main) and,
/// for whoever manages the sub, "Detach from main" with a reason.
class MainProjectLink extends StatelessWidget {
  const MainProjectLink({super.key, required this.project, required this.onChanged});
  final Json project;
  final VoidCallback onChanged;

  Future<void> _detach(BuildContext context) async {
    final p = project;
    final reason = await promptDialog(context,
        title: 'Detach ${p['project_code']} from ${p['parent_project_code']}?',
        message: 'The project keeps all its work and becomes a normal project again. '
            '${b(p['held_by_parent']) ? 'It stays on hold until its own Resume. ' : ''}'
            'The reason is saved in the history of both projects.',
        label: 'Why is it detached?',
        confirmLabel: 'Detach');
    if (reason == null || !context.mounted) return;
    if (await runAction(context, () => Api.post('/projects/${p['id']}/detach', data: {'reason': reason}),
        success: 'Detached from the main project.')) {
      onChanged();
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = project;
    final parentId = i(p['parent_project_id']);
    if (parentId == null) return const SizedBox.shrink();
    final closed = ['closed', 'cancelled'].contains(s(p['status']));
    final canDetach = b(p['can_manage']) && Perm.can('projects', 'overview', 'edit') && !closed;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Wrap(spacing: 10, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
        WebTap(
          onTap: () => openScreen(context, ProjectWorkspaceScreen(projectId: parentId, title: s(p['parent_project_code'])))
              .then((_) => onChanged()),
          builder: (_, _) => Text.rich(
            TextSpan(style: const TextStyle(fontSize: 13), children: [
              const TextSpan(text: 'Main: ', style: TextStyle(color: Brand.muted)),
              TextSpan(
                  text: '${s(p['parent_project_code']) ?? ''} ${s(p['parent_project_name']) ?? ''} ›'.trim(),
                  style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF2563EB))),
            ]),
          ),
        ),
        if (canDetach) SmallBtn('Detach from main', icon: Icons.link_off_rounded, onPressed: () => _detach(context)),
      ]),
    );
  }
}

/// "Attach to a main project" for a normal project in planning / active
/// (POST /projects/{id}/attach).
Future<bool> attachToMainProject(BuildContext context, Json project) async {
  int? mainId;
  String? mainLabel;
  return showFormSheet(
    context,
    title: 'Attach to a main project',
    saveLabel: 'Attach',
    builder: (ctx, setS) => [
      Text('${project['project_code']} · ${project['name']}', style: const TextStyle(color: Brand.muted)),
      const Hint('The project keeps all its work; the main project shows it in its roll-up. '
          'Only main projects that are open or active are listed.'),
      AppSelect<int>(
        label: 'Main project',
        required: true,
        value: mainId,
        valueLabel: mainLabel,
        loadOptions: mainProjectOptions,
        onChanged: (o) => setS(() {
          mainId = o?.value;
          mainLabel = o?.label;
        }),
      ),
    ],
    onSave: () async {
      if (mainId == null) throw 'Pick the main project to attach ${project['project_code']} to.';
      await Api.post('/projects/${project['id']}/attach', data: {'parent_project_id': mainId});
    },
  );
}
