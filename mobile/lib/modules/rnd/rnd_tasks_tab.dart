import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'rnd_common.dart';
import 'rnd_machine_tasks.dart';
import 'rnd_projects.dart';
import 'rnd_requirements.dart';
import 'rnd_task_board.dart';

/// R&D › R&D Tasks (portal: app/dashboard/rnd/tasks + RndTaskAnalytics +
/// TaskCreateSheet): tiles, By task / By person / By project views, filters,
/// Create Task by type.
class RndTasksTab extends StatefulWidget {
  const RndTasksTab({super.key, this.initial = const {}, this.showTitle = true});

  /// Opened from a dashboard chip (e.g. my overdue tasks).
  final Map<String, String> initial;

  /// False when pushed inside a SubPage that already shows the title.
  final bool showTitle;

  @override
  State<RndTasksTab> createState() => _RndTasksTabState();
}

const _statusOptions = [
  Option('pending', 'Pending (open, not overdue)'),
  Option('overdue', 'Overdue'),
  Option('completed', 'Completed'),
  Option('cancelled', 'Cancelled'),
];
const _bandOptions = [
  Option('0', '0% — not started'),
  Option('1-49', '1–49%'),
  Option('50-99', '50–99%'),
  Option('100', '100% — done'),
];
const _typeOptions = [Option('requirement', 'Requirement'), Option('prototype', 'Prototype'), Option('project', 'Project')];

class _RndTasksTabState extends State<RndTasksTab> {
  final _list = GlobalKey<ApiListViewState>();
  late Map<String, String> _f = {...widget.initial};
  String _view = 'task';
  Json? _analytics;
  List<Json> _users = [];
  List<Option<String>> _parents = [];

  static const _pageSize = 50;

  @override
  void initState() {
    super.initState();
    _loadPickers();
  }

  Future<void> _loadPickers() async {
    try {
      final u = jsonList(await Api.get('/users/directory'))
        ..sort((a, b) => (str(a, 'name') ?? '').compareTo(str(b, 'name') ?? ''));
      if (mounted) setState(() => _users = u);
    } catch (_) {}
    final parents = <Option<String>>[];
    try {
      final p = jsonList(await Api.get('/rnd/projects'))
        ..sort((a, b) => (str(a, 'project_number') ?? '').compareTo(str(b, 'project_number') ?? ''));
      parents.addAll(
        p.map((x) => Option('project:${x['id']}', '${x['project_number']} — ${x['title']}', subtitle: 'Prototype / Research')),
      );
    } catch (_) {}
    try {
      final p = jsonList(await Api.get('/rnd/tasks/pm-project-options'))
        ..sort((a, b) => (str(a, 'project_code') ?? '').compareTo(str(b, 'project_code') ?? ''));
      parents.addAll(
        p.map(
          (x) =>
              Option('${x['kind'] == 'machine' ? 'machine' : 'pm_project'}:${x['id']}', str(x, 'label') ?? '${x['project_code']} — ${x['name']}', subtitle: 'All Projects'),
        ),
      );
    } catch (_) {}
    try {
      final r =
          jsonList(await Api.get('/rnd/requirements'))
              .where((x) => x['rd_number'] != null && x['requirement_id'] != null)
              .toList()
            ..sort((a, b) => (str(a, 'rd_number') ?? '').compareTo(str(b, 'rd_number') ?? ''));
      parents.addAll(
        r.map((x) => Option('requirement:${x['requirement_id']}', str(x, 'rd_number')!, subtitle: 'Requirements (R&D ID)')),
      );
    } catch (_) {}
    if (mounted) setState(() => _parents = parents);
  }

  /// List tab: open work (default), open tasks I gave to others, completed
  /// work, or everything (portal: Open / Given by me / Completed / All).
  String _tab = 'open';
  int? _givenCount;

  static const _listTabs = [
    ('open', 'Open'),
    ('given', 'Given by me'),
    ('completed', 'Completed'),
    ('all', 'All'),
  ];

  /// The API filters for a list tab: the tab decides the status unless the
  /// Status filter picked one (Completed always = completed).
  Map<String, dynamic> _query(String search, {String? tab}) {
    final t = tab ?? _tab;
    final q = _baseQuery(search);
    if (t == 'given') q['given_by_me'] = true;
    if (t == 'completed') {
      q['status'] = 'closed';
    } else if ((t == 'open' || t == 'given') && (_f['status'] ?? '').isEmpty) {
      q['status'] = 'active';
    }
    return q;
  }

