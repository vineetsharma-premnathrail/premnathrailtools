import 'package:dio/dio.dart' show MultipartFile;
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'p2p_common.dart';
import 'po_vendor.dart';
import 'pr_actions.dart' show jsonText;
import 'pr_detail.dart';
import 'requisitions.dart' show naturalCompare;
import 'rfq.dart';
import 'rfq_handoff.dart';
import '../../ui/po_no.dart';

// Accounts' side of a PO (portal purchase-orders/sent/[id], PoAccountsSection,
// PoDeskUploadDialog, ClosePoDialog, ReuploadTallyPoDialog, poAccounts.ts).

const _liveStatus = {'issued', 'acknowledged', 'partially_fulfilled'};

/// Approval comes from the approval record, never from status 'issued' alone; the hand-off state is the fallback.
bool poIsApproved(Json po, String handoffState) {
  final a = po['approval'] is Map ? asJson(po['approval']) : null;
  if (a != null) return jStr(a, 'status') == 'approved';
  return const ['approved', 'released', 'closed'].contains(handoffState) && _liveStatus.contains(jStr(po, 'status'));
}

String poWaitingText(Json po) {
  final w = jStr(po, 'waiting_on');
  if (w == 'buyer_terms') return "Waiting for the purchaser's terms pages";
  if (w == 'accounts_reupload') return 'Returned - upload a corrected Tally PO';
  final a = po['approval'] is Map ? asJson(po['approval']) : null;
  final st = jStr(a, 'status');
  if (st == 'rejected' || st == 'returned') return st == 'rejected' ? 'Rejected in approval' : 'Returned for changes';
  if (a == null) return 'Not sent for approval yet';
  final who = jStr(a, 'waiting_on') != null ? ' - waiting on ${a['waiting_on']}' : '';
  final stage = jStr(a, 'stage') != null ? ' (${a['stage']})' : '';
  return 'In approval$who$stage';
}

/// A PO cancelled because its approval was rejected: say "Rejected in approval", not "Cancelled".
bool poIsRejected(Json po) => jStr(po, 'status') == 'cancelled' && jStr(asJson(po['approval']), 'status') == 'rejected';

/// Move to GRN is the PO's purchaser's step; the Purchase head and an admin may stand in.
bool mayMoveToGrn(Json h) =>
    P2pAccess.isAdmin ||
    P2pAccess.feat('purchase_requisitions', 'all_lines', 'edit') ||
    (P2pAccess.me != null && P2pAccess.me == jInt(asJson(h['rfq']), 'buyer_id'));

typedef PoActionState = ({bool open, bool approved, bool needsMove, String moveWhy, String closeWhy});

PoActionState poActionState(Json po, Json h, {required bool canEdit, required bool canMove}) {
  final open = !(jStr(po, 'status') == 'cancelled' || po['closed_at'] != null);
  final approved = poIsApproved(po, jStr(h, 'state') ?? '');
  final needsMove = jBool(po, 'store_release_required') && po['released_to_store_at'] == null;
  final blocked = jStr(asJson(h['reopen_request']), 'status') == 'pending';
  final rfq = asJson(h['rfq']);
  final moveWhy = !canMove
      ? 'Move to GRN is done by ${jStr(rfq, 'buyer_name') ?? 'the purchaser of this PO'} (the purchaser), or the Purchase head when the purchaser is away.'
      : blocked
          ? 'A request to take this vendor back is waiting for approval.'
          : !approved
              ? 'The PO is not approved yet (${poWaitingText(po)}). Once it is approved you can move it.'
              : '';
  final closeWhy = !canEdit
      ? 'Closing a PO needs Edit on Procurement › Purchase Orders. Ask an admin to add it to your role in Organization › Role & Permissions.'
      : blocked
          ? 'A request to take this vendor back is waiting for approval.'
          : !approved
              ? 'Only an approved PO can be closed (${poWaitingText(po)}).'
              : needsMove
                  ? 'Move the PO to GRN first; it can be closed after the store has had it.'
                  : '';
  return (open: open, approved: approved, needsMove: needsMove, moveWhy: moveWhy, closeWhy: closeWhy);
}

String _writtenOff(List<Json> items) => items
    .where((i) => jD(i, 'closed_short_qty') > 0)
    .map((i) => '${i['item_name']} ${fmtQty(i['closed_short_qty'])} ${jStr(i, 'unit') ?? ''}'.trim())
    .join(', ');

/// Confirm + Move to GRN. True when moved.
Future<bool> moveToGrn(BuildContext context, Json po) async {
  final yes = await confirmDialog(context,
      title: 'Move to GRN?',
      message: 'PO ${poLabel(po['po_number'], po['tally_po_number'])} is approved. After this the store can receive the goods against it, and the purchaser and the '
          'requester are told. This cannot be undone.',
      confirmLabel: 'Move to GRN');
  if (!yes || !context.mounted) return false;
  return runAction(context, () => Api.post('/p2p/po-desk/purchase-orders/${po['id']}/move-to-grn', data: {'note': null}),
      success: 'PO ${poLabel(po['po_number'], po['tally_po_number'])} was moved to GRN: the store can now receive it.');
}

