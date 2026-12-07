import 'package:dio/dio.dart' show MultipartFile;
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'p2p_common.dart';
import '../../ui/po_no.dart';

// RFQ → Accounts hand-off (portal SendToAccountsDialog, BackToQuotesDialog,
// AdminRevertAwardsDialog, ReopenRequestDialog, RfqHandoffPanel).

/// Colour of a vendor's place with Accounts (portal HANDOFF_STATE_HEX).
const handoffStateHex = <String, int>{
  'awaiting_po': 0xFFD97706, 'reupload': 0xFFF59E0B, 'buyer_terms': 0xFFF59E0B, 'draft': 0xFF64748B,
  'in_approval': 0xFF2563EB, 'approved': 0xFF7C3AED, 'released': 0xFF16A34A, 'closed': 0xFF475569, 'withdrawn': 0xFF94A3B8,
};

const _mailLabel = <String, (String, int)>{
  'sent': ('Email sent', 0xFF16A34A),
  'partial': ('Email partly sent', 0xFFD97706),
  'links_only': ('Email sent (files as links)', 0xFF16A34A),
  'failed': ('Email failed', 0xFFDC2626),
};

/// Vendor document types the vendor master accepts (backend VENDOR_DOC_TYPES).
const vendorDocTypes = <Option<String>>[
  Option('gst_certificate', 'GST certificate'),
  Option('cancelled_cheque', 'Cancelled cheque'),
  Option('bank_proof', 'Bank letter / passbook copy'),
  Option('pan', 'PAN card'),
  Option('msme', 'MSME / Udyam certificate'),
  Option('iso', 'ISO certificate'),
  Option('other', 'Other'),
];

String vendorDocLabel(String t) => vendorDocTypes.where((o) => o.value == t).firstOrNull?.label ?? typeLabel(t);

const _bankTypes = ['cancelled_cheque', 'bank_proof'];

/// A new vendor's papers not yet ticked (the bank proof is one group: cheque OR bank letter).
List<String> _missingPapers(Json v, List<Json> ticked) {
  if (!jBool(v, 'is_new_vendor')) return const [];
  final required = jStrings(v, 'required_doc_types').expand((t) => t.split('|').map((x) => x.trim()).where((x) => x.isNotEmpty));
  final have = ticked.map((d) => jStr(d, 'doc_type')).toSet();
  final out = <String>[];
  var bankDone = false;
  for (final t in required) {
    if (_bankTypes.contains(t)) {
      if (bankDone) continue;
      bankDone = true;
      if (!_bankTypes.any(have.contains)) out.add('a cancelled cheque or a bank letter / passbook copy');
    } else if (!have.contains(t)) {
      out.add('the ${vendorDocLabel(t)}');
    }
  }
  return out;
}

bool _sendable(Json v) =>
    v['already_sent'] == null && v['vendor_id'] != null && jList(v, 'lines').any((l) => jD(l, 'remaining_qty') > 1e-6);

Future<Json?> _loadPreview(BuildContext context, int rfqId) =>
    withLoading(context, () async => asJson(await Api.get('/p2p/rfqs/$rfqId/send-to-accounts/preview')));

List<Json> _byName(List<Json> vendors) =>
    [...vendors]..sort((a, b) => (jStr(a, 'vendor_name') ?? '').compareTo(jStr(b, 'vendor_name') ?? ''));

