import 'package:dio/dio.dart' show DioException;
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'p2p_common.dart';
import '../../ui/po_no.dart';

// The uploaded Tally PO's vendor side (portal PoVendorActions, PoTermsDialog,
// SendToVendorDialog, ChangeDeliveryDialog, PoApprovalSection).

String _pdfName(String poNumber) => '${poNumber.replaceAll('/', '-')} with terms.pdf';

/// Opens the Tally PO with its two terms pages as one PDF (phone viewer).
Future<void> openPoWithTerms(BuildContext context, int poId, String poNumber) =>
    openApiFile(context, '/p2p/purchase-orders/$poId/terms/pdf', _pdfName(poNumber));

/// Terms pages · View PO + terms · Send to vendor - shown wherever a PO is worked.
/// Hides itself for a viewer who may not work the PO's terms (the server answers 403).
class PoVendorActions extends StatefulWidget {
  const PoVendorActions({super.key, required this.poId, required this.poNumber, this.onChanged});
  final int poId;
  final String poNumber;

  /// The terms were saved / sent for approval / the PO was sent to the vendor.
  final VoidCallback? onChanged;

  @override
  State<PoVendorActions> createState() => _PoVendorActionsState();
}

class _PoVendorActionsState extends State<PoVendorActions> {
  Json? _state;
  bool _hidden = false;
  String? _error;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(covariant PoVendorActions old) {
    super.didUpdateWidget(old);
    if (old.poId != widget.poId) _load();
  }

  Future<void> _load() async {
    try {
      final s = asJson(await Api.get('/p2p/purchase-orders/${widget.poId}/terms'));
      if (mounted) {
        setState(() {
          _state = s;
          _hidden = false;
          _error = null;
        });
      }
    } catch (e) {
      if (!mounted) return;
      final code = e is DioException ? e.response?.statusCode : null;
      setState(() {
        if (code == 403 || code == 404) {
          _hidden = true;
        } else {
          _error = ApiClient.describe(e);
        }
      });
    }
  }

  void _changed() {
    _load();
    widget.onChanged?.call();
  }

  Future<void> _remove() async {
    final yes = await confirmDialog(context,
        title: 'Remove the terms pages of ${widget.poNumber}?',
        message: 'The saved terms pages are removed and the PO shows the standard terms text again. '
            'Add the terms pages again before it goes for approval.',
        confirmLabel: 'Remove',
        danger: true);
    if (!yes || !mounted) return;
    setState(() => _busy = true);
    final ok = await runAction(context, () => Api.delete('/p2p/purchase-orders/${widget.poId}/terms'), success: 'Terms pages removed.');
    if (!mounted) return;
    setState(() => _busy = false);
    if (ok) _changed();
  }