/// Close PO: what was not received is written off for good. Returns the notice, or null when cancelled.
Future<String?> closePo(BuildContext context, Json po) async {
  final items = jList(po, 'items');
  final known = items.any((i) => i.containsKey('received_qty'));
  double bal(Json i) {
    final b = jD(i, 'quantity') - jD(i, 'received_qty') - jD(i, 'closed_short_qty');
    return b < 0 ? 0 : b;
  }

  final anyBalance = items.any((i) => bal(i) > 1e-6);
  final minLen = anyBalance || !known ? 10 : 5;
  final reason = TextEditingController();
  List<Json> written = const [];
  final ok = await showFormSheet(
    context,
    title: 'Close PO ${poLabel(po['po_number'], po['tally_po_number'])}',
    saveLabel: 'Close PO',
    builder: (ctx, setS) => [
      const Hint('The quantity not received is written off. The requisition line is not opened again.'),
      const FormHeading('What stays unreceived'),
      for (final i in items)
        InnerCard(children: [
          Text('${jStr(i, 'item_code') != null ? '${i['item_code']} — ' : ''}${i['item_name']}', style: const TextStyle(fontWeight: FontWeight.w600)),
          MiniGrid([
            MiniField('Ordered', '${fmtQty(i['quantity'])} ${jStr(i, 'unit') ?? ''}'),
            if (known) MiniField('Received', fmtQty(jD(i, 'received_qty'))),
            if (known) MiniField('Written off', fmtQty(bal(i))),
            if (known && i['unit_price'] != null)
              MiniField('Value (incl. tax)', money(bal(i) * jD(i, 'unit_price') * (1 + jD(i, 'tax_rate') / 100))),
          ]),
        ]),
      if (!known)
        const Hint('The received quantities were not sent with this entry. The server works out the exact balance when you close and lists it afterwards.',
            color: Color(0xFF92400E)),
      if (known && !anyBalance)
        const Hint('Everything ordered shows as received, so nothing would be written off. If the PO is already complete it does not need closing.',
            color: Color(0xFF92400E)),
      const Hint('The quantity and value written off are recorded on the PO and in the requisition history. This cannot be undone. '
          'It is refused while a delivery waits for its quality check, an amendment is pending or a service entry is open: finish those first.'),
      AppTextField(
          label: 'Why is this PO closed short?', required: true, controller: reason, maxLines: 3,
          hint: 'e.g. Vendor cannot supply the balance; cancelled by agreement'),
      Hint('At least $minLen characters${anyBalance ? ' because a balance is being written off' : ''}.'),
    ],
    onSave: () async {
      if (reason.text.trim().length < minLen) {
        throw 'Write the reason (at least $minLen characters) — it stays on the PO and the requisition history'
            '${anyBalance ? ', next to the quantity written off' : ''}.';
      }
      final res = asJson(await Api.post('/p2p/po-desk/purchase-orders/${po['id']}/close', data: {'reason': reason.text.trim()}));
      written = jList(res, 'written_off');
    },
  );
  if (!ok) return null;
  return 'PO ${poLabel(po['po_number'], po['tally_po_number'])} was closed.${written.isNotEmpty ? ' Written off: ${written.map((x) => '${x['item_name']} ${fmtQty(x['qty'])} ${jStr(x, 'unit') ?? ''}'.trim()).join(', ')}.' : ' Nothing was left to write off.'}';
}

/// Who returned the PO, why and when (best effort).
Future<String> _returnNote(int poId) async {
  final a = asJson(await Api.get('/approvals/entity/p2p_purchase_order/$poId'));
  final requests = [if (a['current'] is Map) asJson(a['current']), ...jList(a, 'history')];
  for (final r in requests) {
    final returned = jList(r, 'steps').where((s) => jStr(s, 'status') == 'returned').toList()
      ..sort((x, y) => '${y['decided_at'] ?? ''}'.compareTo('${x['decided_at'] ?? ''}'));
    final step = returned.firstOrNull;
    final why = jStr(r, 'return_reason_label') ?? jStr(r, 'return_reason');
    if (step == null && why == null) continue;
    final parts = [if (why != null) 'Reason: $why', if (jStr(step, 'comment') != null) '"${step!['comment']}"'];
    if (parts.isEmpty) continue;
    final who = jStr(step, 'decided_by_name') ?? jStr(step, 'approver_name');
    return '${parts.join(' - ')}${who != null ? ' (returned by $who${step?['decided_at'] != null ? ' on ${fmtDateTime(step!['decided_at'])}' : ''})' : ''}';
  }
  return '';
}

/// Accounts: upload a corrected Tally PO after an approver returned it (the PO number stays).
Future<bool> reuploadTallyPo(BuildContext context, {required int poId, required int rfqId, required String poNumber, String? currentTallyNo}) async {
  final note = await withLoading(context, () => _returnNote(poId).catchError((_) => ''));
  if (!context.mounted) return false;
  final tallyNo = TextEditingController(text: currentTallyNo ?? '');
  MultipartFile? file;
  return showFormSheet(
    context,
    title: 'Upload corrected Tally PO',
    saveLabel: 'Upload',
    builder: (ctx, setS) => [
      Hint('$poNumber — an approver returned this PO because of a mistake in the Tally PO.'),
      if ((note ?? '').isNotEmpty) NoteBox('Returned. $note', tone: NoteTone.warn),
      AppTextField(label: 'Tally PO no.', required: true, controller: tallyNo, hint: 'e.g. PO/0042/26-27'),
      _filePickRow(file, 'Corrected Tally PO print (PDF) *', () async {
        final f = await Files.pickFile(extensions: ['pdf']);
        if (f != null) setS(() => file = f);
      }),
      const Hint('PDF only · up to 15 MB'),
      const Hint('Fix wrong prices or quantities on the PO lines first if needed; the PO number stays the same. '
          'After upload the PO goes to the purchaser for the terms pages.'),
    ],
    onSave: () async {
      final problems = [
        if (tallyNo.text.trim().isEmpty) 'Enter the Tally PO number - the voucher number of the corrected PO in Tally.',
        if (file == null) 'Attach the corrected Tally PO print as a PDF (print it from Tally to PDF).',
      ];
      if (problems.isNotEmpty) throw problems.join(' ');
      await Api.post('/p2p/rfqs/$rfqId/po-draft/$poId/document', data: formData({'tally_po_no': tallyNo.text.trim(), 'file': file}));
    },
  );
}

Widget _filePickRow(MultipartFile? file, String empty, VoidCallback onPick) => Row(children: [
      Expanded(child: Text(file?.filename ?? empty, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 14))),
      const SizedBox(width: 8),
      secondaryBtn(file == null ? 'Attach PDF' : 'Change', onPick, icon: Icons.attach_file_rounded),
    ]);

class _DeskLine {
  _DeskLine(this.l)
      : qty = TextEditingController(text: qtyText(jD(l, 'remaining_qty'))),
        price = TextEditingController(text: l['unit_price'] != null ? '${l['unit_price']}' : ''),
        tax = TextEditingController(text: l['gst_rate'] != null ? '${l['gst_rate']}' : '');
  final Json l;
  bool on = true;
  final TextEditingController qty;
  final TextEditingController price;
  final TextEditingController tax;
  int get id => jInt(l, 'pr_item_id')!;
  double get max => jD(l, 'remaining_qty');
  String get name => jStr(l, 'item_name') ?? 'Item';
}

