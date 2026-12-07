import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/ph_icons.dart';
import '../../ui/widgets.dart';
import 'erp_common.dart';

const _visitStatuses = ['assigned', 'scheduled', 'in_progress', 'pending_parts', 'on_hold', 'work_completed'];
const _slaLabels = {'met': 'Met', 'breached': 'Breached', 'at_risk': 'At risk', 'running': 'On track', 'stopped': 'Stopped'};
const _slaHex = {
  'met': Color(0xFF16A34A),
  'breached': Color(0xFFDC2626),
  'at_risk': Color(0xFFF59E0B),
  'running': Color(0xFF2563EB),
  'stopped': Color(0xFF78716C),
};

String _inr(Object? v) => fmtMoney(numOf(v));

/// SR › Visits (portal: components/erp/ServiceVisitsTab.tsx) - every engineer
/// visit with hours, travel, expenses, work done and the customer's sign-off;
/// each visit has a Word service report.
class SrVisitsTab extends StatefulWidget {
  const SrVisitsTab(
      {super.key,
      required this.srId,
      required this.srStatus,
      required this.assignedId,
      this.srChangeable = true,
      required this.onChanged});
  final int srId;
  final String srStatus;
  final int? assignedId;

  /// The SR is inside the user's Service Edit scope (Role › Data access › Edit) — the SR screen works it out.
  final bool srChangeable;
  final VoidCallback onChanged;

  @override
  State<SrVisitsTab> createState() => _SrVisitsTabState();
}

class _SrVisitsTabState extends State<SrVisitsTab> {
  Json? _data;
  String? _error;
  List<Option<int>> _users = [];

  // Mirrors service_visits.py _ensure_can_log: your own visit (you are its engineer, or the SR's assigned
  // engineer for a new one) — or Service Requests › Edit with the SR inside your Edit scope for anyone else's.
  bool get _canEditAll => Perm.can('erp', 'service_requests', 'edit') && widget.srChangeable;
  bool _visitFeat(String action) => Perm.canFeature('erp', 'service_requests', 'visits', action);
  bool _ownVisit(Json v) =>
      v['engineer_id'] == Perm.userId || (v['engineer_id'] == null && widget.assignedId == Perm.userId);
  bool _mayTouch(Json v) => _canEditAll || _ownVisit(v);
  bool get _open => _visitStatuses.contains(widget.srStatus.toLowerCase());
  bool get _canLog => _open && _visitFeat('create') && (_canEditAll || widget.assignedId == Perm.userId);

  @override
  void initState() {
    super.initState();
    _load();
    if (_canEditAll) _loadUsers();
  }