  @override
  Widget build(BuildContext context) {
    if (_hidden) return const SizedBox.shrink();
    if (_error != null) return Hint(_error!, color: Brand.danger);
    final s = _state;
    if (s == null) return const Hint('Loading the PO terms…');
    final stage = jStr(s, 'stage');
    if (stage == 'cancelled' || stage == 'rejected') return const SizedBox.shrink();
    final canReupload = P2pAccess.can('purchase_orders', 'create') && P2pAccess.can('purchase_orders', 'edit');
    if (jStr(s, 'waiting_on') == 'accounts_reupload') {
      if (canReupload) return const SizedBox.shrink();
      return const Hint('Returned - Accounts upload a corrected Tally PO', color: Color(0xFFB45309));
    }
    final noDoc = !jBool(s, 'has_document');
    final approved = jBool(s, 'approved');
    final waitingBuyer = jStr(s, 'waiting_on') == 'buyer_terms';
    final canSubmit = jBool(s, 'can_submit');
    final sig = asJson(s['signature']);
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Wrap(spacing: 8, runSpacing: 8, children: [
        if (waitingBuyer && canSubmit)
          primaryBtn('Add terms pages', _busy
              ? null
              : () async {
                  await openScreen(context, PoTermsScreen(poId: widget.poId, onSaved: widget.onChanged));
                  _load();
                })
        else
          secondaryBtn('Terms pages', _busy
              ? null
              : () async {
                  await openScreen(context, PoTermsScreen(poId: widget.poId, onSaved: widget.onChanged));
                  _load();
                }),
        if (jBool(s, 'saved') && s['can_edit'] != false) secondaryBtn('Remove terms pages', _busy ? null : _remove, color: Brand.danger),
        secondaryBtn('View PO + terms', noDoc ? null : () => openPoWithTerms(context, widget.poId, widget.poNumber)),
        secondaryBtn(s['sent_to_vendor_at'] != null ? 'Send again' : 'Send to vendor', noDoc || !approved
            ? null
            : () async {
                final sent = await sendPoToVendor(context, widget.poId, widget.poNumber);
                if (!sent || !context.mounted) return;
                showSnack(context, 'The PO was mailed to the vendor.');
                _changed();
              }),
      ]),
      const SizedBox(height: 6),
      if (s['sent_to_vendor_at'] != null) Hint('✓ Sent to vendor ${fmtDateTime(s['sent_to_vendor_at'])}', color: const Color(0xFF15803D)),
      if (noDoc) const Hint('Accounts have not uploaded the Tally PO yet.'),
      if (waitingBuyer)
        Hint(canSubmit ? 'Waiting for your terms pages - then the PO goes for approval' : "Waiting for the purchaser's terms pages",
            color: const Color(0xFFB45309)),
      if (!noDoc && !approved && !waitingBuyer) Hint('Send to vendor opens after approval (now: ${jStr(s, 'stage_label') ?? 'not approved'}).'),
      if (!noDoc && approved && jStr(sig, 'signed_by') != null) Hint('Signed by ${sig['signed_by']}', color: const Color(0xFF15803D)),
      if (!noDoc && approved && jStr(sig, 'note') != null) Hint('${sig['note']}', color: const Color(0xFFB45309)),
    ]);
  }
}

/// The two terms pages behind the Tally PO (page 2 commercial, page 3 general terms).
class PoTermsScreen extends StatefulWidget {
  const PoTermsScreen({super.key, required this.poId, this.onSaved});
  final int poId;
  final VoidCallback? onSaved;

  @override
  State<PoTermsScreen> createState() => _PoTermsScreenState();
}

