import 'dart:async';

import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/web_controls.dart' show FilterButton;
import '../../ui/widgets.dart';
import 'p2p_common.dart';
import 'pr_detail.dart';
import 'pr_form.dart';

// Purchase Requisitions tab (portal app/dashboard/p2p/page.tsx + components/p2p/P2PRequestList.tsx).

// Approvals are given from My Approvals / the approval mails; these segments only list.
const _segments = <String, (String, List<String>?, String)>{
  'approvedByMe': ('Approved by me', null, 'You have not approved any requisition yet.'),
  'mine': ('My requisitions', null, 'You have not raised any requisition yet.'),
  'all': ('All PRs', null, 'No Purchase Requisitions yet.'),
};

/// Once approved, the list shows where procurement stands (the least-advanced line decides).
const _progressHex = <String, int>{
  'awaiting_stock_decision': 0xFF64748B, 'to_quote': 0xFF22C55E, 'quoting': 0xFF6366F1, 'awarded': 0xFF0EA5E9,
  'po_in_approval': 0xFFF59E0B, 'with_vendor': 0xFF2563EB, 'partly_received': 0xFFD97706, 'received': 0xFF16A34A,
  'issued_from_stock': 0xFF16A34A, 'short_closed': 0xFF94A3B8,
};

({String label, Color color, String? note}) _listStatus(Json pr) {
  final stage = jStr(pr, 'progress_stage');
  final label = jStr(pr, 'progress_label');
  if (stage != null && label != null) return (label: label, color: Color(_progressHex[stage] ?? 0xFF64748B), note: jStr(pr, 'progress_note'));
  final st = prDisplayStatus(pr);
  return (label: st.label, color: st.color, note: null);
}

class RequisitionsTab extends StatefulWidget {
  const RequisitionsTab({super.key, required this.prApprover});
  final bool prApprover;

  @override
  State<RequisitionsTab> createState() => _RequisitionsTabState();
}

class _RequisitionsTabState extends State<RequisitionsTab> {
  String? _picked;
  int _listKey = 0;

  bool get _canApprove => widget.prApprover && P2pAccess.feat('purchase_requisitions', 'approvals', 'view');
  bool get _canMine => P2pAccess.feat('purchase_requisitions', 'my_requisitions', 'view');

  /// Purchasers (Purchase Desk) see every requisition - the server's rule; the All PRs tab follows it.
  bool get _canAll => P2pAccess.feat('purchase_requisitions', 'all_requisitions', 'view') || P2pAccess.can('purchase_desk', 'view');

  List<String> get _views => [
        if (_canApprove) 'approvedByMe',
        if (_canMine) 'mine',
        if (_canAll) 'all',
      ];

  String get _view {
    final v = _views;
    if (_picked != null && v.contains(_picked)) return _picked!;
    if (v.contains('all')) return 'all';
    if (v.contains('mine')) return 'mine';
    return v.isEmpty ? 'all' : v.first;
  }

  Future<void> _newPr() async {
    final created = await openPrForm(context);
    if (created != null && mounted) {
      setState(() => _listKey++);
      openScreen(context, PrDetailScreen(prId: created));
    }
  }

  Future<void> _import() async {
    final go = await showFormSheet(
      context,
      title: 'Import purchase requisitions',
      saveLabel: 'Choose file & import',
      icon: Icons.upload_file_outlined,
      builder: (ctx, setS) => [
        const Text(
            'One row per item. Rows with the same PR Ref become one requisition. Category Code, Project Type (existing / new), Project, '
            'Item Name, Quantity and Project / Inhouse are required. Each one goes for approval like a requisition raised by hand '
            '(Organization › Approval Workflows).',
            style: TextStyle(fontSize: 13, color: Brand.body)),
        Align(
          alignment: Alignment.centerLeft,
          child: secondaryBtn('Download template', () {
            openApiFile(context, '/p2p/requests/import/template', 'purchase_requisition_import_template.csv');
          }, icon: Icons.download_outlined),
        ),
      ],
      onSave: () async {},
    );
    if (go && mounted) _doImport();
  }