  Future<void> _load() async {
    try {
      final d = await Api.get('/erp/service-requests/${widget.srId}/visits');
      if (mounted) {
        setState(() {
          _data = Map<String, dynamic>.from(d as Map);
          _error = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = ApiClient.describe(e));
    }
  }

  Future<void> _loadUsers() async {
    try {
      final p = await Api.list('/users/directory');
      if (mounted) {
        setState(() => _users = [
              for (final u in p.rows)
                if (u['id'] is int) Option<int>(u['id'] as int, txt(u['name'] ?? u['email']), subtitle: u['department']?.toString()),
            ]);
      }
    } catch (_) {
      // The engineer picker is optional - without the list the visit is logged under you.
    }
  }

  Future<void> _edit(Json? v) async {
    int? engineerId = v == null ? Perm.userId : (v['engineer_id'] as num?)?.toInt();
    String? engineerName = v?['engineer_name']?.toString() ?? (Perm.user['name'] as String?);
    DateTime? visitDate = v == null ? DateTime.now() : parseDate(v['visit_date']);
    DateTime? travelStart = parseDate(v?['travel_start']);
    DateTime? arrive = parseDate(v?['arrive_at']);
    DateTime? depart = parseDate(v?['depart_at']);
    String s(Object? x) => x == null ? '' : '$x';
    final workHours = TextEditingController(text: s(v?['work_hours']));
    final travelHours = TextEditingController(text: s(v?['travel_hours']));
    final km = TextEditingController(text: s(v?['km']));
    final travelCost = TextEditingController(text: s(v?['travel_cost']));
    final stayCost = TextEditingController(text: s(v?['stay_cost']));
    final miscCost = TextEditingController(text: s(v?['misc_cost']));
    final workDone = TextEditingController(text: s(v?['work_done']));
    final signName = TextEditingController(text: s(v?['customer_sign_name']));
    final remarks = TextEditingController(text: s(v?['customer_remarks']));

    num? numOrNull(TextEditingController c, String label) {
      final t = c.text.trim();
      if (t.isEmpty) return null;
      final n = num.tryParse(t);
      if (n == null) throw '$label must be a number — enter digits only.';
      return n;
    }

    final saved = await showFormSheet(
      context,
      title: v == null ? 'Log visit' : 'Edit visit',
      saveLabel: 'Save visit',
      builder: (ctx, setS) => [
        if (_canEditAll && _users.isNotEmpty)
          AppSelect<int>(
            label: 'Engineer',
            value: engineerId,
            valueLabel: engineerName,
            options: _users,
            onChanged: (o) => setS(() {
              engineerId = o?.value;
              engineerName = o?.label;
            }),
          ),
        DateField(label: 'Visit date', value: visitDate, onChanged: (d) => setS(() => visitDate = d)),
        DateTimeField(label: 'Left for site', value: travelStart, onChanged: (d) => setS(() => travelStart = d)),
        DateTimeField(label: 'Arrived at site', value: arrive, onChanged: (d) => setS(() => arrive = d)),
        DateTimeField(label: 'Left site', value: depart, onChanged: (d) => setS(() => depart = d)),
        FormRow(children: [
          AppTextField(label: 'Hours on site', controller: workHours, keyboardType: AppTextField.number),
          AppTextField(label: 'Travel hours', controller: travelHours, keyboardType: AppTextField.number),
        ]),
        AppTextField(label: 'Km', controller: km, keyboardType: AppTextField.number),
        FormRow(children: [
          AppTextField(label: 'Travel ₹', controller: travelCost, keyboardType: AppTextField.number),
          AppTextField(label: 'Stay ₹', controller: stayCost, keyboardType: AppTextField.number),
        ]),
        AppTextField(label: 'Other ₹', controller: miscCost, keyboardType: AppTextField.number),
        AppTextField(label: 'Work done', required: true, controller: workDone, maxLines: 3),
        AppTextField(
            label: 'Customer signed by', controller: signName, hint: "Name of the customer's representative"),
        AppTextField(label: 'Customer remarks', controller: remarks),
        const Text(
            'Hours on site are worked out from arrival / departure when left blank. '
            'Upload the signed paper report on the Attachments tab.',
            style: TextStyle(fontSize: 12, color: Brand.muted)),
      ],
      onSave: () async {
        final payload = {
          'engineer_id': engineerId,
          'visit_date': visitDate == null ? null : apiDate(visitDate!),
          'travel_start': travelStart?.toUtc().toIso8601String(),
          'arrive_at': arrive?.toUtc().toIso8601String(),
          'depart_at': depart?.toUtc().toIso8601String(),
          'work_hours': numOrNull(workHours, 'Hours on site'),
          'travel_hours': numOrNull(travelHours, 'Travel hours'),
          'km': numOrNull(km, 'Km'),
          'travel_cost': numOrNull(travelCost, 'Travel ₹'),
          'stay_cost': numOrNull(stayCost, 'Stay ₹'),
          'misc_cost': numOrNull(miscCost, 'Other ₹'),
          'work_done': workDone.text,
          'customer_sign_name': signName.text.trim().isEmpty ? null : signName.text.trim(),
          'customer_remarks': remarks.text.trim().isEmpty ? null : remarks.text.trim(),
        };
        final d = v == null
            ? await Api.post('/erp/service-requests/${widget.srId}/visits', data: payload)
            : await Api.patch('/erp/service-requests/${widget.srId}/visits/${v['id']}', data: payload);
        if (mounted) setState(() => _data = Map<String, dynamic>.from(d as Map));
      },
    );
    if (saved) widget.onChanged();
  }

  Future<void> _remove(Json v) async {
    final ok = await confirmDialog(context,
        title: 'Remove visit',
        message:
            'Remove the ${fmtDate(v['visit_date'])} visit by ${txt(v['engineer_name'])}? Its hours and costs come off the bill.',
        confirmLabel: 'Remove',
        danger: true);
    if (!ok || !mounted) return;
    final done = await runAction(context, () async {
      final d = await Api.delete('/erp/service-requests/${widget.srId}/visits/${v['id']}');
      if (mounted) setState(() => _data = Map<String, dynamic>.from(d as Map));
    }, success: 'Visit removed.');
    if (done) widget.onChanged();
  }

  @override
  Widget build(BuildContext context) {
    final d = _data;
    if (d == null && _error == null) return const LoadingView();
    final t = d?['totals'] is Map ? d!['totals'] as Map : const {};
    final visits = (d?['visits'] as List? ?? const []).whereType<Map>().map((m) => Map<String, dynamic>.from(m)).toList();
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      if (_error != null) Padding(padding: const EdgeInsets.only(bottom: 12), child: ErrorBanner(_error!, onRetry: _load)),
      DetailSection('Visits',
          action: _canLog ? SmallButton('+ Log visit', onPressed: () => _edit(null)) : null,
          children: [
        Text('${t['visit_count'] ?? 0} visit(s) · ${t['engineer_count'] ?? 0} engineer(s)',
            style: const TextStyle(fontSize: 13, color: Brand.body)),
        Text('${t['work_hours'] ?? 0} h on site · ${t['travel_hours'] ?? 0} h travel · ${t['km'] ?? 0} km',
            style: const TextStyle(fontSize: 13, color: Brand.body)),
        const SizedBox(height: 8),
        Wrap(spacing: 8, runSpacing: 6, children: [
          if (d?['sla_response_state'] != null)
            HexPill('Response: ${_slaLabels[d!['sla_response_state']] ?? d['sla_response_state']}',
                _slaHex[d['sla_response_state']] ?? Brand.muted),
          if (d?['sla_resolution_state'] != null)
            HexPill('Resolution: ${_slaLabels[d!['sla_resolution_state']] ?? d['sla_resolution_state']}',
                _slaHex[d['sla_resolution_state']] ?? Brand.muted),
        ]),
        if (!_open)
          const Padding(
            padding: EdgeInsets.only(top: 6),
            child: Text('Visits are logged from Assigned until Work Completed.',
                style: TextStyle(fontSize: 12, color: Brand.muted)),
          ),
      ]),
      if (d != null)
        WebTable<Json>(
          rows: visits,
          emptyText: _canLog ? 'No visits logged yet - use + Log visit to add one.' : 'No visits logged yet.',
          columns: [
            WebColumn<Json>('Date', cell: (v) => fmtDate(v['visit_date']), width: 110, link: true),
            WebColumn<Json>('Engineer', cell: (v) => v['engineer_name'], minWidth: 140),
            WebColumn<Json>('On site', cell: (v) {
              if (v['arrive_at'] == null) return null;
              return '${fmtDateTime(v['arrive_at'])} → ${v['depart_at'] == null ? '—' : fmtDateTime(v['depart_at'])}';
            }, minWidth: 200),
            WebColumn<Json>('Hours', cell: (v) => '${v['work_hours'] ?? 0} h', width: 80, numeric: true),
            WebColumn<Json>('Travel', cell: (v) => '${v['travel_hours'] ?? 0} h · ${v['km'] ?? 0} km', width: 130),
            WebColumn<Json>('Expenses',
                cell: (v) => _inr(numOf(v['travel_cost']) + numOf(v['stay_cost']) + numOf(v['misc_cost'])),
                width: 110,
                numeric: true),
            WebColumn<Json>('Work done', cell: (v) => v['work_done'], minWidth: 200, flex: 2),
            WebColumn<Json>('Customer sign-off',
                cell: (v) => v['customer_signed_at'] != null
                    ? '${txt(v['customer_sign_name'])}, ${fmtDateTime(v['customer_signed_at'])}'
                    : 'Not signed',
                minWidth: 160),
            WebColumn<Json>('', cell: _visitMenu, width: 56),
          ],
          onRowTap: _openReport,
        ),
    ]);
  }