  Map<String, dynamic> _baseQuery(String search) {
    final q = <String, dynamic>{};
    final parent = (_f['parent'] ?? '').split(':');
    if (parent.length == 2) {
      q[switch (parent[0]) {
            'requirement' => 'requirement_id',
            'project' => 'rnd_project_id',
            'machine' => 'machine_id',
            _ => 'pm_project_id',
          }] =
          parent[1];
    }
    for (final k in ['assigned_to_id', 'department', 'type', 'status', 'priority', 'due_from', 'due_to', 'progress_band']) {
      if ((_f[k] ?? '').isNotEmpty) q[k] = _f[k];
    }
    if (search.trim().isNotEmpty) q['q'] = search.trim();
    return q;
  }

  /// Tiles and tab counts: the same filters without the tab's status.
  void _loadAnalytics(String search) {
    final tiles = _query(search, tab: _tab == 'given' ? 'given' : 'all');
    Api.get('/rnd/tasks/analytics', query: tiles).then(
      (a) {
        if (mounted) setState(() => _analytics = jsonMap(a));
      },
      onError: (_) {
        if (mounted) setState(() => _analytics = {});
      },
    );
    Api.get('/rnd/tasks/analytics', query: {..._query(search, tab: 'given'), 'status': 'active'}).then(
      (a) {
        if (mounted) setState(() => _givenCount = intOf(jsonMap(jsonMap(a)['totals'])['total']));
      },
      onError: (_) {},
    );
  }

  void _reloadAll() {
    if (_view == 'task') {
      _list.currentState?.reload();
    } else {
      _loadAnalytics('');
    }
  }

  Future<ApiPage> _load(int page, String search) async {
    final q = _query(search);
    if (page == 1) _loadAnalytics(search);
    final data = await Api.get('/rnd/tasks', query: {...q, 'page': page, 'page_size': _pageSize});
    final p = ApiPage.from(data);
    p.rows.sort((a, b) {
      final c = (str(jsonMap(a['parent']), 'ref') ?? '').compareTo(str(jsonMap(b['parent']), 'ref') ?? '');
      return c != 0 ? c : (intOf(a['id']) ?? 0) - (intOf(b['id']) ?? 0);
    });
    return p;
  }

  void _apply(Map<String, String> f) {
    setState(() => _f = f);
    _reloadAll();
  }

  /// The funnel's fields (portal: one Filter button); each change applies at once.
  List<Widget> _filterFields(StateSetter setS) {
    final departments = _users.map((u) => str(u, 'department')).whereType<String>().toSet().toList()..sort();
    void set(String k, String? v) {
      final d = {..._f};
      v == null || v.isEmpty ? d.remove(k) : d[k] = v;
      _apply(d);
      setS(() {});
    }

    return [
      AppSelect<String>(
        label: 'Project / requirement',
        value: _f['parent'],
        options: _parents,
        onChanged: (o) => set('parent', o?.value),
      ),
      AppSelect<String>(
        label: 'Assigned user',
        value: _f['assigned_to_id'],
        options: [for (final u in _users) Option('${u['id']}', str(u, 'name') ?? '', subtitle: str(u, 'department'))],
        onChanged: (o) => set('assigned_to_id', o?.value),
      ),
      AppSelect<String>(
        label: 'Department',
        value: _f['department'],
        options: [for (final x in departments) Option(x, x)],
        onChanged: (o) => set('department', o?.value),
      ),
      AppSelect<String>(label: 'Type', value: _f['type'], options: _typeOptions, onChanged: (o) => set('type', o?.value)),
      AppSelect<String>(label: 'Status', value: _f['status'], options: _statusOptions, onChanged: (o) => set('status', o?.value)),
      AppSelect<String>(
        label: 'Priority',
        value: _f['priority'],
        options: priorityOptions,
        onChanged: (o) => set('priority', o?.value),
      ),
      DateField(
        label: 'Due from',
        value: parseDate(_f['due_from']),
        onChanged: (v) => set('due_from', v == null ? null : apiDate(v)),
      ),
      DateField(
        label: 'Due to',
        value: parseDate(_f['due_to']),
        onChanged: (v) => set('due_to', v == null ? null : apiDate(v)),
      ),
      AppSelect<String>(
        label: 'Completion progress',
        value: _f['progress_band'],
        options: _bandOptions,
        onChanged: (o) => set('progress_band', o?.value),
      ),
    ];
  }