/// Send to Accounts for PO. Returns the server's message about the email to Accounts, or null when cancelled.
Future<String?> sendToAccounts(BuildContext context, Json rfq) async {
  final rfqId = jInt(rfq, 'id')!;
  final preview = await _loadPreview(context, rfqId);
  if (preview == null || !context.mounted) return null;
  final vendors = _byName(jList(preview, 'vendors'));
  final deskUsers = jList(preview, 'po_desk_users');
  final picked = <int>{for (final v in vendors) if (_sendable(v)) jInt(v, 'vendor_quotation_id')!};
  final docs = <int, List<Json>>{for (final v in vendors) jInt(v, 'vendor_quotation_id')!: jList(v, 'documents')};
  final ticks = <int, Set<int>>{};
  final upType = <int, String?>{};
  final upFile = <int, MultipartFile?>{};
  final upBusy = <int>{};
  final upError = <int, String>{};
  final note = TextEditingController();
  String? mailMessage;
  var sent = false;

  final ok = await showFormSheet(
    context,
    title: 'Send to Accounts for PO',
    saveLabel: 'Send',
    builder: (ctx, setS) {
      final pickedVendors = vendors.where((v) => picked.contains(jInt(v, 'vendor_quotation_id'))).toList();
      return [
        Hint('${rfq['rfq_number']} · ${rfq['p2p_number'] ?? 'requisition'} — Accounts make the Tally PO for each vendor you send.'),
        if (deskUsers.isEmpty)
          const NoteBox(
              "Nobody is set up to receive this at Accounts. Ask the admin to tick 'Accounts: make the PO' for the Accounts role in "
              'Organization › Role & Permissions › Procurement › Purchase Orders, then send again.',
              tone: NoteTone.warn)
        else
          Hint('Goes to: ${deskUsers.map((u) => u['name']).join(', ')}'),
        if (vendors.isEmpty) const Text('No vendor has an award on this RFQ yet. Award the lines in Line quotes & comparison first.'),
        for (final v in vendors)
          Builder(builder: (_) {
            final vq = jInt(v, 'vendor_quotation_id')!;
            final on = picked.contains(vq);
            final canPick = _sendable(v);
            final lines = jList(v, 'lines').where((l) => jD(l, 'awarded_qty') > 0).toList();
            final anyPrice = lines.any((l) => l['unit_price'] != null);
            double value(Json l) => jD(l, 'remaining_qty') * jD(l, 'unit_price') * (1 + jD(l, 'gst_rate') / 100);
            final total = lines.where((l) => l['unit_price'] != null).fold<double>(0, (s, l) => s + value(l));
            final vDocs = docs[vq] ?? const <Json>[];
            final vTicks = ticks[vq] ?? <int>{};
            final missing = on ? _missingPapers(v, vDocs.where((d) => vTicks.contains(jInt(d, 'id'))).toList()) : const <String>[];
            final already = v['already_sent'] is Map ? asJson(v['already_sent']) : null;
            final status = jStr(v, 'vendor_status');
            return InnerCard(color: on ? const Color(0x0A2563EB) : null, children: [
              PickTile(
                selected: on,
                bold: true,
                onTap: canPick ? () => setS(() => on ? picked.remove(vq) : picked.add(vq)) : null,
                title: jStr(v, 'vendor_name') ?? 'Vendor not named',
              ),
              Wrap(spacing: 6, runSpacing: 4, children: [
                if (jBool(v, 'is_new_vendor')) const Pill('New vendor', Color(0xFFD97706)),
                if (already != null) Pill('Already sent ${fmtDate(already['sent_at'])}', const Color(0xFF16A34A)),
                if (already == null && v['vendor_id'] == null) const Pill('Not in vendor master', Color(0xFFDC2626)),
                if (already == null && v['vendor_id'] != null && !lines.any((l) => jD(l, 'remaining_qty') > 1e-6))
                  const Pill('Nothing left to send', Color(0xFF64748B)),
                if (status != null && status != 'active') Pill('Vendor $status', const Color(0xFFDC2626)),
              ]),
              const SizedBox(height: 6),
              for (final l in lines)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('${jStr(l, 'item_code') != null ? '${l['item_code']} — ' : ''}${l['item_name']}',
                        style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                    Hint('Qty to send ${fmtQty(l['remaining_qty'])} ${jStr(l, 'unit') ?? ''}'
                        '${jD(l, 'on_po_qty') > 0 ? ' (of ${fmtQty(l['awarded_qty'])}; ${fmtQty(l['on_po_qty'])} on a PO)' : ''}'
                        '${l['unit_price'] != null ? ' · rate ${money(l['unit_price'])}' : ''}'
                        '${l['gst_rate'] != null ? ' · GST ${l['gst_rate']}%' : ''}'
                        '${l['unit_price'] != null ? ' · ${money(value(l))}' : ''}'),
                  ]),
                ),
              if (anyPrice) ...[
                const SizedBox(height: 6),
                Text('Total (incl. GST): ${money(total)}', style: const TextStyle(fontWeight: FontWeight.w700)),
              ],
              if (on) ...[
                if (jBool(v, 'is_new_vendor')) ...[
                  const SizedBox(height: 10),
                  NoteBox(
                      missing.isNotEmpty
                          ? '${v['vendor_name']} is a new vendor — sharing its papers is optional. Not shared yet: ${missing.join(' and ')}. '
                              'Tick them below or upload them here (they are saved to the vendor master).'
                          : '${v['vendor_name']} is a new vendor — its GST certificate and bank proof are ticked.',
                      tone: missing.isNotEmpty ? NoteTone.warn : NoteTone.ok),
                ],
                const SizedBox(height: 6),
                const Caps('Documents to share with Accounts'),
                if (vDocs.isEmpty) Hint('No document is in the vendor master for ${v['vendor_name']} yet. Upload one below.'),
                for (final d in vDocs)
                  Row(children: [
                    Expanded(
                      child: PickTile(
                        selected: vTicks.contains(jInt(d, 'id')),
                        onTap: () => setS(() {
                          final set = ticks.putIfAbsent(vq, () => <int>{});
                          set.contains(jInt(d, 'id')) ? set.remove(jInt(d, 'id')) : set.add(jInt(d, 'id')!);
                        }),
                        title: '${d['file_name']}',
                        subtitle: jStr(d, 'doc_type_label') ?? vendorDocLabel(jStr(d, 'doc_type') ?? ''),
                      ),
                    ),
                    linkBtn('View', () => openApiFile(ctx, '/p2p/vendors/${v['vendor_id']}/documents/${d['id']}/content', '${d['file_name']}')),
                  ]),
                if (v['vendor_id'] != null) ...[
                  const SizedBox(height: 8),
                  const Caps('Upload a new document'),
                  const SizedBox(height: 6),
                  AppSelect<String>(
                    label: 'Document type',
                    value: upType[vq],
                    options: vendorDocTypes,
                    onChanged: (o) => setS(() => upType[vq] = o?.value),
                  ),
                  const SizedBox(height: 8),
                  Row(children: [
                    Expanded(child: Text(upFile[vq]?.filename ?? 'No file chosen', overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13))),
                    secondaryBtn(upFile[vq] == null ? 'Choose file' : 'Change', () async {
                      final f = await Files.pickFile(extensions: ['pdf', 'jpg', 'jpeg', 'png', 'docx', 'xlsx']);
                      if (f != null) setS(() => upFile[vq] = f);
                    }, icon: Icons.attach_file_rounded),
                  ]),
                  const Hint('PDF, photo, Word or Excel · up to 10 MB'),
                  const SizedBox(height: 6),
                  Align(
                    alignment: Alignment.centerRight,
                    child: secondaryBtn(upBusy.contains(vq) ? 'Uploading…' : 'Upload to vendor master & tick', upBusy.contains(vq)
                        ? null
                        : () async {
                            if (upType[vq] == null) {
                              setS(() => upError[vq] = 'Pick what kind of document this is (for example GST certificate), then upload.');
                              return;
                            }
                            if (upFile[vq] == null) {
                              setS(() => upError[vq] = 'Choose the file to upload.');
                              return;
                            }
                            setS(() {
                              upBusy.add(vq);
                              upError.remove(vq);
                            });
                            try {
                              final rows = asList(await Api.post('/p2p/vendors/${v['vendor_id']}/documents',
                                  data: formData({'doc_type': upType[vq], 'files': [upFile[vq]]})));
                              setS(() {
                                docs[vq] = [...vDocs, ...rows];
                                ticks.putIfAbsent(vq, () => <int>{}).addAll(rows.map((r) => jInt(r, 'id')).whereType<int>());
                                upFile[vq] = null;
                                upType[vq] = null;
                                upBusy.remove(vq);
                              });
                            } catch (e) {
                              setS(() {
                                upBusy.remove(vq);
                                upError[vq] = ApiClient.describe(e);
                              });
                            }
                          }),
                  ),
                  if (upError[vq] != null) Hint(upError[vq]!, color: Brand.danger),
                ],
              ],
            ]);
          }),
        if (vendors.isNotEmpty) ...[
          AppTextField(
              label: 'Note for Accounts (optional)', controller: note, maxLines: 2,
              hint: 'e.g. Vendor agreed 30 days credit; deliver to Plant 2 store'),
          const Hint("The RFQ's payment terms, delivery time and late-delivery clause go with it automatically."),
        ],
        if (pickedVendors.isNotEmpty) Hint('${pickedVendors.length} vendor${pickedVendors.length == 1 ? '' : 's'} will be sent.'),
      ];
    },
    onSave: () async {
      if (deskUsers.isEmpty) {
        throw "Nobody is set up to receive this at Accounts. Ask the admin to tick 'Accounts: make the PO' for the Accounts role, then send again.";
      }
      if (picked.isEmpty) throw 'Tick at least one vendor to send to Accounts.';
      final res = asJson(await Api.post('/p2p/rfqs/$rfqId/send-to-accounts', data: {
        'vendors': [
          for (final vq in picked) {'vendor_quotation_id': vq, 'document_ids': (ticks[vq] ?? <int>{}).toList()},
        ],
        'note': note.text.trim().isEmpty ? null : note.text.trim(),
      }));
      sent = true;
      mailMessage = jStr(asJson(res['mail']), 'message');
    },
  );
  if (!ok || !sent) return null;
  return 'Sent to Accounts. ${mailMessage ?? 'Accounts can now see it in Procurement › Purchase Orders.'}';
}