class _PoTermsScreenState extends State<PoTermsScreen> {
  Json? _state;
  Object? _loadError;
  final _fields = <String, TextEditingController>{};
  final _sections = <String, TextEditingController>{};
  String _busy = '';
  String? _error;
  String? _notice;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    for (final c in [..._fields.values, ..._sections.values]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final s = asJson(await Api.get('/p2p/purchase-orders/${widget.poId}/terms'));
      if (!mounted) return;
      setState(() {
        _apply(s);
        _loadError = null;
      });
    } catch (e) {
      if (mounted) setState(() => _loadError = e);
    }
  }

  void _apply(Json s) {
    _state = s;
    for (final f in jList(s, 'fields')) {
      _fields.putIfAbsent(jStr(f, 'key')!, () => TextEditingController()).text = jStr(f, 'value') ?? '';
    }
    for (final f in jList(s, 'sections')) {
      _sections.putIfAbsent(jStr(f, 'key')!, () => TextEditingController()).text = jStr(f, 'value') ?? '';
    }
  }

  Map<String, dynamic> get _payload => {
        'fields': {for (final e in _fields.entries) e.key: e.value.text},
        'sections': {for (final e in _sections.entries) e.key: e.value.text},
      };

  Future<void> _save({bool thenPdf = false}) async {
    setState(() {
      _busy = thenPdf ? 'pdf' : 'save';
      _error = null;
      _notice = null;
    });
    try {
      final s = asJson(await Api.put('/p2p/purchase-orders/${widget.poId}/terms', data: _payload));
      if (!mounted) return;
      setState(() => _apply(s));
      widget.onSaved?.call();
      if (thenPdf) {
        if (!jBool(s, 'has_document')) {
          setState(() => _notice = 'Saved. The PDF can be opened once Accounts upload the Tally PO.');
        } else {
          setState(() => _notice = 'Saved.');
          await openPoWithTerms(context, widget.poId, (jStr(s, 'po_number') == null ? 'PO' : poLabel(s['po_number'], s['tally_po_number'])));
        }
      } else {
        setState(() => _notice = 'Saved.');
      }
    } catch (e) {
      if (mounted) setState(() => _error = ApiClient.describe(e));
    }
    if (mounted) setState(() => _busy = '');
  }

  Future<void> _submit() async {
    final yes = await confirmDialog(context,
        title: 'Save the terms and send the PO for approval?',
        message: 'The terms lock once sent; the PO then goes to the approvers.',
        confirmLabel: 'Save & send');
    if (!yes || !mounted) return;
    setState(() {
      _busy = 'submit';
      _error = null;
      _notice = null;
    });
    try {
      await Api.post('/p2p/purchase-orders/${widget.poId}/terms/submit', data: _payload);
      widget.onSaved?.call();
      if (mounted) {
        showSnack(context, 'Terms saved and the PO was sent for approval.');
        Navigator.pop(context);
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _busy = '';
          _error = ApiClient.describe(e);
        });
      }
    }
  }

  Widget _box(Json f, Map<String, TextEditingController> ctrls, bool canEdit, {bool section = false}) {
    final key = jStr(f, 'key')!;
    final long = section || jBool(f, 'long');
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        AppTextField(
          label: jStr(f, 'label') ?? key,
          controller: ctrls[key],
          maxLines: long ? (key == 'general_terms' ? 10 : 4) : 1,
          enabled: canEdit,
        ),
        if (section && jBool(f, 'numbered')) const Padding(padding: EdgeInsets.only(top: 4), child: Hint('One clause per line - each line is numbered 01., 02. on the page')),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = _state;
    if (s == null) {
      return SubPage(
          title: 'PO terms pages', body: _loadError != null ? ErrorView(_loadError!, onRetry: _load) : const LoadingView());
    }
    final canEdit = s['can_edit'] != false;
    final canSubmit = jBool(s, 'can_submit');
    final locked = !canEdit ? (jStr(s, 'locked_reason') ?? 'The terms of this PO can no longer be changed.') : null;
    int pageOf(Json f) => jInt(f, 'page') ?? (jStr(f, 'key') == 'general_terms' ? 3 : 2);
    final page2 = jList(s, 'sections').where((f) => pageOf(f) == 2).toList();
    final page3 = jList(s, 'sections').where((f) => pageOf(f) == 3).toList();
    final busy = _busy.isNotEmpty;
    final buttons = <Widget>[
      if (!canEdit && jBool(s, 'has_document'))
        secondaryBtn('Open PDF', busy ? null : () => openPoWithTerms(context, widget.poId, (jStr(s, 'po_number') == null ? 'PO' : poLabel(s['po_number'], s['tally_po_number'])))),
      if (canEdit) secondaryBtn(_busy == 'save' ? 'Saving…' : canSubmit ? 'Save (not sent yet)' : 'Save', busy ? null : () => _save()),
      if (canEdit && !canSubmit) primaryBtn(_busy == 'pdf' ? 'Preparing PDF…' : 'Save & open PDF', busy ? null : () => _save(thenPdf: true)),
      if (canSubmit) primaryBtn(_busy == 'submit' ? 'Sending…' : 'Save & send for approval', busy ? null : _submit),
    ];
    final bar = detailActions(context, buttons);
    return SubPage(
      title: canSubmit ? 'Add terms pages' : 'PO terms pages',
      actions: bar.header,
      bottom: bar.bottom,
      body: ListView(padding: const EdgeInsets.only(top: 12, bottom: 24), children: [
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: Hint('${poLabel(s['po_number'], s['tally_po_number'])}${jStr(s, 'vendor_name') != null ? ' · ${s['vendor_name']}' : ''}'),
        ),
        Padding(
          padding: EdgeInsets.zero,
          child: Column(children: [
            if (_error != null) Padding(padding: const EdgeInsets.only(bottom: 12), child: ErrorBanner(_error!)),
            if (locked != null) NoteBox(locked, tone: NoteTone.warn),
            if (canSubmit)
              const NoteBox(
                  'Accounts uploaded the Tally PO. Check the two terms pages, then Save & send for approval - the terms lock once sent. '
                  "Payment terms and Delivery are filled from the vendor's quote and the delivery days; change them if needed."),
            if (_notice != null) NoteBox(_notice!, tone: NoteTone.ok),
          ]),
        ),
        DetailSection('Page 2 — Commercial Terms and Conditions', children: [
          for (final f in jList(s, 'fields')) _box(f, _fields, canEdit),
          for (final f in page2) _box(f, _sections, canEdit, section: true),
          if (canEdit)
            const Hint("Starts from the company's standard PO terms. Changes here apply to this PO only. A blank field is left off the page. "
                'Write one item per line in long fields.'),
        ]),
        DetailSection('Page 3 — General Terms', children: [
          for (final f in page3) _box(f, _sections, canEdit, section: true),
        ]),
        Padding(
          padding: EdgeInsets.zero,
          child: Hint([
            if (s['terms_submitted_at'] != null)
              'Sent for approval${jStr(s, 'terms_submitted_by_name') != null ? ' by ${s['terms_submitted_by_name']}' : ''} on ${fmtDateTime(s['terms_submitted_at'])}.',
            jBool(s, 'saved')
                ? 'Last saved${jStr(s, 'updated_by') != null ? ' by ${s['updated_by']}' : ''}${s['updated_at'] != null ? ' on ${fmtDateTime(s['updated_at'])}' : ''}.'
                : "Not saved for this PO yet — showing the company's standard terms.",
            if (!jBool(s, 'has_document')) 'The Tally PO is not uploaded yet: the PDF can be opened after Accounts upload it.',
          ].join(' ')),
        ),
      ]),
    );
  }
}