  void _openParent(Json parent, VoidCallback reload) {
    final kind = parent['kind'];
    final Widget screen;
    if (kind == 'requirement') {
      screen = RequirementDetailScreen(
        source: str(parent, 'source') ?? 'inquiry',
        recordId: intOf(parent['record_id']) ?? 0,
        initialTab: 'Tasks',
      );
    } else if (kind == 'pm_project') {
      screen = PmProjectTasksScreen(pmProjectId: intOf(parent['id']) ?? 0);
    } else if (kind == 'machine') {
      screen = MachineTasksScreen(machineId: intOf(parent['id']) ?? 0);
    } else {
      screen = ProjectDetailScreen(projectId: intOf(parent['id']) ?? 0, initialTab: 'Tasks');
    }
    openThen(context, screen, reload);
  }

  Future<void> _create() async {
    final ok = await showCreateRndTask(context);
    if (ok) _reloadAll();
  }

  @override
  Widget build(BuildContext context) {
    final wide = !webNarrow(context);
    final t = jsonMap(_analytics?['totals']);
    final seesAll = RndPerm.feature('tasks', 'analytics', 'view');
    final canCreate = RndPerm.can('tasks', 'create');
    final active = _f.length - (_f.containsKey('status') ? 1 : 0);
    Widget tile(String label, String? status, Object? value) => CountChip(
      label,
      value,
      selected: status != null && _f['status'] == status,
      onTap: status == null
          ? () => _apply({..._f}..remove('status'))
          : () => _apply(_f['status'] == status ? ({..._f}..remove('status')) : {..._f, 'status': status}),
    );
    int? tabCount(String k) {
      final v = switch (k) {
        'open' when t.isNotEmpty => numOf(t['pending']) + numOf(t['overdue']),
        'completed' when t.isNotEmpty && _tab != 'given' => t['completed'],
        'given' => _givenCount,
        _ => null,
      };
      return v is num ? v.toInt() : null;
    }

    const views = [('task', 'By task'), ('person', 'By person'), ('project', 'By project / requirement')];
    final create = canCreate ? HeaderButton('+ Create Task', onPressed: _create) : null;
    final header = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.showTitle)
          PageHeader(
            'R&D Tasks',
            subtitle:
                'Tasks on requirements, on prototype / research projects and on projects from Project Management — '
                'create, track and see progress.'
                '${seesAll ? '' : ' You see the tasks assigned to you or created by you; R&D heads and people with “All R&D tasks & analytics” see every task.'}',
            actions: [?create],
          ),
        // Toolbar: list tab pills, the one Filter button, the grouping pills.
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Wrap(
            spacing: 10,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              if (!widget.showTitle) ?create,
              SegmentPills(
                labels: [for (final x in _listTabs) x.$2],
                counts: [for (final x in _listTabs) tabCount(x.$1)],
                index: _listTabs.indexWhere((x) => x.$1 == _tab),
                onChanged: (i) {
                  final k = _listTabs[i].$1;
                  if (_tab == k) return;
                  setState(() => _tab = k);
                  _reloadAll();
                },
              ),
              FilterFunnel(
                active: active,
                onClear: () => _apply(_f.containsKey('status') ? {'status': _f['status']!} : {}),
                builder: (ctx, setS) => _filterFields(setS),
              ),
              SegmentPills(
                labels: [for (final v in views) v.$2],
                index: views.indexWhere((v) => v.$1 == _view),
                onChanged: (i) => setState(() => _view = views[i].$1),
              ),
            ],
          ),
        ),
        ChipBar(
          children: [
            tile('Total', null, t['total']),
            tile('Pending', 'pending', t['pending']),
            tile('Completed', 'completed', t['completed']),
            tile('Overdue', 'overdue', t['overdue']),
            if (t['avg_progress'] is num) CountChip('Average progress', '${(t['avg_progress'] as num).round()}%'),
          ],
        ),
      ],
    );

    if (_view != 'task') {
      return RefreshIndicator(
        onRefresh: () async => _reloadAll(),
        child: ListView(
          padding: const EdgeInsets.only(bottom: 32),
          children: [header, if (_analytics == null) const LoadingView(), ..._groups()],
        ),
      );
    }
    return ApiListView(
      key: _list,
      paged: true,
      pageSize: _pageSize,
      searchHint: 'Search task, R&D ID, project or person…',
      header: header,
      emptyText: 'No tasks match these filters.',
      load: _load,
      columns: wide
          ? [
              WebColumn<Json>('Project / Requirement', cell: (r) {
                final p = jsonMap(r['parent']);
                return '${p['ref'] ?? ''}${p['title'] != null ? ' — ${p['title']}' : ''}';
              }, minWidth: 180),
              WebColumn<Json>('Task Name', cell: (r) => r['title'], flex: 2, minWidth: 200),
              WebColumn<Json>('Type', cell: (r) => _typeLabel(str(r, 'type')), width: 110),
              WebColumn<Json>('Assignee', cell: (r) => jsonMap(r['assignee'])['name'], minWidth: 140),
              WebColumn<Json>('Priority', cell: (r) => priorityLabel(r['priority']), width: 100),
              WebColumn<Json>('Due Date', cell: (r) => fmtDate(r['due_date']), width: 120),
              WebColumn<Json>('Status', cell: (r) {
                final (st, color) = _rowState(r);
                return Align(alignment: Alignment.centerLeft, child: Pill(st, color));
              }, width: 130),
              WebColumn<Json>('Progress', cell: (r) => '${numOf(r['progress_percent']).round()}%', width: 90, numeric: true),
            ]
          : null,
      rowEdge: (r) => r['status'] == 'open' && numOf(r['days_overdue']) > 0 ? const Color(0xFFDC2626) : null,
      onRowTap: (r, reload) => _openParent(jsonMap(r['parent']), reload),
      itemBuilder: (ctx, r, reload) => _taskCard(r, reload),
    );
  }

  String _typeLabel(String? type) => type == 'requirement'
      ? 'Requirement'
      : type == 'project'
      ? 'Project'
      : 'Prototype';

  (String, Color) _rowState(Json r) {
    if (r['status'] == 'cancelled') return ('Cancelled', const Color(0xFF78716C));
    if (r['status'] != 'open') return ('Completed', const Color(0xFF16A34A));
    if (numOf(r['days_overdue']) > 0) return ('Overdue', const Color(0xFFDC2626));
    final w = str(r, 'work_status');
    return (workLabels[w] ?? 'Open', hexColor(workHex[w] ?? '#2563EB'));
  }

  Widget _taskCard(Json r, VoidCallback reload) {
    final parent = jsonMap(r['parent']);
    final assignee = jsonMap(r['assignee']);
    final (st, color) = _rowState(r);
    final type = str(r, 'type');
    final overdue = r['status'] == 'open' && numOf(r['days_overdue']) > 0;
    return Opacity(
      opacity: r['status'] != 'open' ? 0.75 : 1,
      child: RecordCard(
        code: '${parent['ref'] ?? ''}${parent['title'] != null ? ' — ${parent['title']}' : ''}',
        title: str(r, 'title') ?? '',
        subtitle: boolOf(r['requirement_changed']) && r['status'] == 'open'
            ? 'Requirement changed since this task was created'
            : null,
        trailing: Padding(
          padding: const EdgeInsets.only(left: 6),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Pill(st, color),
              const SizedBox(height: 4),
              Pill(
                type == 'requirement'
                    ? 'Requirement'
                    : type == 'project'
                    ? 'Project'
                    : 'Prototype',
                hexColor(
                  type == 'requirement'
                      ? '#FF6A2A'
                      : type == 'project'
                      ? '#047857'
                      : '#2563EB',
                ),
              ),
            ],
          ),
        ),
        meta: [
          ('Assignee', txt(assignee['name'])),
          ('Department', txt(assignee['department'])),
          ('Priority', priorityLabel(r['priority'])),
          ('Progress', '${numOf(r['progress_percent']).round()}%'),
          ('Start', fmtDate(r['start_date'])),
          ('Due', fmtDate(r['due_date'])),
          if (r['closed_at'] != null && r['status'] != 'cancelled') ('Completed on', fmtDate(r['closed_at'])),
          if (overdue) ('Days overdue', '${r['days_overdue']}'),
        ],
        onTap: () => _openParent(parent, reload),
      ),
    );
  }

  List<Widget> _groups() {
    final a = _analytics;
    if (a == null) return [];
    final byPerson = _view == 'person';
    final rows = jsonList(byPerson ? a['by_user'] : a['by_project']);
    String label(Json g) =>
        g['kind'] != null ? (g['title'] != null ? '${g['ref']} — ${g['title']}' : txt(g['ref'])) : txt(g['name']);
    rows.sort((x, y) => label(x).compareTo(label(y)));
    if (rows.isEmpty) return [const EmptyView('No tasks match these filters.')];
    return [
      for (final g in rows)
        RecordCard(
          title: label(g),
          subtitle: byPerson ? txt(g['department']) : null,
          meta: [
            ('Tasks', '${g['total'] ?? 0}'),
            ('Pending', '${g['pending'] ?? 0}'),
            ('Completed', '${g['completed'] ?? 0}'),
            ('Overdue', '${g['overdue'] ?? 0}'),
            ('Progress', '${numOf(g['progress']).round()}%'),
          ],
          onTap: byPerson
              ? null
              : () => _openParent({
                  'kind': g['kind'],
                  'id': g['id'],
                  'source': g['source'],
                  'record_id': g['record_id'],
                }, _reloadAll),
        ),
    ];
  }
}

