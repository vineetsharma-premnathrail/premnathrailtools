import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'fin_common.dart';
import 'fin_journals.dart';
import 'fin_payments.dart';

/// Finance › Outstanding (portal finance/outstanding/* with OutstandingSubNav).
class FinOutstandingPage extends StatelessWidget {
  const FinOutstandingPage({super.key});

  @override
  Widget build(BuildContext context) => FinTabbedPage(
        title: 'Outstanding',
        subtitle: 'Party-wise receivables and payables, aged by due date, with open bills, advances and the party ledger statement.',
        tabs: [
          FinSubTab('Receivables & Payables', (_) => const _Outstanding(), permTab: 'outstanding'),
          FinSubTab('Collections & Dunning', (_) => const _Collections(), permTab: 'collections'),
          FinSubTab('Disputes', (_) => const _Disputes(), permTab: 'disputes'),
          FinSubTab('Credit Management', (_) => const _Credit(), permTab: 'credit_management'),
          FinSubTab('MSME Dues', (_) => const _Msme(), visible: finCanFeature('outstanding', 'msme_dues', 'view')),
        ],
      );
}

const _buckets = ['not_due', '1_30', '31_60', '61_90', 'over_90'];
const _bucketLabels = {'not_due': 'Not due', '1_30': '1–30', '31_60': '31–60', '61_90': '61–90', 'over_90': '>90'};
const _bucketHex = {
  'not_due': Color(0xFF22C55E), '1_30': Color(0xFFEAB308), '31_60': Color(0xFFF59E0B), '61_90': Color(0xFFDC2626), 'over_90': Color(0xFF991B1B),
};
const _red = Color(0xFFB91C1C);
const _purple = Color(0xFF7C3AED);
const _amber = Color(0xFFB45309);

// ── Receivables & payables ───────────────────────────────────────────────────

class _Outstanding extends StatefulWidget {
  const _Outstanding();

  @override
  State<_Outstanding> createState() => _OutstandingState();
}

class _OutstandingState extends State<_Outstanding> {
  late String _type = finCanFeature('outstanding', 'receivables', 'view') ? 'customer' : 'vendor';
  DateTime? _asOf;
  String? _filter;

  @override
  Widget build(BuildContext context) {
    final seeAr = finCanFeature('outstanding', 'receivables', 'view');
    final seeAp = finCanFeature('outstanding', 'payables', 'view');
    if (!seeAr && !seeAp) {
      return ListView(children: const [
        InfoBanner(
            'Your role can open Receivables & Payables but neither the customer nor the vendor view (Finance & Accounting › Receivables & Payables › '
            'Receivables / Payables). Ask an admin to grant one in Organization › Role & Permissions.',
            tone: Tone.warning),
      ]);
    }
    final keyDate = _asOf != null && apiDate(_asOf!).compareTo(todayIso()) < 0;
    return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
      // Portal: Receivables / Payables pills, then the key-date field (fixed width).
      if (seeAr && seeAp)
        Padding(
          padding: const EdgeInsets.only(top: 4, bottom: 8),
          child: SegmentPills(
            labels: const ['Receivables (customers)', 'Payables (vendors)'],
            index: _type == 'customer' ? 0 : 1,
            onChanged: (i) => setState(() {
              _type = i == 0 ? 'customer' : 'vendor';
              _filter = null;
            }),
          ),
        ),
      padded(DateField(label: 'Key date (as of)', value: _asOf, onChanged: (d) => setState(() => _asOf = d)), maxWidth: 240),
      if (keyDate)
        InfoBanner(
            'Key-date view as of ${dmy(_asOf)}: only bills posted by then, at the amount that was still due then '
            '(settlements after the key date are added back), aged against the key date. Clear the date to see today.',
            tone: Tone.warning),
      InfoBanner(
          'Aging is by due date (invoice date + credit days), not invoice date — a bill only becomes overdue after its due date. '
          'Net = outstanding bills − advances / unadjusted ${_type == 'vendor' ? 'debit' : 'credit'} notes, which equals the '
          "party's balance in the ${_type == 'vendor' ? 'Sundry Creditors' : 'Sundry Debtors'} control account."),
      ApiLoader<Json>(
        key: ValueKey('$_type${dateOrNull(_asOf)}'),
        load: () async => asJson(await Api.get('/accounts/outstanding', query: {'party_type': _type, 'as_of': dateOrNull(_asOf)})),
        builder: (ctx, d, _) {
          final all = listOf(d['rows']);
          final rows = _filter == null ? all : all.where((r) => _filter == 'overdue' ? toD(r['overdue']) > 0 : toD(r['advances']) > 0).toList();
          final t = asJson(d['totals']);
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            StatGrid([
              StatCard('Total outstanding', inr(t['outstanding'] ?? 0)),
              StatCard('Overdue', inr(t['overdue'] ?? 0),
                  tone: toD(t['overdue']) > 0 ? _red : null,
                  active: _filter == 'overdue',
                  onTap: () => setState(() => _filter = _filter == 'overdue' ? null : 'overdue')),
              StatCard(_type == 'vendor' ? 'Advances paid' : 'Advances received', inr(t['advances'] ?? 0),
                  tone: _amber, active: _filter == 'advances', onTap: () => setState(() => _filter = _filter == 'advances' ? null : 'advances')),
              StatCard('Net', inr(t['net'] ?? 0)),
            ]),
            WebTable<Json>(
              rows: rows,
              emptyText: _filter != null
                  ? 'No ${_type == 'vendor' ? 'vendor' : 'customer'} matches this card. $tapWord the highlighted card again to show everyone.'
                  : 'No ${_type == 'vendor' ? 'payables' : 'receivables'} outstanding.',
              onRowTap: (r) => openScreen(ctx, _PartyScreen(partyType: _type, party: r, asOf: _asOf)),
              columns: [
                WebColumn<Json>(_type == 'vendor' ? 'Vendor' : 'Customer', cell: (r) => r['party_name'], minWidth: 180, flex: 2, link: true),
                WebColumn<Json>('Open bills', cell: (r) => '${r['open_bills'] ?? 0}', numeric: true, width: 96),
                WebColumn<Json>('Outstanding (₹)', cell: (r) => amt(r['outstanding']), numeric: true, width: 140),
                for (final b in _buckets)
                  WebColumn<Json>(_bucketLabels[b]!, cell: (r) => amt(r[b], blankZero: true), numeric: true, width: 120),
                if (_type == 'customer')
                  WebColumn<Json>('Disputed (₹)', cell: (r) => amt(r['disputed'], blankZero: true), numeric: true, width: 120),
                WebColumn<Json>('Overdue (₹)', cell: (r) => amt(r['overdue'], blankZero: true), numeric: true, width: 120),
                WebColumn<Json>('Advances (₹)', cell: (r) => amt(r['advances'], blankZero: true), numeric: true, width: 120),
                WebColumn<Json>('Net (₹)', cell: (r) => amt(r['net']), numeric: true, width: 130),
              ],
            ),
            const SizedBox(height: 12),
            if (all.isNotEmpty)
              DetailSection(_filter != null ? 'Total (all parties)' : 'Total', children: [
                AmountRow('Open bills', '${all.fold<int>(0, (s, r) => s + (toInt(r['open_bills']) ?? 0))}'),
                AmountRow('Outstanding', inr(t['outstanding'] ?? 0), bold: true),
                for (final b in _buckets) AmountRow(_bucketLabels[b]!, inr(t[b] ?? 0)),
                if (_type == 'customer') AmountRow('Disputed', inr(t['disputed'] ?? 0)),
                AmountRow('Overdue', inr(t['overdue'] ?? 0)),
                AmountRow('Advances', inr(t['advances'] ?? 0)),
                AmountRow('Net', inr(t['net'] ?? 0), bold: true),
              ]),
          ]);
        },
      ),
    ]);
  }
}