  /// Row click = the visit's Word service report (portal).
  void _openReport(Json v) {
    showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => Dialog(
        backgroundColor: Colors.white,
        insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(Control.cardRadius)),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 520),
          child: WordDocumentSheet(
            entityType: 'erp_service_visit_report',
            entityId: v['id'] as int,
            canModify: _visitFeat('edit') && _mayTouch(v),
            recordLabel: 'service report',
            downloadName: 'ServiceReport-${widget.srId}-V${v['id']}',
          ),
        ),
      ),
    );
  }

  Widget _visitMenu(Json v) {
    final canEditVisit = _open && _mayTouch(v) && _visitFeat('edit');
    final canRemoveVisit = _open && _mayTouch(v) && _visitFeat('delete');
    return PopupMenuButton<String>(
      tooltip: 'Visit actions',
      icon: const Icon(Ph.dotsThree, size: 18, color: Web.stone600),
      onSelected: (a) {
        if (a == 'report') {
          _openReport(v);
        } else if (a == 'edit') {
          _edit(v);
        } else if (a == 'remove') {
          _remove(v);
        }
      },
      itemBuilder: (_) => [
        const PopupMenuItem(value: 'report', child: Text('Report')),
        if (canEditVisit) const PopupMenuItem(value: 'edit', child: Text('Edit')),
        if (canRemoveVisit) const PopupMenuItem(value: 'remove', child: Text('Remove', style: TextStyle(color: Brand.danger))),
      ],
    );
  }
}