/// Accounts: upload the Tally PO of the one vendor the purchaser sent.
Future<bool> deskUploadPo(BuildContext context, Json h) async {
  final pr = asJson(h['pr']);
  final rfq = asJson(h['rfq']);
  final vendor = asJson(h['vendor']);
  final needsCostCenter = jBool(pr, 'needs_cost_center');
  final loaded = await withLoading(context, () async {
    final stores = asList(await Api.get('/store/locations', query: {'all_plants': true})).where((l) => l['is_active'] != false).toList();
    final branches = asList(await Api.get('/organization/branches').catchError((_) => <dynamic>[]));
    Json? fullPr;
    try {
      fullPr = asJson(await Api.get('/p2p/requests/${pr['id']}'));
    } catch (_) {}
    List<Json> costCenters = const [];
    if (needsCostCenter) {
      try {
        costCenters = jList(asJson(await Api.get('/p2p/account-assignment/options', query: {'kind': 'cost_center'})), 'options');
      } catch (_) {}
    }
    return (stores: stores, branches: branches, pr: fullPr, costCenters: costCenters);
  });
  if (loaded == null || !context.mounted) return false;
  int? storeId;
  final targets = jList(loaded.pr, 'items').map((i) => (jStr(i, 'ship_to') ?? '').trim()).where((s) => s.isNotEmpty).toSet();
  if (targets.length == 1) {
    final b = loaded.branches.where((b) => '${b['name']} (${b['code']})' == targets.first).firstOrNull;
    if (b != null) {
      final first = loaded.stores.where((l) => jInt(l, 'branch_id') == jInt(b, 'id')).toList()
        ..sort((a, c) => (jStr(a, 'name') ?? '').compareTo(jStr(c, 'name') ?? ''));
      if (first.isNotEmpty) storeId = jInt(first.first, 'id');
    }
  }
  final lines = jList(h, 'lines').where((l) => jD(l, 'remaining_qty') > eps).map(_DeskLine.new).toList();
  final tallyNo = TextEditingController();
  MultipartFile? file;
  DateTime? expected;
  int? costCenterId;
  final days = jInt(h, 'delivery_days');
  double qtyOf(_DeskLine l) => double.tryParse(l.qty.text.trim()) ?? l.max;
  double priceOf(_DeskLine l) => double.tryParse(l.price.text.trim()) ?? 0;
  double? taxOf(_DeskLine l) => l.tax.text.trim().isEmpty ? null : double.tryParse(l.tax.text.trim());

  return showFormSheet(
    context,
    title: 'Upload PO',
    saveLabel: 'Upload',
    builder: (ctx, setS) {
      final ticked = lines.where((l) => l.on);
      final total = ticked.fold<double>(0, (s, l) => s + qtyOf(l) * priceOf(l) * (1 + (taxOf(l) ?? 0) / 100));
      return [
        Hint('${pr['number']} · ${rfq['number']} · ${vendor['name']} — attach the PO made in Tally; it goes to the purchaser for the terms pages, then for approval.'),
        const FormHeading('1. Tally PO'),
        AppTextField(label: 'Tally PO no.', required: true, controller: tallyNo, hint: 'e.g. PO/0042/26-27'),
        _filePickRow(file, 'Tally PO print (PDF) *', () async {
          final f = await Files.pickFile(extensions: ['pdf']);
          if (f != null) setS(() => file = f);
        }),
        const Hint('PDF only · up to 15 MB'),
        const FormHeading('2. Vendor'),
        Text('${vendor['name']}', style: const TextStyle(fontWeight: FontWeight.w600)),
        const Hint('The purchaser sent this vendor, so the PO is made for it.'),
        const FormHeading('3. Delivery'),
        AppSelect<int>(
          label: 'Deliver to store',
          required: true,
          value: storeId,
          options: [for (final s in loaded.stores) Option(jInt(s, 'id')!, '${s['code']} — ${s['name']}')],
          onChanged: (o) => setS(() => storeId = o?.value),
        ),
        const Hint("The store's address is the PO's delivery address; the GRN is done there."),
        if (days != null) ...[
          MiniField('Expected delivery',
              '$days day${days == 1 ? '' : 's'} after the PO — ${fmtDate(DateTime.now().add(Duration(days: days)))} if the PO is uploaded today'),
          Hint('Filled by the purchaser${jStr(rfq, 'buyer_name') != null ? ' (${rfq['buyer_name']})' : ''} when sending this vendor. To change it, ask the purchaser.'),
        ] else ...[
          DateField(label: 'Expected delivery', value: expected, onChanged: (d) => setS(() => expected = d)),
          if (jStr(rfq, 'delivery_lead_time') != null) Hint("Vendor's lead time: ${rfq['delivery_lead_time']}"),
        ],
        if (needsCostCenter) ...[
          AppSelect<int>(
            label: 'Cost centre (charged to)',
            required: true,
            value: costCenterId,
            options: [for (final c in loaded.costCenters) Option(jInt(c, 'id')!, jStr(c, 'label') ?? '')],
            onChanged: (o) => setS(() => costCenterId = o?.value),
          ),
          const Hint('A department running-cost purchase is charged to a cost centre; Finance books the invoice to it.'),
        ],
        FormHeading('4. Lines on this PO (prices as on the Tally PO)'),
        if (lines.isEmpty) const Hint('Every awarded quantity of this vendor is already on a PO, so there is nothing left to upload.'),
        for (final l in lines)
          InnerCard(children: [
            PickTile(
              selected: l.on,
              onTap: () => setS(() => l.on = !l.on),
              title: '${jStr(l.l, 'item_code') != null ? '${l.l['item_code']} — ' : ''}${l.name}',
              subtitle: 'Left to order: ${fmtQty(l.max)} ${jStr(l.l, 'unit') ?? ''}',
            ),
            if (l.on) ...[
              AppTextField(label: 'Quantity', required: true, controller: l.qty, keyboardType: AppTextField.number, onChanged: (_) => setS(() {})),
              const SizedBox(height: 8),
              AppTextField(label: 'Unit price', required: true, controller: l.price, keyboardType: AppTextField.number, onChanged: (_) => setS(() {})),
              const SizedBox(height: 8),
              AppTextField(label: 'Tax %', required: true, controller: l.tax, keyboardType: AppTextField.number, onChanged: (_) => setS(() {})),
            ],
          ]),
        Text('PO value (incl. tax): ${money(total)}', style: const TextStyle(fontWeight: FontWeight.w700)),
        const Hint("The boxes start with the vendor's quoted rate and GST; change them to match the Tally PO. Lower a quantity to order less than is "
            'left (the rest can go on another PO). Un-tick a line to leave it off this PO. The PO goes to the purchaser, who adds the terms pages; '
            'saving them sends it for approval. The store receives it only after Move to GRN.'),
      ];
    },
    onSave: () async {
      final ticked = lines.where((l) => l.on).toList();
      final problems = <String>[
        if (tallyNo.text.trim().isEmpty) 'Enter the Tally PO number — the voucher number of this PO in Tally.',
        if (file == null) 'Attach the Tally PO print as a PDF (print it from Tally to PDF).',
        if (storeId == null) 'Pick the store the goods are delivered to.',
        if (needsCostCenter && costCenterId == null) 'Pick the cost centre this department purchase is charged to.',
        if (ticked.isEmpty) 'Tick at least one line to put on this PO.',
      ];
      final badQty = ticked.where((l) => !(qtyOf(l) > 0) || qtyOf(l) > l.max + eps).map((l) => '${l.name} (up to ${fmtQty(l.max)})');
      if (badQty.isNotEmpty) problems.add('Quantity must be more than 0 and not above what is left to order for: ${badQty.join(', ')}.');
      final unpriced = ticked.where((l) => !(priceOf(l) > 0)).map((l) => l.name);
      if (unpriced.isNotEmpty) problems.add('Enter the unit price (as on the Tally PO) for: ${unpriced.join(', ')}.');
      final noTax = ticked.where((l) => taxOf(l) == null).map((l) => l.name);
      if (noTax.isNotEmpty) problems.add('Enter the GST / tax % (as on the Tally PO; type 0 if the item is exempt) for: ${noTax.join(', ')}.');
      final badTax = ticked.where((l) => taxOf(l) != null && (taxOf(l)! < 0 || taxOf(l)! > 100)).map((l) => l.name);
      if (badTax.isNotEmpty) problems.add('Tax % must be between 0 and 100 for: ${badTax.join(', ')}.');
      if (problems.isNotEmpty) throw problems.join(' ');
      final details = {
        'vendor_quotation_id': h['vendor_quotation_id'],
        if (needsCostCenter) 'cost_center_id': costCenterId,
        'ship_to_location_id': storeId,
        if (days == null && expected != null) 'expected_delivery': apiDate(expected!),
        'lines': [
          for (final l in ticked) {'pr_item_id': l.id, 'quantity': qtyOf(l), 'unit_price': priceOf(l), 'tax_rate': taxOf(l)},
        ],
      };
      await Api.post('/p2p/po-desk/handoffs/${h['id']}/upload-po',
          data: formData({'tally_po_no': tallyNo.text.trim(), 'details': jsonText(details), 'file': file}));
    },
  );
}