class _PartyScreen extends StatefulWidget {
  const _PartyScreen({required this.partyType, required this.party, this.asOf});
  final String partyType;
  final Json party;
  final DateTime? asOf;

  @override
  State<_PartyScreen> createState() => _PartyScreenState();
}

class _PartyScreenState extends State<_PartyScreen> {
  int _tick = 0;
  DateTime? _from = fyStart();
  DateTime? _to = DateTime.now();

  String _creditKind(Json c) => switch (c['source_type']) {
        'payment' => 'On-account voucher',
        'advance' => 'Advance (down payment)',
        'journal' => 'Journal (JV) credit',
        _ => widget.partyType == 'vendor' ? 'Debit note' : 'Credit note',
      };

  @override
  Widget build(BuildContext context) {
    final p = widget.party;
    final vendor = widget.partyType == 'vendor';
    final historical = widget.asOf != null && apiDate(widget.asOf!).compareTo(todayIso()) < 0;
    return SubPage(
      title: '${p['party_name']}',
      actions: [
        if (finCan('payments', 'create'))
          actionBtn(vendor ? 'Record payment' : 'Record receipt', () async {
            if (await showPaymentVoucherForm(context,
                paymentType: widget.partyType,
                vendorId: vendor ? toInt(p['party_id']) : null,
                customerId: vendor ? null : toInt(p['party_id']),
                partyLabel: '${p['party_name']}')) {
              setState(() => _tick++);
            }
          }, primary: true),
      ],
      body: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
        padded(Text(
            vendor
                ? 'What we owe this vendor: open bills, advances and debit notes not yet set off, and the account statement.'
                : 'What this customer owes us: open invoices, advances and credit notes not yet set off, and the account statement.',
            style: const TextStyle(color: Brand.muted))),
        StatGrid([
          StatCard('Outstanding', inr(p['outstanding'])),
          StatCard('Overdue', inr(p['overdue']), tone: toD(p['overdue']) > 0 ? _red : null),
          StatCard('Advances', inr(p['advances'])),
          StatCard('Net', inr(p['net'])),
        ]),
        ApiLoader<Json>(
          key: ValueKey('ob$_tick'),
          load: () async => asJson(await Api.get('/accounts/outstanding/bills',
              query: {'party_type': widget.partyType, 'party_id': p['party_id'], 'as_of': dateOrNull(widget.asOf)})),
          builder: (ctx, d, _) {
            final docs = listOf(d['documents']);
            final credits = listOf(d['credits']);
            return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              const SectionTitle('Open bills'),
              if (docs.isEmpty)
                padded(Text(
                    vendor
                        ? 'No open bills — everything booked for this vendor is paid or set off.'
                        : 'No open invoices — everything billed to this customer is received or set off.',
                    style: const TextStyle(color: Brand.muted))),
              if (docs.isNotEmpty)
                WebTable<Json>(
                  rows: docs,
                  columns: [
                    WebColumn<Json>('Bill no.', cell: (x) => x['doc_number'], width: 140, link: true),
                    WebColumn<Json>('Date', cell: (x) => dmy(x['doc_date']), width: 110),
                    WebColumn<Json>('Due date', cell: (x) => dmy(x['due_date']), width: 110),
                    WebColumn<Json>('Days overdue',
                        cell: (x) => (toInt(x['days_overdue']) ?? 0) > 0 ? '${x['days_overdue']}' : '', numeric: true, width: 110),
                    WebColumn<Json>('Bucket', cell: (x) => FinStatusPill(x['bucket'], labels: _bucketLabels, colors: _bucketHex), width: 110),
                    WebColumn<Json>('Bill total (₹)', cell: (x) => amt(x['total']), numeric: true, width: 130),
                    WebColumn<Json>('Settled (₹)', cell: (x) => amt(x['settled'], blankZero: true), numeric: true, width: 120),
                    WebColumn<Json>('Due (₹)',
                        cell: (x) => toD(x['disputed']) > 0
                            ? '${amt(x['amount_due'])} (disputed ${amt(x['disputed'])})'
                            : amt(x['amount_due']),
                        numeric: true,
                        width: 150),
                  ],
                ),
              if (credits.isNotEmpty) ...[
                const SectionTitle('Open credits (advances / unadjusted notes)'),
                WebTable<Json>(
                  rows: credits,
                  columns: [
                    WebColumn<Json>('Document', cell: (c) => c['doc_number'], width: 140, link: true),
                    WebColumn<Json>('Kind', cell: (c) => _creditKind(c), minWidth: 160),
                    WebColumn<Json>('Date', cell: (c) => dmy(c['doc_date']), width: 110),
                    WebColumn<Json>('Amount (₹)', cell: (c) => amt(c['amount']), numeric: true, width: 130),
                    WebColumn<Json>('Available to allocate (₹)', cell: (c) => amt(c['available']), numeric: true, width: 170),
                    if (!historical && docs.isNotEmpty && finCanFeature('payments', 'allocation', 'edit'))
                      WebColumn<Json>('',
                          cell: (c) => WebButton('Set off', small: true, onPressed: () async {
                                final ok = await showAllocateSheet(ctx,
                                    sourceType: '${c['source_type']}',
                                    sourceId: toInt(c['id'])!,
                                    docNumber: '${c['doc_number']}',
                                    available: toD(c['available']),
                                    partyType: widget.partyType,
                                    partyId: toInt(p['party_id'])!,
                                    partyName: '${p['party_name']}');
                                if (ok) setState(() => _tick++);
                              }),
                          width: 110),
                  ],
                ),
                padded(const Text(
                    "Set a credit off against this party's open bills with \"Set off\" — advances, notes and JV credits alike — so the open items match the party balance.",
                    style: TextStyle(fontSize: 12, color: Brand.muted))),
              ],
            ]);
          },
        ),
        const SectionTitle('Statement'),
        DateRangeRow(from: _from, to: _to, onChanged: (f, t) => setState(() {
              _from = f;
              _to = t;
            })),
        ApiLoader<Json>(
          key: ValueKey('st${dateOrNull(_from)}${dateOrNull(_to)}$_tick'),
          load: () async => asJson(await Api.get('/accounts/outstanding/statement', query: {
            'party_type': widget.partyType,
            'party_id': p['party_id'],
            'from_date': dateOrNull(_from),
            'to_date': dateOrNull(_to),
          })),
          builder: (ctx, s, _) => FinLedgerStatementView(data: s, emptyText: 'No postings for this party in the range.'),
        ),
      ]),
    );
  }
}

