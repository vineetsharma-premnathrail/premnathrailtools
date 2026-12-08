import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'hr_common.dart';

// Portal: app/dashboard/hr/me/travel/page.tsx, app/dashboard/hr/travel/page.tsx,
// components/hr/admin/TravelDialogs.tsx (form with times + documents,
// TravelDetailDialog, TravelFiles). Expense claims left HR (old claims are
// under Finance), so travel has no "Claim expenses" step any more.

const travelDocTypeLabels = {
  'ticket': 'Ticket',
  'booking': 'Hotel / cab booking',
  'approval_letter': 'Approval letter',
  'itinerary': 'Itinerary',
  'visa': 'Visa / permit',
  'other': 'Other',
};
const _maxFileMb = 10;

/// 'HH:MM:SS' or 'HH:MM' -> 'HH:MM' ('' when empty).
String _hm(Object? t) {
  final s = str(t);
  return s.length >= 5 ? s.substring(0, 5) : s;
}

/// '05-12-2026, 09:30' - the date plus the time when one was given.
String travelWhen(Object? date, Object? time) {
  if (str(date).isEmpty) return '—';
  return _hm(time).isEmpty ? fmtDate(date) : '${fmtDate(date)}, ${_hm(time)}';
}

/// Departure – return, with times.
String travelDates(Json t) =>
    '${travelWhen(t['depart_date'], t['depart_time'])}${str(t['return_date']).isEmpty ? '' : ' – ${travelWhen(t['return_date'], t['return_time'])}'}';

String _size(Object? bytes) {
  final b = toNum(bytes);
  if (b <= 0) return '';
  if (b < 1024 * 1024) return '${(b / 1024).toStringAsFixed(0)} KB';
  return '${(b / 1024 / 1024).toStringAsFixed(1)} MB';
}

/// Files over the size limit, as plain messages (checked before upload).
List<String> _oversize(List<MultipartFile> files) => [
      for (final f in files)
        if (f.length > _maxFileMb * 1024 * 1024)
          '${f.filename} is ${(f.length / 1024 / 1024).toStringAsFixed(1)} MB; each file can be at most $_maxFileMb MB. '
              'Compress it or scan it at a lower resolution.',
    ];

Future<Json> _upload(int id, List<MultipartFile> files, String docType) async => mapOf(await Api.post(
      '/hr/travel/$id/attachments',
      data: FormData.fromMap({'files': [for (final f in files) f.clone()], 'doc_type': docType}),
    ));

