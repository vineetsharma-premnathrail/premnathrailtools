import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import '../../ui/widgets.dart';
import 'employees.dart';
import 'hr_common.dart';

// Portal: app/dashboard/hr/org-chart/page.tsx — who reports to whom.

class OrgChartPage extends StatefulWidget {
  const OrgChartPage({super.key, this.openEmployees});
  final VoidCallback? openEmployees;

  @override
  State<OrgChartPage> createState() => _OrgChartPageState();
}

class _OrgChartPageState extends State<OrgChartPage> {
  List<Json> _nodes = [];
  List<int> _roots = [];
  Object? _error;
  bool _loading = true;
  String _q = '';
  String? _dept;
  final _open = <int>{};
  bool _showStandalone = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = mapOf(await Api.get('/hr/employees/org-chart'));
      if (!mounted) return;
      setState(() {
        _nodes = rowsOf(d['nodes']);
        _roots = [for (final r in (d['root_ids'] is List ? d['root_ids'] as List : const [])) asInt(r) ?? 0];
        _open.addAll(_roots);
        _loading = false;
      });
    } catch (e) {
      if (mounted) setState(() { _error = e; _loading = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const LoadingView();
    if (_error != null) return ErrorView(_error!, onRetry: _load);
    final byId = {for (final n in _nodes) asInt(n['id']) ?? 0: n};
    final children = <int, List<Json>>{};
    for (final n in _nodes) {
      final m = asInt(n['manager_id']);
      if (m != null && byId.containsKey(m)) children.putIfAbsent(m, () => []).add(n);
    }
    for (final l in children.values) {
      l.sort((a, b) => str(a['name']).compareTo(str(b['name'])));
    }
    final desc = <int, int>{};
    int count(int id, Set<int> guard) {
      if (desc.containsKey(id)) return desc[id]!;
      if (!guard.add(id)) return 0;
      final t = (children[id] ?? const []).fold<int>(0, (s, c) => s + 1 + count(asInt(c['id']) ?? 0, guard));
      desc[id] = t;
      return t;
    }

    for (final n in _nodes) {
      count(asInt(n['id']) ?? 0, {});
    }
    final roots = [for (final r in _roots) if (byId[r] != null) byId[r]!];
    final leaders = roots.where((r) => (children[r['id']] ?? const []).isNotEmpty).toList()
      ..sort((a, b) => (desc[b['id']] ?? 0).compareTo(desc[a['id']] ?? 0));
    final standalone = roots.where((r) => (children[r['id']] ?? const []).isEmpty).toList()..sort((a, b) => str(a['name']).compareTo(str(b['name'])));
    final q = _q.trim().toLowerCase();
    final filtering = q.isNotEmpty || _dept != null;
    final matches = <int>{}, visible = <int>{};
    if (filtering) {
      for (final n in _nodes) {
        final hit = (q.isEmpty || [n['name'], n['designation'], n['department']].any((v) => str(v).toLowerCase().contains(q))) &&
            (_dept == null || n['department'] == _dept);
        if (!hit) continue;
        matches.add(asInt(n['id']) ?? 0);
        Json? cur = n;
        final guard = <int>{};
        while (cur != null && guard.add(asInt(cur['id']) ?? 0)) {
          visible.add(asInt(cur['id']) ?? 0);
          cur = byId[asInt(cur['manager_id'])];
        }
      }
    }
    final depts = _nodes.map((n) => str(n['department'])).where((d) => d.isNotEmpty).toSet().toList()..sort();
    final me = myUserId;
    // One row of the tree (portal OrgChartApp node, as a compact list row):
    // guide lines for the depth, chevron, initials, name + role on one line,
    // report count on the right. Rows sit together in one white card.
    Widget row(Json n, int depth, {required bool isOpen, required int all, required bool last}) {
      final id = asInt(n['id']) ?? 0;
      final role = joinNonEmpty([n['designation'], n['department'], n['branch']]);
      final hit = filtering && matches.contains(id);
      final name = str(n['name']);
      final initials = name.trim().split(RegExp(r'\s+')).where((w) => w.isNotEmpty).take(2).map((w) => w[0].toUpperCase()).join();
      return Material(
        color: hit ? const Color.fromRGBO(244, 113, 59, .08) : Colors.transparent,
        child: InkWell(
          hoverColor: const Color.fromRGBO(244, 113, 59, .04),
          onTap: isHrUser ? () => openScreen(context, EmployeeDetailScreen(userId: id)) : null,
          child: Container(
            constraints: const BoxConstraints(minHeight: 46),
            padding: const EdgeInsets.only(left: 8, right: 14),
            decoration: BoxDecoration(
              border: last ? null : const Border(bottom: BorderSide(color: Color.fromRGBO(0, 0, 0, .05))),
            ),
            child: Row(children: [
              // Depth guides: a thin line per level.
              for (var d = 0; d < depth; d++)
                Container(
                  width: 22,
                  height: 46,
                  alignment: Alignment.center,
                  child: Container(width: 1, color: const Color.fromRGBO(15, 23, 42, .10)),
                ),
              SizedBox(
                width: 28,
                height: 28,
                child: all == 0
                    ? null
                    : IconButton(
                        padding: EdgeInsets.zero,
                        iconSize: 18,
                        tooltip: isOpen ? 'Collapse' : 'Expand',
                        icon: Icon(isOpen ? Icons.expand_more_rounded : Icons.chevron_right_rounded, color: Web.stone500),
                        onPressed: filtering ? null : () => setState(() => _open.contains(id) ? _open.remove(id) : _open.add(id)),
                      ),
              ),
              const SizedBox(width: 6),
              Container(
                width: 28,
                height: 28,
                alignment: Alignment.center,
                decoration: const BoxDecoration(
                  shape: BoxShape.circle,
                  gradient: LinearGradient(colors: [Color(0xFFFF7A45), Color(0xFFFF6A2A)]),
                ),
                child: Text(initials.isEmpty ? '?' : initials,
                    style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text.rich(
                  TextSpan(children: [
                    TextSpan(
                        text: '$name${id == me ? '  (You)' : ''}',
                        style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: Brand.heading)),
                    if (role.isNotEmpty)
                      TextSpan(text: '   $role', style: const TextStyle(fontSize: 12.5, color: Brand.muted)),
                  ]),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              if (all > 0) ...[
                const SizedBox(width: 10),
                HrPill('$all direct${(desc[id] ?? 0) > all ? ' · ${desc[id]} total' : ''}', '#475569'),
              ],
            ]),
          ),
        ),
      );
    }

    // The visible tree flattened into rows (depth-first).
    void collect(Json n, int depth, Set<int> guard, List<(Json, int, bool, int)> out) {
      final id = asInt(n['id']) ?? 0;
      if (guard.contains(id)) return;
      final g2 = {...guard, id};
      var kids = children[id] ?? const <Json>[];
      if (filtering) kids = kids.where((k) => visible.contains(k['id'])).toList();
      final all = (children[id] ?? const []).length;
      final isOpen = (filtering ? visible.contains(id) : _open.contains(id)) && kids.isNotEmpty;
      out.add((n, depth, isOpen, all));
      if (isOpen) {
        for (final k in kids) {
          collect(k, depth + 1, g2, out);
        }
      }
    }

    Widget tree(List<Json> tops) {
      final rows = <(Json, int, bool, int)>[];
      for (final r in tops) {
        collect(r, 0, {}, rows);
      }
      if (rows.isEmpty) return const SizedBox.shrink();
      return Container(
        margin: const EdgeInsets.only(bottom: 16),
        clipBehavior: Clip.antiAlias,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: const Color(0xFFE2E8F0)),
          boxShadow: const [BoxShadow(offset: Offset(0, 4), blurRadius: 16, color: Color.fromRGBO(15, 23, 42, .06))],
        ),
        child: Column(children: [
          for (var i = 0; i < rows.length; i++)
            row(rows[i].$1, rows[i].$2, isOpen: rows[i].$3, all: rows[i].$4, last: i == rows.length - 1),
        ]),
      );
    }

    final shownLeaders = filtering ? leaders.where((r) => visible.contains(r['id'])).toList() : leaders;
    final shownStandalone = filtering ? standalone.where((r) => visible.contains(r['id'])).toList() : standalone;
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(padding: const EdgeInsets.only(bottom: 32), children: [
        PageHeader('Org Chart',
            subtitle: "Who reports to whom, from each person's reporting manager.${_nodes.isEmpty ? '' : ' ${_nodes.length} people.'}",
            actions: [if (isHrUser && widget.openEmployees != null) headerButton('Manage Employees', widget.openEmployees, primary: false)]),
        // Toolbar (portal: one row): search, department, expand / collapse.
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Wrap(
            spacing: 10,
            runSpacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 360),
                child: SearchField(hint: 'Find a person, designation or department…', onChanged: (v) => setState(() => _q = v)),
              ),
              ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 240),
                child: AppSelect<String>(
                    label: '',
                    hint: 'All departments',
                    value: _dept,
                    options: [for (final d in depts) Option(d, d)],
                    onChanged: (o) => setState(() => _dept = o?.value)),
              ),
              if (!filtering) ...[
                WebButton('Expand all', onPressed: () => setState(() => _open.addAll(children.keys))),
                WebButton('Collapse all', onPressed: () => setState(_open.clear)),
              ] else
                HintText('${matches.length} match${matches.length == 1 ? '' : 'es'}'),
            ],
          ),
        ),
        if (_nodes.isEmpty) const EmptyView('No people to show yet.'),
        if (_nodes.isNotEmpty && shownLeaders.isEmpty && shownStandalone.isEmpty) const EmptyView('Nobody matches your search.'),
        if (_nodes.isNotEmpty && leaders.isEmpty && !filtering)
          HintText('No reporting lines are set yet. ${isHrUser ? 'Set each person’s Reporting Manager on their HR profile to build the chart.' : 'HR sets reporting managers on employee profiles.'}'),
        tree(shownLeaders),
        if (shownStandalone.isNotEmpty) ...[
          Row(children: [
            Expanded(
              child: Text('No reporting line (${shownStandalone.length})',
                  style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: Brand.heading)),
            ),
            if (!filtering)
              TextButton(
                  onPressed: () => setState(() => _showStandalone = !_showStandalone),
                  child: Text(_showStandalone ? 'Hide' : 'Show')),
          ]),
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: HintText('People with no reporting manager and no direct reports.${isHrUser ? ' Set their manager on the HR profile so their approvals route correctly.' : ''}'),
          ),
          if (_showStandalone || filtering) tree(shownStandalone),
        ],
      ]),
    );
  }
}