/// Vendor checklist + reason (Back to quotes / Revert awards).
Future<bool> _awardsSheet(
  BuildContext context, {
  required Json rfq,
  required bool admin,
}) async {
  final rfqId = jInt(rfq, 'id')!;
  final preview = await _loadPreview(context, rfqId);
  if (preview == null || !context.mounted) return false;
  final vendors = _byName(jList(preview, 'vendors').where((v) {
    final awarded = jList(v, 'lines').any((l) => jD(l, 'awarded_qty') > 0);
    return admin ? (v['already_sent'] != null || awarded) : (v['already_sent'] == null && awarded);
  }).toList());
  final picked = <int>{for (final v in vendors) jInt(v, 'vendor_quotation_id')!};
  final reason = TextEditingController();
  final minLen = admin ? 10 : 5;
  final buyer = jStr(rfq, 'buyer_name') ?? 'The purchaser';
  return showFormSheet(
    context,
    title: admin ? 'Revert awards (admin)' : 'Back to quotes',
    saveLabel: admin ? 'Revert awards' : 'Clear awards',
    builder: (ctx, setS) {
      final anySent = vendors.any((v) => picked.contains(jInt(v, 'vendor_quotation_id')) && v['already_sent'] != null);
      return [
        Hint(admin
            ? '${rfq['rfq_number']} — clears the awards at any stage, without approval. $buyer can then record quotes, add a new vendor and award again.'
            : '${rfq['rfq_number']} — clears the awards so you can choose the vendors again. No approval is needed.'),
        const FormHeading('Vendors'),
        if (vendors.isEmpty)
          Text(admin
              ? 'Nothing is awarded on this RFQ, so there is nothing to revert.'
              : 'No vendor holds an award that can be cleared here. A vendor already sent to Accounts is taken back with Ask to reopen.'),
        for (final v in vendors)
          Builder(builder: (_) {
            final vq = jInt(v, 'vendor_quotation_id')!;
            final n = jList(v, 'lines').where((l) => jD(l, 'awarded_qty') > 0).length;
            return PickTile(
              selected: picked.contains(vq),
              bold: true,
              onTap: () => setS(() => picked.contains(vq) ? picked.remove(vq) : picked.add(vq)),
              title: jStr(v, 'vendor_name') ?? 'Vendor not named',
              subtitle: '$n awarded line${n == 1 ? '' : 's'}${admin && v['already_sent'] != null ? ' · with Accounts' : ''}',
            );
          }),
        if (admin && anySent)
          const Hint(
              'A vendor with Accounts is taken back and any PO made for it is cancelled (also an approved one — the Partners are told). '
              'Cancel the Tally PO in Tally too.',
              color: Brand.danger),
        Hint(admin
            ? "A PO with goods received, a vendor bill, a payment or a bank guarantee can't be cancelled this way; the server will say which one — Accounts short-close it instead."
            : 'A line already on a PO cannot be taken back here; the server will say which one.'),
        AppTextField(
          label: admin ? 'Why are the awards reverted?' : 'Why are you going back?',
          required: true,
          controller: reason,
          maxLines: 3,
          hint: admin ? 'e.g. Wrong vendor awarded by mistake; purchaser to choose again' : 'e.g. Vendor revised the rate; choosing the second-lowest instead',
        ),
        Hint('At least $minLen characters.'),
      ];
    },
    onSave: () async {
      if (reason.text.trim().length < minLen) {
        throw admin
            ? "Write the reason (at least $minLen characters) — the purchaser and Accounts read it, and it is kept on the RFQ's history."
            : 'Write the reason (at least $minLen characters) — it is kept in the history of the RFQ and the requisition.';
      }
      if (picked.isEmpty) throw admin ? 'Tick at least one vendor whose award is reverted.' : 'Tick at least one vendor to take back to quotes.';
      await Api.post('/p2p/rfqs/$rfqId/${admin ? 'admin-revert-awards' : 'back-to-quotes'}',
          data: {'reason': reason.text.trim(), 'vendor_quotation_ids': picked.toList()});
    },
  );
}