// ── Collections & dunning ────────────────────────────────────────────────────

const _priorityLabels = {'high': 'High', 'medium': 'Medium', 'low': 'Low'};
const _priorityHex = {'high': Color(0xFFDC2626), 'medium': Color(0xFFF59E0B), 'low': Color(0xFF22C55E)};
const _promiseLabels = {'open': 'Open', 'kept': 'Kept', 'broken': 'Broken', 'cancelled': 'Cancelled'};
const _promiseHex = {'open': Color(0xFF2563EB), 'kept': Color(0xFF16A34A), 'broken': Color(0xFFDC2626), 'cancelled': Color(0xFF78716C)};
const _letterLabels = {'issued': 'Issued', 'cancelled': 'Cancelled'};
const _letterHex = {'issued': Color(0xFF0F766E), 'cancelled': Color(0xFF78716C)};
const _noteTypes = {
  'call': 'Phone call', 'email': 'E-mail', 'visit': 'Visit / meeting', 'promise_to_pay': 'Promise to pay', 'reminder_sent': 'Reminder letter sent', 'note': 'Note',
};

class _Collections extends StatefulWidget {
  const _Collections();

  @override
  State<_Collections> createState() => _CollectionsState();
}

class _CollectionsState extends State<_Collections> {
  int _tick = 0;
  bool _highOnly = false;

  bool get _seeDunning => finCanFeature('collections', 'dunning', 'view');

  Future<void> _run() async {
    Json prop;
    try {
      prop = asJson(await Api.get('/accounts/collections/dunning-proposal'));
    } catch (e) {
      if (mounted) showMessage(context, 'Could not build the dunning proposal', ApiClient.describe(e), danger: true);
      return;
    }
    final customers = listOf(prop['customers']);
    final th = (prop['thresholds'] is List ? prop['thresholds'] as List : const []);
    final picked = {for (final c in customers) toInt(c['customer_id'])!};
    if (!mounted) return;
    final ok = await showFormSheet(
      context,
      title: 'Dunning run — today',
      saveLabel: 'Issue letters',
      builder: (ctx, setS) => [
        const Text("One reminder letter per ticked customer; each invoice's reminder level is raised.", style: TextStyle(color: Brand.muted)),
        Text(
            'Customers with an invoice whose reminder level goes up today'
            '${th.length == 3 ? ' (level 1 after ${th[0]} days overdue, level 2 after ${th[1]}, final notice after ${th[2]})' : ''}.',
            style: const TextStyle(fontSize: 12.5)),
        Caps('Customers to remind — ${picked.length} of ${customers.length} ticked'),
        if (customers.isEmpty) const Text('No reminder is due today.'),
        for (final c in customers)
          Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            CheckField(
              label: '${c['customer_name']} · level ${c['level']} · ${inr(c['total_overdue'])}',
              value: picked.contains(toInt(c['customer_id'])),
              onChanged: (v) => setS(() => v == true ? picked.add(toInt(c['customer_id'])!) : picked.remove(toInt(c['customer_id']))),
            ),
            Padding(
              padding: const EdgeInsets.only(left: 32, top: 2),
              child: Text(listOf(c['items']).map((i) => '${i['invoice_number']} (${i['previous_level']}→${i['level']})').join(', '),
                  style: const TextStyle(fontSize: 12, color: Brand.muted)),
            ),
          ]),
      ],
      onSave: () async {
        if (picked.isEmpty) throw 'Tick at least one customer.';
        await Api.post('/accounts/collections/dunning-run', data: {'customer_ids': picked.toList()});
      },
    );
    if (ok) setState(() => _tick++);
  }

  @override
  Widget build(BuildContext context) {
    return finListWithBar(
      actions: [
        if (finCanFeature('collections', 'dunning', 'create')) HeaderButton('Dunning run', onPressed: _run),
      ],
      child: ApiLoader<(Json, List<Json>)>(
        key: ValueKey(_tick),
        load: () async => (
          asJson(await Api.get('/accounts/collections/worklist')),
          _seeDunning ? asRows(await Api.get('/accounts/collections/letters')) : <Json>[],
        ),
        builder: (ctx, data, reload) {
          final (w, letters) = data;
          final t = asJson(w['totals']);
          final rows = listOf(w['rows']).where((r) => !_highOnly || r['priority'] == 'high').toList();
          return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
            const InfoBanner(
                'Only the undisputed overdue amount is chased here — open disputes (Outstanding › Disputes) are left out of the worklist and of reminder letters. '
                'Reminder levels and the minimum amount are set in Finance › Settings › Collections & dunning.'),
            StatGrid([
              StatCard('Overdue (undisputed)', inr(t['overdue_amount'] ?? 0), tone: toD(t['overdue_amount']) > 0 ? _red : null),
              StatCard('Customers to chase', '${t['customers'] ?? 0}', onTap: () => setState(() => _highOnly = false)),
              StatCard('High priority', '${t['high'] ?? 0}',
                  tone: (toInt(t['high']) ?? 0) > 0 ? _red : null, active: _highOnly, onTap: () => setState(() => _highOnly = !_highOnly)),
              StatCard('Disputed (not chased)', inr(t['disputed'] ?? 0), tone: _purple),
            ]),
            WebTable<Json>(
              rows: rows,
              emptyText: _highOnly
                  ? 'No high-priority customers right now. $tapWord High priority again to show everyone.'
                  : 'No customer has an undisputed overdue invoice.',
              onRowTap: (r) async {
                await Navigator.of(ctx).push(MaterialPageRoute(
                    builder: (_) => _CustomerScreen(customerId: toInt(r['customer_id'])!, customerName: '${r['customer_name']}')));
                reload();
              },
              columns: [
                WebColumn<Json>('Priority', cell: (r) => FinStatusPill(r['priority'], labels: _priorityLabels, colors: _priorityHex), width: 100),
                WebColumn<Json>('Customer', cell: (r) => r['customer_name'], minWidth: 180, flex: 2, link: true),
                WebColumn<Json>('Overdue (₹)', cell: (r) => amt(r['overdue_amount']), numeric: true, width: 130),
                WebColumn<Json>('Invoices', cell: (r) => '${r['invoices'] ?? 0}', numeric: true, width: 90),
                WebColumn<Json>('Oldest (days)', cell: (r) => '${r['max_days_overdue'] ?? ''}', numeric: true, width: 110),
                WebColumn<Json>('Level', cell: (r) => r['max_dunning_level'], numeric: true, width: 80),
                WebColumn<Json>('Last contact',
                    cell: (r) => r['last_contact_date'] != null
                        ? '${dmy(r['last_contact_date'])} · ${_noteTypes['${r['last_contact_type']}'] ?? r['last_contact_type']}'
                        : null,
                    minWidth: 160),
                WebColumn<Json>('Promise to pay',
                    cell: (r) => r['open_promise_date'] != null
                        ? '${inr(r['open_promise_amount'] ?? 0)} by ${dmy(r['open_promise_date'])}'
                        : null,
                    minWidth: 160),
                WebColumn<Json>('Next follow-up', cell: (r) => r['next_follow_up'] == null ? null : dmy(r['next_follow_up']), width: 120),
                WebColumn<Json>('Broken promises',
                    cell: (r) => (toInt(r['broken_promises']) ?? 0) > 0 ? '${r['broken_promises']}' : '', numeric: true, width: 120),
              ],
            ),
            if (_seeDunning) ...[
              const SectionTitle('Reminder letters'),
              _Letters(letters: letters, onChanged: () => setState(() => _tick++)),
            ],
          ]);
        },
      ),
    );
  }
}

