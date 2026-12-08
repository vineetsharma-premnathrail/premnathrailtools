import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'hr_common.dart';
import 'leave.dart';

// Portal: app/dashboard/hr/leave/page.tsx (Requests / Balances, apply on
// behalf, allot year, adjust balance)

class HrLeavePage extends StatefulWidget {
  const HrLeavePage({super.key});

  @override
  State<HrLeavePage> createState() => _HrLeavePageState();
}

class _HrLeavePageState extends State<HrLeavePage> {
  int _tab = 0;
  int _rev = 0;
  String _status = '';
  int? _type;
  DateTime? _from, _to;
  int _year = DateTime.now().year;
  int? _balType;
  List<Json> _types = [];
  List<Option<int>> _employees = [];

  /// profile_id → has a working portal login (from attendance lookups). False
  /// for no login or a deactivated account (missing login_active = active):
  /// HR then enters the leave for them.
  Map<int, bool> _hasLogin = {};
  String? _notice;

  bool get _canAllot => Perm.canFeature('hr', 'leave', 'balance_admin', 'create');
  bool get _canAdjust => Perm.canFeature('hr', 'leave', 'balance_admin', 'edit');

  @override
  void initState() {
    super.initState();
    _setup();
  }

  Future<void> _setup() async {
    try {
      final t = (await Api.list('/hr/leave/types', query: {'include_inactive': true})).rows;
      final l = mapOf(await Api.get('/hr/attendance/lookups'));
      if (!mounted) return;
      setState(() {
        _types = t;
        _employees = hrRecordOptions(l['employees']);
        _hasLogin = {
          for (final e in rowsOf(l['employees']))
            if (asInt(e['profile_id']) != null) asInt(e['profile_id'])!: e['has_login'] != false && e['login_active'] != false,
        };
      });
    } catch (e) {
      if (mounted) setState(() => _notice = null);
      if (mounted) showMessage(context, 'Leave setup not loaded', 'Could not load leave setup: ${ApiClient.describe(e)}', danger: true);
    }
  }

  List<Json> get _active => _types.where((t) => t['is_active'] != false).toList();
  void _refresh(String msg) => setState(() { _notice = msg; _rev++; });

  /// HR picks an HR record. With a portal login: a request on their behalf
  /// that goes to their approver. Without a login: leave entered for them,
  /// saved approved at once (POST /hr/leave/requests/for-employee).
  Future<void> _applyOnBehalf() async {
    int? pid;
    String? name;
    final picked = await showFormSheet(context,
        title: 'Leave for an employee',
        saveLabel: 'Next',
        builder: (ctx, setS) => [
              const HintText('Pick the employee. For someone with a portal login the request still goes to their reporting manager for approval; '
                  'for someone without a login (No login) or whose account is deactivated, the leave is saved as approved at once.'),
              AppSelect<int>(label: 'Employee', required: true, value: pid, valueLabel: name,
                  loadOptions: (q) async => filterOptions(_employees, q), onChanged: (o) => setS(() { pid = o?.value; name = o?.label; })),
            ],
        onSave: () async {
          if (pid == null) throw 'Pick the employee.';
        });
    if (!picked || pid == null || !mounted) return;
    final noLogin = _hasLogin[pid] == false;
    final no = await showLeaveApplyForm(context, types: _active, profileId: pid, enterApproved: noLogin,
        title: noLogin ? 'Enter leave for ${name ?? 'employee'}' : 'Apply leave on behalf');
    if (no != null && mounted) {
      _refresh(noLogin
          ? '$no was saved as approved for ${name ?? 'the employee'}; the balance and attendance are updated and their supervisor is told.'
          : "$no was submitted and sent to the employee's approver.");
    }
  }