/// Before Send to Accounts: clear the awards and choose again (no approval).
Future<bool> backToQuotes(BuildContext context, Json rfq) => _awardsSheet(context, rfq: rfq, admin: false);

/// Admin only, any stage, no approval: revert the awards.
Future<bool> adminRevertAwards(BuildContext context, Json rfq) => _awardsSheet(context, rfq: rfq, admin: true);

typedef ReopenVendor = ({int vqId, String name, List<String> poNumbers});

/// Ask to take vendors back from Accounts (needs Accounts' and the purchaser's approval).
Future<bool> askToReopen(BuildContext context, {required int rfqId, required String rfqNumber, required List<ReopenVendor> vendors}) {
  final picked = <int>{if (vendors.length == 1) vendors.first.vqId};
  final reason = TextEditingController();
  final anyPo = vendors.any((v) => v.poNumbers.isNotEmpty);
  return showFormSheet(
    context,
    title: 'Ask to reopen',
    saveLabel: 'Send request',
    builder: (ctx, setS) {
      final withPo = vendors.where((v) => picked.contains(v.vqId) && v.poNumbers.isNotEmpty).toList();
      return [
        Hint('$rfqNumber — take a vendor back from Accounts.'),
        NoteBox(
            anyPo
                ? "If it is approved: the vendor's PO is cancelled (cancel it in Tally too), the awards are cleared and the RFQ goes back to vendor "
                    "selection. It needs the approval of Accounts and of the RFQ's purchaser. If goods were already received or a bill was booked "
                    'on the PO, it cannot be taken back — Accounts close the PO short instead.'
                : 'If it is approved: Accounts stop making the PO (none is uploaded yet), the awards are cleared and the RFQ goes back to vendor '
                    "selection. It needs the approval of Accounts and of the RFQ's purchaser.",
            tone: NoteTone.warn),
        const FormHeading('Vendors to take back'),
        if (vendors.isEmpty) const Text('No vendor is with Accounts on this RFQ.'),
        for (final v in vendors)
          PickTile(
            selected: picked.contains(v.vqId),
            bold: true,
            onTap: () => setS(() => picked.contains(v.vqId) ? picked.remove(v.vqId) : picked.add(v.vqId)),
            title: v.name,
            subtitle: v.poNumbers.isEmpty ? null : 'PO ${v.poNumbers.join(', ')}',
          ),
        if (withPo.isNotEmpty)
          Hint('${withPo.map((v) => v.name).join(', ')} already ${withPo.length == 1 ? 'has' : 'have'} a PO — it will be cancelled if the request is approved.',
              color: const Color(0xFF92400E)),
        AppTextField(
            label: 'Why should this vendor be taken back?', required: true, controller: reason, maxLines: 3,
            hint: 'e.g. Vendor withdrew the quote / wrong item awarded'),
        const Hint('At least 10 characters. The approvers read it before they decide.'),
      ];
    },
    onSave: () async {
      if (picked.isEmpty) throw 'Tick at least one vendor to take back.';
      if (reason.text.trim().length < 10) throw 'Write the reason (at least 10 characters) — the approvers read it before they decide.';
      await Api.post('/p2p/rfqs/$rfqId/reopen-requests', data: {'vendor_quotation_ids': picked.toList(), 'reason': reason.text.trim()});
    },
  );
}