class _Letters extends StatelessWidget {
  const _Letters({required this.letters, required this.onChanged});
  final List<Json> letters;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final canCancel = finCanFeature('collections', 'dunning', 'cancel');
    if (letters.isEmpty) return padded(const Text('No reminder letters yet — run dunning to issue them.', style: TextStyle(color: Brand.muted)));
    // Portal: letters table with PDF / Cancel buttons in the row.
    return WebTable<Json>(
      rows: letters,
      columns: [
        WebColumn<Json>('Letter', cell: (l) => l['letter_number'], width: 140, link: true),
        WebColumn<Json>('Customer', cell: (l) => l['customer_name'], minWidth: 160, flex: 2),
        WebColumn<Json>('Date', cell: (l) => dmy(l['letter_date']), width: 110),
        WebColumn<Json>('Level', cell: (l) => '${l['dunning_level'] ?? ''}', numeric: true, width: 70),
        WebColumn<Json>('Overdue (₹)', cell: (l) => amt(l['total_overdue']), numeric: true, width: 130),
        WebColumn<Json>('Invoices', cell: (l) => '${listOf(l['items']).length}', numeric: true, width: 90),
        WebColumn<Json>('Status',
            cell: (l) => l['status'] == 'cancelled' && l['cancelled_reason'] != null
                ? Tooltip(
                    message: 'Cancelled: ${l['cancelled_reason']}',
                    child: FinStatusPill(l['status'], labels: _letterLabels, colors: _letterHex))
                : FinStatusPill(l['status'], labels: _letterLabels, colors: _letterHex),
            width: 110),
        WebColumn<Json>('',
            cell: (l) => Wrap(spacing: 6, runSpacing: 4, children: [
                  WebButton('PDF',
                      small: true,
                      onPressed: () => finDownload(context, '/accounts/collections/letters/${l['id']}/letter.pdf',
                          'Reminder-${l['letter_number']}.pdf'.replaceAll('/', '-'))),
                  if (canCancel && l['status'] == 'issued')
                    WebButton('Cancel', small: true, kind: WebButtonKind.danger, onPressed: () async {
                      final reason = await promptDialog(context,
                          title: 'Cancel ${l['letter_number']}?',
                          label: 'Reason (e.g. payment received before sending)',
                          confirmLabel: 'Cancel letter');
                      if (reason == null || !context.mounted) return;
                      if (await runAction(context, () => Api.post('/accounts/collections/letters/${l['id']}/cancel', data: {'reason': reason}),
                          success: 'Letter cancelled.')) {
                        onChanged();
                      }
                    }),
                ]),
            width: 170),
      ],
    );
  }
}

class _CustomerScreen extends StatefulWidget {
  const _CustomerScreen({required this.customerId, required this.customerName});
  final int customerId;
  final String customerName;

  @override
  State<_CustomerScreen> createState() => _CustomerScreenState();
}

class _CustomerScreenState extends State<_CustomerScreen> {
  int _tick = 0;

  Future<void> _log(List<Json> invoices) async {
    String type = 'call';
    DateTime? date = DateTime.now();
    final contact = TextEditingController();
    int? invoiceId;
    final remarks = TextEditingController();
    DateTime? promisedDate;
    final promisedAmount = TextEditingController();
    DateTime? followUp;
    final ok = await showFormSheet(
      context,
      title: 'Log contact',
      builder: (ctx, setS) {
        final promise = type == 'promise_to_pay';
        return [
          Text(widget.customerName, style: const TextStyle(color: Brand.muted)),
          const Caps('Contact'),
          AppSelect<String>(
            label: 'Type',
            required: true,
            value: type,
            clearable: false,
            options: [
              for (final e in _noteTypes.entries)
                if (e.key != 'reminder_sent') Option(e.key, e.value),
            ],
            onChanged: (o) => setS(() => type = o?.value ?? type),
          ),
          DateField(label: 'Date', value: date, onChanged: (d) => setS(() => date = d)),
          AppTextField(label: 'Spoke to', controller: contact, hint: 'Name / designation'),
          AppSelect<int>(
            label: 'Invoice',
            value: invoiceId,
            valueLabel: invoiceId == null ? 'Whole account' : null,
            options: [for (final i in invoices) Option(toInt(i['ar_transaction_id'])!, '${i['invoice_number']} — ${inr(i['undisputed_due'])}')],
            onChanged: (o) => setS(() => invoiceId = o?.value),
          ),
          AppTextField(label: 'What was said', required: true, controller: remarks, maxLines: 4),
          if (promise) ...[
            const Caps('Promise to pay'),
            DateField(label: 'Promised date', required: true, value: promisedDate, onChanged: (d) => setS(() => promisedDate = d)),
            AppTextField(label: 'Promised amount (₹)', required: true, controller: promisedAmount, keyboardType: AppTextField.number),
            const Text('Checked against receipts after its date: kept if the amount came in, otherwise broken (you are reminded).',
                style: TextStyle(fontSize: 12, color: Brand.muted)),
          ],
          const Caps('Follow-up'),
          DateField(label: 'Follow-up date', value: followUp, onChanged: (d) => setS(() => followUp = d)),
          if (promise) const Text('Blank = the promised date.', style: TextStyle(fontSize: 12, color: Brand.muted)),
        ];
      },
      onSave: () async {
        final promise = type == 'promise_to_pay';
        if (remarks.text.trim().isEmpty) throw 'Write what was discussed.';
        if (promise && (promisedDate == null || (double.tryParse(promisedAmount.text) ?? 0) == 0)) {
          throw 'A promise to pay needs the promised date and amount.';
        }
        await Api.post('/accounts/collections/notes', data: {
          'customer_id': widget.customerId,
          'note_type': type,
          'note_date': dateOrNull(date),
          'contact_person': contact.text.trim().isEmpty ? null : contact.text.trim(),
          'remarks': remarks.text.trim(),
          'ar_transaction_id': invoiceId,
          'promised_date': promise ? dateOrNull(promisedDate) : null,
          'promised_amount': promise ? double.tryParse(promisedAmount.text) : null,
          'follow_up_date': dateOrNull(followUp),
        });
      },
    );
    if (ok) setState(() => _tick++);
  }

