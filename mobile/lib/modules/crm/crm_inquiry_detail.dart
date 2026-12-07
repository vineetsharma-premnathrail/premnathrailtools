import 'dart:io' show Platform;

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'crm_change_requirement.dart';
import 'crm_common.dart';
import 'crm_inquiry_forms.dart';
import 'crm_quotations.dart';
import 'crm_record_tabs.dart';

/// Opens an inquiry or tender by id.
void openCrmRecord(BuildContext context, CrmKind kind, int id, {VoidCallback? onChanged}) =>
    openScreen(context, CrmRecordScreen(kind: kind, id: id, onChanged: onChanged));

/// Inquiry / tender detail (InquiryDetailPanel.tsx / TenderDetailPanel.tsx).
class CrmRecordScreen extends StatefulWidget {
  const CrmRecordScreen({super.key, required this.kind, required this.id, this.onChanged, this.initialTab});
  final CrmKind kind;
  final int id;
  final VoidCallback? onChanged;

  /// 'Quotations' / 'Technical Offers' (approval links).
  final String? initialTab;

  @override
  State<CrmRecordScreen> createState() => _CrmRecordScreenState();
}

class _CrmRecordScreenState extends State<CrmRecordScreen> {
  Json? _rec;
  Json? _org;
  Json? _contact;
  Json? _rnd;
  List<Json> _revisions = const [];
  int? _revSel;
  Object? _error;
  String _tab = 'Info';
  bool _sending = false;

  bool get _isInq => widget.kind == CrmKind.inquiry;
  String get _base => widget.kind.base(widget.id);

  @override
  void initState() {
    super.initState();
    if (widget.initialTab != null) _tab = widget.initialTab!;
    _load();
  }