/// Create Task by type (portal: TaskCreateSheet).
Future<bool> showCreateRndTask(BuildContext context) async {
  final m = _CreateDraft();
  return showFormSheet(
    context,
    title: 'Create Task',
    saveLabel: 'Create Task',
    builder: (ctx, setS) => [_CreateFields(draft: m)],
    onSave: () async {
      if (m.type == 'requirement' && m.reqKey == null) {
        throw 'Pick the requirement this task is for (only accepted requirements are listed).';
      }
      if (m.type == 'prototype' && m.projectId == null) throw 'Pick the Prototype / Research project this task is for.';
      if (m.type == 'project' && m.pmProjectKey == null) throw 'Pick the project this task is for.';
      if (m.title.text.trim().isEmpty) throw 'Give the task a title — what should be done.';
      if (m.assignee == null) throw 'Pick who should do this task.';
      if (m.due == null) throw 'Set the Due Date.';
      if (apiDate(m.due!).compareTo(todayIso()) < 0) throw 'Due Date is in the past — pick today or a later date.';
      if (m.start != null && m.start!.isAfter(m.due!)) {
        throw 'Start date ${fmtDate(m.start)} is after the Due Date ${fmtDate(m.due)} — the task must start on or before it is due.';
      }
      final parts = (m.reqKey ?? '').split(':');
      await postForm('/rnd/tasks', {
        'type': m.type,
        if (m.type == 'requirement') 'source': parts.first,
        if (m.type == 'requirement') 'record_id': parts.last,
        if (m.type == 'prototype') 'rnd_project_id': m.projectId,
        if (m.type == 'project' && !(m.pmProjectKey ?? '').startsWith('machine:')) 'pm_project_id': (m.pmProjectKey ?? '').split(':').last,
        if (m.type == 'project' && (m.pmProjectKey ?? '').startsWith('machine:')) 'machine_id': m.pmProjectKey!.split(':').last,
        'title': m.title.text.trim(),
        'remarks': m.remarks.text.trim(),
        'assigned_to_id': m.assignee,
        'start_date': m.start == null ? null : apiDate(m.start!),
        'due_date': apiDate(m.due!),
        'priority': m.priority,
        'checklist': [
          for (final s in m.steps)
            if ((str(s, 'text') ?? '').trim().isNotEmpty) {'text': (str(s, 'text') ?? '').trim()},
        ],
      }, files: m.files);
    },
  );
}

