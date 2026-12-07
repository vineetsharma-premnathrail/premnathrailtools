import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/web_kit.dart' show AutoGrid;
import '../../ui/widgets.dart';
import 'fin_common.dart';

/// Finance › Payments › Old HR claims (portal finance/payments/old-hr-claims +
/// components/finance/OldHrClaimSheet.tsx). Expense claims approved in HR
/// before claim entry was removed (2026-12-04): Finance posts them to the books
/// and pays them here. No new claims can be raised anywhere.
/// Gate: Finance › Payments & Receipts › View (same as GET /accounts/hr-claims).
class OldHrClaimsTab extends StatelessWidget {
  const OldHrClaimsTab({super.key});

  @override
  Widget build(BuildContext context) => FinTabbedPage(
        title: 'Old HR claims',
        showHeader: false,
        tabs: [
          FinSubTab('Waiting for payment', (_) => const _ClaimList(waiting: true)),
          FinSubTab('Paid in the last 90 days', (_) => const _ClaimList(waiting: false)),
        ],
      );
}

const _modes = ['neft', 'rtgs', 'imps', 'upi', 'cheque', 'cash'];

int _byClaimNo(Json a, Json b) {
  final x = '${a['claim_no'] ?? ''}', y = '${b['claim_no'] ?? ''}';
  final nx = int.tryParse(x.replaceAll(RegExp(r'\D'), '')), ny = int.tryParse(y.replaceAll(RegExp(r'\D'), ''));
  if (nx != null && ny != null && nx != ny) return nx.compareTo(ny);
  return x.compareTo(y);
}

class _ClaimList extends StatelessWidget {
  const _ClaimList({required this.waiting});
  final bool waiting;

  @override
  Widget build(BuildContext context) {
    final canPay = finCan('payments', 'create');
    return ApiListView(
      load: (p, s) async {
        final rows = asRows(await Api.get('/accounts/hr-claims', query: {'status': waiting ? 'approved' : 'paid'}))..sort(_byClaimNo);
        return ApiPage(rows);
      },
      header: const InfoBanner(
          'Expense claims that were approved in HR before claims were removed. Post them to the books and pay them here. '
          'New claims can no longer be raised.'),
      emptyText: waiting ? 'No old claims waiting for payment.' : 'No old claims were paid in the last 90 days.',
      // Portal table: Claim no., Employee, Title, Claim date, Amount (₹), Journal, Payment / Voucher, action.
      columns: [
        WebColumn<Json>('Claim no.', cell: (c) => c['claim_no'], width: 120, link: true, sortKey: 'claim_no'),
        WebColumn<Json>('Employee', cell: (c) => c['employee_name'], minWidth: 150),
        WebColumn<Json>('Title', cell: (c) => c['title'], minWidth: 180, flex: 2),
        WebColumn<Json>('Claim date', cell: (c) => dmy(c['claim_date']), width: 110),
        WebColumn<Json>('Amount (₹)', cell: (c) => amt(c['total_amount']), numeric: true, width: 130),
        WebColumn<Json>('Journal',
            cell: (c) => c['posted_je_number'] != null
                ? '${c['posted_je_number']}'
                : (c['posting_error'] != null ? 'Posting failed' : 'Not posted'),
            width: 140),
        WebColumn<Json>(waiting ? 'Payment' : 'Voucher',
            cell: (c) => c['payment_voucher_number'] != null
                ? '${c['payment_voucher_number']} · ${dmy(c['paid_on'])}'
                : 'Waiting',
            minWidth: 150),
        if (waiting && canPay) WebColumn<Json>('', cell: (c) => '$tapWord to pay', width: 120),
      ],
      onRowTap: (c, reload) async {
        await Navigator.of(context).push(MaterialPageRoute(builder: (_) => _ClaimScreen(claim: c)));
        reload();
      },
    );
  }
}

class _ClaimScreen extends StatefulWidget {
  const _ClaimScreen({required this.claim});
  final Json claim;

  @override
  State<_ClaimScreen> createState() => _ClaimScreenState();
}

class _ClaimScreenState extends State<_ClaimScreen> {
  late Json _c = widget.claim;
  bool _busy = false;

  bool get _canPay => finCan('payments', 'create');
  bool get _canPost => finCan('journal_vouchers', 'create');
  bool get _payable => _c['status'] == 'approved' && _canPay;