  @override
  Widget build(BuildContext context) {
    return ApiLoader<Json>(
      key: ValueKey(_tick),
      load: () async => asJson(await Api.get('/accounts/collections/customers/${widget.customerId}')),
      builder: (ctx, d, reload) {
        final items = listOf(d['overdue_items']);
        final notes = listOf(d['notes']);
        final letters = listOf(d['letters']);
        return SubPage(
          title: widget.customerName,
          actions: [
            if (finCan('collections', 'create')) actionBtn('Log contact / promise', () => _log(items), primary: true),
          ],
          body: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
            const SectionTitle('Overdue invoices'),
            if (items.isEmpty) padded(const Text('Nothing overdue.', style: TextStyle(color: Brand.muted))),
            if (items.isNotEmpty)
              WebTable<Json>(
                rows: items,
                columns: [
                  WebColumn<Json>('Invoice', cell: (i) => i['invoice_number'], width: 140, link: true),
                  WebColumn<Json>('Date', cell: (i) => dmy(i['invoice_date']), width: 110),
                  WebColumn<Json>('Due', cell: (i) => dmy(i['due_date']), width: 110),
                  WebColumn<Json>('Days overdue', cell: (i) => '${i['days_overdue'] ?? ''}', numeric: true, width: 110),
                  WebColumn<Json>('Due (₹)', cell: (i) => amt(i['amount_due']), numeric: true, width: 120),
                  WebColumn<Json>('Disputed (₹)', cell: (i) => amt(i['disputed'], blankZero: true), numeric: true, width: 120),
                  WebColumn<Json>('To collect (₹)', cell: (i) => amt(i['undisputed_due']), numeric: true, width: 130),
                  WebColumn<Json>('Level', cell: (i) => i['dunning_level'], numeric: true, width: 70),
                ],
              ),
            const SectionTitle('Contact log'),
            if (notes.isEmpty) padded(const Text('No contact logged yet.', style: TextStyle(color: Brand.muted))),
            if (notes.isNotEmpty)
              WebTable<Json>(
                rows: notes,
                columns: [
                  WebColumn<Json>('Date', cell: (n) => dmy(n['note_date']), width: 110),
                  WebColumn<Json>('Type', cell: (n) => _noteTypes['${n['note_type']}'] ?? n['note_type'], width: 140),
                  WebColumn<Json>('Contact', cell: (n) => n['contact_person'], width: 140),
                  WebColumn<Json>('Notes',
                      cell: (n) => '${n['remarks'] ?? ''}${n['invoice_number'] != null ? '\nInvoice ${n['invoice_number']}' : ''}',
                      minWidth: 220,
                      flex: 2,
                      maxLines: 4),
                  WebColumn<Json>('Promise',
                      cell: (n) => n['note_type'] != 'promise_to_pay'
                          ? null
                          : Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
                              Text(
                                  '${inr(n['promised_amount'] ?? 0)} by ${dmy(n['promised_date'])}${n['promise_received'] != null && n['promise_status'] != 'open' ? ' · received ${inr(n['promise_received'])}' : ''}',
                                  style: const TextStyle(fontSize: 13)),
                              if (n['promise_status'] != null)
                                FinStatusPill(n['promise_status'], labels: _promiseLabels, colors: _promiseHex),
                            ]),
                      minWidth: 180),
                  WebColumn<Json>('Follow-up', cell: (n) => n['follow_up_date'] == null ? null : dmy(n['follow_up_date']), width: 110),
                  WebColumn<Json>('By', cell: (n) => n['created_by_name'], width: 130),
                  if (finCan('collections', 'edit'))
                    WebColumn<Json>('',
                        cell: (n) => n['promise_status'] == 'open'
                            ? WebButton('Cancel promise', small: true, kind: WebButtonKind.danger, onPressed: () async {
                                final ok = await confirmDialog(context,
                                    title: 'Cancel this promise?',
                                    message: 'The promise to pay is cancelled; the contact stays in the log.',
                                    confirmLabel: 'Cancel promise',
                                    danger: true);
                                if (ok && context.mounted) {
                                  if (await runAction(context, () => Api.post('/accounts/collections/notes/${n['id']}/cancel-promise'))) reload();
                                }
                              })
                            : const SizedBox.shrink(),
                        width: 150),
                ],
              ),
            if (letters.isNotEmpty && finCanFeature('collections', 'dunning', 'view')) ...[
              const SectionTitle('Reminder letters to this customer'),
              _Letters(letters: letters, onChanged: reload),
            ],
          ]),
        );
      },
    );
  }
}

// ── Disputes ─────────────────────────────────────────────────────────────────

const _reasons = {
  'quality': 'Quality claim', 'quantity': 'Quantity / short supply', 'price': 'Price / rate', 'ld': 'LD (liquidated damages)',
  'documentation': 'Documentation', 'other': 'Other',
};
const _dispLabels = {
  'open': 'Open', 'under_review': 'Under review', 'resolved_credit_note': 'Credit note', 'resolved_paid': 'Customer paid', 'written_off': 'Written off',
};
const _dispHex = {
  'open': Color(0xFFDC2626), 'under_review': Color(0xFFF59E0B), 'resolved_credit_note': Color(0xFF16A34A),
  'resolved_paid': Color(0xFF0F766E), 'written_off': Color(0xFF7C3AED),
};

class _Disputes extends StatefulWidget {
  const _Disputes();

  @override
  State<_Disputes> createState() => _DisputesState();
}

class _DisputesState extends State<_Disputes> {
  String _filter = 'Open';
  int _tick = 0;

  Future<void> _new() async {
    List<Json> docs;
    try {
      docs = listOf(asJson(await Api.get('/accounts/outstanding/bills', query: {'party_type': 'customer'}))['documents']);
    } catch (e) {
      if (mounted) showMessage(context, 'Could not load the open sales invoices', ApiClient.describe(e), danger: true);
      return;
    }
    int? invoiceId;
    final amount = TextEditingController();
    String reason = 'quality';
    final desc = TextEditingController();
    if (!mounted) return;
    final ok = await showFormSheet(
      context,
      title: 'Raise dispute',
      saveLabel: 'Raise dispute',
      builder: (ctx, setS) => [
        const Text('A customer claim against a posted sales invoice.', style: TextStyle(color: Brand.muted)),
        AppSelect<int>(
          label: 'Sales invoice',
          required: true,
          value: invoiceId,
          options: [
            for (final d in docs)
              Option(toInt(d['id'])!, '${d['doc_number']} — ${d['party_name'] ?? ''}', subtitle: '${inr(d['amount_due'])} due'),
          ],
          onChanged: (o) => setS(() => invoiceId = o?.value),
        ),
        AppTextField(label: 'Disputed amount (₹)', required: true, controller: amount, keyboardType: AppTextField.number),
        AppSelect<String>(
          label: 'Reason',
          required: true,
          value: reason,
          clearable: false,
          options: [for (final e in _reasons.entries) Option(e.key, e.value)],
          onChanged: (o) => setS(() => reason = o?.value ?? reason),
        ),
        AppTextField(label: 'What does the customer dispute?', required: true, controller: desc, maxLines: 4),
      ],
      onSave: () async {
        if (invoiceId == null) throw 'Pick the sales invoice the customer disputes.';
        final a = double.tryParse(amount.text) ?? 0;
        if (a <= 0) throw 'Enter the disputed amount — a number greater than zero.';
        requireField(desc.text, 'What does the customer dispute?');
        await Api.post('/accounts/disputes', data: {'ar_transaction_id': invoiceId, 'disputed_amount': a, 'reason': reason, 'description': desc.text.trim()});
      },
    );
    if (ok) setState(() => _tick++);
  }