/// A record's managed Word document (portal: shared/ManagedDocumentPanel.tsx):
/// "Create in Word" / "Edit in Word" opens Word, "Download .docx" opens the
/// latest file on the phone, plus the version history.
class WordDocumentSheet extends StatefulWidget {
  const WordDocumentSheet({
    super.key,
    required this.entityType,
    required this.entityId,
    required this.canModify,
    required this.recordLabel,
    required this.downloadName,
  });
  final String entityType;
  final int entityId;
  final bool canModify;
  final String recordLabel;
  final String downloadName;

  @override
  State<WordDocumentSheet> createState() => _WordDocumentSheetState();
}

class _WordDocumentSheetState extends State<WordDocumentSheet> {
  Json? _doc;
  bool _loaded = false;
  String? _error;
  bool _busy = false;

  String get _base => '/managed-documents/${widget.entityType}/${widget.entityId}';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final r = await Api.get(_base);
      final doc = r is Map && r['document'] is Map ? Map<String, dynamic>.from(r['document'] as Map) : null;
      if (mounted) {
        setState(() {
          _doc = doc;
          _loaded = true;
          _error = null;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _loaded = true;
          _error = 'Could not load the Word document status: ${ApiClient.describe(e)}';
        });
      }
    }
  }

  Future<void> _editInWord() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await Api.get(_base);
      final current = r is Map ? r['document'] : null;
      if (current == null || (current is Map && current['is_stale'] == true)) await Api.post(_base);
      final e = await Api.post('$_base/edit');
      final url = e is Map ? e['url']?.toString() : null;
      if (url == null || url.isEmpty) {
        throw 'The server did not return a Word link for this ${widget.recordLabel}. Try again in a minute.';
      }
      await Files.openUrl(url);
      await _load();
    } catch (e) {
      if (mounted) setState(() => _error = e is String ? e : 'Could not open the ${widget.recordLabel} in Word: ${ApiClient.describe(e)}');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _download() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await Files.downloadAndOpen('$_base/docx', '${widget.downloadName}.docx');
    } catch (e) {
      if (mounted) setState(() => _error = 'Could not download the Word file: ${ApiClient.describe(e)}');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final doc = _doc;
    final versions = (doc?['versions'] as List? ?? const []).whereType<Map>().toList();
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 12, 16, 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(children: [
              Expanded(
                child: Text(
                    doc == null
                        ? 'Word document'
                        : 'Word document${versions.isNotEmpty ? ' · v${versions.first['version']}' : ''}',
                    style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: Brand.heading)),
              ),
              IconButton(tooltip: 'Close', icon: const Icon(Ph.x, size: 18), onPressed: () => Navigator.pop(context)),
            ]),
            const SizedBox(height: 6),
            if (!_loaded) const LoadingView(),
            if (_error != null) ...[ErrorBanner(_error!), const SizedBox(height: 10)],
            if (_loaded && doc == null && !widget.canModify && _error == null)
              Text('No ${widget.recordLabel} has been created yet.', style: const TextStyle(color: Brand.muted)),
            if (doc?['is_stale'] == true)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Text(
                    'This Word draft was made from an older version of the ${widget.recordLabel}, so it may not match.'
                    '${widget.canModify ? ' Use "Rebuild from current revision & edit".' : ''}',
                    style: const TextStyle(fontSize: 12.5, color: Color(0xFFB45309))),
              ),
            Wrap(spacing: 8, runSpacing: 8, children: [
              if (_loaded && widget.canModify)
                WebButton(
                    _busy
                        ? 'Opening Word…'
                        : doc == null
                            ? 'Create in Word'
                            : doc['is_stale'] == true
                                ? 'Rebuild from current revision & edit'
                                : 'Edit in Word',
                    kind: WebButtonKind.primary,
                    icon: Ph.fileText,
                    busy: _busy,
                    onPressed: _busy ? null : _editInWord),
              if (doc != null)
                WebButton('Download .docx', icon: Ph.downloadSimple, onPressed: _busy ? null : _download),
            ]),
            if (versions.isNotEmpty) ...[
              const SizedBox(height: 12),
              const Caps('History'),
              const SizedBox(height: 4),
              for (final v in versions.take(8))
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 2),
                  child: Text(
                      'v${v['version']}  ${txt(v['action'])} · ${txt(v['modified_by'])}${v['modified_at'] != null ? ' · ${fmtDateTime(v['modified_at'])}' : ''}',
                      style: const TextStyle(fontSize: 12, color: Brand.body)),
                ),
            ],
          ],
        ),
      ),
    );
  }
}