/// New / edit travel request. Returns the saved request or null. [onNote]
/// gets a message when the request was saved but its files were not attached.
Future<Json?> showTravelForm(BuildContext context, {Json? request, void Function(String note)? onNote}) async {
  final r = request;
  final purpose = TextEditingController(text: str(r?['purpose']));
  final fromCity = TextEditingController(text: str(r?['from_city']));
  final toCity = TextEditingController(text: str(r?['to_city']));
  DateTime? depart = dateOf(r?['depart_date']);
  DateTime? ret = dateOf(r?['return_date']);
  String? departTime = textOrNull(_hm(r?['depart_time']));
  String? returnTime = textOrNull(_hm(r?['return_time']));
  var mode = str(r?['travel_mode']).isEmpty ? 'train' : str(r?['travel_mode']);
  var stay = r?['accommodation_required'] == true;
  final cost = TextEditingController(text: r?['estimated_cost'] == null ? '' : numTxt(r?['estimated_cost']));
  final advance = TextEditingController(text: toNum(r?['advance_required']) > 0 ? numTxt(r?['advance_required']) : '');
  final project = TextEditingController(text: str(r?['project_reference']));
  var docType = 'ticket';
  final files = <MultipartFile>[];
  Json? saved;
  final ok = await showFormSheet(
    context,
    title: r != null ? 'Edit ${r['request_no']}' : 'New travel request',
    saveLabel: r != null ? 'Save changes' : 'Submit',
    builder: (ctx, setS) => [
      HintText(r != null
          ? '${r['from_city']} → ${r['to_city']} — changes go to the approver.'
          : 'Goes to your reporting manager for approval (or to HR if you have no manager set).'),
      AppTextField(label: 'Purpose', controller: purpose, required: true, maxLines: 2, hint: 'Customer site visit, vendor audit, training…'),
      AppTextField(label: 'From', controller: fromCity, required: true),
      AppTextField(label: 'To', controller: toCity, required: true),
      DateField(label: 'Departure date', required: true, value: depart, onChanged: (d) => setS(() => depart = d)),
      TimeField(label: 'Departure time', value: departTime, onChanged: (v) => setS(() => departTime = v)),
      DateField(label: 'Return date', value: ret, onChanged: (d) => setS(() => ret = d)),
      TimeField(label: 'Return time', value: returnTime, onChanged: (v) => setS(() => returnTime = v)),
      AppSelect<String>(
          label: 'Mode', value: mode, clearable: false, options: optionsOf(travelModeLabels), onChanged: (o) => setS(() => mode = o?.value ?? mode)),
      CheckField(label: 'Accommodation required', value: stay, onChanged: (v) => setS(() => stay = v)),
      AppTextField(label: 'Estimated cost (₹)', controller: cost, keyboardType: AppTextField.number),
      AppTextField(label: 'Advance needed (₹)', controller: advance, keyboardType: AppTextField.number, hint: '0'),
      AppTextField(label: 'Project / reference', controller: project),
      if (r == null) ...[
        const Text('Documents (optional)', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: Brand.heading)),
        const HintText('Tickets, bookings or an approval letter. You can also add files later from the request.'),
        AppSelect<String>(
            label: 'Document type', value: docType, clearable: false, options: optionsOf(travelDocTypeLabels),
            onChanged: (o) => setS(() => docType = o?.value ?? docType)),
        Align(
          alignment: Alignment.centerLeft,
          child: headerButton('Choose files (up to $_maxFileMb MB each)', () async {
            final picked = await Files.pickFiles();
            if (picked.isNotEmpty) setS(() => files.addAll(picked));
          }, primary: false),
        ),
        for (var i = 0; i < files.length; i++)
          Row(children: [
            Expanded(
              child: Text('${files[i].filename} · ${_size(files[i].length)}',
                  maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13)),
            ),
            IconButton(
              tooltip: 'Remove ${files[i].filename}',
              icon: const Icon(Icons.close_rounded, size: 20, color: Brand.danger),
              onPressed: () => setS(() => files.removeAt(i)),
            ),
          ]),
      ],
    ],
    onSave: () async {
      final p = <String>[];
      if (purpose.text.trim().isEmpty) p.add('Describe the purpose of the trip.');
      if (fromCity.text.trim().isEmpty) p.add('Enter the city you are travelling from.');
      if (toCity.text.trim().isEmpty) p.add('Enter the destination city.');
      if (depart == null) p.add('Pick the departure date.');
      if (depart != null && ret != null && ret!.isBefore(depart!)) p.add('Return date cannot be before the departure date.');
      if ((returnTime ?? '').isNotEmpty && ret == null) p.add('Pick the return date for the return time, or clear the return time.');
      if (depart != null && ret != null && apiDate(depart!) == apiDate(ret!) && (departTime ?? '').isNotEmpty &&
          (returnTime ?? '').isNotEmpty && returnTime!.compareTo(departTime!) <= 0) {
        p.add('On a same-day trip the return time must be after the departure time.');
      }
      p.addAll(_oversize(files));
      if (p.isNotEmpty) throw p.join(' ');
      final payload = {
        'purpose': purpose.text.trim(), 'from_city': fromCity.text.trim(), 'to_city': toCity.text.trim(),
        'depart_date': apiDate(depart!), 'depart_time': departTime, 'return_date': isoOrNull(ret), 'return_time': returnTime,
        'travel_mode': mode, 'accommodation_required': stay,
        'advance_required': advance.text.trim().isEmpty ? '0' : advance.text.trim(),
        'estimated_cost': textOrNull(cost.text), 'project_reference': textOrNull(project.text),
      };
      saved = mapOf(r != null ? await Api.patch('/hr/travel/${r['id']}', data: payload) : await Api.post('/hr/travel', data: payload));
      if (r == null && files.isNotEmpty) {
        // The request is already submitted; a failed upload must not undo it.
        try {
          saved = await _upload(asInt(saved!['id']) ?? 0, files, docType);
        } catch (e) {
          onNote?.call('${saved!['request_no']} was submitted, but the files were not attached: ${ApiClient.describe(e)} '
              'Open the request and add them again.');
        }
      }
    },
  );
  return ok ? saved : null;
}