class _CreateDraft {
  String type = 'requirement';
  String? reqKey;
  int? projectId;
  /// Key "pm:ID" (Project Management project) or "machine:ID" (past machine).
  String? pmProjectKey;
  final title = TextEditingController();
  final remarks = TextEditingController();
  int? assignee;
  DateTime? start;
  DateTime? due;
  String priority = 'standard';
  List<Json> steps = [];
  List<MultipartFile> files = [];
}

class _CreateFields extends StatefulWidget {
  const _CreateFields({required this.draft});
  final _CreateDraft draft;

  @override
  State<_CreateFields> createState() => _CreateFieldsState();
}

class _CreateFieldsState extends State<_CreateFields> {
  List<Option<String>>? _reqs;
  List<Option<int>>? _projects;
  List<Option<String>>? _pm;
  String? _pmEmptyReason;
  List<Json> _people = [];
  String? _peopleHint;
  String? _error;
  int _token = 0;

  _CreateDraft get d => widget.draft;

  @override
  void initState() {
    super.initState();
    _loadPicker();
  }

  Future<void> _loadPicker() async {
    try {
      if (d.type == 'requirement' && _reqs == null) {
        final rows =
            jsonList(await Api.get('/rnd/requirements', query: {'status': 'accepted'}))
                .where((r) => r['status'] == 'accepted')
                .toList()
              ..sort((a, b) => (str(a, 'rd_number') ?? '').compareTo(str(b, 'rd_number') ?? ''));
        _reqs = [
          for (final r in rows)
            Option(
              '${r['source']}:${r['record_id']}',
              '${r['rd_number'] ?? r['universal_id']}',
              subtitle: [str(r, 'org_name'), str(r, 'product')].whereType<String>().join(' · '),
            ),
        ];
      }
      if (d.type == 'prototype' && _projects == null) {
        final rows = jsonList(await Api.get('/rnd/projects', query: {'status': 'active'}))
          ..sort((a, b) => (str(a, 'project_number') ?? '').compareTo(str(b, 'project_number') ?? ''));
        _projects = [for (final p in rows) Option(intOf(p['id']) ?? 0, '${p['project_number']} — ${p['title']}')];
      }
      if (d.type == 'project' && _pm == null) {
        final rows = jsonList(await Api.get('/rnd/tasks/pm-project-options'))
          ..sort((a, b) => (str(a, 'project_code') ?? '').compareTo(str(b, 'project_code') ?? ''));
        _pm = [for (final p in rows) Option('${p['kind'] == 'machine' ? 'machine' : 'pm'}:${p['id']}', str(p, 'label') ?? '${p['project_code']} — ${p['name']}')];
        // Why the list is empty: nothing exists yet, or nothing this user may give tasks on.
        if (rows.isEmpty) {
          try {
            _pmEmptyReason = str(await Api.get('/rnd/tasks/pm-project-options/empty-reason'), 'reason');
          } catch (_) {
            _pmEmptyReason = 'no_rights';
          }
        }
      }
      if (mounted) setState(() => _error = null);
    } catch (e) {
      if (mounted) setState(() => _error = ApiClient.describe(e));
    }
  }