/// Withdraw my pending reopen request. True when withdrawn.
Future<bool> withdrawReopen(BuildContext context, {required int rfqId, required int requestId}) async {
  final yes = await confirmDialog(context,
      title: 'Withdraw the request?',
      message: 'The request to take the vendor back from Accounts is cancelled and nothing changes. You can ask again later.',
      confirmLabel: 'Withdraw request');
  if (!yes || !context.mounted) return false;
  return runAction(context, () => Api.post('/p2p/rfqs/$rfqId/reopen-requests/$requestId/withdraw'),
      success: 'The request to take the vendor back was withdrawn.');
}

/// Whether the pending reopen request was asked by the viewer.
bool iAskedReopen(Json? req) {
  if (req == null) return false;
  final by = jInt(req, 'requested_by_id');
  if (by != null) return by == P2pAccess.me;
  final name = jStr(P2pAccess.user, 'name');
  return name != null && jStr(req, 'requested_by_name') == name;
}

/// Red banner: a reopen request waits for approval.
Widget reopenBanner(Json req, {required String effect, Widget? action}) => NoteBox(
      'A request to take a vendor back from Accounts is waiting for approval. Asked by ${jStr(req, 'requested_by_name') ?? 'someone'} '
      'on ${fmtDate(req['created_at'])}: “${req['reason']}”. $effect',
      tone: NoteTone.error,
      child: action == null ? null : Padding(padding: const EdgeInsets.only(top: 8), child: Align(alignment: Alignment.centerRight, child: action)),
    );