/// One travel request with its files (portal TravelDetailDialog). [actions]
/// builds the bottom buttons (Edit / Cancel, or Approve / Reject).
class TravelDetailScreen extends StatefulWidget {
  const TravelDetailScreen({super.key, required this.request, this.actions});
  final Json request;
  final List<Widget> Function(BuildContext context, Json request)? actions;

  @override
  State<TravelDetailScreen> createState() => _TravelDetailScreenState();
}

class _TravelDetailScreenState extends State<TravelDetailScreen> {
  late Json _t = widget.request;
  var _docType = 'ticket';
  bool _busy = false;
  String? _error;
  String? _notice;

  Future<void> _add() async {
    final picked = await Files.pickFiles();
    if (picked.isEmpty || !mounted) return;
    final tooBig = _oversize(picked);
    if (tooBig.isNotEmpty) {
      setState(() => _error = tooBig.join(' '));
      return;
    }
    setState(() { _busy = true; _error = null; _notice = null; });
    try {
      final t = await _upload(asInt(_t['id']) ?? 0, picked, _docType);
      if (mounted) setState(() { _t = t; _notice = '${picked.length} file${picked.length == 1 ? '' : 's'} attached.'; });
    } catch (e) {
      if (mounted) setState(() => _error = ApiClient.describe(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _remove(Json a) async {
    final yes = await confirmDialog(context,
        title: 'Remove ${a['filename']}?', message: 'The file is taken off this travel request.', confirmLabel: 'Remove', danger: true);
    if (!yes || !mounted) return;
    setState(() { _busy = true; _error = null; _notice = null; });
    try {
      final t = mapOf(await Api.delete('/hr/travel/${_t['id']}/attachments/${a['id']}'));
      if (mounted) setState(() { _t = t; _notice = '${a['filename']} removed.'; });
    } catch (e) {
      if (mounted) setState(() => _error = ApiClient.describe(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = _t;
    final files = rowsOf(t['attachments']);
    final acts = widget.actions?.call(context, t) ?? const <Widget>[];
    return SubPage(
      title: str(t['request_no']),
      bottom: acts.isEmpty ? null : Wrap(spacing: 8, runSpacing: 8, alignment: WrapAlignment.end, children: acts),
      body: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
        padded(Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${t['from_city']} → ${t['to_city']}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: Brand.heading)),
          if (str(t['user_name']).isNotEmpty)
            HintText(joinNonEmpty([t['user_name'], t['employee_code'], t['user_department']])),
          const SizedBox(height: 6),
          Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
            statusPill(t['status'], travelStatusLabels, travelStatusHex),
            Text(str(t['purpose']), style: const TextStyle(fontSize: 13.5)),
          ]),
        ])),
        if (_error != null) padded(ErrorBanner(_error!)),
        if (_notice != null) padded(NoticeBanner(_notice!)),
        DetailSection('Schedule', children: [
          FieldRow('Departure', travelWhen(t['depart_date'], t['depart_time'])),
          FieldRow('Return', str(t['return_date']).isEmpty ? '—' : travelWhen(t['return_date'], t['return_time'])),
          FieldRow('Mode', '${labelOf(travelModeLabels, t['travel_mode'])}${t['accommodation_required'] == true ? ' · accommodation needed' : ''}'),
        ]),
        DetailSection('Cost', children: [
          FieldRow('Estimated cost', t['estimated_cost'] == null ? '—' : fmtMoney(t['estimated_cost'])),
          FieldRow('Advance', toNum(t['advance_required']) > 0 ? fmtMoney(t['advance_required']) : '—'),
          FieldRow('Project / reference', str(t['project_reference']).isEmpty ? '—' : str(t['project_reference'])),
        ]),
        DetailSection('Approval', children: [
          FieldRow('Approver', str(t['decided_by_name']).isNotEmpty
              ? str(t['decided_by_name'])
              : str(t['approver_name']).isNotEmpty ? str(t['approver_name']) : (t['status'] == 'pending' ? 'HR (no manager set)' : '—')),
          if (str(t['decision_remarks']).isNotEmpty) FieldRow('Remarks', str(t['decision_remarks'])),
        ]),
        DetailSection('Documents (${files.length})', children: [
          if (files.isEmpty) const HintText('No files attached yet.'),
          for (final a in files)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(
                  child: InkWell(
                    onTap: () => openApiFile(context, '/hr/travel/${t['id']}/attachments/${a['id']}', str(a['filename'])),
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      HrPill(labelOf(travelDocTypeLabels, a['doc_type']), '#2563EB'),
                      const SizedBox(height: 4),
                      Text(str(a['filename']),
                          style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: Brand.primaryActive)),
                      HintText(joinNonEmpty([_size(a['file_size']), a['uploaded_by_name'], str(a['created_at']).isEmpty ? null : fmtDateTime(a['created_at'])])),
                    ]),
                  ),
                ),
                if (a['can_delete'] == true)
                  IconButton(
                    tooltip: 'Remove',
                    icon: const Icon(Icons.delete_outline_rounded, color: Brand.danger),
                    onPressed: _busy ? null : () => _remove(a),
                  ),
              ]),
            ),
          if (t['can_attach'] == true) ...[
            const SizedBox(height: 4),
            AppSelect<String>(
                label: 'Document type', value: _docType, clearable: false, options: optionsOf(travelDocTypeLabels),
                onChanged: (o) => setState(() => _docType = o?.value ?? _docType)),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: headerButton(_busy ? 'Working…' : 'Add files', _busy ? null : _add, icon: Icons.attach_file_rounded),
            ),
            const SizedBox(height: 4),
            const HintText('Up to $_maxFileMb MB each.'),
          ],
        ]),
      ]),
    );
  }
}