  Future<void> _decide(String kind, Json r) async {
    final v = await promptDialog(context,
        title: '${kind == 'approve' ? 'Approve' : kind == 'reject' ? 'Reject' : 'Cancel'} ${r['request_no']}?',
        message: '${r['user_name']} · ${r['leave_type_name']} · ${numTxt(r['days'])} day(s) from ${fmtDate(r['from_date'])}.'
            '${kind == 'reject' ? ' A reason is required.' : kind == 'cancel' ? ' Approved days go back to the balance.' : ''}',
        label: kind == 'reject' ? 'Reason for rejecting' : 'Remarks (optional)',
        required: kind == 'reject',
        confirmLabel: kind == 'approve' ? 'Approve' : kind == 'reject' ? 'Reject' : 'Cancel leave');
    if (v == null || !mounted) return;
    final ok = await runAction(context, () => Api.post('/hr/leave/requests/${r['id']}/$kind', data: {'remarks': textOrNull(v)}));
    if (ok && mounted) _refresh('${r['request_no']} ${kind == 'approve' ? 'approved' : kind == 'reject' ? 'rejected' : 'cancelled'}. ${r['user_name']} has been notified.');
  }

  Future<void> _allot() async {
    var year = _year;
    final picked = <int>{};
    var prorate = true;
    Json? result;
    final ok = await showFormSheet(context,
        title: 'Allot annual leave',
        saveLabel: 'Allot',
        builder: (ctx, setS) => [
              const HintText("Sets each active employee's allotted days to the type's annual quota and brings forward carry-forward balances."),
              AppSelect<int>(label: 'Year', value: year, clearable: false, options: yearOptions(back: 1), onChanged: (o) => setS(() => year = o?.value ?? year)),
              CheckField(label: 'Pro-rate for employees who join during the year', value: prorate, onChanged: (v) => setS(() => prorate = v)),
              const Caps('Leave Types — none ticked = all active'),
              Wrap(spacing: 6, runSpacing: 6, children: [
                for (final t in _active)
                  TogglePill(
                    label: Text('${t['code']} · ${t['is_paid'] == false ? 'unpaid' : '${numTxt(t['annual_quota'])}/yr'}${t['carry_forward'] == true ? ' · carry ≤ ${numTxt(t['max_carry_forward'])}' : ''}'),
                    selected: picked.contains(asInt(t['id'])),
                    onSelected: (on) => setS(() => on ? picked.add(asInt(t['id'])!) : picked.remove(asInt(t['id']))),
                  ),
              ]),
              const HintText('Safe to run again — manual adjustments and days already used are never touched. Types with a quota of 0 and nothing to carry are skipped.'),
            ],
        onSave: () async {
          result = mapOf(await Api.post('/hr/leave/balances/allot',
              data: {'year': year, 'leave_type_ids': picked.isEmpty ? null : picked.toList(), 'prorate_joiners': prorate}));
        });
    if (!ok || result == null || !mounted) return;
    final r = result!;
    setState(() => _year = year);
    _refresh('${r['year']} leave (${(r['leave_types'] is List ? r['leave_types'] as List : const []).join(', ')}) for ${r['employees']} active employees: '
        '${r['created']} new balance rows, ${r['updated']} updated, ${r['unchanged']} already up to date'
        '${toNum(r['skipped_gender']) > 0 ? ', ${r['skipped_gender']} skipped (gender-restricted type)' : ''}'
        '${toNum(r['skipped_not_joined']) > 0 ? ', ${r['skipped_not_joined']} skipped (joining date after ${r['year']})' : ''}.');
  }