List<String> _splitEmails(String s) => s.split(RegExp(r'[,;\s]+')).map((x) => x.trim()).where((x) => x.isNotEmpty).toList();

final _emailRe = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

/// Send to vendor: the draft mail first (vendor contacts, cc the purchaser, PO + terms attached); anything may be changed.
Future<bool> sendPoToVendor(BuildContext context, int poId, String poNumber) async {
  final loaded = await withLoading(context, () async {
    final draft = asJson(await Api.get('/p2p/purchase-orders/$poId/vendor-mail'));
    List<Json> people = const [];
    try {
      people = asList(await Api.get('/users/directory'));
    } catch (_) {/* Cc by typing only */}
    return (draft: draft, people: people);
  });
  if (loaded == null || !context.mounted) return false;
  final d = loaded.draft;
  final to = TextEditingController(text: jStrings(d, 'to').join(', '));
  final cc = TextEditingController(text: jStrings(d, 'cc').join(', '));
  final subject = TextEditingController(text: jStr(d, 'subject') ?? '');
  final body = TextEditingController(text: jStr(d, 'body') ?? '');
  final lineFiles = jList(d, 'line_files');
  final fileIds = <int>{for (final f in lineFiles) jInt(f, 'id')!};
  final contacts = jList(d, 'vendor_contacts');
  final people = loaded.people.where((u) => (jStr(u, 'email') ?? '').isNotEmpty).toList()
    ..sort((a, b) => (jStr(a, 'name') ?? '').compareTo(jStr(b, 'name') ?? ''));
  final blocked = !jBool(d, 'approved')
      ? 'This PO is not approved yet — it can be sent to the vendor only after its final approval.'
      : !jBool(d, 'has_document')
          ? 'Accounts have not uploaded the Tally PO yet.'
          : null;
  bool has(TextEditingController c, String email) => _splitEmails(c.text).any((e) => e.toLowerCase() == email.toLowerCase());
  void add(TextEditingController c, String email) => c.text = [..._splitEmails(c.text), email].join(', ');

  return showFormSheet(
    context,
    title: 'Send PO to vendor',
    saveLabel: 'Send',
    builder: (ctx, setS) => [
      Hint(poNumber),
      if (blocked != null) NoteBox(blocked, tone: NoteTone.error),
      if (d['sent_to_vendor_at'] != null)
        Hint('Already sent on ${fmtDateTime(d['sent_to_vendor_at'])} — sending again mails the vendor a second time.', color: const Color(0xFF92400E)),
      if (contacts.isNotEmpty)
        AppSelect<String>(
          label: contacts.every((c) => has(to, jStr(c, 'email') ?? '')) ? 'All saved vendor contacts are added' : 'Add a saved vendor contact',
          value: null,
          options: [
            for (final c in contacts)
              if (!has(to, jStr(c, 'email') ?? '')) Option(jStr(c, 'email') ?? '', jStr(c, 'name') ?? '', subtitle: jStr(c, 'email')),
          ],
          onChanged: (o) => setS(() {
            if (o != null && !has(to, o.value)) add(to, o.value);
          }),
        ),
      AppTextField(label: 'To', required: true, controller: to, maxLines: 2),
      const Hint("The vendor's saved contacts (Procurement › Vendors), or more email addresses separated by commas."),
      if (people.isNotEmpty)
        AppSelect<String>(
          label: 'Add a person to Cc',
          value: null,
          options: [
            for (final u in people)
              if (!has(cc, jStr(u, 'email')!))
                Option(jStr(u, 'email')!, jStr(u, 'name') ?? '',
                    subtitle: [jStr(u, 'designation'), jStr(u, 'department')].whereType<String>().join(' · ')),
          ],
          onChanged: (o) => setS(() {
            if (o != null && !has(cc, o.value)) add(cc, o.value);
          }),
        ),
      AppTextField(label: 'Cc', controller: cc, maxLines: 2),
      AppTextField(label: 'Subject', required: true, controller: subject),
      AppTextField(label: 'Message', required: true, controller: body, maxLines: 10),
      const Hint("Sent from your own mailbox; the vendor's reply comes to you."),
      const FormHeading('Attachment'),
      Row(children: [
        Expanded(child: Text(jStr(d, 'attachment') ?? _pdfName(poNumber), style: const TextStyle(fontSize: 13), overflow: TextOverflow.ellipsis)),
        if (jBool(d, 'has_document')) linkBtn('View', () => openPoWithTerms(ctx, poId, poNumber)),
      ]),
      const Hint('The Tally PO followed by the two terms pages, as one PDF.'),
      if (lineFiles.isNotEmpty) ...[
        const Caps('Requisition line files'),
        for (final f in lineFiles)
          Row(children: [
            Expanded(
              child: PickTile(
                selected: fileIds.contains(jInt(f, 'id')),
                onTap: () => setS(() => fileIds.contains(jInt(f, 'id')) ? fileIds.remove(jInt(f, 'id')) : fileIds.add(jInt(f, 'id')!)),
                title: '${f['name']}',
              ),
            ),
            if (d['p2p_request_id'] != null)
              linkBtn('View', () => openApiFile(ctx, '/p2p/requests/${d['p2p_request_id']}/attachments/${f['id']}/content', '${f['name']}')),
          ]),
        const Hint("Drawings / specs on the PO's lines. Ticked files go with the PO; the mail carries about 3 MB in all - what doesn't fit is named in the history to send separately."),
      ],
    ],
    onSave: () async {
      if (blocked != null) throw blocked;
      final toList = _splitEmails(to.text);
      final ccList = _splitEmails(cc.text);
      if (toList.isEmpty) {
        throw 'Add at least one vendor email in To. If the vendor has none, add it on the vendor (Procurement › Vendors › Edit › Contact persons).';
      }
      final bad = [...toList, ...ccList].where((x) => !_emailRe.hasMatch(x)).firstOrNull;
      if (bad != null) throw "'$bad' is not a valid email address — correct it (name@company.com) or remove it.";
      if (subject.text.trim().isEmpty || body.text.trim().isEmpty) throw 'Write a subject and a message before sending.';
      await Api.post('/p2p/purchase-orders/$poId/vendor-mail', data: {
        'to': toList,
        'cc': ccList,
        'subject': subject.text.trim(),
        'body': body.text.trim(),
        'line_file_ids': fileIds.toList(),
      });
    },
  );
}

