import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'hr_common.dart';

// Portal: app/dashboard/hr/attendance/page.tsx (Daily register, Employee
// month, Monthly summary, Import, Corrections, Biometric punches › All machine
// punches). Shift roster, unmatched machine User IDs, punch file import,
// payroll periods and time evaluation open in the portal.

const _sourceLabels = {'manual': 'HR', 'self': 'Self', 'regularization': 'Correction', 'leave': 'Leave', 'import': 'Import'};
const _markable = ['present', 'absent', 'half_day', 'on_duty', 'work_from_home', 'holiday', 'weekly_off'];

class HrAttendancePage extends StatefulWidget {
  const HrAttendancePage({super.key});

  @override
  State<HrAttendancePage> createState() => _HrAttendancePageState();
}

class _HrAttendancePageState extends State<HrAttendancePage> {
  int _tab = 0;
  int _rev = 0;
  Json? _lookups;
  int? _branch, _dept;
  DateTime _date = DateTime.now();
  String _statusF = '';
  final _selected = <int>{};
  int? _monthUser;
  String? _monthUserName;
  int _y = DateTime.now().year, _m = DateTime.now().month;
  String _regStatus = 'pending';
  String? _notice;
  DateTime _punchDay = DateTime.now();
  bool _onlyUnlinked = false;
  MultipartFile? _importFile;
  Json? _importResult;

  bool get _canMark => Perm.can('hr', 'attendance', 'edit');

  List<(String, String)> get _tabs => [
        ('register', 'Daily register'),
        ('month', 'Employee month'),
        ('summary', 'Monthly summary'),
        if (Perm.can('hr', 'attendance', 'import')) ('import', 'Import'),
        ('corrections', 'Corrections'),
        if (Perm.canFeature('hr', 'attendance', 'roster', 'view')) ('roster', 'Shift roster'),
        if (Perm.canFeature('hr', 'attendance', 'punches', 'import')) ('punches', 'Biometric punches'),
        if (Perm.canFeature('hr', 'attendance', 'periods', 'view')) ('periods', 'Payroll periods'),
      ];

  @override
  void initState() {
    super.initState();
    Api.get('/hr/attendance/lookups').then((l) {
      if (mounted) setState(() => _lookups = mapOf(l));
    }, onError: (Object e) {
      if (mounted) showMessage(context, 'Lists not loaded', 'Could not load plants and employees: ${ApiClient.describe(e)}', danger: true);
    });
  }

  void _refresh([String? msg]) => setState(() { _rev++; if (msg != null) _notice = msg; });

  /// Every HR record (with or without a portal login); value = profile_id.
  List<Option<int>> get _employeeOpts => hrRecordOptions(_lookups?['employees']);