  Future<void> _resolve(Json d) async {
    List<Json> notes = [];
    String? notesError;
    try {
      notes = asRows(await Api.get('/accounts/notes', query: {'note_type': 'credit_note', 'customer_id': d['customer_id']}));
    } catch (e) {
      notesError = 'Could not load this customer\'s credit notes: ${ApiClient.describe(e)}';
    }
    String resolution = 'credit_note';
    int? noteId;
    final note = TextEditingController();
    if (!mounted) return;
    final ok = await showFormSheet(
      context,
      title: 'Resolve ${d['dispute_number']}',
      saveLabel: 'Resolve',
      builder: (ctx, setS) => [
        Text('${inr(d['disputed_amount'])} disputed on ${d['invoice_number']}', style: const TextStyle(color: Brand.muted)),
        if (notesError != null) ErrorBanner(notesError),
        AppSelect<String>(
          label: 'Resolution',
          required: true,
          value: resolution,
          clearable: false,
          options: const [
            Option('credit_note', 'Credit note given (GST reversed by the note)'),
            Option('write_off', 'Write off the disputed amount (no GST change)'),
            Option('paid', 'Claim withdrawn — customer pays in full'),
          ],
          onChanged: (o) => setS(() => resolution = o?.value ?? resolution),
        ),
        if (resolution == 'credit_note')
          AppSelect<int>(
            label: 'Credit note against this invoice',
            value: noteId,
            valueLabel: notes.isEmpty ? 'None yet — raise it in Finance › Sales › Credit Notes first' : null,
            options: [for (final n in notes) Option(toInt(n['id'])!, '${n['note_number']} — ${inr(n['total_amount'])} (${n['status']})')],
            onChanged: (o) => setS(() => noteId = o?.value),
          ),
        if (resolution == 'write_off')
          const Text(
              'Posts Dr deduction ledger / Cr Debtors for the disputed amount (up to what is still due). Above the small-difference tolerance in Finance › Settings it needs Approve on Finance & Accounting › Payments & Receipts. '
              'A reduction of the taxable value (price/rate) should go by credit note instead, so GST is reversed.',
              style: TextStyle(fontSize: 12.5)),
        AppTextField(label: 'Resolution note', required: true, controller: note, maxLines: 3),
      ],
      onSave: () async {
        requireField(note.text, 'Resolution note');
        await Api.post('/accounts/disputes/${d['id']}/resolve', data: {
          'resolution': resolution,
          'note': note.text.trim(),
          if (resolution == 'credit_note' && noteId != null) 'party_note_id': noteId,
        });
      },
    );
    if (ok) setState(() => _tick++);
  }

  @override
  Widget build(BuildContext context) {
    final canEdit = finCan('disputes', 'edit');
    final canResolve = finCanFeature('disputes', 'resolution', 'approve');
    return finListWithBar(
      actions: [
        if (finCan('disputes', 'create')) HeaderButton('Raise dispute', onPressed: _new),
      ],
      child: ApiLoader<List<Json>>(
        key: ValueKey('$_filter$_tick'),
        load: () async => asRows(await Api.get('/accounts/disputes', query: _filter == 'Open' ? {'status': 'open_all'} : null)),
        builder: (ctx, all, _) {
          final rows = _filter == 'Resolved' ? all.where((r) => !const ['open', 'under_review'].contains(r['status'])).toList() : all;
          final open = all.where((r) => const ['open', 'under_review'].contains(r['status'])).toList();
          return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
            const InfoBanner(
                'While a dispute is open its amount is shown in the Disputed column of aging, is not chased in Collections and does not put the customer on credit hold. '
                'Resolve it with a credit note (Finance › Sales › Credit Notes, against the same invoice), a write-off, or mark it paid when the customer withdraws the claim.'),
            StatGrid([
              StatCard('Open disputes', '${open.length}', active: _filter == 'Open', onTap: () => setState(() => _filter = _filter == 'Open' ? 'All' : 'Open')),
              StatCard('Disputed amount (open)', inr(open.fold<double>(0, (s, r) => s + toD(r['disputed_amount']))), tone: _purple),
            ]),
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: SegmentPills(
                labels: const ['Open', 'Resolved', 'All'],
                index: const ['Open', 'Resolved', 'All'].indexOf(_filter),
                onChanged: (i) => setState(() => _filter = const ['Open', 'Resolved', 'All'][i]),
              ),
            ),
            // Portal: disputes table, Under review / Resolve as row buttons.
            WebTable<Json>(
              rows: rows,
              emptyText: 'No disputes — use Raise dispute when a customer contests an invoice.',
              columns: [
                WebColumn<Json>('Dispute', cell: (d) => '${d['dispute_number']}\n${dmy(d['raised_on'])}', width: 130, link: true),
                WebColumn<Json>('Customer', cell: (d) => d['customer_name'], minWidth: 160),
                WebColumn<Json>('Invoice', cell: (d) => d['invoice_number'], width: 130),
                WebColumn<Json>('Disputed (₹)', cell: (d) => amt(d['disputed_amount']), numeric: true, width: 120),
                WebColumn<Json>('Invoice due (₹)', cell: (d) => amt(d['invoice_due'] ?? 0), numeric: true, width: 130),
                WebColumn<Json>('Reason', cell: (d) => _reasons['${d['reason']}'] ?? '${d['reason']}', width: 150),
                WebColumn<Json>('Description',
                    cell: (d) => '${d['description'] ?? ''}'
                        '${d['resolution_note'] != null ? '\nResolution (${d['resolved_by_name']}, ${dmy(d['resolved_on'])}): ${d['resolution_note']}${d['credit_note_number'] != null ? ' — ${d['credit_note_number']}' : ''}' : ''}',
                    minWidth: 220,
                    flex: 2,
                    maxLines: 4),
                WebColumn<Json>('Owner', cell: (d) => d['owner_name'], width: 130),
                WebColumn<Json>('Status', cell: (d) => FinStatusPill(d['status'], labels: _dispLabels, colors: _dispHex), width: 120),
                if (canEdit || canResolve)
                  WebColumn<Json>('',
                      cell: (d) => Wrap(spacing: 6, runSpacing: 4, children: [
                            if (canEdit && d['status'] == 'open')
                              WebButton('Under review', small: true, onPressed: () async {
                                if (await runAction(context, () => Api.patch('/accounts/disputes/${d['id']}', data: {'status': 'under_review'}))) {
                                  setState(() => _tick++);
                                }
                              }),
                            if (canResolve && const ['open', 'under_review'].contains(d['status']))
                              WebButton('Resolve', small: true, onPressed: () => _resolve(d)),
                          ]),
                      width: 200),
              ],
            ),
          ]);
        },
      ),
    );
  }
}