/// My HR › Travel.
class MyTravelPage extends StatefulWidget {
  // [openClaims] is no longer used (claims left HR); kept so older callers compile.
  const MyTravelPage({super.key, this.openClaims});
  final VoidCallback? openClaims;

  @override
  State<MyTravelPage> createState() => _MyTravelPageState();
}

class _MyTravelPageState extends State<MyTravelPage> {
  final _list = GlobalKey<ApiListViewState>();
  String _status = '';
  String? _notice;
  String? _uploadNote;

  Future<void> _form([Json? t]) async {
    String? note;
    final saved = await showTravelForm(context, request: t, onNote: (n) => note = n);
    if (saved != null && mounted) {
      setState(() {
        _notice = t != null
            ? '${saved['request_no']} updated.'
            : '${saved['request_no']} submitted${str(saved['approver_name']).isNotEmpty ? ' to ${saved['approver_name']}' : ' to HR'} for approval.';
        _uploadNote = note;
      });
      _list.currentState?.reload();
    }
  }

  Future<bool> _cancel(Json t) async {
    final remarks = await promptDialog(context,
        title: 'Cancel ${t['request_no']}?',
        message: t['status'] == 'approved'
            ? 'This trip is already approved; your approver will be told it is cancelled.'
            : 'The request will be withdrawn.',
        label: 'Reason (optional)',
        required: false,
        confirmLabel: 'Cancel request');
    if (remarks == null || !mounted) return false;
    final ok = await runAction(context, () => Api.post('/hr/travel/${t['id']}/cancel', data: {'remarks': textOrNull(remarks)}));
    if (ok && mounted) {
      setState(() => _notice = '${t['request_no']} cancelled.');
      _list.currentState?.reload();
    }
    return ok;
  }

  Future<void> _open(Json t) async {
    await openScreen(
      context,
      TravelDetailScreen(
        request: t,
        actions: (ctx, r) => [
          if (r['can_cancel'] == true)
            OutlinedButton(
              style: OutlinedButton.styleFrom(foregroundColor: Brand.danger, minimumSize: const Size(0, 40)),
              onPressed: () async {
                if (await _cancel(r) && ctx.mounted) Navigator.pop(ctx);
              },
              child: const Text('Cancel request'),
            ),
          if (r['can_edit'] == true)
            FilledButton(
              style: FilledButton.styleFrom(minimumSize: const Size(0, 40)),
              onPressed: () {
                Navigator.pop(ctx);
                _form(r);
              },
              child: const Text('Edit'),
            ),
        ],
      ),
    );
    _list.currentState?.reload();
  }

