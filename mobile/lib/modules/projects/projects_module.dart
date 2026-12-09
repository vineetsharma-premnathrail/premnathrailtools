import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../modules.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/web_controls.dart' show FilterButton;
import '../../ui/web_kit.dart' show AutoGrid;
import '../../ui/widgets.dart';
import 'department_work.dart';
import 'machine_form.dart';
import 'machine_screen.dart';
import 'main_project_screen.dart';
import 'pm_common.dart';
import 'project_plan.dart';
import 'project_workspace.dart';

/// Project Management - native copy of frontend/src/app/dashboard/projects/
/// (ProjectsNav: Dashboard, All Projects, Department Board, Department Work,
/// My Tasks).
class ProjectsModuleHome extends StatelessWidget {
  const ProjectsModuleHome({super.key, required this.module});
  final ErpModule module;

  @override
  Widget build(BuildContext context) {
    final hasPm = Perm.hasApp('projects');
    return ModuleScaffold(module: module, tabs: [
      ModuleTab(
          label: 'Dashboard',
          icon: Icons.dashboard_outlined,
          visible: hasPm && PmPerm.tabAllowed('dashboard'),
          builder: (_) => const PmDashboardTab()),
      ModuleTab(
          label: 'All Projects',
          icon: Icons.folder_copy_outlined,
          visible: hasPm && PmPerm.tabAllowed('all_projects'),
          builder: (_) => const AllProjectsView()),
      ModuleTab(
          label: 'Department Board',
          icon: Icons.bar_chart_rounded,
          visible: hasPm && PmPerm.tabAllowed('department_board'),
          builder: (_) => const DepartmentBoardTab()),
      ModuleTab(
          label: 'Department Work',
          icon: Icons.groups_outlined,
          visible: PmPerm.tabAllowed('department_work'),
          builder: (_) => const DepartmentWorkTab()),
      ModuleTab(
          label: 'My Tasks',
          icon: Icons.check_box_outlined,
          visible: PmPerm.tabAllowed('my_tasks') || PmPerm.tabAllowed('department_work'),
          builder: (_) => const MyTasksTab()),
    ]);
  }
}

Future<void> openProject(BuildContext context, Json p) =>
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => ProjectWorkspaceScreen(projectId: i(p['id'])!, title: s(p['project_code']))));

// ── Dashboard ───────────────────────────────────────────────────────────────

class PmDashboardTab extends StatelessWidget {
  const PmDashboardTab({super.key});