/// New delivery date of an overdue PO (its purchaser or the Purchase head; reason required, no approval).
Future<bool> changePoDeliveryDate(BuildContext context,
    {required int prId, required int poId, required String poNumber, Object? expectedDelivery, int lateDays = 0}) {
  DateTime? date;
  final reason = TextEditingController();
  return showFormSheet(
    context,
    title: 'Change delivery date',
    saveLabel: 'Save new date',
    builder: (ctx, setS) => [
      Hint(poNumber),
      NoteBox(
          lateDays > 0
              ? '${expectedDelivery != null ? 'Was due ${fmtDate(expectedDelivery)} — late' : 'Late'} by $lateDays day${lateDays == 1 ? '' : 's'}.'
              : expectedDelivery != null
                  ? 'Due ${fmtDate(expectedDelivery)}.'
                  : 'No delivery date set yet.',
          tone: NoteTone.warn),
      DateField(label: 'New delivery date', value: date, onChanged: (d) => setS(() => date = d)),
      const Hint('The date the vendor now promises. The late tag counts from this date.'),
      AppTextField(
          label: 'Reason', required: true, controller: reason, maxLines: 3,
          hint: 'e.g. Vendor delayed dispatch — material arriving from their supplier next week'),
      const Hint('At least 5 characters. Saved in the requisition history and sent to the requester.'),
    ],
    onSave: () async {
      if (date == null) throw 'Pick the new delivery date — the date the vendor now promises.';
      final now = DateTime.now();
      if (date!.isBefore(DateTime(now.year, now.month, now.day))) throw 'The new delivery date is in the past. Pick today or a later date.';
      if (reason.text.trim().length < 5) {
        throw 'Write why the date changed (at least 5 characters), e.g. "Vendor delayed dispatch". The requester is told the reason.';
      }
      await Api.post('/p2p/requests/$prId/pos/$poId/delivery-date', data: {'expected_delivery': apiDate(date!), 'reason': reason.text.trim()});
    },
  );
}