  @override
  Widget build(BuildContext context) {
    final canCreate = Perm.can('hr', 'me', 'create');
    return ApiListView(
      key: _list,
      load: (_, _) => Api.list('/hr/travel/mine', query: {'status': _status}),
      emptyText: _status.isNotEmpty ? 'No travel requests with this status.' : 'You have not raised any travel requests yet.',
      header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        PageHeader('My Travel',
            subtitle: 'Request approval for business trips and keep the tickets, bookings and approval letters with the request.',
            actions: [if (canCreate) headerButton('+ New Travel Request', () => _form())]),
        if (_uploadNote != null) padded(ErrorBanner(_uploadNote!)),
        if (_notice != null) padded(NoticeBanner(_notice!)),
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: SegmentPills(
            labels: ['All statuses', ...travelStatusLabels.values],
            index: _status.isEmpty ? 0 : travelStatusLabels.keys.toList().indexOf(_status) + 1,
            onChanged: (i) {
              setState(() => _status = i == 0 ? '' : travelStatusLabels.keys.elementAt(i - 1));
              _list.currentState?.reload();
            },
          ),
        ),
      ]),
      columns: [
        WebColumn<Json>('Request', cell: (t) => t['request_no'], link: true, width: 130),
        WebColumn<Json>('Trip', minWidth: 200, flex: 2, cell: (t) => _trip(t)),
        WebColumn<Json>('Dates', minWidth: 150, cell: (t) => travelDates(t)),
        WebColumn<Json>('Mode', width: 120, cell: (t) => labelOf(travelModeLabels, t['travel_mode'])),
        WebColumn<Json>('Est. cost', minWidth: 140, cell: (t) => '${fmtMoney(t['estimated_cost'])}${toNum(t['advance_required']) > 0 ? ' · Advance ${fmtMoney(t['advance_required'])}' : ''}'),
        WebColumn<Json>('Approver', minWidth: 150, cell: (t) =>
            '${str(t['decided_by_name']).isNotEmpty ? t['decided_by_name'] : str(t['approver_name']).isNotEmpty ? t['approver_name'] : (t['status'] == 'pending' ? 'HR' : '—')}'
            '${str(t['decision_remarks']).isEmpty ? '' : ' “${t['decision_remarks']}”'}'),
        WebColumn<Json>('Status', width: 110, cell: (t) => statusPill(t['status'], travelStatusLabels, travelStatusHex)),
      ],
      onRowTap: (t, reload) => _open(t),
    );
  }
}

/// Route + purpose (+ file count) cell for the travel tables.
Widget _trip(Json t) {
  final n = rowsOf(t['attachments']).length;
  final sub = joinNonEmpty([t['purpose'], if (n > 0) '$n file${n == 1 ? '' : 's'}']);
  return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
    Text('${t['from_city']} → ${t['to_city']}', maxLines: 1, overflow: TextOverflow.ellipsis,
        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Brand.heading)),
    if (sub.isNotEmpty) Text(sub, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Brand.muted)),
  ]);
}

/// HR › Travel (every employee's trips).
class HrTravelPage extends StatefulWidget {
  const HrTravelPage({super.key});

  @override
  State<HrTravelPage> createState() => _HrTravelPageState();
}

class _HrTravelPageState extends State<HrTravelPage> {
  String _travelStatus = '';
  DateTime? _from;
  DateTime? _to;
  String? _notice;
  int _rev = 0;

  Map<String, dynamic> get _common => {'date_from': isoOrNull(_from), 'date_to': isoOrNull(_to)};

  Future<bool> _act(String kind, Json t) async {
    final remarks = await promptDialog(context,
        title: '${kind == 'approve' ? 'Approve' : kind == 'reject' ? 'Reject' : 'Mark completed —'} ${t['request_no']}?',
        message: kind == 'reject'
            ? "${t['user_name']}'s trip ${t['from_city']} → ${t['to_city']}. Say why (required) so they can re-plan."
            : kind == 'approve'
                ? "${t['user_name']}'s trip ${t['from_city']} → ${t['to_city']} on ${fmtDate(t['depart_date'])}."
                : 'Closes the trip.',
        label: kind == 'reject' ? 'Reason for rejection' : 'Remarks (optional)',
        required: kind == 'reject',
        confirmLabel: kind == 'approve' ? 'Approve' : kind == 'reject' ? 'Reject' : 'Mark completed');
    if (remarks == null || !mounted) return false;
    final ok = await runAction(context, () => Api.post('/hr/travel/${t['id']}/$kind', data: {'remarks': textOrNull(remarks)}));
    if (ok && mounted) {
      setState(() {
        _notice = '${t['request_no']} ${kind == 'approve' ? 'approved' : kind == 'reject' ? 'rejected' : 'marked completed'}.';
        _rev++;
      });
    }
    return ok;
  }