  Future<void> _doImport() async {
    final f = await Files.pickFile(extensions: ['csv', 'xlsx']);
    if (f == null || !mounted) return;
    final r = await withLoading(context, () async => asJson(await Api.post('/p2p/requests/import', data: formData({'file': f}))));
    if (r == null || !mounted) return;
    final created = jList(r, 'created');
    final errors = jList(r, 'errors');
    await showMessage(
      context,
      'Import finished',
      [
        'Requisitions created: ${created.length}'
            '${created.isEmpty ? '' : ' (${created.map((c) => c['p2p_number']).join(', ')})'}',
        for (final e in errors) 'PR Ref ${e['ref']} (row ${e['row']}): ${e['reason']}',
      ].join('\n'),
      danger: errors.isNotEmpty && created.isEmpty,
      success: errors.isEmpty,
      okLabel: 'Close',
    );
    if (mounted) setState(() => _listKey++);
  }

  @override
  Widget build(BuildContext context) {
    final views = _views;
    final view = _view;
    final seg = _segments[view]!;
    final canCreate = P2pAccess.can('purchase_requisitions', 'create');
    final header = <Widget>[
      PageHeader('Purchase Requisitions', actions: [
        if (P2pAccess.can('purchase_requisitions', 'export'))
          HeaderButton('Export',
              primary: false, onPressed: () => openApiFile(context, '/p2p/requests/export', 'purchase_requisitions.xlsx')),
        if (canCreate) HeaderButton('Import', primary: false, onPressed: _import),
        if (canCreate) HeaderButton('+ New Purchase Requisition', onPressed: _newPr),
      ]),
      if (views.length > 1)
        SegmentRow(
          items: [for (final v in views) (v, _segments[v]!.$1, null)],
          selected: view,
          onTap: (v) => setState(() {
            _picked = v;
            _listKey++;
          }),
        ),
    ];
    return views.isEmpty
          ? ListView(children: [
              ...header,
              const EmptyView(
                  'Your role does not show any requisition tab. Ask an administrator to switch one on for your role '
                  '(Organization › Role & Permissions › Purchase Requisitions).'),
            ])
          : PrList(
              key: ValueKey('$view-$_listKey'),
              statuses: seg.$2,
              emptyLabel: seg.$3,
              queue: view == 'approvedByMe' ? 'pr-approved-by-me' : null,
              onlyMine: view == 'mine',
              showFilters: true,
              mineToggle: true,
              showChips: true,
              top: header,
            );
  }
}

/// "Pending" in the approval queue = pending on THE VIEWER.
bool pendingOnViewer(Json pr) {
  if (P2pAccess.isAdmin) return true;
  final me = P2pAccess.me;
  final engine = pr['engine_approval'] is Map ? asJson(pr['engine_approval']) : null;
  if (engine != null) return jStr(engine, 'status') == 'pending' && jBool(engine, 'can_decide');
  final approvals = jList(pr, 'approvals');
  if (approvals.isNotEmpty) return approvals.any((a) => jInt(a, 'approver_id') == me && a['approved_at'] == null);
  if (jInt(pr, 'approver_id') == me && pr['department_head_approved_at'] == null) return true;
  if (jInt(pr, 'project_head_id') == me && pr['project_head_approved_at'] == null) return true;
  if (jInt(pr, 'plant_head_id') == me && pr['plant_head_approved_at'] == null) return true;
  return false;
}

const _groups = <String, (String, List<String>)>{
  'pending': ('Pending approval', ['submitted']),
  'progress': ('In progress (all stages)', inProgressStatuses),
  'closed': ('Closed (received / closed)', ['received', 'closed']),
};

bool _matchesStatus(String status, String filter) {
  if (filter.isEmpty) return true;
  if (filter.startsWith('group:')) return _groups[filter.substring(6)]?.$2.contains(status) ?? false;
  return status == filter;
}

typedef ProjectPick = ({int projectId, int? elementId, String label});