  Future<void> _loadPeople() async {
    final t = ++_token;
    setState(() {
      _people = [];
      _peopleHint = null;
    });
    try {
      List<Json> people = [];
      String? hint;
      if (d.type == 'requirement' && d.reqKey != null) {
        final p = d.reqKey!.split(':');
        people = jsonList(await Api.get('/rnd/requirement-work/${p.first}/${p.last}/assignees'));
      } else if (d.type == 'prototype' && d.projectId != null) {
        final a = jsonMap(await Api.get('/rnd/projects/${d.projectId}/task-access'));
        people = jsonList(a['people']);
        if (!boolOf(a['can_manage'])) {
          hint = 'Only the project lead can give tasks on this project — pick another project or ask the lead.';
        }
      } else if (d.type == 'project' && d.pmProjectKey != null) {
        final isMachine = d.pmProjectKey!.startsWith('machine:');
        final pid = d.pmProjectKey!.split(':').last;
        final a = jsonMap(await Api.get(isMachine ? '/rnd/machines/$pid/task-access' : '/rnd/pm-projects/$pid/task-access'));
        people = jsonList(a['people']);
        if (!boolOf(a['can_manage'])) {
          hint = isMachine
              ? 'Only R&D heads or management can give R&D tasks on a past machine — pick another project or ask them.'
              : 'Only R&D heads or the project manager can give R&D tasks on this project — pick another project or ask them.';
        }
      }
      if (mounted && t == _token) {
        setState(() {
          _people = people;
          _peopleHint = hint;
        });
      }
    } catch (e) {
      if (mounted && t == _token) setState(() => _peopleHint = ApiClient.describe(e));
    }
  }

  Widget _gap() => const SizedBox(height: 14);