/// New vendor: Accounts confirm the GST certificate and bank proof were checked.
Future<bool> papersChecked(BuildContext context, Json h) {
  final note = TextEditingController();
  return showFormSheet(
    context,
    title: 'Papers checked',
    saveLabel: 'Confirm',
    builder: (ctx, setS) => [
      Hint('${asJson(h['vendor'])['name']} is a new vendor: confirm you checked its GST certificate and bank proof.'),
      AppTextField(
          label: 'Note (optional)', controller: note, maxLines: 3,
          hint: 'e.g. GSTIN verified on the GST portal; bank details match the cancelled cheque'),
      const Hint("Your name and today's date are kept with the entry. Uploading the PO is allowed after this."),
    ],
    onSave: () async {
      await Api.post('/p2p/po-desk/handoffs/${h['id']}/papers-checked', data: {'note': note.text.trim().isEmpty ? null : note.text.trim()});
    },
  );
}

const _poStatus = <String, (String, int)>{
  'draft': ('Not sent for approval yet', 0xFFD97706),
  'issued': ('Approved', 0xFF16A34A),
  'acknowledged': ('Approved', 0xFF16A34A),
  'partially_fulfilled': ('Partly received', 0xFFD97706),
  'fulfilled': ('Received', 0xFF16A34A),
  'cancelled': ('Cancelled', 0xFF94A3B8),
};

(String, Color) _deskPoStatus(Json po, String state) {
  final approved = poIsApproved(po, state);
  final s = jStr(po, 'status') ?? '';
  final waiting = s != 'cancelled' && !approved && !const ['partially_fulfilled', 'fulfilled'].contains(s);
  final w = jStr(po, 'waiting_on');
  if (waiting && w == 'buyer_terms') return ("Waiting for purchaser's terms", const Color(0xFFF59E0B));
  if (waiting && w == 'accounts_reupload') return ('Returned - Accounts to upload a corrected Tally PO', const Color(0xFFF59E0B));
  if (waiting) {
    final as = jStr(asJson(po['approval']), 'status');
    return (poWaitingText(po), Color(as == 'rejected' || as == 'returned' ? 0xFFDC2626 : 0xFF2563EB));
  }
  if (poIsRejected(po)) return ('Rejected in approval', const Color(0xFFDC2626));
  if (approved && s == 'draft') return ('Approved', const Color(0xFF16A34A));
  final p = _poStatus[s];
  return (p?.$1 ?? humanize(s), Color(p?.$2 ?? 0xFF64748B));
}

/// One vendor sent to Accounts: Details · Documents · Purchase orders, with Upload PO,
/// Papers checked, Move to GRN, Close PO and Ask to reopen.
class HandoffScreen extends StatefulWidget {
  const HandoffScreen({super.key, required this.handoffId});
  final int handoffId;

  @override
  State<HandoffScreen> createState() => _HandoffScreenState();
}

class _HandoffScreenState extends State<HandoffScreen> {
  Json? _h;
  Object? _error;
  String? _tab;
  String _notice = '';
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final h = asJson(await Api.get('/p2p/po-desk/handoffs/${widget.handoffId}'));
      if (mounted) {
        setState(() {
          _h = h;
          _error = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _run(Future<String?> Function() fn) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _notice = '';
    });
    final msg = await fn();
    if (!mounted) return;
    setState(() {
      _busy = false;
      if (msg != null) _notice = msg;
    });
    if (msg != null) _load();
  }