  Future<void> _adjust([Json? b]) async {
    int? pid = asInt(b?['profile_id']);
    int? typeId = asInt(b?['leave_type_id']) ?? (_active.isEmpty ? null : asInt(_active.first['id']));
    final year = asInt(b?['year']) ?? _year;
    final delta = TextEditingController();
    final reason = TextEditingController();
    Json? res;
    final ok = await showFormSheet(context,
        title: 'Adjust leave balance',
        saveLabel: 'Save adjustment',
        builder: (ctx, setS) => [
              HintText(b != null
                  ? '${b['user_name']} · ${b['leave_type_name']} · ${b['year']} (available ${numTxt(b['available'])})'
                  : "Add or take away days on one employee's balance."),
              AppSelect<int>(label: 'Employee', required: true, value: pid, valueLabel: str(b?['user_name']),
                  loadOptions: (q) async => filterOptions(_employees, q), onChanged: (o) => setS(() => pid = o?.value)),
              AppSelect<int>(label: 'Leave type', required: true, value: typeId,
                  options: [for (final t in _active) Option(asInt(t['id']) ?? 0, '${t['name']} (${t['code']})')], onChanged: (o) => setS(() => typeId = o?.value)),
              AppTextField(label: 'Days (+ add / − deduct)', controller: delta, required: true, keyboardType: const TextInputType.numberWithOptions(decimal: true, signed: true), hint: 'e.g. 1 or -0.5'),
              AppTextField(label: 'Reason', controller: reason, required: true, hint: 'e.g. Comp-off for Sunday dispatch work'),
            ],
        onSave: () async {
          final p = <String>[];
          if (pid == null) p.add('Pick the employee.');
          if (typeId == null) p.add('Pick the leave type.');
          final d = num.tryParse(delta.text.trim());
          if (d == null || d == 0) {
            p.add('Enter the days to add (e.g. 2) or deduct (e.g. -1.5).');
          } else if ((d * 2) % 1 != 0) {
            p.add('Adjust in steps of 0.5 day.');
          }
          if (reason.text.trim().length < 3) p.add('Give a reason — it is kept in the audit log and shown to the employee.');
          if (p.isNotEmpty) throw p.join(' ');
          res = mapOf(await Api.post('/hr/leave/balances/adjust',
              data: {'profile_id': pid, 'leave_type_id': typeId, 'year': year, 'delta': d, 'reason': reason.text.trim()}));
        });
    if (ok && res != null && mounted) _refresh("${res!['user_name']}'s ${res!['leave_type_name']} for ${res!['year']} is now ${numTxt(res!['available'])} days.");
  }