/// Who approves the PO: the live approval once sent, else the planned stages.
class PoApprovalSection extends StatefulWidget {
  const PoApprovalSection({super.key, required this.poId, required this.poNumber});
  final int poId;
  final String poNumber;

  @override
  State<PoApprovalSection> createState() => _PoApprovalSectionState();
}

class _PoApprovalSectionState extends State<PoApprovalSection> {
  bool? _hasRequest;
  List<Json>? _planned;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = asJson(await Api.get('/approvals/entity/p2p_purchase_order/${widget.poId}'));
      final any = d['current'] != null || jList(d, 'history').isNotEmpty;
      if (!mounted) return;
      setState(() => _hasRequest = any);
      if (!any) {
        try {
          final p = asJson(await Api.get('/p2p/purchase-orders/${widget.poId}/approval-preview'));
          if (mounted) setState(() => _planned = jList(p, 'stages'));
        } catch (e) {
          if (mounted) setState(() => _error = ApiClient.describe(e));
        }
      }
    } catch (_) {
      if (mounted) setState(() => _hasRequest = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_hasRequest == null) return const SizedBox.shrink();
    if (_hasRequest!) {
      return EngineApprovalSection(entityType: 'p2p_purchase_order', entityId: widget.poId, title: 'PO approval — ${widget.poNumber}');
    }
    final planned = _planned;
    return DetailSection('PO approval — ${widget.poNumber}', children: [
      const Hint('Not sent yet - it goes for approval when the purchaser saves the terms pages. These people will approve it:'),
      const SizedBox(height: 8),
      if (_error != null) Hint(_error!, color: Brand.danger),
      if (planned == null && _error == null) const Hint('Loading…'),
      if (planned != null && planned.isEmpty && _error == null)
        const Hint('No approval workflow applies (Organization › Approval Workflows › Purchase order).'),
      for (final st in planned ?? const <Json>[])
        InnerCard(children: [
          Text('${st['sequence']}. ${st['name']}', style: const TextStyle(fontWeight: FontWeight.w700, color: Brand.heading)),
          const SizedBox(height: 4),
          if (jStrings(st, 'approvers').isNotEmpty)
            Text(
                '${jStrings(st, 'approvers').length > 1 ? (jStr(st, 'approval_mode') == 'all' ? 'Everyone of: ' : 'Any one of: ') : ''}${jStrings(st, 'approvers').join(', ')}',
                style: const TextStyle(fontSize: 13))
          else
            Hint('${jBool(st, 'skipped') ? 'Will be skipped' : 'Blocks sending'}${jStr(st, 'problem') != null ? ': ${st['problem']}' : ''}',
                color: jBool(st, 'skipped') ? Brand.muted : Brand.danger),
        ]),
    ]);
  }
}