/// "With Accounts": where each vendor stands after Send to Accounts.
class RfqHandoffList extends StatelessWidget {
  const RfqHandoffList({
    super.key,
    required this.handoffs,
    required this.canResend,
    required this.resendBusyId,
    required this.onResend,
    this.onOpenDesk,
  });
  final List<Json> handoffs;
  final bool canResend;
  final int? resendBusyId;
  final ValueChanged<Json> onResend;

  /// Accounts users (not the RFQ's purchaser): open the Sent to Accounts entry.
  final ValueChanged<Json>? onOpenDesk;

  @override
  Widget build(BuildContext context) {
    final rows = _byName(handoffs);
    return DetailSection('With Accounts', children: [
      const Hint('Vendors you sent to Accounts. Accounts upload the Tally PO; it then goes for approval, and the store can receive it once the PO is moved to GRN.'),
      const SizedBox(height: 8),
      for (final h in rows)
        Builder(builder: (_) {
          final gone = h['withdrawn_at'] != null;
          final mail = _mailLabel[jStr(h, 'mail_status')];
          final pos = poLabels(h['po_numbers'], h['tally_po_numbers']);
          return Opacity(
            opacity: gone ? 0.6 : 1,
            child: InnerCard(children: [
              Text(jStr(h, 'vendor_name') ?? '—', style: const TextStyle(fontWeight: FontWeight.w700, color: Brand.heading)),
              const SizedBox(height: 4),
              Wrap(spacing: 6, runSpacing: 4, children: [
                if (jBool(h, 'is_new_vendor')) const Pill('New vendor', Color(0xFFD97706)),
                gone
                    ? Pill('Taken back', Color(handoffStateHex['withdrawn']!))
                    : Pill(jStr(h, 'state_label') ?? '', Color(handoffStateHex[jStr(h, 'state')] ?? 0xFF64748B)),
                if (jBool(h, 'reopen_pending') && !gone) const Pill('Reopen requested', Color(0xFFDC2626)),
                if (mail != null) Pill(mail.$1, Color(mail.$2)),
              ]),
              const SizedBox(height: 6),
              MiniGrid([
                MiniField('PO', pos.isNotEmpty ? pos.join(', ') : (gone ? '—' : 'not uploaded yet')),
                MiniField('Sent', '${fmtDate(h['sent_at'])}${jStr(h, 'sent_by_name') != null ? '\nby ${h['sent_by_name']}' : ''}'),
              ]),
              if (jStr(h, 'mail_status') == 'failed' || jStr(h, 'mail_status') == 'partial')
                Hint(jStr(h, 'mail_error') ?? 'No reason was given by the mail server.', color: Brand.danger),
              if (!gone && (canResend || onOpenDesk != null))
                Wrap(spacing: 12, children: [
                  if (canResend)
                    linkBtn(resendBusyId == jInt(h, 'id') ? 'Sending…' : 'Resend email', resendBusyId == jInt(h, 'id') ? null : () => onResend(h)),
                  if (onOpenDesk != null) linkBtn('Open in Purchase Orders', () => onOpenDesk!(h)),
                ]),
            ]),
          );
        }),
    ]);
  }
}