  @override
  Widget build(BuildContext context) {
    final picked = d.type == 'requirement'
        ? d.reqKey != null
        : d.type == 'prototype'
        ? d.projectId != null
        : d.pmProjectKey != null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Hint(
          'Give R&D work to a person — on a requirement R&D has accepted, on a prototype / research project, or on a '
          'project from Project Management.',
        ),
        if (_error != null) Padding(padding: const EdgeInsets.only(top: 8), child: ErrorBanner(_error!)),
        _gap(),
        const FormHeading('Type'),
        const SizedBox(height: 6),
        Segmented<String>(
          options: _typeOptions,
          value: d.type,
          onChanged: (v) {
            if (v == d.type) return;
            setState(() {
              d.type = v;
              d.reqKey = null;
              d.projectId = null;
              d.pmProjectKey = null;
              d.assignee = null;
              _people = [];
              _peopleHint = null;
            });
            _loadPicker();
          },
        ),
        _gap(),
        if (d.type == 'requirement') ...[
          AppSelect<String>(
            label: 'Requirement',
            required: true,
            value: d.reqKey,
            options: _reqs ?? const [],
            enabled: _reqs != null,
            onChanged: (o) {
              setState(() {
                d.reqKey = o?.value;
                d.assignee = null;
              });
              _loadPeople();
            },
          ),
          const Hint('Only requirements whose latest revision R&D has accepted are listed, by R&D ID.'),
        ],
        if (d.type == 'prototype')
          AppSelect<int>(
            label: 'Prototype / Research project',
            required: true,
            value: d.projectId,
            options: _projects ?? const [],
            enabled: _projects != null,
            onChanged: (o) {
              setState(() {
                d.projectId = o?.value;
                d.assignee = null;
              });
              _loadPeople();
            },
          ),
        if (d.type == 'project') ...[
          AppSelect<String>(
            label: 'Project (All Projects)',
            required: true,
            value: d.pmProjectKey,
            options: _pm ?? const [],
            enabled: _pm != null,
            onChanged: (o) {
              setState(() {
                d.pmProjectKey = o?.value;
                d.assignee = null;
              });
              _loadPeople();
            },
          ),
          const Hint(
            'Every project in Project Management › All Projects — running projects and past machines — by PEW code. The task stays R&D work — the assignee tracks '
            'it in R&D › R&D Tasks.',
          ),
          if (_pm != null && _pm!.isEmpty && _pmEmptyReason == 'no_projects')
            const Hint(
              'Why is this empty? Project Management › All Projects has no running project or past machine yet. Create the '
              'project there first (All Projects › New Project); it then appears here.',
              color: Color(0xFFB45309),
            ),
          if (_pm != null && _pm!.isEmpty && _pmEmptyReason == 'no_rights')
            const Hint(
              "Why is this empty? R&D tasks on All Projects are given by the R&D head(s) (Organization › Departments), the "
              "project's project manager, or management (Directors, Senior managers, All Projects › Create) for projects "
              'inside their Project Management data access. Ask one of them to give the task.',
              color: Color(0xFFB45309),
            ),
        ],
        _gap(),
        const FormHeading('Basic Information'),
        const SizedBox(height: 8),
        AppTextField(
          label: 'Task Name',
          controller: d.title,
          required: true,
          hint: 'e.g. Feasibility + GA drawing for 600 mm platform',
        ),
        _gap(),
        AppTextField(
          label: 'Details',
          controller: d.remarks,
          maxLines: 4,
          hint: 'What exactly you need back, references, constraints…',
        ),
        _gap(),
        const FormHeading('Assignment'),
        const SizedBox(height: 8),
        AppSelect<int>(
          label: picked ? 'Assignee' : 'Assignee (pick the requirement / project first)',
          required: true,
          value: d.assignee,
          enabled: picked,
          options: personOptions(_people),
          onChanged: (o) => setState(() => d.assignee = o?.value),
        ),
        if (_peopleHint != null) Hint(_peopleHint!, color: const Color(0xFFB45309)),
        _gap(),
        const FormHeading('Schedule & Priority'),
        const SizedBox(height: 8),
        DateField(label: 'Start Date', value: d.start, onChanged: (v) => setState(() => d.start = v)),
        _gap(),
        DateField(label: 'Due Date', required: true, value: d.due, onChanged: (v) => setState(() => d.due = v)),
        _gap(),
        AppSelect<String>(
          label: 'Priority',
          value: d.priority,
          clearable: false,
          options: priorityOptions,
          onChanged: (o) => setState(() => d.priority = o?.value ?? 'standard'),
        ),
        _gap(),
        ChecklistEditor(steps: d.steps, onChanged: (s) => setState(() => d.steps = s)),
        _gap(),
        FilesField(label: 'Attachments (optional)', files: d.files, onChanged: (f) => setState(() => d.files = f)),
        const SizedBox(height: 4),
        const Hint(
          'Steps the assignee ticks off — progress then follows the ticked steps, and all must be ticked to complete the task.',
          color: Brand.muted,
        ),
      ],
    );
  }
}