// ── Credit management ────────────────────────────────────────────────────────

const _relLabels = {'pending_approval': 'Waiting approval', 'released': 'Released', 'rejected': 'Rejected', 'withdrawn': 'Withdrawn'};
const _relHex = {'pending_approval': Color(0xFFF59E0B), 'released': Color(0xFF16A34A), 'rejected': Color(0xFFDC2626), 'withdrawn': Color(0xFF78716C)};
const _cpLabels = {'so_confirmation': 'SO confirmation', 'dispatch': 'Dispatch'};

class _Credit extends StatefulWidget {
  const _Credit();

  @override
  State<_Credit> createState() => _CreditState();
}

class _CreditState extends State<_Credit> {
  int _tick = 0;
  bool _holdOnly = false;
  bool _pendingOnly = false;

  Future<void> _request(Json pos) async {
    String checkpoint = 'dispatch';
    final reason = TextEditingController();
    final ok = await showFormSheet(
      context,
      title: 'Request credit release',
      saveLabel: 'Request release',
      builder: (ctx, setS) => [
        Text('${pos['customer_name']}', style: const TextStyle(color: Brand.muted)),
        const Caps('Why it is blocked'),
        for (final r in (pos['block_reasons'] is List ? pos['block_reasons'] as List : const []))
          Text('• $r', style: const TextStyle(color: _red)),
        const Caps('Release request'),
        AppSelect<String>(
          label: 'For',
          required: true,
          value: checkpoint,
          clearable: false,
          options: [for (final e in _cpLabels.entries) Option(e.key, e.value)],
          onChanged: (o) => setS(() => checkpoint = o?.value ?? checkpoint),
        ),
        const Text('Order: any order of this customer.', style: TextStyle(fontSize: 12, color: Brand.muted)),
        AppTextField(label: 'Why should it go ahead?', required: true, controller: reason, maxLines: 3),
      ],
      onSave: () async {
        if (reason.text.trim().isEmpty) throw 'Say why the order / dispatch should go ahead despite the credit block.';
        await Api.post('/accounts/credit/releases',
            data: {'customer_id': pos['customer_id'], 'checkpoint': checkpoint, 'reason': reason.text.trim()});
      },
    );
    if (ok) setState(() => _tick++);
  }

  @override
  Widget build(BuildContext context) {
    return ApiLoader<(List<Json>, List<Json>)>(
      key: ValueKey(_tick),
      load: () async => (asRows(await Api.get('/accounts/credit/overview')), asRows(await Api.get('/accounts/credit/releases'))),
      builder: (ctx, data, _) {
        final (all, releases) = data;
        final rows = _holdOnly ? all.where((r) => r['would_block'] == true).toList() : all;
        final rels = _pendingOnly ? releases.where((r) => r['status'] == 'pending_approval').toList() : releases;
        final blocked = all.where((r) => r['would_block'] == true).length;
        final pending = releases.where((r) => r['status'] == 'pending_approval').length;
        return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
          const InfoBanner(
              'Credit exposure = open invoices + delivered-not-billed + open order value − unapplied receipts, against the CRM credit limit. '
              'Over the limit, or an invoice overdue beyond its credit days, puts SO confirmation and dispatch on hold until a release is approved.'),
          StatGrid([
            StatCard('Customers on hold', '$blocked', tone: blocked > 0 ? _red : null, active: _holdOnly, onTap: () => setState(() => _holdOnly = !_holdOnly)),
            StatCard('Releases waiting', '$pending', tone: pending > 0 ? _amber : null, active: _pendingOnly, onTap: () => setState(() => _pendingOnly = !_pendingOnly)),
            StatCard('Total exposure', inr(all.fold<double>(0, (s, r) => s + toD(r['exposure'])))),
          ]),
          WebTable<Json>(
            rows: rows,
            emptyText: _holdOnly
                ? 'No customer is on hold. $tapWord Customers on hold again to show everyone.'
                : 'No customer has a credit limit, open invoices or open orders.',
            columns: [
              WebColumn<Json>('Customer',
                  cell: (r) => r['would_block'] == true && r['block_reasons'] is List
                      ? '${r['customer_name']}\n${(r['block_reasons'] as List).join('; ')}'
                      : r['customer_name'],
                  minWidth: 200,
                  flex: 2,
                  maxLines: 3),
              WebColumn<Json>('Limit (₹)', cell: (r) => r['credit_limit'] != null ? amt(r['credit_limit']) : null, numeric: true, width: 120),
              WebColumn<Json>('Open invoices (₹)', cell: (r) => amt(r['open_ar']), numeric: true, width: 140),
              WebColumn<Json>('Delivered, not billed (₹)', cell: (r) => amt(r['unbilled_delivered']), numeric: true, width: 170),
              WebColumn<Json>('Open orders (₹)', cell: (r) => amt(r['open_order_value']), numeric: true, width: 130),
              WebColumn<Json>('Unapplied (₹)', cell: (r) => amt(r['unapplied_credits']), numeric: true, width: 120),
              WebColumn<Json>('Exposure (₹)', cell: (r) => amt(r['exposure']), numeric: true, width: 130),
              WebColumn<Json>('Available (₹)', cell: (r) => r['available'] != null ? amt(r['available']) : null, numeric: true, width: 130),
              WebColumn<Json>('Overdue (₹)',
                  cell: (r) => '${amt(r['overdue_amount'])}${(toInt(r['max_days_overdue']) ?? 0) > 0 ? ' · ${r['max_days_overdue']} d' : ''}',
                  numeric: true,
                  width: 140),
              WebColumn<Json>('Status',
                  cell: (r) => StatusBadge(r['would_block'] == true ? 'On hold' : 'Within credit',
                      color: r['would_block'] == true ? const Color(0xFFDC2626) : const Color(0xFF16A34A)),
                  width: 120),
              WebColumn<Json>('',
                  cell: (r) => r['would_block'] == true
                      ? WebButton('Request release', small: true, onPressed: () => _request(r))
                      : const SizedBox.shrink(),
                  width: 150),
            ],
          ),
          const SectionTitle('Credit releases'),
          WebTable<Json>(
            rows: rels,
            emptyText: _pendingOnly
                ? 'No release is waiting for approval. $tapWord Releases waiting again to show all.'
                : 'No credit release requested yet.',
            columns: [
              WebColumn<Json>('Release', cell: (r) => '${r['release_number']}\n${r['requested_by_name'] ?? ''}', width: 140, link: true),
              WebColumn<Json>('Customer', cell: (r) => r['customer_name'], minWidth: 160),
              WebColumn<Json>('For', cell: (r) => _cpLabels['${r['checkpoint']}'] ?? '${r['checkpoint']}', width: 120),
              WebColumn<Json>('Order', cell: (r) => '${r['so_number'] ?? 'Any order'}', width: 120),
              WebColumn<Json>('Why blocked', cell: (r) => txt(r['block_reasons']), minWidth: 160, maxLines: 3),
              WebColumn<Json>('Reason given',
                  cell: (r) => '${r['request_reason'] ?? ''}${r['decision_comment'] != null ? '\nDecision: ${r['decision_comment']}' : ''}',
                  minWidth: 180,
                  maxLines: 3),
              WebColumn<Json>('Status',
                  cell: (r) => Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
                        FinStatusPill(r['status'], labels: _relLabels, colors: _relHex),
                        if (r['status'] == 'pending_approval')
                          ApprovalBadge(status: r['approval_status'] as String?, stage: r['approval_stage'] as String?),
                      ]),
                  width: 170),
              WebColumn<Json>('Valid until', cell: (r) => r['valid_until'] == null ? null : dmy(r['valid_until']), width: 110),
              WebColumn<Json>('',
                  cell: (r) => r['status'] == 'pending_approval' && toInt(r['requested_by_id']) == Perm.userId
                      ? WebButton('Withdraw', small: true, kind: WebButtonKind.danger, onPressed: () async {
                          final ok = await confirmDialog(context,
                              title: 'Withdraw this release request?', message: 'The approvers will no longer see it.', confirmLabel: 'Withdraw');
                          if (ok && context.mounted) {
                            if (await runAction(context, () => Api.post('/accounts/credit/releases/${r['id']}/withdraw', data: {}),
                                success: 'Release withdrawn.')) {
                              setState(() => _tick++);
                            }
                          }
                        })
                      : const SizedBox.shrink(),
                  width: 120),
            ],
          ),
          if (finCan('credit_management', 'approve'))
            padded(const Text('Approve or reject pending releases from your Approvals inbox (Organization › Approvals).',
                style: TextStyle(fontSize: 12, color: Brand.muted))),
        ]);
      },
    );
  }
}