  Future<void> _open(Json t) async {
    Widget btn(BuildContext ctx, String label, String kind, {bool primary = false, Color? color}) {
      Future<void> go() async {
        if (await _act(kind, t) && ctx.mounted) Navigator.pop(ctx);
      }

      return primary
          ? FilledButton(style: FilledButton.styleFrom(minimumSize: const Size(0, 40)), onPressed: go, child: Text(label))
          : OutlinedButton(
              style: OutlinedButton.styleFrom(foregroundColor: color, minimumSize: const Size(0, 40)), onPressed: go, child: Text(label));
    }

    await openScreen(
      context,
      TravelDetailScreen(
        request: t,
        actions: (ctx, r) => [
          if (r['can_decide'] == true) btn(ctx, 'Reject', 'reject', color: Brand.danger),
          if (r['can_decide'] == true) btn(ctx, 'Approve', 'approve', primary: true),
          if (r['status'] == 'approved' && Perm.canFeature('hr', 'travel', 'complete_trip', 'edit'))
            btn(ctx, 'Mark completed', 'complete', primary: true),
        ],
      ),
    );
    if (mounted) setState(() => _rev++);
  }

  @override
  Widget build(BuildContext context) {
    final dates = (_from != null ? 1 : 0) + (_to != null ? 1 : 0);
    return ApiListView(
      key: ValueKey('travel_${_travelStatus}_${_from}_${_to}_$_rev'),
      searchHint: 'Search no., employee, city, purpose…',
      load: (_, q) => Api.list('/hr/travel', query: {..._common, 'search': q, 'status': _travelStatus}),
      emptyText: 'No travel requests match these filters.',
      header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        const PageHeader('Travel',
            eyebrow: 'HR & Administration',
            subtitle: "Every employee's travel requests. Approvals for your own reports also appear under Approvals. "
                'Open a request to see its details and files.'),
        if (_notice != null) padded(NoticeBanner(_notice!)),
        Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(children: [
            Expanded(
              child: Text(
                dates == 0 ? 'Any travel date' : 'Travel ${_from != null ? 'from ${fmtDate(apiDate(_from!))} ' : ''}${_to != null ? 'to ${fmtDate(apiDate(_to!))}' : ''}',
                style: const TextStyle(fontSize: 13, color: Brand.muted),
              ),
            ),
            HrFilterButton(
              active: dates + (_travelStatus.isEmpty ? 0 : 1),
              apply: setState,
              onClear: () { _from = null; _to = null; _travelStatus = ''; },
              fields: (set) => [
                AppSelect<String>(label: 'Status', hint: 'All statuses', value: _travelStatus.isEmpty ? null : _travelStatus,
                    options: optionsOf(travelStatusLabels), onChanged: (o) => set(() => _travelStatus = o?.value ?? '')),
                DateField(label: 'From', value: _from, onChanged: (d) => set(() => _from = d)),
                DateField(label: 'To', value: _to, onChanged: (d) => set(() => _to = d)),
              ],
            ),
          ]),
        ),
      ]),
      columns: [
        WebColumn<Json>('Request', cell: (t) => t['request_no'], link: true, width: 130),
        WebColumn<Json>('Employee', minWidth: 150, cell: (t) => t['user_name']),
        WebColumn<Json>('Trip', minWidth: 200, flex: 2, cell: (t) => _trip(t)),
        WebColumn<Json>('Dates', minWidth: 150, cell: (t) => travelDates(t)),
        WebColumn<Json>('Mode', width: 120, cell: (t) => labelOf(travelModeLabels, t['travel_mode'])),
        WebColumn<Json>('Est. / Advance', minWidth: 150, cell: (t) => '${fmtMoney(t['estimated_cost'])} / ${fmtMoney(t['advance_required'])}'),
        WebColumn<Json>('Approver', minWidth: 140, cell: (t) => str(t['decided_by_name']).isNotEmpty ? str(t['decided_by_name']) : (str(t['approver_name']).isEmpty ? 'HR' : str(t['approver_name']))),
        WebColumn<Json>('Status', width: 110, cell: (t) => statusPill(t['status'], travelStatusLabels, travelStatusHex)),
      ],
      onRowTap: (t, reload) => _open(t),
    );
  }
}