  Future<void> _load() async {
    try {
      final r = await Api.get(_base);
      final rec = Map<String, dynamic>.from(r as Map);
      if (mounted) {
        setState(() {
          _rec = rec;
          _error = null;
        });
      }
      final orgId = asInt(rec['org_id']);
      if (orgId != null) {
        Api.get('/crm/organizations/$orgId').then((o) {
          if (mounted && o is Map) setState(() => _org = Map<String, dynamic>.from(o));
        }).catchError((_) {});
        final cid = asInt(rec['org_contact_id']);
        if (cid != null) {
          loadContacts(orgId).then((cs) {
            if (mounted) setState(() => _contact = cs.where((c) => asInt(c['id']) == cid).firstOrNull);
          }).catchError((_) {});
        } else {
          _contact = null;
        }
      }
      _loadRevisions();
      _loadRnd();
      _loadMoves();
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _loadRevisions() async {
    try {
      final r = (await Api.list('$_base/spec-revisions', query: {if (_isInq) 'requirement_only': true})).rows;
      if (mounted) setState(() => _revisions = r);
    } catch (_) {}
  }

  /// Every send with its R&D request: whether R&D waits on BD (portal: requirement-movements).
  Json? _latestRequest;
  List<Json>? _moves;

  /// Sent to R&D and not taken back: the Customer Requirement changes only through "Change requirement".
  bool get _requirementLocked => requirementLockedBySend(_moves, _rec?['technical_offer_sent_at']);

  Future<void> _changeRequirement() async {
    final ok = await showChangeRequirement(context, inquiry: _rec!, latestStatus: str(_rnd?['status']).isEmpty ? null : str(_rnd!['status']));
    if (ok) {
      if (mounted) {
        showSnack(context, 'Requirement changed — R&D is told.');
        setState(() => _tab = 'Info');
      }
      _changed();
    }
  }

  Future<void> _loadMoves() async {
    try {
      final moves = (await Api.list('$_base/requirement-movements')).rows;
      if (mounted) setState(() => _moves = moves);
      Json? latest;
      for (final m in moves.reversed) {
        if (m['rnd_request'] is Map) {
          latest = Map<String, dynamic>.from(m['rnd_request'] as Map);
          break;
        }
      }
      if (mounted) setState(() => _latestRequest = latest);
    } catch (_) {
      if (mounted) setState(() => _latestRequest = null);
    }
  }

  /// The question R&D asked that BD has not answered yet.
  Json? get _bdQuestion {
    final r = _latestRequest;
    if (r == null || r['waiting_on'] != 'bd') return null;
    for (final q in jsonList(r['queries']).reversed) {
      if (q['answered_at'] == null && q['answer'] == null) return q;
    }
    return null;
  }

  /// BD answers R&D's question on the same request (no new revision) and sets R&D's new due date.
  Future<void> _replyToRnd(Json req, Json q) async {
    var channel = 'portal';
    final answer = TextEditingController();
    DateTime? due;
    var files = <MultipartFile>[];
    const placeholders = {
      'portal': 'The details R&D asked for — e.g. axle load 22.5 t, track gauge 1676 mm',
      'phone': 'Summary of what you told R&D on the call',
      'email': 'Summary of what you emailed R&D, and when',
      'meeting': 'Summary of what was agreed with R&D in the meeting',
    };
    final ok = await showFormSheet(
      context,
      title: 'Reply to R&D',
      saveLabel: 'Send reply',
      builder: (ctx, setS) => [
        Note('R&D asked on ${fmtDateTime(q['asked_at'])} · currently due ${fmtDate(req['due_date'])}'),
        InfoBox('R&D asked — ${str(q['asked_by']).isEmpty ? 'R&D' : str(q['asked_by'])}\n${str(q['remarks'])}',
            color: const Color(0xFF5B21B6), bg: const Color(0xFFF5F3FF)),
        const FormSection('Your answer'),
        AppSelect<String>(
          label: 'How did you give the details',
          required: true,
          value: channel,
          clearable: false,
          options: const [Option('portal', 'Portal'), Option('phone', 'Phone'), Option('email', 'Email'), Option('meeting', 'Meeting')],
          onChanged: (o) => setS(() => channel = o?.value ?? channel),
        ),
        AppTextField(
          label: channel == 'portal' ? 'Answer' : 'What you told R&D',
          required: true,
          controller: answer,
          maxLines: 4,
          hint: placeholders[channel],
        ),
        Note(channel == 'portal'
            ? 'R&D reads this on the same request — no new revision is made.'
            : 'R&D sees this note on the same request, so the record shows what was told off the portal.'),
        const FormSection('Attachments (optional)'),
        Wrap(spacing: 8, runSpacing: 8, children: [
          secondaryBtn('Choose files', () async {
            final picked = await Files.pickFiles();
            setS(() => files = [...files, ...picked]);
          }, icon: Icons.attach_file_rounded),
          if (!Platform.isWindows)
            secondaryBtn('Take photo', () async {
              final p = await Files.takePhoto();
              if (p != null) setS(() => files = [...files, p]);
            }, icon: Icons.photo_camera_outlined),
        ]),
        for (var i = 0; i < files.length; i++)
          ListRow(
            title: files[i].filename ?? 'File ${i + 1}',
            trailing: IconButton(
                tooltip: 'Remove', icon: const Icon(Icons.close_rounded, size: 18), onPressed: () => setS(() => files = [...files]..removeAt(i))),
          ),
        const FormSection('R&D due date'),
        DateField(label: 'New due date for R&D', required: true, value: due, onChanged: (d) => setS(() => due = d)),
        Note("R&D's due date was on hold while it waited for you. This is the date R&D must respond by now; it replaces "
            '${fmtDate(req['due_date'])}.'),
      ],
      onSave: () async {
        if (q['id'] == null) throw 'This question has no reference yet — go back, refresh and try again.';
        if (answer.text.trim().length < 10) {
          throw channel == 'portal'
              ? 'Write the details R&D asked for (at least 10 characters).'
              : 'Write a short summary of what you gave R&D by $channel (at least 10 characters) so the record shows it.';
        }
        if (due == null) throw "Set R&D's new due date — the date R&D must reply by now that you have answered.";
        if (isoDate(due).compareTo(todayIso()) < 0) throw "R&D's due date is in the past — pick today or a later date.";
        await guard(() async {
          final form = FormData.fromMap({'answer': answer.text.trim(), 'channel': channel, 'due_date': isoDate(due)});
          for (final f in files) {
            form.files.add(MapEntry('files', f.clone()));
          }
          await Api.dio.post('/crm/rnd-requests/${req['id']}/queries/${q['id']}/answer',
              data: form, options: Options(receiveTimeout: const Duration(minutes: 10), sendTimeout: const Duration(minutes: 10)));
        });
      },
    );
    if (ok) {
      if (mounted) showSnack(context, 'Reply sent to R&D.');
      _changed();
    }
  }

  Widget _waitingBanner() {
    final req = _latestRequest;
    final q = _bdQuestion;
    if (req == null || q == null) return const SizedBox.shrink();
    final asked = dateOf(q['asked_at']);
    final days = asked == null ? 0 : DateTime.now().difference(asked).inDays.clamp(0, 1 << 30);
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: const Color(0xFF7C3AED).withValues(alpha: 0.05),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0xFF7C3AED).withValues(alpha: 0.25)),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('R&D is waiting for your response', style: TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF5B21B6))),
          const SizedBox(height: 6),
          Text(str(q['remarks']), style: const TextStyle(fontSize: 13, color: Brand.body)),
          const SizedBox(height: 4),
          Note('Asked by ${str(q['asked_by']).isEmpty ? 'R&D' : str(q['asked_by'])} on ${fmtDateTime(q['asked_at'])} · '
              '${days == 0 ? 'waiting since today' : 'waiting $days day${days == 1 ? '' : 's'}'}. R&D\'s due date is on hold until you reply.'),
          const SizedBox(height: 8),
          if (_canSendTor)
            primaryBtn('Reply to R&D', () => _replyToRnd(req, q), icon: Icons.reply_rounded)
          else
            const Note('Replying to R&D needs Inquiries & Tenders › Send Technical Requirement to R&D › Create in your role. '
                'Ask your admin, or ask the BD owner to reply.'),
        ]),
      ),
    );
  }

  Future<void> _loadRnd() async {
    try {
      final r = await Api.get('$_base/rnd-requirement');
      if (mounted) setState(() => _rnd = r is Map ? Map<String, dynamic>.from(r) : null);
    } catch (_) {
      if (mounted) setState(() => _rnd = null);
    }
  }

  void _changed() {
    widget.onChanged?.call();
    _load();
  }

  // Edit tick AND the record inside the role's CRM Edit scope (server: can_change; else creator / BD owner).
  bool get _canModify =>
      _rec != null &&
      CrmPerm.changeable(_rec, assignedIds: [_rec!['bd_owner_id'], _rec!['sales_engineer_id']]) &&
      CrmPerm.can('inquiries_tenders', 'edit');
  bool get _canDelete => _rec != null && CrmPerm.canDelete('inquiries_tenders', _rec!['created_by_id']);
  bool get _canSendTor => CrmPerm.it('send_tor', 'create');

  bool get _torActive {
    final r = _rec!;
    final sent = dateOf(r['technical_offer_sent_at']);
    final upd = dateOf(r['updated_at']);
    return sent == null || (upd != null && upd.isAfter(sent));
  }

  bool get _canSendAgain => _torActive || _rnd?['status'] == 'returned';

  List<String> get _tabs {
    final all = _isInq
        ? ['Info', 'Documents', 'Technical Offers', 'Quotations', 'Follow Ups', 'Timeline']
        : ['Info', 'Documents', 'Technical Offers', 'Quotations', 'Dates', 'Follow Ups', 'Timeline'];
    bool see(String t) => switch (t) {
          'Info' => true,
          'Dates' => CrmPerm.it('tender_dates', 'view'),
          'Quotations' => CrmPerm.it('quotations', 'view'),
          'Technical Offers' => CrmPerm.it('technical_offer', 'view'),
          'Documents' => CrmPerm.it('documents', 'view'),
          'Follow Ups' => CrmPerm.it('followups', 'view'),
          'Timeline' => CrmPerm.it('timeline', 'view'),
          _ => false,
        };
    return all.where(see).toList();
  }

  Future<void> _sendTor() async {
    final r = _rec!;
    if (_isInq && (str(r['product']).isEmpty || str(r['product_spec']).isEmpty)) {
      showMessage(
          context,
          'Requirement details missing',
          'Please fill Product and Customer Requirement ($tapWord Edit) before sending the Technical Requirement to R&D — otherwise R&D gets a document with no requirement details.',
          danger: true);
      return;
    }
    setState(() => _sending = true);
    // Sent before (even if taken back): a new send asks why.
    final res = await sendToRnd(context, widget.kind, widget.id,
        askReason: r['technical_offer_sent_at'] != null || (_moves?.isNotEmpty ?? false));
    if (mounted) setState(() => _sending = false);
    if (res != null) {
      if (mounted) showSnack(context, 'Technical Requirement sent to R&D.');
      setState(() => _tab = 'Info');
      _changed();
    }
  }

  Future<void> _edit() async {
    final saved = _isInq
        ? await showInquiryForm(context, initial: _rec, lockRequirement: _requirementLocked)
        : await showTenderForm(context, initial: _rec);
    if (saved != null) _changed();
  }

  Future<void> _delete() async {
    final yes = await confirmDialog(context,
        title: 'Delete this ${widget.kind.key}?',
        message: 'Delete ${widget.kind.key} ${str(_rec!['universal_id'])}? This action cannot be undone.',
        confirmLabel: 'Delete',
        danger: true);
    if (!yes || !mounted) return;
    if (await crmRun(context, () => Api.delete(_base), success: '${widget.kind.label} deleted.')) {
      widget.onChanged?.call();
      if (mounted) Navigator.pop(context);
    }
  }

  /// Status / priority quick change (lead info).
  Future<void> _patchLead(Map<String, dynamic> payload) async {
    if (await crmRun(context, () => Api.patch(_base, data: payload), success: 'Saved.')) _changed();
  }

  Future<void> _pickStatus() async {
    final list = keepCurrent(_isInq ? CrmLists.inquiryStatuses : CrmLists.tenderStatuses, _rec!['status']);
    final picked = await _pickFrom('Status', list, str(_rec!['status']));
    if (picked == null || !mounted) return;
    if (_isInq && picked == CrmLists.lostStatus && str(_rec!['lost_reason_code']).isEmpty) {
      final lost = await askLostReason(context);
      if (lost == null) return;
      _patchLead({'status': picked, ...lost});
    } else {
      _patchLead({'status': picked});
    }
  }

  Future<void> _pickPriority() async {
    final picked = await _pickFrom('Customer requirement priority', CrmLists.priorities, CrmLists.normalizePriority(_rec!['priority']),
        label: CrmLists.priorityLabel);
    if (picked != null) _patchLead({'priority': picked});
  }

  Future<String?> _pickFrom(String title, List<String> values, String current, {String Function(String)? label}) =>
      crmChoose<String>(context, title, [for (final v in values) Option(v, label == null ? v : label(v))], current: current);

  Future<void> _changeStage(String stage) async {
    final cur = str(_rec!['current_stage']);
    final back = CrmLists.tenderStages.indexOf(stage) < CrmLists.tenderStages.indexOf(cur);
    if (back) {
      final reason = await promptDialog(context,
          title: 'Move Stage Back',
          message: 'Move this tender back from "$cur" to "$stage"? This reverses the pipeline — the reason is kept on the timeline.',
          label: 'Reason for moving the stage back',
          confirmLabel: 'Move Back');
      if (reason == null) return;
      _patchLead({'current_stage': stage, 'stage_reason': reason.trim()});
    } else {
      final yes = await confirmDialog(context,
          title: 'Update Stage',
          message: 'Move this tender from "$cur" to "$stage"? The move is recorded on the timeline.',
          confirmLabel: 'Update Stage');
      if (yes) _patchLead({'current_stage': stage});
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _rec;
    if (r == null) {
      return SubPage(
        title: widget.kind.label,
        body: _error != null ? ErrorView(crmError(_error!), onRetry: _load) : const LoadingView(),
      );
    }
    final tabs = _tabs;
    if (!tabs.contains(_tab)) _tab = 'Info';
    final color = _isInq ? CrmLists.inquiryColor(r['status']) : CrmLists.tenderColor(r['status']);
    final heading = _isInq
        ? (str(_org?['name']).isEmpty ? 'Inquiry' : str(_org!['name']))
        : (str(r['tender_name']).isNotEmpty ? str(r['tender_name']) : (str(_org?['name']).isEmpty ? 'Tender' : str(_org!['name'])));
    // Portal header row order: Send Technical Requirement to R&D, Change
    // requirement, Edit, Delete, then Back (added by SubPage).
    final buttons = <Widget>[
      if (_canSendTor)
        HeaderButton(_sending ? 'Sending…' : 'Send Technical Requirement to R&D',
            busy: _sending, onPressed: !_canSendAgain || _sending ? null : _sendTor),
      if (_isInq && _canSendTor && _canModify && _requirementLocked)
        HeaderButton('Change requirement', primary: false, onPressed: _changeRequirement),
      if (_canModify) HeaderButton('Edit', primary: false, onPressed: _edit),
      if (_canDelete) HeaderButton('Delete', primary: false, danger: true, onPressed: _delete),
    ];
    return SubPage(
      title: heading,
      actions: buttons,
      body: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
              Text(str(r['universal_id']), style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Web.orangeInk)),
              if (_isInq && r['created_at'] != null) Text(fmtDate(r['created_at']), style: const TextStyle(fontSize: 11, color: Brand.muted)),
              pill(r['status'], color),
            ]),
            if (str(r['technical_offer_number']).isNotEmpty)
              Note('${_torActive ? 'Previously sent as ' : 'Sent as '}${r['technical_offer_number']}'
                  '${r['technical_offer_sent_at'] == null ? '' : ' on ${fmtDateTime(r['technical_offer_sent_at'])}'}'
                  '${!_canSendAgain && _canSendTor ? ' — edit the ${widget.kind.key} to send again.' : ''}'),
          ]),
        ),
        Expanded(
          child: _tab == 'Info'
              ? RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
                    if (!_isInq) _stageBar(r),
                    RndIntakeCard(rnd: _rnd, canResend: _canSendTor && !_sending, onResend: _sendTor),
                    _waitingBanner(),
                    SubTabs(tabs: tabs, index: tabs.indexOf(_tab), onChanged: (i) => setState(() => _tab = tabs[i])),
                    ..._isInq ? _inquiryInfo(r) : _tenderInfo(r),
                  ]),
                )
              : Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  SubTabs(tabs: tabs, index: tabs.indexOf(_tab), onChanged: (i) => setState(() => _tab = tabs[i])),
                  Expanded(child: KeyedSubtree(key: ValueKey(_tab), child: _tabBody(r))),
                ]),
        ),
      ]),
    );
  }

  Widget _tabBody(Json r) {
    switch (_tab) {
      case 'Quotations':
        // Tenders carry quotations too (the price bid) - same screens, tender paths.
        return QuotationsTab(inquiry: _isInq ? r : {...r, '_kind': 'tender'}, org: _org, contact: _contact);
      case 'Technical Offers':
        return TechnicalOffersTab(kind: widget.kind, recordId: widget.id);
      case 'Documents':
        return CrmDocumentsTab(kind: widget.kind, record: r, canModify: _canModify && CrmPerm.it('documents', 'create'));
      case 'Follow Ups':
        return FollowUpsTab(kind: widget.kind, record: r, orgName: _org?['name'] as String?);
      case 'Timeline':
        return TimelineTab(kind: widget.kind, recordId: widget.id);
      case 'Dates':
        String day(Object? v) => str(v).isEmpty ? 'Not set' : fmtDate(v);
        final closing = str(r['closing_at']);
        return tabList(_load, [
          DetailSection('Milestone (4)', children: [
            row('Publish Date', day(r['publish_date'])),
            row('Document Download', day(r['doc_download_date'])),
            row('Submission Date', day(r['submission_date'])),
            row('Tender Closing', closing.length >= 16 ? '${fmtDate(closing.substring(0, 10))} ${closing.substring(11, 16)}' : 'Not set'),
          ]),
        ]);
    }
    return const SizedBox.shrink();
  }

  Widget _stageBar(Json r) {
    final cur = str(r['current_stage']);
    final idx = CrmLists.tenderStages.indexOf(cur);
    final can = _canModify && CrmPerm.it('stage', 'edit');
    // Wraps onto more lines instead of a sideways scroller (every stage visible).
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Wrap(
        spacing: 4,
        runSpacing: 6,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          for (var i = 0; i < CrmLists.tenderStages.length; i++) ...[
          if (i > 0) const Icon(Icons.chevron_right_rounded, size: 18, color: Brand.muted),
          () {
          final s = CrmLists.tenderStages[i];
          final done = i <= idx;
          return InkWell(
            borderRadius: BorderRadius.circular(20),
            onTap: can && s != cur ? () => _changeStage(s) : null,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: s == cur ? Brand.primary : done ? Brand.primarySoft : Colors.white,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: done ? Brand.primary : Brand.border),
              ),
              child: Text(s,
                  style: TextStyle(
                      fontSize: 12,
                      fontWeight: s == cur ? FontWeight.w700 : FontWeight.w500,
                      color: s == cur ? Colors.white : Brand.body)),
            ),
          );
          }(),
          ],
        ],
      ),
    );
  }

  Json? get _selRev => _revisions.where((x) => asInt(x['id']) == _revSel).firstOrNull;

  Widget _spec(String label, String field, Object? value) {
    final ch = jsonList(_selRev?['changes']).where((c) => c['field'] == field).firstOrNull;
    if (ch == null) return row(label, value);
    return FieldRow(
        label,
        Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(txt(value)),
          Text('Was: ${str(ch['old']).trim().isEmpty ? '(empty)' : str(ch['old'])}',
              style: const TextStyle(fontSize: 12, color: Brand.danger, decoration: TextDecoration.lineThrough)),
        ]));
  }

  Widget _revisionPicker() {
    if (_revisions.isEmpty) return const SizedBox.shrink();
    final sel = _selRev;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Align(
          alignment: Alignment.centerLeft,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 360),
            child: AppSelect<int>(
          label: 'Revision (${_revisions.length})',
          value: _revSel,
          options: [
            for (var i = 0; i < _revisions.length; i++)
              Option(asInt(_revisions[i]['id'])!, 'Revision ${_revisions.length - i}',
                  subtitle: joinNonEmpty([_revisions[i]['performed_by'], fmtDateTime(_revisions[i]['performed_at'])], ' · ')),
          ],
          onChanged: (o) => setState(() => _revSel = o?.value),
        ),
          ),
        ),
        if (sel != null) ...[
          const SizedBox(height: 8),
          InfoBox(
              'What changed in this revision\n${jsonList(sel['changes']).isEmpty ? 'No changes recorded for this revision.' : changesText(jsonList(sel['changes']))}',
              color: Brand.primaryActive,
              bg: Brand.primarySoft),
        ],
      ]),
    );
  }

  List<Widget> _customer(Json r, {required bool tender}) {
    if (!CrmPerm.it('customer_contact', 'view')) return const [];
    final o = _org;
    final c = _contact;
    return [
      detailGroup('Customer'),
        if (tender) row('Customer organization', o?['name']) else row('Client company', o == null ? null : joinNonEmpty([o['name'], o['org_type']])),
        if (!tender) row('GST number', o?['gst_number']),
        if (!tender) row('Address', o == null ? null : joinNonEmpty([o['address'], o['city'], o['state']])),
        if (tender) _spec('Railway zone', 'railway_zone', r['railway_zone']),
        if (tender) _spec('Division', 'division', r['division']),
        row('Contact person', c == null ? null : joinNonEmpty([c['name'], c['designation'], c['department']])),
        row('Mobile', c == null ? null : joinNonEmpty([c['mobile'], ...strList(c['additional_mobiles'])])),
        row('Email', c == null ? null : joinNonEmpty([c['email'], ...strList(c['additional_emails'])])),
    ];
  }

  /// Summary title at the top of the single Info card (portal 20 / 700).
  Widget _summaryTitle(String t) => Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Text(t, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: Brand.heading)),
      );

  Widget _tapValue(Widget child, VoidCallback? onTap) => onTap == null
      ? child
      : InkWell(
          onTap: onTap,
          child: Row(children: [Flexible(child: child), const SizedBox(width: 4), const Icon(Icons.edit_outlined, size: 16, color: Brand.primary)]));

  List<Widget> _inquiryInfo(Json r) {
    final lostCode = str(r['lost_reason_code']);
    final lostReason = lostCode.isEmpty
        ? null
        : '${CrmLists.lostReasonLabels[lostCode] ?? lostCode}${str(r['lost_to_competitor']).isEmpty ? '' : ' — ${r['lost_to_competitor']}'}'
            '${str(r['lost_remarks']).isEmpty ? '' : ' (${r['lost_remarks']})'}';
    // Portal Info: ONE white card - summary, then divided groups.
    return [
      _revisionPicker(),
      DetailSection('', children: [
        _summaryTitle(str(r['product']).isEmpty ? 'Product not filled in yet' : str(r['product'])),
        Text(str(r['current_status_note']).isEmpty
            ? 'No current status written yet — use Edit to add where this inquiry stands.'
            : str(r['current_status_note'])),
        const SizedBox(height: 6),
        Note(joinNonEmpty([
          'Inquiry of ${fmtDate(r['created_at'])}',
          'Lead source: ${txt(r['lead_source'])}',
          'BD Owner: ${txt(r['bd_owner'])}',
          if (str(r['created_by_name']).isNotEmpty) 'Created by ${r['created_by_name']}',
        ], ' · ')),
      ..._customer(r, tender: false),
      detailGroup('Lead'),
        FieldRow('Status', _tapValue(pill(r['status'], CrmLists.inquiryColor(r['status'])), _canModify ? _pickStatus : null)),
        FieldRow('Customer requirement priority',
            _tapValue(Text(str(r['priority']).isEmpty ? 'Not set' : CrmLists.priorityLabel(r['priority'])), _canModify ? _pickPriority : null)),
        if (CrmPerm.it('prices', 'view') && r['expected_value'] != null) row('Expected value', money(r['expected_value'])),
        if (r['probability'] != null) row('Win probability', '${r['probability']}%'),
        if (r['expected_order_date'] != null) row('Expected order', fmtDate(r['expected_order_date'])),
        if (lostReason != null) row('Lost reason', lostReason),
      detailGroup('Product Requirement'),
        _spec('Product', 'product', r['product']),
        _spec('Customer requirement', 'product_spec', r['product_spec']),
        for (final (i, it) in jsonList(r['additional_items']).indexed)
          FieldRow('Additional product ${i + 1}', joinNonEmpty([it['product'], it['product_spec']], '\n')),
        _spec('Project details', 'project_details', r['project_details']),
      ]),
    ];
  }

  List<Widget> _tenderInfo(Json r) {
    return [
      _revisionPicker(),
      DetailSection('', children: [
        _summaryTitle(str(r['tender_number']).isEmpty ? 'Tender number not filled in yet' : 'Tender No. ${r['tender_number']}'),
        Text(str(r['current_status_note']).isEmpty
            ? 'No current status written yet — use Edit to add where this tender stands.'
            : str(r['current_status_note'])),
        const SizedBox(height: 6),
        Note(joinNonEmpty([
          'Submission due: ${str(r['submission_date']).isEmpty ? 'not set' : fmtDate(r['submission_date'])}',
          if (str(r['priority']).isNotEmpty) 'Priority: ${CrmLists.priorityLabel(r['priority'])}',
          'BD Owner: ${txt(r['bd_owner'])}',
          if (r['created_at'] != null) 'Created ${fmtDate(r['created_at'])}${str(r['created_by_name']).isEmpty ? '' : ' by ${r['created_by_name']}'}',
        ], ' · ')),
      detailGroup('Tender Information'),
        FieldRow('Status', _tapValue(pill(r['status'], CrmLists.tenderColor(r['status'])), _canModify ? _pickStatus : null)),
        _spec('Tender details', 'tender_details', r['tender_details']),
        _spec('Tender authority', 'tender_authority', r['tender_authority']),
        _spec('Tender portal', 'tender_portal', r['tender_portal']),
        _spec('Tender type', 'tender_type', r['tender_type']),
        if (CrmPerm.it('prices', 'view'))
          _spec('Tender value', 'tender_value', r['tender_value'] == null ? null : '${str(r['currency'])} ${fmtNumber(r['tender_value'])}'),
        row('Lead source', r['lead_source']),
      ..._customer(r, tender: true),
      ]),
    ];
  }
}