  @override
  Widget build(BuildContext context) {
    return ApiLoader<Json>(
      load: () async => obj(await Api.get('/projects/dashboard')) ?? {},
      builder: (ctx, d, reload) {
        final today = todayIso();
        final in30 = apiDate(DateTime.now().add(const Duration(days: 30)));
        final live = rowsOf(d['projects'])
          ..sort((a, c) {
            final x = (s(a['target_handover_date']) ?? '9999').compareTo(s(c['target_handover_date']) ?? '9999');
            return x != 0 ? x : txt(a['project_code']).compareTo(txt(c['project_code']));
          });
        bool late(Json p) => s(p['target_handover_date']) != null && s(p['target_handover_date'])!.compareTo(today) < 0;
        final overdue = live.where(late).length;
        final soon = live
            .where((p) =>
                s(p['target_handover_date']) != null &&
                s(p['target_handover_date'])!.compareTo(today) >= 0 &&
                s(p['target_handover_date'])!.compareTo(in30) <= 0)
            .length;
        void openAll(String? due) => openScreen(
            ctx,
            SubPage(title: 'All Projects', body: AllProjectsView(due: due)));
        return ListView(padding: const EdgeInsets.only(bottom: 32), children: [
          const PageHeader('Projects Dashboard', subtitle: 'Every open project, nearest closing date first.'),
          // Portal: grid auto-fit minmax(220px, 1fr).
          AutoGrid(minWidth: (_) => 220, fit: true, children: [
            StatTile(label: 'OPEN PROJECTS', value: live.length, onTap: () => openAll(null)),
            StatTile(label: 'CLOSING IN NEXT 30 DAYS', value: soon, color: hx('#b45309'), onTap: () => openAll('soon')),
            StatTile(label: 'CLOSING DATE PASSED', value: overdue, color: hx('#dc2626'), onTap: () => openAll('passed')),
          ]),
          const SizedBox(height: 16),
          DetailSection('Open projects', children: [
            WebTable<Json>(
              rows: live,
              emptyText: 'No open projects right now — new ones are started from All Projects › + Create Project.',
              onRowTap: (p) => openProject(ctx, p).then((_) => reload()),
              columns: [
                WebColumn<Json>('Project ID', width: 130, link: true, cell: (p) => s(p['project_code'])),
                WebColumn<Json>('Project', minWidth: 200, flex: 2, cell: (p) => s(p['name'])),
                WebColumn<Json>('Customer', minWidth: 160, cell: (p) => s(p['client_name'])),
                WebColumn<Json>('Status', width: 130, cell: (p) => Pill.of(s(p['status']), projectLabels, projectHex)),
                WebColumn<Json>('Project manager', minWidth: 150, cell: (p) => s(p['project_manager_name'])),
                WebColumn<Json>('Closing date ↑',
                    width: 150,
                    cell: (p) => s(p['target_handover_date']) == null
                        ? null
                        : Text.rich(TextSpan(style: const TextStyle(fontSize: 13, color: Brand.body), children: [
                            TextSpan(text: fmtDate(p['target_handover_date'])),
                            if (late(p))
                              const TextSpan(text: ' · passed', style: TextStyle(color: Color(0xFFDC2626), fontWeight: FontWeight.w600)),
                          ])),
                ),
              ],
            ),
          ]),
        ]);
      },
    );
  }
}

// ── All Projects ────────────────────────────────────────────────────────────

/// PEW number first, then letter suffixes (A, B ...) before numeric ones; non-PEW codes last.
int compareCode(String a, String b) {
  (int, String) key(String v) {
    final m = RegExp(r'^PEW-(\d+)-?(.*)$', caseSensitive: false).firstMatch(v.trim());
    return m == null ? (1 << 62, v.trim()) : (int.parse(m.group(1)!), m.group(2)!.toUpperCase());
  }

  final ka = key(a), kb = key(b);
  if (ka.$1 != kb.$1) return ka.$1.compareTo(kb.$1);
  if (ka.$2 == kb.$2) return 0;
  if (ka.$2.isEmpty) return -1;
  if (kb.$2.isEmpty) return 1;
  final ad = RegExp(r'^\d').hasMatch(ka.$2), bd = RegExp(r'^\d').hasMatch(kb.$2);
  if (ad != bd) return ad ? 1 : -1;
  final na = int.tryParse(ka.$2), nb = int.tryParse(kb.$2);
  if (na != null && nb != null) return na.compareTo(nb);
  return ka.$2.toLowerCase().compareTo(kb.$2.toLowerCase());
}

class AllProjectsView extends StatefulWidget {
  const AllProjectsView({super.key, this.due});

  /// 'soon' | 'passed' - from the Dashboard counters.
  final String? due;

  @override
  State<AllProjectsView> createState() => _AllProjectsViewState();
}

class _AllProjectsViewState extends State<AllProjectsView> {
  List<Json> _projects = [];
  List<Json> _machines = [];
  bool _loading = true;
  Object? _error;
  bool _canCreate = false;
  String? _status;
  String? _stage;
  bool _activeScope = false;
  String _search = '';
  late String? _due = widget.due;

  /// "Main projects" count chip: only main projects (their sub projects open under them).
  bool _mainOnly = false;

  /// Main project ids whose sub projects are shown under them.
  final Set<int> _expanded = {};

  /// Service Requests per machine id; null = not loaded (no Service Requests access) and SRs show "—".
  Map<int, int>? _srCount;

  bool get _canCurrent => Perm.can('projects', 'all_projects', 'view');
  // Warranty dates follow the same feature tick as the machine page's Warranty & AMC block.
  bool get _seeWarranty => Perm.canFeature('projects', 'all_projects', 'warranty', 'view');
  final _vis = PmVis('projects:all_projects');