  Future<void> _post() async {
    setState(() => _busy = true);
    try {
      final r = await Api.post('/accounts/hr-claims/${_c['id']}/post');
      if (!mounted) return;
      if (r is Map) setState(() => _c = Map<String, dynamic>.from(r));
      showSnack(context, '${_c['claim_no']} posted to the books.');
    } catch (e) {
      if (mounted) showMessage(context, 'Could not post the claim', ApiClient.describe(e), danger: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _pay() async {
    List<Json> banks = [];
    try {
      banks = asRows(await Api.get('/accounts/bank-accounts', query: {'status': 'active'}))
          .where((b) => b['status'] == null || b['status'] == 'active')
          .toList()
        ..sort((a, b) => (toInt(a['id']) ?? 0).compareTo(toInt(b['id']) ?? 0));
    } catch (e) {
      if (mounted) showMessage(context, 'Could not load the bank accounts', ApiClient.describe(e), danger: true);
      return;
    }
    if (!mounted) return;
    int? bankId;
    var mode = 'neft';
    DateTime? paidOn = DateTime.now();
    var reference = '';
    Json? result;
    final saved = await showFormSheet(
      context,
      title: 'Pay ${_c['claim_no']}',
      saveLabel: 'Record payment',
      builder: (ctx, setS) => [
        Text(
            'Records a payment voucher of ${inr(_c['total_amount'])}: Dr Employee reimbursements payable / Cr the bank or cash account, '
            "numbered in the year's payment series.",
            style: const TextStyle(fontSize: 12.5, color: Brand.muted, height: 1.35)),
        AppSelect<int>(
          label: banks.isEmpty ? 'No active bank / cash account — add one in Finance › Masters' : 'Bank / cash account',
          required: true,
          value: bankId,
          options: [
            for (final b in banks)
              Option(toInt(b['id'])!,
                  '${b['bank_name']}${(b['account_no'] ?? '').toString().isNotEmpty ? ' — ${b['account_no']}' : ''}${b['account_kind'] == 'cash' ? ' (cash)' : ''}'),
          ],
          onChanged: (o) => setS(() {
            bankId = o?.value;
            final b = banks.where((x) => toInt(x['id']) == bankId).firstOrNull;
            mode = b?['account_kind'] == 'cash' ? 'cash' : (mode == 'cash' ? 'neft' : mode);
          }),
        ),
        AppSelect<String>(
          label: 'Mode',
          value: mode,
          clearable: false,
          options: [for (final m in _modes) Option(m, m.toUpperCase())],
          onChanged: (o) => setS(() => mode = o?.value ?? 'neft'),
        ),
        DateField(label: 'Paid on *', value: paidOn, onChanged: (d) => setS(() => paidOn = d)),
        AppTextField(label: 'Bank reference (optional)', onChanged: (v) => reference = v),
      ],
      onSave: () async {
        if (bankId == null) throw 'Pick the bank or cash account the money is paid from.';
        if (paidOn == null) throw 'Enter the date the claim was paid on.';
        final r = await Api.post('/accounts/hr-claims/${_c['id']}/pay', data: {
          'bank_account_id': bankId,
          'payment_mode': mode,
          'paid_on': apiDate(paidOn!),
          'payment_reference': reference.trim().isEmpty ? null : reference.trim(),
        });
        if (r is Map) result = Map<String, dynamic>.from(r);
      },
    );
    if (!saved || !mounted) return;
    if (result != null) setState(() => _c = result!);
    showSnack(context, 'Payment recorded for ${_c['claim_no']}.');
  }

  @override
  Widget build(BuildContext context) {
    final c = _c;
    final posted = c['posted_je_number'] != null;
    return SubPage(
      title: '${c['claim_no']}',
      actions: [
        if (!posted && _canPost) actionBtn('Post to books', _busy ? null : _post),
        if (_payable) actionBtn('Pay', _busy ? null : _pay, primary: true),
      ],
      body: ListView(padding: const EdgeInsets.only(bottom: 32), children: [
        AutoGrid(minWidth: (_) => 420, children: [
        DetailSection('Claim', children: [
          FieldRow('Title', c['title']),
          FieldRow('Employee', c['employee_name']),
          FieldRow('Claim date', dmy(c['claim_date'])),
          FieldRow('Amount', inr(c['total_amount'])),
          FieldRow(
              'Status',
              c['status'] == 'paid'
                  ? const StatusBadge('Paid', color: Color(0xFF16A34A))
                  : const StatusBadge('Waiting for payment', color: Color(0xFFF59E0B))),
        ]),
        DetailSection('Books', children: [
          FieldRow(
              'Approval journal',
              posted
                  ? StatusBadge('${c['posted_je_number']}', color: const Color(0xFF16A34A))
                  : const StatusBadge('Not posted', color: Color(0xFFF59E0B))),
          FieldRow('Payment voucher',
              c['payment_voucher_number'] == null ? null : '${c['payment_voucher_number']} · ${dmy(c['paid_on'])}'),
          if (c['payment_reference'] != null) FieldRow('Bank reference', c['payment_reference']),
        ]),
        ]),
        const SizedBox(height: 12),
        if (c['posting_error'] != null && !posted)
          InfoBanner("Couldn't post when it was approved: ${c['posting_error']}", tone: Tone.danger),
        if (!posted && _canPost)
          const InfoBanner("Post to books: Dr expense / Cr Employee reimbursements payable. Paying also posts it if it isn't posted yet."),
      ]),
    );
  }
}