  @override
  Widget build(BuildContext context) {
    final h = _h;
    if (!P2pAccess.can('purchase_orders', 'view')) {
      return const SubPage(
          title: 'Sent to Accounts',
          body: EmptyView("You don't have 'View' permission on Procurement › Purchase Orders. Ask an admin to add it to one of your roles in "
              'Organization › Role & Permissions.'));
    }
    if (h == null) {
      return SubPage(title: 'Sent to Accounts', body: _error != null ? ErrorView(_error!, onRetry: _load) : const LoadingView());
    }
    final canCreate = P2pAccess.can('purchase_orders', 'create');
    final canEdit = P2pAccess.can('purchase_orders', 'edit');
    final seeDocs = P2pAccess.feat('purchase_orders', 'documents', 'view');
    final seePrices = P2pAccess.feat('purchase_orders', 'prices', 'view');
    final rfq = asJson(h['rfq']);
    final pr = asJson(h['pr']);
    final vendor = asJson(h['vendor']);
    final state = jStr(h, 'state') ?? '';
    final withdrawn = h['withdrawn_at'] != null;
    final pos = jList(h, 'purchase_orders')..sort((a, b) => naturalCompare(jStr(a, 'po_number') ?? '', jStr(b, 'po_number') ?? ''));
    final livePos = pos.where((p) => jStr(p, 'status') != 'cancelled').toList();
    final reopenReq = h['reopen_request'] is Map ? asJson(h['reopen_request']) : null;
    final reopenPending = jStr(reopenReq, 'status') == 'pending' ? reopenReq : null;
    final lines = jList(h, 'lines');
    final remaining = lines.any((l) => jD(l, 'remaining_qty') > 1e-6);
    final newVendor = jBool(h, 'is_new_vendor') || jBool(vendor, 'is_new');
    final papersDone = h['papers_checked_at'] != null;
    final papersRequired = h['papers_required'] != false;
    final iAmBuyer = P2pAccess.me != null && P2pAccess.me == jInt(rfq, 'buyer_id');
    final uploadWhy = !canCreate
        ? 'Uploading a PO needs Create on Procurement › Purchase Orders. Ask an admin to add it to your role in Organization › Role & Permissions.'
        : reopenPending != null
            ? 'A request to take this vendor back is waiting for approval; wait for the decision first.'
            : newVendor && papersRequired && !papersDone
                ? "This is a new vendor: check its papers (GST certificate and bank proof) first, then confirm with 'Papers checked'."
                : !remaining
                    ? 'Every awarded quantity of this vendor is already on a PO.'
                    : '';
    final canAskReopen = canEdit && !withdrawn && reopenPending == null && state != 'closed';
    final tabs = [
      ('details', 'Details', null as int?),
      if (seeDocs) ('documents', 'Documents (${jList(h, 'documents').length})', null),
      ('orders', 'Purchase orders (${pos.length})', null),
    ];
    final tab = tabs.any((t) => t.$1 == _tab) ? _tab! : (pos.isNotEmpty ? 'orders' : 'details');
    final anyPrice = seePrices && lines.any((l) => l['unit_price'] != null);
    final shipTo = <String, String?>{
      for (final l in lines)
        if (jStr(l, 'ship_to') != null) jStr(l, 'ship_to')!: jStr(l, 'ship_to_address'),
    };

    return SubPage(
      title: jStr(vendor, 'name') ?? 'Sent to Accounts',
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(padding: const EdgeInsets.only(top: 12, bottom: 24), children: [
          Padding(padding: const EdgeInsets.only(bottom: 8), child: Hint('Sent to Accounts · ${rfq['number']} · ${pr['number']}')),
          Padding(
            padding: EdgeInsets.zero,
            child: Column(children: [
              if (_notice.isNotEmpty) NoteBox(_notice, tone: NoteTone.ok),
              if (withdrawn)
                NoteBox('This vendor was taken back from Accounts on ${fmtDate(h['withdrawn_at'])}'
                    '${jStr(h, 'withdrawn_reason') != null ? ': ${h['withdrawn_reason']}' : ''}. Nothing more can be done here; '
                    'if the purchaser sends it again it appears as a new entry.'),
              if (reopenPending != null && !withdrawn)
                reopenBanner(reopenPending,
                    effect: 'Until it is decided, uploading, moving and closing are paused. If it is approved, the PO is cancelled — cancel it in Tally too.',
                    action: iAskedReopen(reopenPending)
                        ? secondaryBtn('Withdraw request', _busy
                            ? null
                            : () => _run(() async => await withdrawReopen(context, rfqId: jInt(rfq, 'id')!, requestId: jInt(reopenPending, 'id')!)
                                ? 'The request to take this vendor back was withdrawn.'
                                : null))
                        : null),
            ]),
          ),
          SegmentRow(underline: true, items: tabs, selected: tab, onTap: (t) => setState(() => _tab = t)),
          if (tab == 'details') ...[
            DetailSection('${rfq['number']} · ${vendor['name']}', children: [
              Text('Sent to Accounts by ${jStr(h, 'sent_by_name') ?? 'the purchaser'} on ${fmtDateTime(h['sent_at'])}. '
                  'Make the PO in Tally for the lines below and upload it here.'),
              const SizedBox(height: 6),
              Wrap(spacing: 6, runSpacing: 4, children: [
                Pill(withdrawn ? 'Taken back' : jStr(h, 'state_label') ?? state,
                    Color(handoffStateHex[withdrawn ? 'withdrawn' : state] ?? 0xFF64748B)),
                if (jBool(vendor, 'is_new')) const Pill('New vendor', Color(0xFFD97706)),
                if (reopenPending != null) const Pill('Reopen requested', Color(0xFFDC2626)),
              ]),
              const Divider(height: 24),
              const Caps('Requisition and RFQ'),
              FieldRow(
                  'RFQ',
                  P2pAccess.can('rfq', 'view')
                      ? linkBtn('${rfq['number']}', () => openScreen(context, RfqDetailScreen(rfqId: jInt(rfq, 'id')!)))
                      : rfq['number']),
              FieldRow('Requisition', linkBtn('${pr['number']}', () => openScreen(context, PrDetailScreen(prId: jInt(pr, 'id')!)))),
              FieldRow('Purpose', purposeLabels[jStr(pr, 'purpose')] ?? jStr(pr, 'purpose')),
              FieldRow('Project / charged to', jStr(pr, 'project_label')),
              FieldRow('Requester', jStr(pr, 'requester_name')),
              FieldRow('Purchaser', jStr(rfq, 'buyer_name')),
              if (jBool(pr, 'needs_cost_center')) const FieldRow('Cost centre', 'Not named on the requisition: pick one when you upload the PO.'),
              const Divider(height: 24),
              const Caps('Vendor'),
              FieldRow('Vendor', vendor['name']),
              FieldRow('GSTIN', jStr(vendor, 'gstin')),
              FieldRow('Vendor status', jStr(vendor, 'status') == null ? null : typeLabel(jStr(vendor, 'status')!)),
              if (newVendor)
                FieldRow(
                    'Papers (GST, bank proof)',
                    papersDone
                        ? 'Checked by ${jStr(h, 'papers_checked_by_name') ?? 'an Accounts user'} on ${fmtDate(h['papers_checked_at'])}'
                            '${jStr(h, 'papers_check_note') != null ? ' — ${h['papers_check_note']}' : ''}'
                        : papersRequired
                            ? 'Not checked yet — an Accounts user must check the shared papers before the PO is uploaded.'
                            : 'Not checked — optional for now; the PO can be uploaded without it.'),
              const Divider(height: 24),
              const Caps('Ship to'),
              if (shipTo.isEmpty) const FieldRow('Plant', null),
              for (final e in shipTo.entries)
                FieldRow(e.key,
                    e.value ?? 'No address saved for this plant - add it in Organization › Branches › ${e.key.replaceAll(RegExp(r'\s*\([^)]*\)\s*$'), '')} › Addresses'),
              const Divider(height: 24),
              const Caps('Terms from the RFQ'),
              FieldRow('Payment terms', jStr(rfq, 'payment_terms')),
              if (jInt(h, 'delivery_days') != null)
                FieldRow('Delivery (from the purchaser)', '${h['delivery_days']} day${h['delivery_days'] == 1 ? '' : 's'} after the PO date'),
              FieldRow('Delivery lead time', jStr(rfq, 'delivery_lead_time')),
              if (jStr(rfq, 'late_delivery_clause') != null) FieldRow('Late delivery clause', rfq['late_delivery_clause']),
              if (jStr(h, 'note') != null) ...[const Divider(height: 24), FieldRow('Note from the purchaser', h['note'])],
            ]),
            DetailSection('Awarded lines', children: [
              if (lines.isEmpty) const Text('No line is awarded to this vendor.'),
              for (final l in lines)
                InnerCard(children: [
                  Text('${jStr(l, 'item_code') != null ? '${l['item_code']} — ' : ''}${l['item_name']}', style: const TextStyle(fontWeight: FontWeight.w600)),
                  Hint([
                    jStr(l, 'order_project_display') ??
                        (jStr(l, 'project_inhouse') == 'Project' ? jStr(pr, 'project_label') : jStr(l, 'project_inhouse')) ??
                        jStr(pr, 'project_label'),
                    if (jStr(l, 'ship_to') != null) 'Ship to ${l['ship_to']}',
                  ].whereType<String>().join(' · ')),
                  const SizedBox(height: 6),
                  MiniGrid([
                    MiniField('Awarded', '${fmtQty(l['awarded_qty'])} ${jStr(l, 'unit') ?? ''}'),
                    MiniField('On a PO', fmtQty(l['on_po_qty'])),
                    MiniField('Left', fmtQty(l['remaining_qty'])),
                    if (anyPrice) MiniField('Rate', money(l['unit_price'])),
                    if (anyPrice && l['gst_rate'] != null) MiniField('GST %', '${l['gst_rate']}%'),
                  ]),
                ]),
            ]),
          ],
          if (tab == 'documents' && seeDocs)
            DetailSection('Documents shared by the purchaser', children: [
              const Hint('Vendor papers from the vendor master (GST certificate, bank proof and so on) for setting the vendor up in Tally.'),
              const SizedBox(height: 8),
              if (jList(h, 'documents').isEmpty)
                Text(jBool(vendor, 'is_new')
                    ? 'The purchaser shared no document for this new vendor. Ask the purchaser to send the GST certificate and a cancelled cheque or bank letter.'
                    : 'The purchaser shared no document; the vendor is already known to Accounts.'),
              for (final d in jList(h, 'documents'))
                InnerCard(children: [
                  Hint(jStr(d, 'doc_type_label') ?? vendorDocLabel(jStr(d, 'doc_type') ?? '')),
                  linkBtn('${d['file_name']}',
                      () => openApiFile(context, '/p2p/po-desk/handoffs/${h['id']}/documents/${d['id']}/content', '${d['file_name']}')),
                ]),
            ]),
          if (tab == 'orders') ...[
            if (!withdrawn)
              DetailSection('Next step', children: [
                Text(remaining
                    ? 'Make the PO in Tally for this vendor, then Upload PO: it goes to the purchaser, who adds the terms pages and sends it to the PO '
                        'approvers and a Director. When it is approved, the purchaser sends it to the vendor and clicks Move to GRN so the store can receive it.'
                    : 'Every awarded quantity is on a PO. When a PO is approved, the purchaser clicks Move to GRN so the store can receive it. '
                        'A PO that will not be received in full can be closed short.'),
                const SizedBox(height: 8),
                if (newVendor && papersRequired)
                  NoteBox(
                      papersDone
                          ? 'Papers checked by ${jStr(h, 'papers_checked_by_name') ?? 'an Accounts user'} on ${fmtDate(h['papers_checked_at'])}.'
                          : 'New vendor — check the papers first. Open the shared GST certificate and bank proof (Documents), then confirm. '
                              'Upload PO stays off until then.${canCreate ? '' : ' Checking the papers needs Create on Procurement › Purchase Orders.'}',
                      tone: papersDone ? NoteTone.ok : NoteTone.warn,
                      child: !papersDone && canCreate
                          ? Padding(
                              padding: const EdgeInsets.only(top: 8),
                              child: Align(
                                alignment: Alignment.centerRight,
                                child: secondaryBtn('Papers checked', _busy
                                    ? null
                                    : () => _run(() async => await papersChecked(context, h) ? 'Papers recorded as checked. You can now upload the PO.' : null)),
                              ))
                          : null),
                Wrap(spacing: 8, runSpacing: 8, children: [
                  if (remaining)
                    primaryBtn('Upload PO', uploadWhy.isNotEmpty || _busy
                        ? null
                        : () => _run(() async => await deskUploadPo(context, h)
                            ? 'The PO was uploaded. It now goes to the purchaser, who adds the terms pages; saving them sends it for approval.'
                            : null)),
                  if (canAskReopen)
                    secondaryBtn('Ask to reopen', _busy
                        ? null
                        : () => _run(() async => await askToReopen(context,
                                rfqId: jInt(rfq, 'id')!,
                                rfqNumber: '${rfq['number']}',
                                vendors: [
                                  (vqId: jInt(h, 'vendor_quotation_id')!, name: '${vendor['name']}', poNumbers: livePos.map((p) => poLabel(p['po_number'], p['tally_po_number'])).toList()),
                                ])
                            ? "Your request was sent. The RFQ's purchaser has been asked to approve it; you will be told when it is decided."
                            : null)),
                ]),
                if (uploadWhy.isNotEmpty && remaining) Padding(padding: const EdgeInsets.only(top: 6), child: Hint('Upload PO: $uploadWhy')),
              ]),
            DetailSection('Purchase orders of this vendor', children: [
              if (pos.isEmpty) const Text('No PO has been uploaded for this vendor yet.'),
              for (final po in pos) _poCard(po, h, state, canCreate, canEdit, seePrices, iAmBuyer, reopenPending != null),
            ]),
            for (final po in livePos) PoApprovalSection(key: ValueKey('appr-${po['id']}-${po['status']}-${po['waiting_on']}'), poId: jInt(po, 'id')!, poNumber: poLabel(po['po_number'], po['tally_po_number'])),
          ],
        ]),
      ),
    );
  }

  Widget _poCard(Json po, Json h, String state, bool canCreate, bool canEdit, bool seePrices, bool iAmBuyer, bool reopenPending) {
    final st = _deskPoStatus(po, state);
    final cancelled = jStr(po, 'status') == 'cancelled';
    final a = poActionState(po, h, canEdit: canEdit, canMove: mayMoveToGrn(h));
    final rfqId = jInt(po, 'rfq_id') ?? jInt(asJson(h['rfq']), 'id')!;
    final off = _writtenOff(jList(po, 'items'));
    return Opacity(
      opacity: cancelled ? 0.6 : 1,
      child: InnerCard(children: [
        Row(children: [
          Expanded(child: PoNo(po: po['po_number'], tally: po['tally_po_number'], style: const TextStyle(fontWeight: FontWeight.w700, color: Brand.heading))),
          if (jStr(po, 'tally_po_number') == null && jStr(po, 'external_ref') != null) Flexible(child: Hint('Tally ${po['external_ref']}')),
        ]),
        const SizedBox(height: 4),
        po['closed_at'] != null ? const Pill('Closed short', Color(0xFF475569)) : Pill(st.$1, st.$2),
        if (po['closed_at'] != null)
          Hint('Closed ${fmtDate(po['closed_at'])}${jStr(po, 'closed_by_name') != null ? ' by ${po['closed_by_name']}' : ''}'
              '${jStr(po, 'close_reason') != null ? ': ${po['close_reason']}' : ''}'),
        const SizedBox(height: 4),
        if (po['released_to_store_at'] != null)
          Hint('Sent to store ${fmtDate(po['released_to_store_at'])}${jStr(po, 'released_to_store_by_name') != null ? ' by ${po['released_to_store_by_name']}' : ''}')
        else if (jBool(po, 'store_release_required') && !cancelled)
          Hint(a.approved ? 'Approved - purchaser moves it to GRN' : 'After approval: purchaser moves it to GRN', color: const Color(0xFF7C3AED)),
        if (off.isNotEmpty) Hint('Written off: $off', color: Brand.danger),
        if (seePrices) Hint('Value (incl. tax): ${money(po['total_value'])}'),
        if (!cancelled) ...[
          const SizedBox(height: 8),
          if (jStr(po, 'waiting_on') == 'accounts_reupload' && canCreate && canEdit)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: primaryBtn('Upload corrected Tally PO', _busy || reopenPending
                  ? null
                  : () => _run(() async => await reuploadTallyPo(context,
                          poId: jInt(po, 'id')!, rfqId: rfqId, poNumber: poLabel(po['po_number'], po['tally_po_number']), currentTallyNo: jStr(po, 'external_ref'))
                      ? 'The corrected Tally PO was uploaded for ${po['po_number']}. It now goes to the purchaser, who adds the terms pages.'
                      : null)),
            ),
          if (iAmBuyer)
            PoVendorActions(key: ValueKey('pva-${po['id']}-${po['status']}-${po['waiting_on']}'), poId: jInt(po, 'id')!, poNumber: poLabel(po['po_number'], po['tally_po_number']), onChanged: _load)
          else
            Align(
              alignment: Alignment.centerLeft,
              child: linkBtn('Open the uploaded Tally PO', () => openApiFile(context, '/p2p/rfqs/$rfqId/po-draft/${po['id']}/document/content',
                  jStr(po, 'document_filename') ?? '${poLabel(po['po_number'], po['tally_po_number']).replaceAll('/', '-')}.pdf', query: {'with_terms': false})),
            ),
          if (a.open && (a.needsMove || a.approved)) ...[
            const SizedBox(height: 8),
            Wrap(spacing: 8, runSpacing: 8, children: [
              if (a.needsMove)
                secondaryBtn('Move to GRN', a.moveWhy.isNotEmpty || _busy
                    ? null
                    : () => _run(() async => await moveToGrn(context, po)
                        ? 'PO ${poLabel(po['po_number'], po['tally_po_number'])} was moved to GRN: the store can now receive it. The purchaser and the requester were told.'
                        : null)),
              if (a.approved) secondaryBtn('Close PO', a.closeWhy.isNotEmpty || _busy ? null : () => _run(() => closePo(context, po)), color: Brand.danger),
            ]),
            if (a.needsMove && a.moveWhy.isNotEmpty) Hint('Move to GRN is off: ${a.moveWhy}'),
            if (a.approved && a.closeWhy.isNotEmpty) Hint('Close PO is off: ${a.closeWhy}'),
          ],
        ],
      ]),
    );
  }
}