  @override
  void initState() {
    super.initState();
    _load();
    _loadSrCounts();
    Api.get('/projects/meta').then((m) {
      if (mounted) setState(() => _canCreate = b(obj(m)?['can_create']));
    }).catchError((Object _) {});
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final r = await Future.wait([
        _canCurrent ? Api.get('/projects') : Future.value(<dynamic>[]),
        _canCurrent ? Api.get('/erp/projects', query: {'limit': 10000}) : Future.value(<dynamic>[]),
      ]);
      if (!mounted) return;
      setState(() {
        _projects = ApiPage.from(r[0]).rows;
        _machines = ApiPage.from(r[1]).rows;
        _error = null;
        _loading = false;
      });
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e;
          _loading = false;
        });
      }
    }
  }

  /// The SRs column (portal ProjectListView): the list returns at most 1000 per call, so page through.
  Future<void> _loadSrCounts() async {
    try {
      final counts = <int, int>{};
      for (var skip = 0; skip < 50000; skip += 1000) {
        final page = ApiPage.from(await Api.get('/erp/service-requests', query: {'limit': 1000, 'skip': skip})).rows;
        for (final sr in page) {
          final pid = i(sr['project_id']);
          if (pid != null) counts[pid] = (counts[pid] ?? 0) + 1;
        }
        if (page.length < 1000) break;
      }
      if (mounted) setState(() => _srCount = counts);
    } catch (_) {
      // No Service Requests access: the SRs line shows "—" (same as the portal).
      if (mounted) setState(() => _srCount = null);
    }
  }

  Future<void> _reloadAll() => Future.wait([_load(), _loadSrCounts()]);

  /// Machines linked to each project (a project with Units can have several), serial A→Z.
  Map<int, List<Json>> get _machinesByProject {
    final map = <int, List<Json>>{};
    for (final m in _machines) {
      final pid = i(m['pm_project_id']);
      if (pid != null) (map[pid] ??= []).add(m);
    }
    for (final l in map.values) {
      l.sort((a, c) => compareCode(txt(a['serial_number']), txt(c['serial_number'])));
    }
    return map;
  }

  List<(bool, String, Json)> get _allRows {
    final out = <(bool, String, Json)>[
      for (final p in _projects) (true, txt(p['project_code']), p),
      for (final m in _machines)
        if (!(m['pm_project_id'] != null && _canCurrent)) (false, txt(m['serial_number']), m),
    ];
    out.sort((a, c) => compareCode(a.$2, c.$2));
    return out;
  }

  String _stageOf((bool, String, Json) r) => s(r.$3['lifecycle_stage']) ?? 'planned';

  static bool _isMain((bool, String, Json) r) => r.$1 && s(r.$3['project_kind']) == 'main';

  void _pickStage(String k, {bool onlyActive = false}) {
    final same = _stage == k && _activeScope == onlyActive;
    setState(() {
      _stage = same ? null : k;
      _activeScope = !same && onlyActive;
      if (!same) _mainOnly = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final all = _allRows;
    // Main projects carry no stage of their own: the stage counts and charts are the work projects.
    final mains = all.where(_isMain).toList();
    final mainIds = {for (final r in mains) i(r.$3['id'])};
    bool underMain((bool, String, Json) r) => r.$1 && mainIds.contains(i(r.$3['parent_project_id']));
    final work = all.where((r) => !_isMain(r)).toList();
    final byStage = <String, int>{};
    for (final r in work) {
      byStage[_stageOf(r)] = (byStage[_stageOf(r)] ?? 0) + 1;
    }
    final breakdown = [for (final k in lifecycleOrder) if ((byStage[k] ?? 0) > 0) (k, byStage[k]!)];
    final active = work.where((r) => !lifecycleInactive.contains(_stageOf(r))).length;
    final today = todayIso();
    final in30 = apiDate(DateTime.now().add(const Duration(days: 30)));
    final q = _search.toLowerCase();
    bool hit(List<Object?> parts) => q.isEmpty || parts.whereType<Object>().join(' ').toLowerCase().contains(q);
    bool stageOk(String st) => (_stage == null || st == _stage) && (!_activeScope || !lifecycleInactive.contains(st));
    final matched = all.where((r) {
      final x = r.$3;
      if (_mainOnly && !_isMain(r)) return false;
      if (_isMain(r) && (_stage != null || _activeScope)) return false;
      if (r.$1) {
        if (_status != null && s(x['status']) != _status) return false;
        if (!stageOk(_stageOf(r)) || !hit([x['project_code'], x['name'], x['client_name'], x['project_manager_name']])) return false;
        final hd = s(x['target_handover_date']);
        if (_due == 'passed' && !(hd != null && hd.compareTo(today) < 0)) return false;
        if (_due == 'soon' && !(hd != null && hd.compareTo(today) >= 0 && hd.compareTo(in30) <= 0)) return false;
        return true;
      }
      if (_status != null || _due != null) return false;
      return stageOk(_stageOf(r)) && hit([x['serial_number'], x['model_name'], x['client_company'], x['site_name'], x['machine_type']]);
    }).toList();
    final filtered = _search.isNotEmpty || _status != null || _stage != null || _activeScope;
    // Sub projects sit under their main project (tap ▸ to open the list) unless a search / filter is on;
    // then every match is listed on its own line, its main project named under the number.
    final nest = !filtered && _due == null;
    final children = Set<Json>.identity();
    final List<(bool, String, Json)> rows;
    if (nest) {
      final subsOf = <int, List<(bool, String, Json)>>{};
      for (final r in all) {
        if (underMain(r)) (subsOf[i(r.$3['parent_project_id'])!] ??= []).add(r);
      }
      rows = [];
      for (final r in matched) {
        if (underMain(r)) continue;
        rows.add(r);
        final id = i(r.$3['id']);
        if (_isMain(r) && _expanded.contains(id)) {
          for (final c in subsOf[id] ?? const <(bool, String, Json)>[]) {
            children.add(c.$3);
            rows.add(c);
          }
        }
      }
    } else {
      rows = matched;
    }
    final canExport = _canCurrent && Perm.can('projects', 'all_projects', 'export');
    final canImport = _canCurrent && Perm.can('projects', 'all_projects', 'import') && PmPerm.erp('project_create');
    final isAll = _stage == null && !_activeScope;

    final header = <Widget>[
      PageHeader('All Projects', eyebrow: 'Project Management', actions: [
        // Export / Import run on the portal (the app opens the All Projects page there).
        if (canExport)
          HeaderButton('Export', primary: false, onPressed: () => runAction(context, () => Files.openInPortal('/dashboard/projects/all'))),
        if (canImport)
          HeaderButton('Import', primary: false, onPressed: () => runAction(context, () => Files.openInPortal('/dashboard/projects/all'))),
        if (_canCreate && _canCurrent)
          HeaderButton('+ Create Project', onPressed: () async {
            final created = await openNewProjectForm(context);
            if (created == null || !context.mounted) return;
            _load();
            if (i(created['id']) != null) openProject(context, created);
          }),
        if (_canCreate && _canCurrent)
          HeaderButton('+ Main Project', primary: false, onPressed: () async {
            final created = await openNewMainProjectForm(context);
            if (created == null || !context.mounted) return;
            _load();
            if (i(created['id']) != null) openProject(context, created).then((_) => _load());
          }),
      ]),
      if (_error != null) Padding(padding: const EdgeInsets.only(bottom: 10), child: ErrorBanner(ApiClient.describe(_error!), onRetry: _reloadAll)),
      if (_due == 'soon' || _due == 'passed')
        Padding(
          padding: const EdgeInsets.only(bottom: 6),
          child: Wrap(crossAxisAlignment: WrapCrossAlignment.center, spacing: 8, children: [
            Text('Showing projects ${_due == 'soon' ? 'closing in the next 30 days' : 'whose closing date has passed'}.',
                style: const TextStyle(fontSize: 13, color: Color(0xFF475569))),
            WebButton('Show all projects', kind: WebButtonKind.ghost, small: true, onPressed: () => setState(() => _due = null)),
          ]),
        ),
      Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: ChipWrap(children: [
          CountChip('Projects', work.length, color: hx('#ea580c'), rightGap: 0, selected: isAll && !_mainOnly, onTap: () => setState(() {
                _stage = null;
                _activeScope = false;
                _mainOnly = false;
              })),
          if (mains.isNotEmpty)
            CountChip('Main projects', mains.length, color: hx('#4f46e5'), rightGap: 0, selected: _mainOnly, onTap: () => setState(() {
                  _mainOnly = !_mainOnly;
                  if (_mainOnly) {
                    _stage = null;
                    _activeScope = false;
                  }
                })),
          CountChip('Active', active, color: hx('#ca8a04'), rightGap: 0, selected: _activeScope && _stage == null, onTap: () => setState(() {
                final same = _activeScope && _stage == null;
                _activeScope = !same;
                _stage = null;
                if (!same) _mainOnly = false;
              })),
          CountChip('Dispatched', byStage['dispatched'] ?? 0,
              color: hx(lifecycleHex['dispatched']!), rightGap: 0, selected: _stage == 'dispatched' && !_activeScope, onTap: () => _pickStage('dispatched')),
          CountChip('Delivered', byStage['delivered'] ?? 0,
              color: hx(lifecycleHex['delivered']!), rightGap: 0, selected: _stage == 'delivered' && !_activeScope, onTap: () => _pickStage('delivered')),
          CountChip('Closed', byStage['closed'] ?? 0,
              color: hx(lifecycleHex['closed']!), rightGap: 0, selected: _stage == 'closed' && !_activeScope, onTap: () => _pickStage('closed')),
          CountChip('Cancelled', byStage['cancelled'] ?? 0,
              color: hx(lifecycleHex['cancelled']!), rightGap: 0, selected: _stage == 'cancelled' && !_activeScope, onTap: () => _pickStage('cancelled')),
        ]),
      ),
      if (!_loading && _error == null)
        // Portal: the two charts side by side (2-column grid).
        AutoGrid(minWidth: (_) => 340, children: [
          _StageBars(
            title: 'Projects by Stage',
            rows: breakdown,
            empty: 'No projects yet.',
            isActive: (k) => _stage == k && !_activeScope,
            onTap: (k) => _pickStage(k),
          ),
          _StageBars(
            title: 'Active Projects Breakdown',
            rows: breakdown.where((x) => !lifecycleInactive.contains(x.$1)).toList(),
            empty: 'No active projects.',
            isActive: (k) => _stage == k && _activeScope,
            onTap: (k) => _pickStage(k, onlyActive: true),
          ),
        ]),
      Padding(
        padding: const EdgeInsets.only(top: 4, bottom: 12),
        child: Wrap(spacing: 10, runSpacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
          SearchField(
              maxWidth: 300,
              hint: 'Search project number, name, client, model or site…',
              onChanged: (v) => setState(() => _search = v.trim())),
          FilterButton(
            active: (_status != null ? 1 : 0) + (_stage != null ? 1 : 0),
            onClear: () => setState(() {
              _status = null;
              _stage = null;
              _activeScope = false;
            }),
            builder: (ctx, setS) => [
              if (_canCurrent)
                AppSelect<String>(
                  label: 'Status',
                  hint: 'All statuses',
                  value: _status,
                  options: [for (final e in projectLabels.entries) Option(e.key, e.value)],
                  onChanged: (o) {
                    setState(() => _status = o?.value);
                    setS(() {});
                  },
                ),
              AppSelect<String>(
                label: 'Stage',
                hint: 'All stages',
                value: _stage,
                options: [for (final k in lifecycleOrder) Option(k, lifecycleLabels[k]!)],
                onChanged: (o) {
                  setState(() {
                    if (o?.value != _stage) _activeScope = false;
                    _stage = o?.value;
                  });
                  setS(() {});
                },
              ),
            ],
          ),
        ]),
      ),
    ];

    final byProject = _machinesByProject;
    return RefreshIndicator(
      onRefresh: _reloadAll,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 32),
        children: [
          ...header,
          if (_loading)
            const LoadingView()
          else if (_error == null || all.isNotEmpty)
            _table(context, rows, byProject, children,
                empty: filtered || _due != null
                    ? 'No project matches this search or filter — clear it to see every project.'
                    : 'No projects yet — use + Create Project to start one.'),
        ],
      ),
    );
  }

  /// Distinct non-empty values, comma-joined (a project with several Units shows each).
  static String _joined(Iterable<Object?> vals) {
    final out = <String>{};
    for (final v in vals) {
      final t = v?.toString().trim() ?? '';
      if (t.isNotEmpty) out.add(t);
    }
    return out.isEmpty ? '—' : out.join(', ');
  }

  static String _warranty(Json? m) => m == null || s(m['warranty_start_date']) == null || s(m['warranty_end_date']) == null
      ? 'No'
      : '${fmtDate(m['warranty_start_date'])} → ${fmtDate(m['warranty_end_date'])}';

  static String _dateOr(Object? v) => s(v) == null ? '—' : fmtDate(v);

  /// Project No.: a main project gets ▸ (its sub projects open under it) and a
  /// "Main" badge; a sub listed under its main is indented; a sub listed on its
  /// own (search / filter) names its main project under the number.
  Widget? _codeCell((bool, String, Json) r, Set<Json> children) {
    final x = r.$3;
    if (!r.$1) return _codeText(s(x['serial_number']));
    final code = _codeText(s(x['project_code']));
    if (_isMain(r)) {
      final id = i(x['id']);
      final subs = i(x['sub_count']) ?? 0;
      final open = _expanded.contains(id);
      return Wrap(spacing: 4, runSpacing: 2, crossAxisAlignment: WrapCrossAlignment.center, children: [
        if (subs > 0 && id != null)
          WebTap(
            radius: 6,
            tooltip: open ? 'Hide sub projects' : 'Show sub projects',
            onTap: () => setState(() => open ? _expanded.remove(id) : _expanded.add(id)),
            builder: (_, _) => Icon(open ? Icons.expand_more_rounded : Icons.chevron_right_rounded, size: 20, color: Brand.muted),
          ),
        code,
        Pill('Main${subs > 0 ? ' · $subs' : ''}', hx('#4f46e5')),
      ]);
    }
    if (children.contains(x)) {
      return Padding(
        padding: const EdgeInsets.only(left: 18),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          const Text('↳ ', style: TextStyle(color: Brand.muted)),
          Flexible(child: code),
        ]),
      );
    }
    if (s(x['parent_project_code']) != null) {
      return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
        code,
        Text('Main: ${x['parent_project_code']}', style: const TextStyle(fontSize: 11.5, color: Brand.muted)),
      ]);
    }
    return code;
  }

  static Widget _codeText(String? v) => Text(v ?? '—',
      maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Web.orangeInk));

  /// The portal All Projects table (2026-11-23): 14 columns, each hideable per
  /// role (Role › Visibility); Warranty also by the Warranty & AMC feature tick.
  /// A project row sums its linked machines; an unlinked machine is its own row.
  Widget _table(BuildContext context, List<(bool, String, Json)> rows, Map<int, List<Json>> byProject, Set<Json> children,
      {required String empty}) {
    bool col(String k) => _vis.showColumn('all_projects', k);
    final seeWarranty = _seeWarranty && col('warranty');
    final srCount = _srCount;
    List<Json> ms((bool, String, Json) r) => r.$1 ? (byProject[i(r.$3['id'])] ?? const <Json>[]) : [r.$3];
    Json? m0((bool, String, Json) r) => ms(r).firstOrNull;
    String? dispatch((bool, String, Json) r) {
      if (!r.$1) return s(r.$3['delivery_date']) == null ? null : fmtDate(r.$3['delivery_date']);
      final d = (ms(r).map((m) => s(m['delivery_date'])).whereType<String>().toList()..sort()).firstOrNull;
      if (d != null) return fmtDate(d);
      return s(r.$3['target_handover_date']) != null ? 'Target ${fmtDate(r.$3['target_handover_date'])}' : null;
    }

    return WebTable<(bool, String, Json)>(
      rows: rows,
      emptyText: empty,
      onRowTap: (r) => r.$1
          ? openProject(context, r.$3).then((_) => _reloadAll())
          : openScreen(context, MachineScreen(machineId: i(r.$3['id'])!, title: s(r.$3['serial_number']))),
      columns: [
        WebColumn('Project No.', width: 150, link: true, cell: (r) => _codeCell(r, children)),
        if (col('serial')) WebColumn('Serial No.', minWidth: 120, cell: (r) => _joined(ms(r).map((m) => m['serial_number']))),
        WebColumn('Project / Model', minWidth: 180, flex: 2, cell: (r) => r.$1 ? s(r.$3['name']) : s(r.$3['model_name'])),
        if (col('machine_type')) WebColumn('Machine Type', cell: (r) => _joined(ms(r).map((m) => m['machine_type']))),
        if (col('application_type')) WebColumn('Application Type', cell: (r) => _joined(ms(r).map((m) => m['application_type']))),
        if (col('client'))
          WebColumn('Client',
              minWidth: 150, cell: (r) => r.$1 ? (s(r.$3['client_name']) ?? s(m0(r)?['client_company'])) : s(r.$3['client_company'])),
        if (col('site')) WebColumn('Site', cell: (r) => _joined(ms(r).map((m) => m['site_name']))),
        if (col('year_mfg')) WebColumn('Year of Mfg.', width: 100, cell: (r) => _joined(ms(r).map((m) => m['year_of_manufacture']))),
        if (col('closing_dispatch')) WebColumn('Dispatch Date', width: 140, cell: dispatch),
        if (col('commissioning')) WebColumn('Commissioning Date', width: 150, cell: (r) => _dateOr(m0(r)?['commissioning_date'])),
        if (col('status'))
          WebColumn('Status',
              width: 120,
              cell: (r) {
                final m = m0(r);
                if (m != null) return s(m['status']) == null ? null : humanize(m['status']);
                return r.$1 ? (projectLabels[s(r.$3['status'])] ?? humanize(r.$3['status'])) : null;
              }),
        WebColumn('Stage', width: 150, cell: (r) {
          final x = r.$3;
          // A main project: the stage summary of its sub projects ("2 of 5 delivered").
          if (_isMain(r)) return s(x['lifecycle_stage_label']) == null ? null : Pill(txt(x['lifecycle_stage_label']), hx('#4f46e5'));
          if (r.$1) return StagePills(stage: s(x['lifecycle_stage']), label: s(x['lifecycle_stage_label']), status: s(x['status']));
          final st = s(x['lifecycle_stage']) ?? 'planned';
          return Pill(s(x['lifecycle_stage_label']) ?? lifecycleLabels[st] ?? '—', hx(lifecycleHex[st] ?? '#64748b'));
        }),
        if (col('srs'))
          WebColumn('SRs',
              width: 70,
              numeric: true,
              cell: (r) => srCount == null ? null : '${ms(r).fold<int>(0, (n, m) => n + (srCount[i(m['id'])] ?? 0))}'),
        if (seeWarranty) WebColumn('Warranty', width: 190, cell: (r) => _warranty(m0(r))),
      ],
    );
  }
}