// ── MSME dues ────────────────────────────────────────────────────────────────

const _msmeLabels = {'breached': 'Past 45-day limit', 'due_soon': 'Due soon', 'ok': 'Within limit'};
const _msmeHex = {'breached': Color(0xFFDC2626), 'due_soon': Color(0xFFF59E0B), 'ok': Color(0xFF16A34A)};

class _Msme extends StatefulWidget {
  const _Msme();

  @override
  State<_Msme> createState() => _MsmeState();
}

class _MsmeState extends State<_Msme> {
  String? _filter;
  late int _fy = fyStart().year - 1;

  @override
  Widget build(BuildContext context) {
    final years = [for (var y = 2023; y <= fyStart().year; y++) y];
    return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
      const InfoBanner(
          'Micro, small and medium suppliers (Udyam) must be paid within the agreed days — at most 45 days from acceptance, 15 if nothing is agreed. '
          'Set the MSME category on the vendor in Procurement › Vendors.'),
      ApiLoader<Json>(
        load: () async => asJson(await Api.get('/accounts/msme/alerts')),
        builder: (ctx, a, _) {
          final rows = listOf(a['rows']).where((r) => _filter == null || r['status'] == _filter).toList();
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            StatGrid([
              StatCard('Bills past the limit', '${a['breached_count']}',
                  tone: const Color(0xFFDC2626), active: _filter == 'breached', onTap: () => setState(() => _filter = _filter == 'breached' ? null : 'breached')),
              StatCard('Amount past the limit', inr(a['breached_amount']),
                  tone: const Color(0xFFDC2626), active: _filter == 'breached', onTap: () => setState(() => _filter = _filter == 'breached' ? null : 'breached')),
              StatCard('Due within 7 days', '${a['due_soon_count']}',
                  tone: const Color(0xFFF59E0B), active: _filter == 'due_soon', onTap: () => setState(() => _filter = _filter == 'due_soon' ? null : 'due_soon')),
            ]),
            WebTable<Json>(
              rows: rows,
              emptyText: _filter != null
                  ? 'No bills in this group. $tapWord the highlighted card again to show all bills.'
                  : 'No open bills of MSME suppliers.',
              columns: [
                WebColumn<Json>('Vendor', cell: (r) => '${r['vendor_name']} (${r['vendor_code']})', minWidth: 180, flex: 2, link: true),
                WebColumn<Json>('Category', cell: (r) => r['msme_category'], width: 110),
                WebColumn<Json>('Bill', cell: (r) => r['invoice_number'], width: 140),
                WebColumn<Json>('Bill date', cell: (r) => dmy(r['invoice_date']), width: 110),
                WebColumn<Json>('Pay by', cell: (r) => '${dmy(r['pay_by'])} (${r['limit_days']} d)', width: 150),
                WebColumn<Json>('Days left', cell: (r) => '${r['days_left'] ?? ''}', numeric: true, width: 90),
                WebColumn<Json>('Amount due (₹)', cell: (r) => amt(r['amount_due']), numeric: true, width: 130),
                WebColumn<Json>('Status', cell: (r) => FinStatusPill(r['status'], labels: _msmeLabels, colors: _msmeHex), width: 140),
              ],
            ),
          ]);
        },
      ),
      SectionTitle('Sec. 43B(h) statement'),
      padded(AppSelect<int>(
        label: 'Financial year',
        value: _fy,
        clearable: false,
        options: [for (final y in years) Option(y, 'FY $y-${((y + 1) % 100).toString().padLeft(2, '0')}')],
        onChanged: (o) => setState(() => _fy = o?.value ?? _fy),
      ), maxWidth: 240),
      ApiLoader<Json>(
        key: ValueKey(_fy),
        load: () async => asJson(await Api.get('/accounts/msme/43bh', query: {'fy_start_year': _fy})),
        builder: (ctx, r, _) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          padded(Text('Disallowed: ${inr(r['total_disallowed'])}', style: const TextStyle(fontWeight: FontWeight.w700))),
          InfoBanner('${r['note'] ?? ''} Medium enterprises and traders are listed separately — outside 43B(h).'),
          WebTable<Json>(
            rows: listOf(r['rows']),
            emptyText: 'Nothing disallowed for this year.',
            columns: [
              WebColumn<Json>('Vendor', cell: (x) => '${x['vendor_name']} (${x['msme_category']})', minWidth: 180, flex: 2, link: true),
              WebColumn<Json>('Udyam', cell: (x) => x['udyam_number'], width: 160),
              WebColumn<Json>('Bill', cell: (x) => x['invoice_number'], width: 140),
              WebColumn<Json>('Bill date', cell: (x) => dmy(x['invoice_date']), width: 110),
              WebColumn<Json>('Pay by', cell: (x) => dmy(x['pay_by']), width: 110),
              WebColumn<Json>('Days beyond', cell: (x) => '${x['days_beyond_limit'] ?? ''}', numeric: true, width: 110),
              WebColumn<Json>('Unpaid at 31 March (₹)', cell: (x) => amt(x['unpaid_at_year_end']), numeric: true, width: 170),
            ],
          ),
        ]),
      ),
    ]);
  }
}