/// The requisition list (portal P2PRequestList): search, Filters popup,
/// count chips, PR number sort, and the PO-approval inline decisions.
class PrList extends StatefulWidget {
  const PrList({
    super.key,
    this.statuses,
    required this.emptyLabel,
    this.contextKey,
    this.queue,
    this.onlyPendingForViewer = false,
    this.showFilters = false,
    this.mineToggle = false,
    this.showChips = false,
    this.onlyMine = false,
    this.top = const [],
  });

  /// Only the requisitions this user raised (the My requisitions tab).
  final bool onlyMine;

  final List<String>? statuses;
  final String emptyLabel;

  /// 'approval' | 'po-approval' | null - how the detail opens.
  final String? contextKey;
  final String? queue;
  final bool onlyPendingForViewer;
  final bool showFilters;
  final bool mineToggle;
  final bool showChips;
  final List<Widget> top;

  @override
  State<PrList> createState() => _PrListState();
}

class _PrListState extends State<PrList> {
  final _listKey = GlobalKey<ApiListViewState>();
  List<Json>? _all;
  bool _useCache = false;
  String _search = '';
  bool _sortAsc = true;
  String _status = '';
  String _category = '';
  String _buyer = '';
  bool _mine = false;
  String _project = '';
  ({int total, int pending, int progress, int closed}) _stats = (total: 0, pending: 0, progress: 0, closed: 0);
  final _searchCtrl = TextEditingController();
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    super.dispose();
  }

  void _onSearch(String v) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), () {
      if (!mounted) return;
      setState(() => _search = v.trim());
      _refilter();
    });
  }

  Future<List<Json>> _fetch() async {
    final q = <String, dynamic>{'limit': 1000, 'queue': widget.queue};
    final rows = (await Api.list('/p2p/requests', query: q)).rows;
    final st = widget.statuses;
    return st == null ? rows : rows.where((pr) => st.contains(jStr(pr, 'status'))).toList();
  }

  Future<ApiPage> _load(int page, String search) async {
    if (_all == null || !_useCache) _all = await _fetch();
    _useCache = false;
    final me = P2pAccess.me;
    final q = _search.toLowerCase();
    final anyStatus = _all!.where((pr) {
      if (widget.onlyPendingForViewer && !pendingOnViewer(pr)) return false;
      if ((_mine || widget.onlyMine) && jInt(pr, 'requested_by_id') != me) return false;
      if (_project.isNotEmpty && '${pr['order_project_id']}' != _project) return false;
      if (_category.isNotEmpty && jStr(pr, 'category_code') != _category) return false;
      if (_buyer.isNotEmpty) {
        final b = jInt(pr, 'assigned_buyer_id');
        if (_buyer == 'none' ? b != null : '$b' != _buyer) return false;
      }
      if (q.isNotEmpty &&
          ![pr['p2p_number'], pr['category_label'], pr['project_label'], pr['requested_by_name'], pr['assigned_buyer_name']]
              .any((x) => (x ?? '').toString().toLowerCase().contains(q))) {
        return false;
      }
      return true;
    }).toList();
    final shown = anyStatus.where((pr) => _matchesStatus(jStr(pr, 'status') ?? '', _status)).toList()
      ..sort((a, b) => (_sortAsc ? 1 : -1) * naturalCompare(jStr(a, 'p2p_number') ?? '', jStr(b, 'p2p_number') ?? ''));
    final stats = (
      total: anyStatus.length,
      pending: anyStatus.where((pr) => jStr(pr, 'status') == 'submitted').length,
      progress: anyStatus.where((pr) => inProgressStatuses.contains(jStr(pr, 'status'))).length,
      closed: anyStatus.where((pr) => const ['received', 'closed'].contains(jStr(pr, 'status'))).length,
    );
    if (mounted) setState(() => _stats = stats);
    return ApiPage(shown);
  }

  /// Re-filter what is loaded (no server call).
  void _refilter() {
    _useCache = true;
    _listKey.currentState?.reload();
  }

  /// Read again from the server.
  void _refetch() {
    _useCache = false;
    _listKey.currentState?.reload();
  }

  void _toggleChip(String? group) {
    setState(() => _status = group == null || _status == 'group:$group' ? '' : 'group:$group');
    _refilter();
  }

  int get _activeCount =>
      [_category, _buyer, _status, _project].where((v) => v.isNotEmpty).length + (_mine ? 1 : 0);

  /// Filter fields (portal FilterMenu): they apply as soon as they change.
  List<Widget> _filterFields(BuildContext ctx, StateSetter setS) {
    final rows = _all ?? const <Json>[];
    final cats = <String, String>{};
    final buyers = <String, String>{};
    final statuses = <String, String>{};
    final projects = <String, String>{};
    for (final pr in rows) {
      if (pr['order_project_id'] != null) {
        final name = jStr(pr, 'order_project_number') ?? jStr(pr, 'project_label');
        if (name != null) projects['${pr['order_project_id']}'] = name;
      }
      final code = jStr(pr, 'category_code');
      if (code != null) cats[code] = jStr(pr, 'category_label') ?? code;
      final b = jInt(pr, 'assigned_buyer_id');
      final bName = jStr(pr, 'assigned_buyer_name');
      if (b != null && bName != null) buyers['$b'] = bName;
      final s = jStr(pr, 'status');
      if (s != null) statuses[s] = prStatusLabels[s] ?? humanize(s);
    }
    List<Option<String>> sorted(Map<String, String> m) =>
        (m.entries.map((e) => Option(e.key, e.value)).toList()..sort((a, b) => a.label.compareTo(b.label)));
    void apply(VoidCallback change) {
      setState(change);
      setS(() {});
      _refilter();
    }

    return [
      AppSelect<String>(
        label: 'Status',
        value: _status.isEmpty ? null : _status,
        options: [
          for (final g in _groups.entries) Option('group:${g.key}', g.value.$1),
          ...sorted(statuses),
        ],
        onChanged: (o) => apply(() => _status = o?.value ?? ''),
      ),
      AppSelect<String>(
        label: 'Category',
        value: _category.isEmpty ? null : _category,
        options: sorted(cats),
        onChanged: (o) => apply(() => _category = o?.value ?? ''),
      ),
      AppSelect<String>(
        label: 'Purchaser',
        value: _buyer.isEmpty ? null : _buyer,
        options: [...sorted(buyers), const Option('none', 'No purchaser assigned')],
        onChanged: (o) => apply(() => _buyer = o?.value ?? ''),
      ),
      AppSelect<String>(
        label: 'Project',
        value: _project.isEmpty ? null : _project,
        options: sorted(projects),
        onChanged: (o) => apply(() => _project = o?.value ?? ''),
      ),
      if (widget.mineToggle && !widget.onlyMine)
        CheckField(label: 'Raised by me', value: _mine, onChanged: (v) => apply(() => _mine = v)),
    ];
  }

  void _clear() {
    setState(() {
      _status = '';
      _category = '';
      _buyer = '';
      _mine = false;
      _project = '';
    });
    _refilter();
  }

  bool _enginePo(Json pr) {
    final e = pr['engine_approval'] is Map ? asJson(pr['engine_approval']) : null;
    return e != null && jStr(e, 'entity_type') == 'p2p_purchase_order' && jStr(e, 'status') == 'pending';
  }

  bool _canApprovePo(Json pr) {
    if (widget.contextKey != 'po-approval' || jStr(pr, 'status') != 'po_raised') return false;
    if (_enginePo(pr)) return jBool(asJson(pr['engine_approval']), 'can_decide');
    final pending = jStrings(pr, 'pending_po_approval_roles');
    return userPoRoles(pr).any(pending.contains);
  }

  bool _canRejectPo(Json pr) {
    if (widget.contextKey != 'po-approval' || jStr(pr, 'status') != 'po_raised') return false;
    if (_enginePo(pr)) return jBool(asJson(pr['engine_approval']), 'can_decide');
    return userPoRoles(pr).isNotEmpty || P2pAccess.isAdmin;
  }

  Future<void> _decidePo(Json pr, bool approve) async {
    final value = jNum(pr, 'po_value');
    final text = await promptDialog(
      context,
      title: approve ? 'Approve this PO?' : 'Reject this PO?',
      message: '${pr['p2p_number']}${value != null ? ' · ${money(value)}' : ''}\n'
          '${approve ? 'Your comment is recorded on the approval trail.' : 'The reason is sent to the purchaser and recorded on the approval trail.'}',
      label: approve ? 'Comment' : 'Reason for rejecting',
      confirmLabel: approve ? 'Approve' : 'Reject',
    );
    if (text == null || !mounted) return;
    final id = jInt(pr, 'id')!;
    final ok = await runAction(context, () async {
      if (_enginePo(pr)) {
        final reqId = jInt(asJson(pr['engine_approval']), 'request_id');
        await Api.post('/approvals/requests/$reqId/decide', data: {'decision': approve ? 'approve' : 'reject', 'comment': text});
      } else if (approve) {
        await Api.post('/p2p/requests/$id/approve-po', data: {'comment': text});
      } else {
        await Api.post('/p2p/requests/$id/reject', data: {'reason': text});
      }
    }, success: approve ? 'PO approved.' : 'PO rejected.');
    if (ok) _refetch();
  }

  Future<void> _open(Json pr) async {
    await Navigator.of(context)
        .push(MaterialPageRoute(builder: (_) => PrDetailScreen(prId: jInt(pr, 'id')!, contextKey: widget.contextKey)));
    _refetch();
  }

  Widget _poButtons(Json pr) => Wrap(spacing: 8, runSpacing: 6, children: [
        if (_canApprovePo(pr)) WebButton('Approve', small: true, onPressed: () => _decidePo(pr, true)),
        if (_canRejectPo(pr)) WebButton('Reject', small: true, kind: WebButtonKind.danger, onPressed: () => _decidePo(pr, false)),
      ]);

  /// Portal P2PRequestList table columns.
  List<WebColumn<Json>> _columns() {
    final showPo = widget.contextKey == 'po-approval';
    return [
      WebColumn<Json>('PR No.', cell: (pr) => jStr(pr, 'p2p_number'), width: 150, link: true, sortKey: 'p2p_number'),
      WebColumn<Json>('Created Date', cell: (pr) => fmtDate(pr['request_date']), width: 120, sortKey: 'request_date'),
      WebColumn<Json>('Project',
          cell: (pr) => jStr(pr, 'project_label') ?? jStr(pr, 'category_label') ?? jStr(pr, 'category_code'),
          flex: 2,
          minWidth: 180),
      WebColumn<Json>('Required By', cell: (pr) => fmtDate(pr['required_date']), width: 120, sortKey: 'required_date'),
      WebColumn<Json>('Priority', cell: (pr) => pr['priority'] == null ? null : priorityLabel(pr['priority']), width: 100),
      WebColumn<Json>('Status', cell: (pr) {
        final st = _listStatus(pr);
        return Align(alignment: Alignment.centerLeft, child: Pill(st.label, st.color));
      }, width: 180),
      if (showPo) WebColumn<Json>('PO Value', cell: (pr) => money(pr['po_value']), width: 140, numeric: true),
      if (showPo) WebColumn<Json>('', cell: _poButtons, width: 190),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final filtersActive = _activeCount > 0 || _search.isNotEmpty;
    final wide = !webNarrow(context);
    return ApiListView(
      key: _listKey,
      load: _load,
      header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        ...widget.top,
        if (widget.showChips)
          ChipStrip([
            CountChip('Requisitions', _stats.total,
                selected: _status.isEmpty, color: const Color(0xFF3B82F6), onTap: () => _toggleChip(null)),
            CountChip('Pending approval', _stats.pending,
                selected: _status == 'group:pending', color: const Color(0xFFEA580C), onTap: () => _toggleChip('pending')),
            CountChip('In progress', _stats.progress,
                selected: _status == 'group:progress', color: const Color(0xFFCA8A04), onTap: () => _toggleChip('progress')),
            CountChip('Closed', _stats.closed,
                selected: _status == 'group:closed', color: const Color(0xFF16A34A), onTap: () => _toggleChip('closed')),
          ]),
        if (widget.showFilters)
          ListToolbar(
            search: SearchField(hint: 'Search PR no., project, requester…', controller: _searchCtrl, onChanged: _onSearch),
            filter: FilterButton(active: _activeCount, onClear: _clear, builder: _filterFields),
            trailing: [
              // Wide windows sort by the PR No. column header.
              if (!wide)
                secondaryBtn('PR No. ${_sortAsc ? '↑' : '↓'}', () {
                  setState(() => _sortAsc = !_sortAsc);
                  _refilter();
                }),
            ],
          ),
      ]),
      emptyText: filtersActive
          ? (widget.showChips && _status.isNotEmpty
              ? 'No requisitions match the status filter in this tab. $tapWord the Requisitions count to show all.'
              : 'No requisitions match the search and filters — clear them to see all.')
          : widget.emptyLabel,
      columns: wide ? _columns() : null,
      onRowTap: (pr, reload) => _open(pr),
      itemBuilder: (ctx, pr, reload) {
        final st = _listStatus(pr);
        final showPo = widget.contextKey == 'po-approval';
        final canA = _canApprovePo(pr);
        final canR = _canRejectPo(pr);
        final sub = [
          if (jStr(pr, 'category_code') != 'ITM') jStr(pr, 'category_label') ?? jStr(pr, 'category_code'),
          st.note,
        ].whereType<String>().join(' · ');
        final card = RecordCard(
          code: jStr(pr, 'p2p_number'),
          title: jStr(pr, 'project_label') ?? jStr(pr, 'category_label') ?? jStr(pr, 'category_code') ?? 'Requisition',
          subtitle: sub.isEmpty ? null : sub,
          trailing: Padding(
              padding: const EdgeInsets.only(left: 8),
              child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 140), child: Pill(st.label, st.color))),
          meta: [
            if (pr['request_date'] != null) ('Created', fmtDate(pr['request_date'])),
            if (pr['required_date'] != null) ('Required By', fmtDate(pr['required_date'])),
            if (pr['priority'] != null) ('Priority', priorityLabel(pr['priority'])),
            if (jStr(pr, 'requested_by_name') != null) ('Requested by', '${pr['requested_by_name']}'),
            if (showPo && pr['po_value'] != null) ('PO Value', money(pr['po_value'])),
          ],
          onTap: () => _open(pr),
        );
        if (!canA && !canR) return card;
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          card,
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Align(alignment: Alignment.centerRight, child: _poButtons(pr)),
          ),
        ]);
      },
    );
  }
}

/// Natural sort for record numbers ("PR-2" before "PR-10").
int naturalCompare(String a, String b) {
  final re = RegExp(r'(\d+)|(\D+)');
  final ma = re.allMatches(a).toList();
  final mb = re.allMatches(b).toList();
  for (var i = 0; i < ma.length && i < mb.length; i++) {
    final x = ma[i].group(0)!;
    final y = mb[i].group(0)!;
    final nx = int.tryParse(x);
    final ny = int.tryParse(y);
    final c = nx != null && ny != null ? nx.compareTo(ny) : x.compareTo(y);
    if (c != 0) return c;
  }
  return ma.length.compareTo(mb.length);
}

/// Projects and their vehicles / lots (portal ProjectUnitPicker), value "projectId:elementId".
Future<List<Option<String>>> projectUnitOptions(String search) async {
  final rows = asList(await Api.get('/projects/units/lookup', query: {'q': search, 'include_projects': true}));
  return [
    for (final r in rows) Option('${r['project_id']}:${r['element_id'] ?? ''}', jStr(r, 'display') ?? '${r['project_id']}'),
  ];
}