/// Clickable stage counts (the portal's bar / pie charts): tap filters the list.
class _StageBars extends StatelessWidget {
  const _StageBars({required this.title, required this.rows, required this.empty, required this.isActive, required this.onTap});
  final String title;
  final List<(String, int)> rows;
  final String empty;
  final bool Function(String) isActive;
  final ValueChanged<String> onTap;

  @override
  Widget build(BuildContext context) {
    final max = rows.fold<int>(0, (a, r) => r.$2 > a ? r.$2 : a);
    return DetailSection(title, children: [
      if (rows.isEmpty) Text(empty, style: const TextStyle(fontSize: 13, color: Brand.muted)),
      for (final r in rows)
        InkWell(
          onTap: () => onTap(r.$1),
          borderRadius: BorderRadius.circular(8),
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 5, horizontal: 4),
            decoration: BoxDecoration(
                color: isActive(r.$1) ? hx(lifecycleHex[r.$1]!).withValues(alpha: 0.1) : null, borderRadius: BorderRadius.circular(8)),
            child: Row(children: [
              SizedBox(width: 120, child: Text(lifecycleLabels[r.$1] ?? r.$1, style: const TextStyle(fontSize: 12.5))),
              Expanded(
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(4),
                  child: LinearProgressIndicator(
                      value: max == 0 ? 0 : r.$2 / max,
                      minHeight: 10,
                      color: hx(lifecycleHex[r.$1]!),
                      backgroundColor: const Color(0xFFF1F5F9)),
                ),
              ),
              SizedBox(width: 36, child: Text('${r.$2}', textAlign: TextAlign.right, style: const TextStyle(fontWeight: FontWeight.w700))),
            ]),
          ),
        ),
    ]);
  }
}