  Widget _two(String a, String b) => Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
        Text(a, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Brand.heading)),
        if (b.isNotEmpty) Text(b, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Brand.muted)),
      ]);

  @override
  Widget build(BuildContext context) {
    final header = Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      PageHeader('Leave', eyebrow: 'HR & Administration', subtitle: 'All leave requests and employee leave balances.', actions: [
        if (_tab == 0 && Perm.can('hr', 'leave', 'create')) headerButton('+ Leave for employee', _applyOnBehalf),
        if (_tab == 1 && _canAdjust) headerButton('Adjust balance', () => _adjust(), primary: false),
        if (_tab == 1 && _canAllot) headerButton('Allot year', _allot, icon: Icons.event_available_rounded),
      ]),
      SubTabs(labels: const ['Requests', 'Balances'], index: _tab, onChanged: (i) => setState(() => _tab = i)),
      if (_notice != null) padded(NoticeBanner(_notice!)),
    ]);
    final typeOpts = [for (final t in _types) Option(asInt(t['id']) ?? 0, str(t['name']))];
    final thisYear = DateTime.now().year;
    if (_tab == 1) {
      return ApiListView(
        key: ValueKey('bal_${_year}_${_balType}_$_rev'),
        searchHint: 'Search employee…',
        load: (_, q) => Api.list('/hr/leave/balances', query: {'year': _year, 'leave_type_id': _balType, 'search': q}),
        emptyText: 'No balances for $_year yet. Use “Allot year” to give every active employee their annual quota.',
        header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          header,
          padded(Align(
            alignment: Alignment.centerLeft,
            child: HrFilterButton(
              active: (_year != thisYear ? 1 : 0) + (_balType != null ? 1 : 0),
              apply: setState,
              onClear: () {
                _year = thisYear;
                _balType = null;
              },
              fields: (set) => [
                AppSelect<int>(label: 'Year', value: _year, clearable: false, options: yearOptions(), onChanged: (o) => set(() => _year = o?.value ?? _year)),
                AppSelect<int>(label: 'Leave type', hint: 'All leave types', value: _balType, options: typeOpts, onChanged: (o) => set(() => _balType = o?.value)),
              ],
            ),
          )),
        ]),
        columns: [
          WebColumn<Json>('Employee', minWidth: 200, flex: 2, cell: (b) => _two(str(b['user_name'] ?? b['employee_name']), hrRecordSub(b, [b['department_name']]))),
          WebColumn<Json>('Leave type', minWidth: 140, cell: (b) => '${b['leave_type_name']} ${str(b['leave_type_code'])}'),
          WebColumn<Json>('Carried', width: 90, numeric: true, cell: (b) => numTxt(b['opening'])),
          WebColumn<Json>('Allotted', width: 90, numeric: true, cell: (b) => numTxt(b['allotted'])),
          WebColumn<Json>('Adjusted', width: 90, numeric: true, cell: (b) => '${toNum(b['adjusted']) > 0 ? '+' : ''}${numTxt(b['adjusted'])}'),
          WebColumn<Json>('Used', width: 80, numeric: true, cell: (b) => numTxt(b['used'])),
          WebColumn<Json>('Pending', width: 90, numeric: true, cell: (b) => numTxt(b['pending'])),
          WebColumn<Json>('Available', width: 100, numeric: true, cell: (b) => b['is_paid'] == false ? null : numTxt(b['available'])),
        ],
        onRowTap: _canAdjust ? (b, reload) => _adjust(b) : null,
      );
    }
    return ApiListView(
      key: ValueKey('req_${_status}_${_type}_${_from}_${_to}_$_rev'),
      searchHint: 'Search employee or request no…',
      load: (_, q) => Api.list('/hr/leave/requests', query: {
        'limit': 2000, 'status': _status, 'leave_type_id': _type, 'search': q, 'date_from': isoOrNull(_from), 'date_to': isoOrNull(_to),
      }),
      emptyText: 'No leave requests match these filters.',
      header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        header,
        padded(Align(
          alignment: Alignment.centerLeft,
          child: HrFilterButton(
            active: [_type, _from, _to].where((v) => v != null).length + (_status.isEmpty ? 0 : 1),
            apply: setState,
            onClear: () {
              _status = '';
              _type = null;
              _from = null;
              _to = null;
            },
            fields: (set) => [
              AppSelect<String>(label: 'Status', hint: 'All statuses', value: _status.isEmpty ? null : _status,
                  options: optionsOf(requestStatusLabels), onChanged: (o) => set(() => _status = o?.value ?? '')),
              AppSelect<int>(label: 'Leave type', hint: 'All leave types', value: _type, options: typeOpts, onChanged: (o) => set(() => _type = o?.value)),
              DateField(label: 'From', value: _from, onChanged: (d) => set(() => _from = d)),
              DateField(label: 'To', value: _to, onChanged: (d) => set(() => _to = d)),
            ],
          ),
        )),
      ]),
      columns: [
        WebColumn<Json>('Request', width: 130, cell: (r) => _two(str(r['request_no']), fmtDate(r['created_at']))),
        WebColumn<Json>('Employee', minWidth: 180, cell: (r) => _two(str(r['employee_name'] ?? r['user_name']),
            joinNonEmpty([hrRecordSub(r, [r['department_name']]), if (str(r['entered_by_name']).isNotEmpty) 'Entered by ${r['entered_by_name']}']))),
        WebColumn<Json>('Leave', minWidth: 150, cell: (r) => _two(str(r['leave_type_name']), str(r['reason']))),
        WebColumn<Json>('Dates', minWidth: 150, cell: (r) => leaveDates(r)),
        WebColumn<Json>('Days', width: 70, numeric: true, cell: (r) => numTxt(r['days'])),
        WebColumn<Json>('Status', width: 110, cell: (r) => statusPill(r['status'], requestStatusLabels, requestStatusHex)),
        WebColumn<Json>('Approver / decision', minWidth: 170, cell: (r) =>
            '${r['status'] == 'pending' ? (str(r['approver_name']).isEmpty ? 'HR (no manager)' : r['approver_name']) : (str(r['decided_by_name']).isEmpty ? '—' : r['decided_by_name'])}'
            '${str(r['decision_remarks']).isEmpty ? '' : ' “${r['decision_remarks']}”'}'),
        WebColumn<Json>('', minWidth: 200, cell: (r) => Wrap(spacing: 6, runSpacing: 4, children: [
              if (str(r['attachment_path']).isNotEmpty)
                WebButton('File', small: true, onPressed: () => openApiFile(context, '/hr/leave/requests/${r['id']}/attachment', '${r['request_no']}_attachment')),
              if (r['can_decide'] == true) WebButton('Approve', small: true, kind: WebButtonKind.primary, onPressed: () => _decide('approve', r)),
              if (r['can_decide'] == true) WebButton('Reject', small: true, kind: WebButtonKind.danger, onPressed: () => _decide('reject', r)),
              if (r['can_cancel'] == true) WebButton('Cancel', small: true, onPressed: () => _decide('cancel', r)),
            ])),
      ],
    );
  }
}