/// The "Accounts" tab of a PO made from Send to Accounts: where the vendor stands, Move to GRN, Close PO, Ask to reopen.
class PoAccountsSection extends StatefulWidget {
  const PoAccountsSection({super.key, required this.handoffId, required this.poId, required this.onChanged});
  final int handoffId;
  final int poId;
  final VoidCallback onChanged;

  @override
  State<PoAccountsSection> createState() => _PoAccountsSectionState();
}

class _PoAccountsSectionState extends State<PoAccountsSection> {
  Json? _h;
  Object? _error;
  String _notice = '';
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final h = asJson(await Api.get('/p2p/po-desk/handoffs/${widget.handoffId}'));
      if (mounted) {
        setState(() {
          _h = h;
          _error = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _run(Future<String?> Function() fn) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _notice = '';
    });
    final msg = await fn();
    if (!mounted) return;
    setState(() {
      _busy = false;
      if (msg != null) _notice = msg;
    });
    if (msg != null) {
      await _load();
      widget.onChanged();
    }
  }

  @override
  Widget build(BuildContext context) {
    final h = _h;
    if (h == null) {
      if (_error != null) {
        return Padding(
          padding: const EdgeInsets.symmetric(vertical: 16),
          child: ErrorView(_error!, onRetry: _load),
        );
      }
      return const LoadingView();
    }
    final canEdit = P2pAccess.can('purchase_orders', 'edit');
    final po = jList(h, 'purchase_orders').where((p) => jInt(p, 'id') == widget.poId).firstOrNull;
    final withdrawn = h['withdrawn_at'] != null;
    final state = jStr(h, 'state') ?? '';
    final rfq = asJson(h['rfq']);
    final reopenReq = h['reopen_request'] is Map ? asJson(h['reopen_request']) : null;
    final reopenPending = jStr(reopenReq, 'status') == 'pending' ? reopenReq : null;
    final canAskReopen = canEdit && !withdrawn && reopenPending == null && state != 'closed';
    final a = po == null ? null : poActionState(po, h, canEdit: canEdit, canMove: mayMoveToGrn(h));
    final livePos = jList(h, 'purchase_orders').where((p) => jStr(p, 'status') != 'cancelled').toList();
    return DetailSection('Accounts', children: [
      if (_notice.isNotEmpty) NoteBox(_notice, tone: NoteTone.ok),
      Wrap(spacing: 6, runSpacing: 4, children: [
        Pill(withdrawn ? 'Taken back' : jStr(h, 'state_label') ?? state, Color(handoffStateHex[withdrawn ? 'withdrawn' : state] ?? 0xFF64748B)),
        if (reopenPending != null) const Pill('Reopen requested', Color(0xFFDC2626)),
      ]),
      const SizedBox(height: 6),
      Hint('Sent to Accounts by ${jStr(h, 'sent_by_name') ?? 'the purchaser'} on ${fmtDate(h['sent_at'])} · ${rfq['number']}'
          '${jStr(po, 'external_ref') != null ? ' · Tally PO ${po!['external_ref']}' : ''}'),
      const SizedBox(height: 8),
      if (withdrawn)
        NoteBox('This vendor was taken back from Accounts on ${fmtDate(h['withdrawn_at'])}'
            '${jStr(h, 'withdrawn_reason') != null ? ': ${h['withdrawn_reason']}' : ''}. Nothing more can be done on this PO.'),
      if (reopenPending != null && !withdrawn)
        reopenBanner(reopenPending,
            effect: 'Until it is decided, moving and closing are paused.',
            action: iAskedReopen(reopenPending)
                ? secondaryBtn('Withdraw request', _busy
                    ? null
                    : () => _run(() async => await withdrawReopen(context, rfqId: jInt(rfq, 'id')!, requestId: jInt(reopenPending, 'id')!)
                        ? 'The request to take this vendor back was withdrawn.'
                        : null))
                : null),
      if (po != null && po['closed_at'] != null)
        Hint('Closed short on ${fmtDate(po['closed_at'])}${jStr(po, 'closed_by_name') != null ? ' by ${po['closed_by_name']}' : ''}'
            '${jStr(po, 'close_reason') != null ? ': ${po['close_reason']}' : ''}.'
            '${_writtenOff(jList(po, 'items')).isNotEmpty ? ' Written off: ${_writtenOff(jList(po, 'items'))}.' : ''}'),
      if (po != null && po['released_to_store_at'] != null)
        Hint('Sent to store on ${fmtDate(po['released_to_store_at'])}${jStr(po, 'released_to_store_by_name') != null ? ' by ${po['released_to_store_by_name']}' : ''}.'),
      if (!withdrawn && a != null) ...[
        const SizedBox(height: 8),
        Wrap(spacing: 8, runSpacing: 8, children: [
          if (a.open && a.needsMove)
            secondaryBtn('Move to GRN', a.moveWhy.isNotEmpty || _busy
                ? null
                : () => _run(() async => await moveToGrn(context, po!)
                    ? 'PO ${poLabel(po['po_number'], po['tally_po_number'])} was moved to GRN: the store can now receive it. The purchaser and the requester were told.'
                    : null)),
          if (a.open && a.approved) secondaryBtn('Close PO', a.closeWhy.isNotEmpty || _busy ? null : () => _run(() => closePo(context, po!)), color: Brand.danger),
          if (canAskReopen)
            secondaryBtn('Ask to reopen', _busy
                ? null
                : () => _run(() async => await askToReopen(context, rfqId: jInt(rfq, 'id')!, rfqNumber: '${rfq['number']}', vendors: [
                          (vqId: jInt(h, 'vendor_quotation_id')!, name: '${asJson(h['vendor'])['name']}', poNumbers: livePos.map((p) => poLabel(p['po_number'], p['tally_po_number'])).toList()),
                        ])
                    ? "Your request was sent. The RFQ's purchaser has been asked to approve it; you will be told when it is decided."
                    : null)),
        ]),
        if (a.open && a.needsMove && a.moveWhy.isNotEmpty) Hint('Move to GRN is off: ${a.moveWhy}'),
        if (a.open && a.approved && a.closeWhy.isNotEmpty) Hint('Close PO is off: ${a.closeWhy}'),
      ],
      if (po != null && a != null && !a.open && po['closed_at'] == null)
        Hint(poIsRejected(po)
            ? 'This PO was rejected in approval; nothing more can be done on it here. The vendor needs a new PO from Accounts.'
            : 'This PO is cancelled; nothing more can be done on it here.'),
      if (po == null) const Hint('This PO is not listed on its Sent to Accounts entry any more. Open the entry to see what happened.'),
      const SizedBox(height: 8),
      linkBtn('Open the Sent to Accounts entry', () async {
        await openScreen(context, HandoffScreen(handoffId: widget.handoffId));
        _load();
        widget.onChanged();
      }),
    ]);
  }
}