  /// Plant / department filters behind one funnel button; [lead] sits on the
  /// left of the same row (date field, export…).
  Widget _filters({Widget? lead}) {
    String? nameOf(String key, int? id) {
      for (final r in rowsOf(_lookups?[key])) {
        if (asInt(r['id']) == id) return str(r['name']);
      }
      return null;
    }

    final on = [if (_branch != null) nameOf('branches', _branch), if (_dept != null) nameOf('departments', _dept)].whereType<String>();
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(crossAxisAlignment: lead == null ? CrossAxisAlignment.center : CrossAxisAlignment.end, children: [
        Expanded(child: lead != null ? Align(alignment: Alignment.centerLeft, child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 240), child: lead)) : Text(on.isEmpty ? 'All plants and departments' : on.join(' · '),
            maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, color: Brand.muted))),
        const SizedBox(width: 8),
        HrFilterButton(
          active: (_branch != null ? 1 : 0) + (_dept != null ? 1 : 0),
          apply: setState,
          onClear: () { _branch = null; _dept = null; },
          fields: (set) => [
            AppSelect<int>(
                label: 'Plant', hint: 'All plants', value: _branch,
                options: [for (final b in rowsOf(_lookups?['branches'])) Option(asInt(b['id']) ?? 0, str(b['name']))],
                onChanged: (o) => set(() { _branch = o?.value; _dept = null; })),
            AppSelect<int>(
                label: 'Department', hint: 'All departments', value: _dept,
                options: [
                  for (final d in rowsOf(_lookups?['departments']))
                    if (_branch == null || d['branch_id'] == null || d['branch_id'] == _branch) Option(asInt(d['id']) ?? 0, str(d['name'])),
                ],
                onChanged: (o) => set(() => _dept = o?.value)),
          ],
        ),
      ]),
    );
  }

  Future<void> _edit(int? profileId, String userName, Json day) async {
    if (profileId == null) return;
    if (!_canMark) return;
    final computed = day['computed'] == true;
    var status = !computed && _markable.contains(day['status']) ? str(day['status']) : 'present';
    String? inT = textOrNull(str(day['check_in_time']));
    String? outT = textOrNull(str(day['check_out_time']));
    final remarks = TextEditingController(text: str(day['remarks']));
    final id = asInt(day['id']);
    final ok = await showFormSheet(context,
        title: '$userName · ${fmtDate(day['date'])}',
        saveLabel: 'Save',
        builder: (ctx, setS) => [
              HintText(id != null ? 'Currently stored (${labelOf(_sourceLabels, day['source'])}).' : 'Nothing stored for this day yet.'),
              AppSelect<String>(label: 'Status', required: true, value: status, clearable: false,
                  options: [for (final s in _markable) Option(s, attLabels[s]!)], onChanged: (o) => setS(() => status = o?.value ?? status)),
              TimeField(label: 'Check-in', value: inT, onChanged: (v) => setS(() => inT = v)),
              TimeField(label: 'Check-out', value: outT, onChanged: (v) => setS(() => outT = v)),
              AppTextField(label: 'Remarks', controller: remarks),
              const HintText('Leave days can only be changed by cancelling the leave request.'),
              if (id != null && Perm.can('hr', 'attendance', 'delete'))
                Align(
                  alignment: Alignment.centerLeft,
                  child: LinkAction('Clear entry', () async {
                    final yes = await confirmDialog(context,
                        title: 'Clear this attendance entry?',
                        message: "$userName's entry for ${fmtDate(day['date'])} will be removed; the day then shows as not marked (or holiday / weekly off from the calendar).",
                        confirmLabel: 'Clear entry',
                        danger: true);
                    if (!yes || !ctx.mounted) return;
                    final done = await runAction(ctx, () => Api.delete('/hr/attendance/entries/$id'));
                    if (done && ctx.mounted) {
                      Navigator.pop(ctx, false);
                      _refresh('$userName: ${fmtDate(day['date'])} cleared.');
                    }
                  }, color: Brand.danger),
                ),
            ],
        onSave: () async {
          await Api.put('/hr/attendance/entries', data: {
            'profile_id': profileId, 'attendance_date': day['date'], 'status': status,
            'check_in': inT, 'check_out': outT, 'remarks': textOrNull(remarks.text),
          });
        });
    if (ok && mounted) _refresh('$userName: ${fmtDate(day['date'])} marked ${attLabels[status]}.');
  }

  Future<void> _bulk() async {
    var status = 'present';
    final n = _selected.length;
    Json? res;
    final ok = await showFormSheet(context,
        title: 'Mark $n employee(s)',
        saveLabel: 'Apply to $n',
        builder: (ctx, setS) => [
              AppSelect<String>(label: 'Mark as', value: status, clearable: false,
                  options: [for (final s in _markable) Option(s, attLabels[s]!)], onChanged: (o) => setS(() => status = o?.value ?? status)),
              HintText('For ${fmtDate(_date)}.'),
            ],
        onSave: () async {
          res = mapOf(await Api.put('/hr/attendance/register/bulk', data: {'attendance_date': apiDate(_date), 'profile_ids': _selected.toList(), 'status': status}));
        });
    if (!ok || res == null || !mounted) return;
    final skipped = rowsOf(res!['skipped']);
    _selected.clear();
    _refresh('${numTxt(toNum(res!['created']) + toNum(res!['updated']))} marked ${attLabels[status]} for ${fmtDate(_date)}.'
        '${skipped.isEmpty ? '' : ' Skipped ${skipped.length}: ${skipped.map((s) => '${s['employee_name'] ?? s['user_name'] ?? 'Employee'} — ${s['reason']}').join('; ')}'}');
  }

  Widget _register() => ApiLoader<Json>(
        key: ValueKey('reg_${_date}_${_branch}_${_dept}_$_rev'),
        load: () async => mapOf(await Api.get('/hr/attendance/register', query: {'date': apiDate(_date), 'branch_id': _branch, 'department_id': _dept})),
        builder: (ctx, reg, reload) {
          final rows = rowsOf(reg['items']).where((r) => _statusF.isEmpty || r['status'] == _statusF).toList();
          final counts = mapOf(reg['counts']);
          final allSel = rows.isNotEmpty && rows.every((r) => _selected.contains(asInt(r['profile_id'])));
          return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
            _head(),
            _filters(
                lead: DateField(label: 'Date', required: true, value: _date, onChanged: (d) { if (d != null) setState(() { _date = d; _selected.clear(); }); })),
            padded(ChipWrap(children: [
              StatChip('employees', toNum(reg['total']), active: _statusF.isEmpty, onTap: () => setState(() => _statusF = '')),
              for (final e in counts.entries)
                if (toNum(e.value) > 0)
                  StatChip(labelOf(attLabels, e.key), toNum(e.value), active: _statusF == e.key, color: hexColor(attHex[e.key] ?? '#64748B'),
                      onTap: () => setState(() => _statusF = _statusF == e.key ? '' : e.key)),
            ])),
            if (_selected.isNotEmpty && _canMark)
              padded(Wrap(spacing: 8, runSpacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
                Text('${_selected.length} selected', style: const TextStyle(fontWeight: FontWeight.w700)),
                headerButton('Mark as…', _bulk, icon: Icons.done_all_rounded),
                headerButton('Clear selection', () => setState(_selected.clear), primary: false),
              ])),
            if (_canMark && rows.isNotEmpty)
              Align(
                alignment: Alignment.centerLeft,
                child: Padding(
                  padding: EdgeInsets.zero,
                  child: LinkAction(allSel ? 'Unselect all' : 'Select all', () => setState(() {
                        if (allSel) {
                          _selected.clear();
                        } else {
                          _selected.addAll(rows.map((r) => asInt(r['profile_id'])).whereType<int>());
                        }
                      })),
                ),
              ),
            WebTable<Json>(
              rows: rows,
              emptyText: 'No employees match these filters.',
              onRowTap: _canMark ? (r) { if (r['source'] != 'leave') _edit(asInt(r['profile_id']), str(r['user_name']), r); } : null,
              columns: [
                if (_canMark)
                  WebColumn<Json>('', width: 48, cell: (r) => Checkbox(
                        value: _selected.contains(asInt(r['profile_id'])),
                        onChanged: asInt(r['profile_id']) == null
                            ? null
                            : (v) => setState(() => v == true ? _selected.add(asInt(r['profile_id'])!) : _selected.remove(asInt(r['profile_id']))),
                      )),
                WebColumn<Json>('Employee', minWidth: 200, flex: 2, cell: (r) {
                  final sub = hrRecordSub(r, [r['department_name'], r['branch_name']]);
                  return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
                    Text(str(r['user_name']), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Brand.heading)),
                    if (sub.isNotEmpty) Text(sub, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Brand.muted)),
                  ]);
                }),
                WebColumn<Json>('Shift', minWidth: 110, cell: (r) => r['shift_name']),
                WebColumn<Json>('Status', width: 130, cell: (r) => str(r['status']).isEmpty ? null : HrPill(labelOf(attLabels, r['status']), attHex[str(r['status'])] ?? '#64748B')),
                WebColumn<Json>('In', width: 120, cell: (r) => str(r['check_in_time']).isEmpty ? null : '${r['check_in_time']}${toNum(r['late_minutes']) > 0 ? ' (late ${numTxt(r['late_minutes'])}m)' : ''}'),
                WebColumn<Json>('Out', width: 90, cell: (r) => r['check_out_time']),
                WebColumn<Json>('Source', width: 120, cell: (r) => str(r['source']).isEmpty ? (r['computed'] == true ? 'Calendar' : null) : labelOf(_sourceLabels, r['source'])),
                WebColumn<Json>('Holiday', minWidth: 110, cell: (r) => r['holiday_name']),
              ],
            ),
          ]);
        },
      );

  Widget _month() => ListView(padding: const EdgeInsets.only(bottom: 24), children: [
        _head(),
        padded(AppSelect<int>(label: 'Pick an employee…', value: _monthUser, valueLabel: _monthUserName,
            loadOptions: (q) async => filterOptions(_employeeOpts, q),
            onChanged: (o) => setState(() { _monthUser = o?.value; _monthUserName = o?.label; }))),
        Center(child: MonthBar(year: _y, month: _m, onChanged: (y, m) => setState(() { _y = y; _m = m; }))),
        if (_monthUser == null)
          padded(HintText('Pick an employee to see their month. $tapWord any day to mark or correct it.'))
        else
          ApiLoader<Json>(
            key: ValueKey('m_${_monthUser}_${_y}_${_m}_$_rev'),
            load: () async => mapOf(await Api.get('/hr/attendance/month', query: {'profile_id': _monthUser, 'year': _y, 'month': _m})),
            builder: (ctx, d, reload) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              padded(Text(
                  '${d['user_name']}${str(d['employee_code']).isEmpty ? '' : ' (${d['employee_code']})'} · ${str(d['department_name']).isEmpty ? '—' : d['department_name']} · ${str(d['shift_name']).isEmpty ? 'no shift' : d['shift_name']}',
                  style: const TextStyle(fontWeight: FontWeight.w700))),
              padded(AttendanceLegend(counts: mapOf(d['counts']))),
              Padding(
                padding: EdgeInsets.zero,
                child: AttendanceCalendar(
                  year: _y, month: _m, days: rowsOf(d['days']),
                  onDayTap: (day) { if (_canMark && day['source'] != 'leave') _edit(asInt(d['profile_id']) ?? _monthUser, str(d['user_name']), day); },
                ),
              ),
            ]),
          ),
      ]);

  Widget _summary() => ApiLoader<Json>(
        key: ValueKey('s_${_y}_${_m}_${_branch}_${_dept}_$_rev'),
        load: () async => mapOf(await Api.get('/hr/attendance/summary', query: {'year': _y, 'month': _m, 'branch_id': _branch, 'department_id': _dept})),
        builder: (ctx, d, reload) {
          final rows = rowsOf(d['items']);
          return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
            _head(),
            Center(child: MonthBar(year: _y, month: _m, onChanged: (y, m) => setState(() { _y = y; _m = m; }))),
            _filters(),
            if (Perm.can('hr', 'attendance', 'export'))
              padded(Align(
                alignment: Alignment.centerLeft,
                child: headerButton('Export CSV', () => openApiFile(context, '/hr/attendance/summary/export', 'attendance_summary_${_y}_${_m.toString().padLeft(2, '0')}.csv',
                    query: {'year': _y, 'month': _m, 'branch_id': ?_branch, 'department_id': ?_dept}), primary: false),
              )),
            WebTable<Json>(
              rows: rows,
              emptyText: 'No employees match these filters.',
              onRowTap: (s) => setState(() { _monthUser = asInt(s['profile_id']); _monthUserName = personLabel(s['user_name'], s['employee_code']); _tab = 1; }),
              columns: [
                WebColumn<Json>('Employee', minWidth: 200, flex: 2, cell: (s) => joinNonEmpty([s['user_name'], hrRecordSub(s)])),
                WebColumn<Json>('Department', minWidth: 120, cell: (s) => s['department_name']),
                for (final c in const [('Present', 'present'), ('Half day', 'half_day'), ('Absent', 'absent'), ('Leave', 'on_leave'), ('On duty', 'on_duty'),
                    ('WFH', 'work_from_home'), ('Holiday', 'holiday'), ('Weekly off', 'weekly_off'), ('Not marked', 'unmarked'), ('Late', 'late_days')])
                  WebColumn<Json>(c.$1, width: 90, numeric: true, cell: (s) => numTxt(s[c.$2])),
                WebColumn<Json>('Present eq.', width: 110, numeric: true, cell: (s) => numTxt(s['present_equivalent'])),
              ],
            ),
            padded(HintText(
                '${monthNames[_m - 1]} $_y. “Present eq.” = present + on duty + WFH + half of half days — share it with ADP for payroll; salaries are not calculated here.')),
          ]);
        },
      );

  Future<void> _runImport(bool dryRun) async {
    final f = _importFile;
    if (f == null) {
      showMessage(context, 'No file chosen', 'Choose the CSV file to import first.', danger: true);
      return;
    }
    try {
      final res = mapOf(await Api.post('/hr/attendance/import', query: {'dry_run': dryRun}, data: FormData.fromMap({'file': f.clone()})));
      if (!mounted) return;
      setState(() {
        _importResult = res;
        if (!dryRun) {
          _notice = 'Imported ${res['created']} new and ${res['updated']} updated attendance rows'
              '${rowsOf(res['errors']).isNotEmpty ? '; ${rowsOf(res['errors']).length} row(s) were skipped — see below' : ''}.';
        }
      });
    } catch (e) {
      if (mounted) showMessage(context, 'Import failed', ApiClient.describe(e), danger: true);
    }
  }

  Widget _import() => ListView(padding: const EdgeInsets.only(bottom: 24), children: [
        _head(),
        DetailSection('Import attendance from CSV', children: [
          const HintText('Download the template, fill one row per employee per day, then check it (dry run) before importing.'),
          const SizedBox(height: 8),
          Wrap(spacing: 8, runSpacing: 8, children: [
            headerButton('Download template', () => openApiFile(context, '/hr/attendance/import/template', 'attendance_import_template.csv'), primary: false),
            headerButton('Choose CSV', () async {
              final f = await Files.pickFile(extensions: ['csv']);
              if (f != null) setState(() { _importFile = f; _importResult = null; });
            }, primary: false),
          ]),
          if (_importFile != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text('File: ${_importFile!.filename}')),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            headerButton('Check (dry run)', () => _runImport(true), primary: false),
            headerButton('Import', () => _runImport(false), icon: Icons.upload_rounded),
          ]),
        ]),
        if (_importResult != null)
          DetailSection('Result', children: [
            Text('Created ${_importResult!['created']} · updated ${_importResult!['updated']}'),
            for (final e in rowsOf(_importResult!['errors']))
              Text('Row ${e['row']} · ${str(e['employee'])} — ${str(e['problem'] ?? e['error'] ?? e['message'])}', style: const TextStyle(color: Brand.danger, fontSize: 13)),
          ]),
      ]);

  Future<void> _decideReg(String kind, Json r) async {
    final v = await promptDialog(context,
        title: '${kind == 'approve' ? 'Approve' : 'Reject'} ${r['request_no']}?',
        message: '${r['user_name']} · ${fmtDate(r['attendance_date'])} → ${labelOf(attLabels, r['requested_status'])}.${kind == 'reject' ? ' A reason is required.' : ''}',
        label: kind == 'reject' ? 'Reason' : 'Remarks (optional)',
        required: kind == 'reject',
        confirmLabel: kind == 'approve' ? 'Approve' : 'Reject');
    if (v == null || !mounted) return;
    final ok = await runAction(context, () => Api.post('/hr/attendance/regularizations/${r['id']}/$kind', data: {'remarks': textOrNull(v)}));
    if (ok && mounted) _refresh('${r['request_no']} ${kind == 'approve' ? 'approved' : 'rejected'}.');
  }

  Widget _corrections() => ApiListView(
        key: ValueKey('c_${_regStatus}_$_rev'),
        load: (_, _) => Api.list('/hr/attendance/regularizations', query: {'status': _regStatus}),
        emptyText: 'No correction requests with this status.',
        header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _head(),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: SegmentPills(
              labels: ['All', ...requestStatusLabels.values],
              index: _regStatus.isEmpty ? 0 : requestStatusLabels.keys.toList().indexOf(_regStatus) + 1,
              onChanged: (i) => setState(() => _regStatus = i == 0 ? '' : requestStatusLabels.keys.elementAt(i - 1)),
            ),
          ),
        ]),
        columns: [
          WebColumn<Json>('Request', cell: (r) => r['request_no'], link: true, width: 130),
          WebColumn<Json>('Employee', minWidth: 160, cell: (r) => joinNonEmpty([r['employee_name'] ?? r['user_name'],
              if (str(r['entered_by_name']).isNotEmpty) 'Entered by ${r['entered_by_name']}'])),
          WebColumn<Json>('Date', width: 110, cell: (r) => fmtDate(r['attendance_date'])),
          WebColumn<Json>('Currently', width: 120, cell: (r) => str(r['current_status']).isEmpty ? 'Not marked' : labelOf(attLabels, r['current_status'])),
          WebColumn<Json>('Asked for', width: 120, cell: (r) => labelOf(attLabels, r['requested_status'])),
          WebColumn<Json>('Times', width: 120, cell: (r) => '${str(r['check_in_time']).isEmpty ? '--' : r['check_in_time']} – ${str(r['check_out_time']).isEmpty ? '--' : r['check_out_time']}'),
          WebColumn<Json>('Reason', minWidth: 160, cell: (r) => r['reason']),
          WebColumn<Json>('Status', width: 110, cell: (r) => statusPill(r['status'], requestStatusLabels, requestStatusHex)),
          WebColumn<Json>('', width: 170, cell: (r) => r['can_decide'] == true
              ? Wrap(spacing: 6, children: [
                  WebButton('Approve', small: true, kind: WebButtonKind.primary, onPressed: () => _decideReg('approve', r)),
                  WebButton('Reject', small: true, kind: WebButtonKind.danger, onPressed: () => _decideReg('reject', r)),
                ])
              : const SizedBox.shrink()),
        ],
      );

  /// Biometric punches › All machine punches (portal MachinePunchesList):
  /// every punch the machines sent for one day, linked to an employee or not.
  Widget _punches() => ApiLoader<Json>(
        key: ValueKey('p_${apiDate(_punchDay)}_$_rev'),
        load: () async => mapOf(await Api.get('/hr/biometric/punches', query: {'date': apiDate(_punchDay)})),
        builder: (ctx, d, reload) {
          final all = rowsOf(d['items']);
          final rows = all.where((r) => !_onlyUnlinked || r['employee'] == null).toList();
          final notLinked = toNum(d['not_linked']);
          return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
            _head(),
            const BlockTitle('All machine punches'),
            padded(const HintText(
                "Every punch the biometric machines sent for the chosen day, as recorded on the machine. A punch counts in attendance only when its User ID is an employee's Attendance ID for that machine.")),
            padded(Align(alignment: Alignment.centerLeft, child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 240), child: DateField(
                label: 'Date',
                required: true,
                value: _punchDay,
                lastDate: DateTime.now(),
                onChanged: (v) {
                  if (v != null) setState(() { _punchDay = v; _onlyUnlinked = false; });
                })))),
            padded(ChipWrap(children: [
              StatChip('All', toNum(d['total']), active: !_onlyUnlinked, onTap: () => setState(() => _onlyUnlinked = false)),
              if (notLinked > 0)
                StatChip('Not linked to an employee', notLinked,
                    active: _onlyUnlinked, color: Brand.danger, onTap: () => setState(() => _onlyUnlinked = !_onlyUnlinked)),
            ])),
            WebTable<Json>(
              rows: rows,
              emptyText: 'No punches arrived from a machine for this day.',
              columns: [
                WebColumn<Json>('Time', width: 90, cell: (r) => r['time']),
                WebColumn<Json>('Employee', minWidth: 200, flex: 2, cell: (r) => r['employee'] is Map
                    ? '${mapOf(r['employee'])['name']}${str(mapOf(r['employee'])['employee_code']).isEmpty ? '' : ' · ${mapOf(r['employee'])['employee_code']}'}'
                    : 'Not linked — no employee has Attendance ID ${r['code']} on this machine'),
                WebColumn<Json>('User ID on machine', width: 140, cell: (r) => r['code']),
                WebColumn<Json>('Name on machine', minWidth: 140, cell: (r) => r['name_on_machine']),
                WebColumn<Json>('Machine', minWidth: 130, cell: (r) => r['machine_name']),
                WebColumn<Json>('State', width: 100, cell: (r) => str(r['state']).isEmpty ? null : HrPill(str(r['state']), '#2563EB')),
                WebColumn<Json>('Verified by', width: 110, cell: (r) => r['verified_by']),
              ],
            ),
            padded(Padding(
              padding: const EdgeInsets.only(top: 8),
              child: LinkAction('Unmatched User IDs, re-read stored punches and punch file import →',
                  () => openPortal(context, '/dashboard/hr/attendance')),
            )),
          ]);
        },
      );

  Widget _head() => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        const PageHeader('Attendance',
            eyebrow: 'HR & Administration',
            subtitle: 'Mark and correct attendance, import biometric exports and pull the monthly summary. Dashed / lighter days are worked out from the calendar — nothing is stored for those days.'),
        SubTabs(labels: [for (final t in _tabs) t.$2], index: _tab, onChanged: (i) => setState(() => _tab = i)),
        if (_notice != null) padded(NoticeBanner(_notice!)),
        if (Perm.canFeature('hr', 'attendance', 'time_evaluation', 'view'))
          Align(
            alignment: Alignment.centerLeft,
            child: LinkAction('Time evaluation & overtime (worked hours, OT approvals, ADP export) →',
                () => openPortal(context, '/dashboard/hr/attendance/time-evaluation')),
          ),
      ]);

  @override
  Widget build(BuildContext context) {
    final tabs = _tabs;
    if (_tab >= tabs.length) _tab = 0;
    switch (tabs[_tab].$1) {
      case 'month':
        return _month();
      case 'summary':
        return _summary();
      case 'import':
        return _import();
      case 'corrections':
        return _corrections();
      case 'punches':
        return _punches();
      case 'roster':
      case 'periods':
        return ListView(children: [
          _head(),
          PortalOnlyCard(
            title: tabs[_tab].$2,
            message: 'The ${tabs[_tab].$2.toLowerCase()} is a wide grid / file workflow kept on the web portal. Open it in the portal to work on it.',
            path: '/dashboard/hr/attendance',
          ),
        ]);
      default:
        return _register();
    }
  }
}