// ── Department Board ────────────────────────────────────────────────────────

class DepartmentBoardTab extends StatelessWidget {
  const DepartmentBoardTab({super.key});

  @override
  Widget build(BuildContext context) {
    return ApiLoader<Json>(
      load: () async => obj(await Api.get('/projects/board')) ?? {},
      builder: (ctx, board, reload) {
        final depts = rowsOf(board['departments']);
        final rows = rowsOf(board['rows']);
        // Portal: a matrix — one row per live project, one column per department.
        return ListView(padding: const EdgeInsets.only(bottom: 32), children: [
          const PageHeader('Department Board',
              subtitle: 'Every live project against every department — red border means overdue, amber means at risk.'),
          WebTable<Json>(
            rows: rows,
            emptyText: 'No live projects.',
            columns: [
              WebColumn<Json>('Project', width: 220, cell: (r) {
                final p = obj(r['project']) ?? {};
                return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
                  WebTap(
                    onTap: () => openProject(ctx, p).then((_) => reload()),
                    builder: (_, _) => Text(txt(p['project_code']),
                        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Color(0xFF2563EB))),
                  ),
                  Text(txt(p['name']), maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12.5)),
                  const SizedBox(height: 4),
                  Pill.of(s(p['status']), projectLabels, projectHex),
                ]);
              }),
              for (final d in depts)
                WebColumn<Json>(txt(d['name']), minWidth: 190, cell: (r) {
                  final list = rowsOf((obj(r['cells']) ?? {})['${d['id']}']);
                  if (list.isEmpty) return null;
                  return Column(crossAxisAlignment: CrossAxisAlignment.stretch, mainAxisSize: MainAxisSize.min, children: [
                    for (final c in list) _cell(ctx, c),
                  ]);
                }),
            ],
          ),
        ]);
      },
    );
  }

  Widget _cell(BuildContext context, Json c) {
    final color = hx(milestoneHex[s(c['status'])] ?? '#64748b');
    final border = b(c['is_overdue']) ? hx('#dc2626') : b(c['is_at_risk']) ? hx('#f59e0b') : color.withValues(alpha: 0.2);
    return InkWell(
      onTap: () => openScreen(context, MilestoneWorkspaceScreen(milestoneId: i(c['id'])!)),
      child: Container(
        width: double.infinity,
        margin: const EdgeInsets.only(bottom: 4),
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
        decoration: BoxDecoration(
            color: color.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(8), border: Border.all(color: border, width: 1.5)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${milestoneLabels[s(c['status'])] ?? c['status']}${s(c['status']) != 'achieved' ? ' · ${c['progress_percent'] ?? 0}%' : ''}',
              style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: color)),
          Text(txt(c['title']), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12)),
          Text(fmtDate(c['target_date']), style: TextStyle(fontSize: 11, color: b(c['is_overdue']) ? hx('#dc2626') : Brand.muted)),
        ]),
      ),
    );
  }
}
