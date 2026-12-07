import 'dart:async';

import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/web_controls.dart' show FilterButton;
import '../../ui/widgets.dart';
import 'p2p_common.dart';
import 'po_accounts.dart';
import 'po_vendor.dart';
import 'pr_detail.dart';
import 'requisitions.dart';
import '../../ui/po_no.dart';

// Purchase Orders tab (portal app/dashboard/p2p/purchase-orders): All POs (every PO
// with its status, plus vendors sent to Accounts with no PO yet) and Before PO.
// POs are made in Tally and uploaded by Accounts; PO approvals are given in My Approvals.

class PurchaseOrdersTab extends StatefulWidget {
  const PurchaseOrdersTab({super.key});

  @override
  State<PurchaseOrdersTab> createState() => _PurchaseOrdersTabState();
}

class _PurchaseOrdersTabState extends State<PurchaseOrdersTab> {
  String? _picked;

  @override
  Widget build(BuildContext context) {
    // Each view follows its own Purchase Orders tick: All POs = View, Before PO = Create.
    final views = [
      if (P2pAccess.can('purchase_orders', 'view')) ('all', 'All POs'),
      if (P2pAccess.can('purchase_orders', 'create')) ('before_po', 'Before PO'),
    ];
    if (views.isEmpty) {
      return ListView(children: const [
        PageHeader('Purchase Orders'),
        EmptyView("You can't open Purchase Orders: your role has no 'View' or 'Create' on Procurement › Purchase Orders. "
            'Ask an admin to add it in Organization › Role & Permissions.'),
      ]);
    }
    final view = views.any((v) => v.$1 == _picked) ? _picked! : views.first.$1;
    final top = <Widget>[
      const PageHeader('Purchase Orders'),
      if (views.length > 1)
        SegmentRow(
          underline: true,
          items: [for (final v in views) (v.$1, v.$2, null)],
          selected: view,
          onTap: (v) => setState(() => _picked = v),
        ),
    ];
    return view == 'before_po'
        ? BeforePoList(key: const ValueKey('before'), top: top)
        : PoTrackingList(key: const ValueKey('all'), top: top);
  }
}

// ── Before PO (goods received before their PO existed) ───────────────────────

class BeforePoList extends StatefulWidget {
  const BeforePoList({super.key, required this.top});
  final List<Widget> top;

  @override
  State<BeforePoList> createState() => _BeforePoListState();
}

class _BeforePoListState extends State<BeforePoList> {
  final _key = GlobalKey<ApiListViewState>();
  int _count = 0;

  Future<ApiPage> _load(int page, String search) async {
    final rows = asList(await Api.get('/p2p/pre-po-receipts/pending'))
      ..sort((a, b) => naturalCompare(jStr(a, 'receipt_number') ?? '', jStr(b, 'receipt_number') ?? ''));
    if (mounted) setState(() => _count = rows.length);
    final q = search.toLowerCase();
    return ApiPage(rows
        .where((r) =>
            q.isEmpty ||
            [r['receipt_number'], r['vendor_name'], r['delivery_challan_number'], r['vendor_invoice_number'], ...jList(r, 'items').map((i) => i['item_name'])]
                .any((x) => (x ?? '').toString().toLowerCase().contains(q)))
        .toList());
  }

  Future<void> _create(Json r) async {
    final items = jList(r, 'items');
    final yes = await confirmDialog(context,
        title: 'Create requisition for ${r['receipt_number']}?',
        message: 'Create a requisition to ${r['vendor_name']} for these ${items.length} item${items.length == 1 ? '' : 's'}? '
            'It opens next — make the PO in Tally and upload it there with Upload PO.',
        confirmLabel: 'Create requisition');
    if (!yes || !mounted) return;
    try {
      final res = asJson(await Api.post('/p2p/pre-po-receipts/${r['id']}/create-requisition'));
      final prId = jInt(asJson(res['rfq']), 'p2p_request_id');
      if (!mounted) return;
      _key.currentState?.reload();
      if (prId != null) openScreen(context, PrDetailScreen(prId: prId));
    } catch (e) {
      if (mounted) {
        showMessage(context, 'Could not create the requisition', '${ApiClient.describe(e)} Reload the list and try again.', danger: true);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final canCreate = P2pAccess.can('purchase_orders', 'create');
    return ApiListView(
      key: _key,
      load: _load,
      searchHint: 'Receipt no., vendor, item...',
      header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        ...widget.top,
        ChipStrip([CountChip('Receipts waiting for a PO', _count, selected: true, color: const Color(0xFFEA580C))]),
        const Padding(
          padding: EdgeInsets.only(bottom: 10),
          child: Hint('The store already holds these goods. Create the requisition for the same vendor and items, make the PO in Tally and upload it on the '
              'requisition; the goods enter stock only when the GRN is done after the PO is approved.'),
        ),
      ]),
      emptyText: 'No goods are waiting for a PO. When the store receives material before its PO exists, it records a Before PO receipt and it appears here.',
      columns: webNarrow(context)
          ? null
          : [
              WebColumn<Json>('Receipt No.', cell: (r) => jStr(r, 'receipt_number'), width: 140, link: true, sortKey: 'receipt_number'),
              WebColumn<Json>('Vendor', cell: (r) => jStr(r, 'vendor_name'), flex: 2, minWidth: 170),
              WebColumn<Json>('Received on', cell: (r) => fmtDate(r['received_date']), width: 120),
              WebColumn<Json>('Items', cell: (r) {
                final items = jList(r, 'items');
                return '${items.length} · ${items.take(2).map((i) => i['item_name']).join(', ')}${items.length > 2 ? ' +${items.length - 2} more' : ''}';
              }, flex: 2, minWidth: 200),
              WebColumn<Json>('Challan / Invoice',
                  cell: (r) => [jStr(r, 'delivery_challan_number'), jStr(r, 'vendor_invoice_number')].whereType<String>().join(' / '),
                  minWidth: 140),
              WebColumn<Json>('', cell: (r) => _actions(r, canCreate), width: 260),
            ],
      itemBuilder: (ctx, r, reload) {
        final items = jList(r, 'items');
        final atts = jList(r, 'attachments');
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          RecordCard(
            code: jStr(r, 'receipt_number'),
            title: jStr(r, 'vendor_name') ?? 'Vendor not named',
            subtitle: '${items.length} · ${items.take(2).map((i) => i['item_name']).join(', ')}${items.length > 2 ? ' +${items.length - 2} more' : ''}',
            meta: [
              ('Received on', fmtDate(r['received_date'])),
              if (jStr(r, 'delivery_challan_number') != null) ('Challan', '${r['delivery_challan_number']}'),
              if (jStr(r, 'vendor_invoice_number') != null) ('Invoice', '${r['vendor_invoice_number']}'),
              if (atts.isNotEmpty) ('Files', '${atts.length}'),
            ],
          ),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Align(alignment: Alignment.centerRight, child: _actions(r, canCreate)),
          ),
        ]);
      },
    );
  }

  Widget _actions(Json r, bool canCreate) => Wrap(spacing: 8, runSpacing: 6, alignment: WrapAlignment.end, children: [
        for (final a in jList(r, 'attachments'))
          linkBtn('${a['filename']}', () => openApiFile(context, '/p2p/pre-po-receipts/${r['id']}/attachments/${a['id']}/content', '${a['filename']}')),
        if (r['p2p_request_id'] != null)
          secondaryBtn('Upload PO on ${r['p2p_number'] ?? 'requisition'}',
              () => openScreen(context, PrDetailScreen(prId: jInt(r, 'p2p_request_id')!)))
        else
          secondaryBtn('Create requisition', canCreate ? () => _create(r) : null),
      ]);
}

// ── PO Tracking ──────────────────────────────────────────────────────────────

const stageOrder = [
  'awaiting_po', 'reupload', 'draft', 'buyer_terms', 'in_approval', 'approved', 'rejected', 'returned', 'with_vendor',
  'partly_received', 'received', 'short_closed', 'closed', 'cancelled',
];
const stageHex = {
  'awaiting_po': 0xFF0891B2, 'reupload': 0xFFF59E0B, 'buyer_terms': 0xFFF59E0B, 'draft': 0xFF94A3B8, 'in_approval': 0xFFF59E0B,
  'approved': 0xFF7C3AED, 'rejected': 0xFFDC2626, 'returned': 0xFFEA580C, 'with_vendor': 0xFF2563EB, 'partly_received': 0xFFD97706,
  'received': 0xFF16A34A, 'short_closed': 0xFF7C3AED, 'closed': 0xFF64748B, 'cancelled': 0xFF94A3B8,
};

/// What the Status column says for each stage (the purchaser's words).
const _stageLabels = {
  'awaiting_po': 'Awaiting PO (with Accounts)', 'reupload': 'Returned - Accounts to upload a corrected Tally PO',
  'buyer_terms': "Waiting for purchaser's terms", 'draft': 'Draft', 'in_approval': 'In approval', 'approved': 'Approved',
  'rejected': 'Rejected', 'returned': 'Returned', 'with_vendor': 'With vendor', 'partly_received': 'Partly received',
  'received': 'Received (GRN done)', 'short_closed': 'Short-closed', 'closed': 'Closed', 'cancelled': 'Cancelled',
};
const _sortOptions = [
  Option('code', 'PO number (A → Z)'), Option('urgency', 'Most urgent first'), Option('due', 'Delivery date'),
  Option('date', 'PO date'), Option('vendor', 'Vendor'), Option('stage', 'Status'), Option('value', 'PO value'),
  Option('progress', 'Delivered %'),
];

String _stageLabel(String s, [String? serverLabel]) => _stageLabels[s] ?? serverLabel ?? typeLabel(s);

/// Status badge + where the PO is with the store + "Reopen requested" (portal StatusCell).
Widget poStatusCell(Json r) {
  final stage = jStr(r, 'stage') ?? '';
  final showStore = jStr(r, 'kind') != 'awaiting_po' && r['handoff_id'] != null &&
      const ['approved', 'with_vendor', 'partly_received', 'received'].contains(stage);
  return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
    Pill(_stageLabel(stage, jStr(r, 'stage_label')), Color(stageHex[stage] ?? 0xFF64748B)),
    if (showStore)
      Padding(
        padding: const EdgeInsets.only(top: 3),
        child: Hint(jBool(r, 'sent_to_store') ? 'Sent to store' : 'Not sent to store yet',
            color: jBool(r, 'sent_to_store') ? Brand.muted : const Color(0xFF7C3AED)),
      ),
    if (jBool(r, 'reopen_pending')) const Padding(padding: EdgeInsets.only(top: 3), child: Pill('Reopen requested', Color(0xFFDC2626))),
  ]);
}

Widget dueChip(Json r) {
  final d = jInt(r, 'days_to_due');
  if (d == null) return const Hint('—');
  final (text, hex) = d < 0
      ? ('late by ${-d} ${d == -1 ? 'day' : 'days'}', 0xFFDC2626)
      : d == 0
          ? ('Due today', 0xFFD97706)
          : ('In $d ${d == 1 ? 'day' : 'days'}', d <= 7 ? 0xFFD97706 : 0xFF64748B);
  return Pill(text, Color(hex));
}

class PoTrackingList extends StatefulWidget {
  const PoTrackingList({super.key, required this.top});
  final List<Widget> top;

  @override
  State<PoTrackingList> createState() => _PoTrackingListState();
}

class _PoTrackingListState extends State<PoTrackingList> {
  final _key = GlobalKey<ApiListViewState>();
  Json? _data;
  String _stage = '';
  bool _overdue = false;
  bool _dueSoon = false;
  int? _vendorId;
  int? _buyerId;
  DateTime? _from;
  DateTime? _to;
  ProjectPick? _project;
  String _sort = 'code';
  bool _desc = false;
  List<Json> _vendors = [];
  List<Json> _buyers = [];
  String? _filtersError;
  String _search = '';
  final _searchCtrl = TextEditingController();
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    super.dispose();
  }

  void _onSearch(String v) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () {
      if (!mounted) return;
      _search = v.trim();
      _reload();
    });
  }

  @override
  void initState() {
    super.initState();
    Api.get('/p2p/po-reports/tracking/filters').then((o) {
      if (mounted) {
        setState(() {
          _vendors = jList(asJson(o), 'vendors');
          _buyers = jList(asJson(o), 'buyers');
        });
      }
    }).catchError((e) {
      if (mounted) setState(() => _filtersError = '${ApiClient.describe(e)} The Vendor and Purchaser filters are empty until it loads.');
    });
  }

  Future<ApiPage> _load(int page, String search) async {
    final p = _project;
    final d = asJson(await Api.get('/p2p/po-reports/tracking', query: {
      'stage': _stage,
      'search': _search,
      'vendor_id': _vendorId,
      'buyer_id': _buyerId,
      'overdue_only': _overdue ? true : null,
      'due_soon_only': _dueSoon ? true : null,
      'date_from': _from == null ? null : apiDate(_from!),
      'date_to': _to == null ? null : apiDate(_to!),
      if (p != null) (p.elementId != null ? 'order_project_element_id' : 'order_project_id'): p.elementId ?? p.projectId,
      'sort': _sort,
      'desc': _desc,
      'skip': (page - 1) * 50,
      'limit': 50,
    }));
    if (mounted) setState(() => _data = d);
    return ApiPage(jList(d, 'rows'), total: jInt(d, 'total'));
  }

  void _reload() => _key.currentState?.reload();

  int get _active => [_stage.isNotEmpty, _vendorId != null, _buyerId != null, _overdue || _dueSoon, _from != null, _to != null, _project != null]
      .where((x) => x)
      .length;

  /// Count chips = quick filters (All, Awaiting PO); the active one clears on a second tap.
  void _chip(String c) {
    final awaitingOn = _stage == 'awaiting_po' && !_overdue && !_dueSoon;
    setState(() {
      _stage = c == 'awaiting_po' && !awaitingOn ? 'awaiting_po' : '';
      _overdue = false;
      _dueSoon = false;
    });
    _reload();
  }

  void _clear() {
    setState(() {
      _stage = '';
      _overdue = false;
      _dueSoon = false;
      _vendorId = null;
      _buyerId = null;
      _from = null;
      _to = null;
      _project = null;
      _sort = 'code';
      _desc = false;
    });
    _reload();
  }

  /// Filter fields (portal FilterMenu, applies as they change; Sort is in here too).
  List<Widget> _filterFields(BuildContext ctx, StateSetter setS) {
    final days = jInt(_data, 'due_soon_days') ?? 7;
    final delivery = _overdue ? 'overdue' : _dueSoon ? 'due_soon' : '';
    void apply(VoidCallback change) {
      setState(change);
      setS(() {});
      _reload();
    }

    return [
      if (_filtersError != null) Hint(_filtersError!, color: Brand.danger),
      AppSelect<String>(
        label: 'Status',
        value: _stage.isEmpty ? null : _stage,
        options: [for (final s in stageOrder) Option(s, _stageLabel(s))],
        onChanged: (o) => apply(() => _stage = o?.value ?? ''),
      ),
      AppSelect<String>(
        label: 'Delivery',
        value: delivery.isEmpty ? null : delivery,
        options: [const Option('overdue', 'Overdue'), Option('due_soon', 'Due in $days days')],
        onChanged: (o) => apply(() {
          _overdue = o?.value == 'overdue';
          _dueSoon = o?.value == 'due_soon';
        }),
      ),
      AppSelect<int>(
        label: 'Vendor',
        value: _vendorId,
        options: [for (final v in _vendors) Option(jInt(v, 'id')!, jStr(v, 'name') ?? '')],
        onChanged: (o) => apply(() => _vendorId = o?.value),
      ),
      AppSelect<int>(
        label: 'Purchaser',
        value: _buyerId,
        options: [for (final b in _buyers) Option(jInt(b, 'id')!, jStr(b, 'name') ?? '')],
        onChanged: (o) => apply(() => _buyerId = o?.value),
      ),
      AppSelect<String>(
        label: 'Project',
        value: _project == null ? null : '${_project!.projectId}:${_project!.elementId ?? ''}',
        valueLabel: _project?.label,
        loadOptions: projectUnitOptions,
        onChanged: (o) => apply(() {
          if (o == null) {
            _project = null;
          } else {
            final parts = o.value.split(':');
            _project = (projectId: int.parse(parts[0]), elementId: int.tryParse(parts.length > 1 ? parts[1] : ''), label: o.label);
          }
        }),
      ),
      DateField(label: 'PO date from', value: _from, onChanged: (d) => apply(() => _from = d)),
      DateField(label: 'PO date to', value: _to, onChanged: (d) => apply(() => _to = d)),
      AppSelect<String>(
          label: 'Sort by',
          value: _sort,
          clearable: false,
          options: _sortOptions,
          onChanged: (o) => apply(() {
            final v = o?.value ?? 'code';
            if (v != _sort) {
              _sort = v;
              _desc = false;
            }
          })),
      CheckField(label: 'Reverse the order', value: _desc, onChanged: (v) => apply(() => _desc = v)),
    ];
  }

  Future<void> _open(Json r) async {
    if (jStr(r, 'kind') == 'awaiting_po') {
      final hid = jInt(r, 'handoff_id');
      if (hid == null) {
        await showMessage(context, 'Could not open this entry',
            'Its link is missing. Reload the list; if it keeps happening, tell an admin.',
            danger: true);
        return;
      }
      await openScreen(context, HandoffScreen(handoffId: hid));
    } else {
      await openScreen(context, PoTrackingDetailScreen(row: r));
    }
    _reload();
  }

  bool _showProgress(Json r) =>
      jStr(r, 'kind') != 'awaiting_po' &&
      !const ['draft', 'buyer_terms', 'reupload', 'in_approval', 'cancelled', 'rejected', 'returned'].contains(jStr(r, 'stage') ?? '');

  /// Delivered progress bar + figures (portal POTrackingList Delivered column).
  Widget _delivered(Json r) {
    if (!_showProgress(r)) return const Text('—', style: TextStyle(color: Brand.muted));
    final pct = (toDouble(r['received_pct']) ?? 0).clamp(0, 100).toDouble();
    return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
      ClipRRect(
        borderRadius: BorderRadius.circular(99),
        child: LinearProgressIndicator(
          value: pct / 100,
          minHeight: 6,
          backgroundColor: const Color(0xFFF1F5F9),
          color: pct >= 100 ? const Color(0xFF16A34A) : const Color(0xFFD97706),
        ),
      ),
      const SizedBox(height: 3),
      Text('${pct.round()}%', style: const TextStyle(fontSize: 11.5, color: Brand.muted)),
    ]);
  }

  List<WebColumn<Json>> _columns() => [
        WebColumn<Json>('PO', cell: (r) {
          final awaiting = jStr(r, 'kind') == 'awaiting_po';
          if (awaiting) return jStr(r, 'rfq_number') != null ? 'RFQ ${r['rfq_number']}' : 'No PO yet';
          final rev = (jInt(r, 'amendment_no') ?? 0) > 0 ? ' · Rev ${r['amendment_no']}' : '';
          return poCell('${r['po_number']}$rev', r['tally_po_number'], link: true);
        }, width: 160, link: true),
        WebColumn<Json>('PO date', cell: (r) => fmtDate(r['po_date']), width: 110),
        WebColumn<Json>('Status', cell: poStatusCell, width: 190),
        WebColumn<Json>('Vendor', cell: (r) => jStr(r, 'vendor_name'), flex: 2, minWidth: 170),
        WebColumn<Json>('Requisition', cell: (r) => jStr(r, 'p2p_number'), width: 140),
        WebColumn<Json>('Charged to', cell: (r) => jStr(r, 'charged_to') ?? jStr(r, 'purpose_label'), minWidth: 140),
        WebColumn<Json>('Purchaser', cell: (r) => jStr(r, 'buyer_name'), minWidth: 130),
        WebColumn<Json>('Delivery', cell: (r) {
          if (jStr(r, 'kind') == 'awaiting_po') return null;
          return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
            Text(r['expected_delivery'] != null ? fmtDate(r['expected_delivery']) : 'Not set', style: const TextStyle(fontSize: 13)),
            if (r['days_to_due'] != null) Padding(padding: const EdgeInsets.only(top: 3), child: dueChip(r)),
          ]);
        }, width: 140),
        WebColumn<Json>('Delivered', cell: _delivered, width: 110),
        WebColumn<Json>('Value', cell: (r) => r['total_value'] == null ? null : money(r['total_value']), width: 140, numeric: true),
        WebColumn<Json>('Last activity', cell: (r) => fmtDate(r['last_activity']), width: 120),
      ];

  @override
  Widget build(BuildContext context) {
    final d = _data;
    final counts = asJson(d?['counts']);
    return ApiListView(
      key: _key,
      load: _load,
      paged: true,
      pageSize: 50,
      header: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        ...widget.top,
        ChipStrip([
          CountChip('All', jInt(d, 'all') ?? 0,
              selected: _stage.isEmpty && !_overdue && !_dueSoon, color: const Color(0xFF3B82F6), onTap: () => _chip('all')),
          CountChip(_stageLabel('awaiting_po'), counts['awaiting_po'] ?? 0,
              selected: _stage == 'awaiting_po' && !_overdue && !_dueSoon, color: Color(stageHex['awaiting_po']!), onTap: () => _chip('awaiting_po')),
        ]),
        if (d?['open_value'] != null)
          Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Hint('Open value ${money(d!['open_value'])} — still awaited from vendors on released POs (balance only).')),
        ListToolbar(
          search: SearchField(hint: 'PO no., vendor, item, requisition...', controller: _searchCtrl, onChanged: _onSearch),
          filter: FilterButton(active: _active, onClear: _clear, builder: _filterFields),
        ),
      ]),
      columns: webNarrow(context) ? null : _columns(),
      onRowTap: (r, reload) => _open(r),
      emptyText: _active > 0
          ? 'No purchase order matches these filters. Use Clear filters to show all.'
          : 'No purchase orders yet — a vendor appears here once a purchaser sends it to Accounts, and its PO once Accounts upload it.',
      itemBuilder: (ctx, r, reload) {
        final awaiting = jStr(r, 'kind') == 'awaiting_po';
        final pct = (toDouble(r['received_pct']) ?? 0).clamp(0, 100).toDouble();
        final showProgress = _showProgress(r);
        return RecordCard(
          code: awaiting
              ? (jStr(r, 'rfq_number') != null ? 'RFQ ${r['rfq_number']}' : 'No PO yet')
              : '${poLabel(r['po_number'], r['tally_po_number'])}${(jInt(r, 'amendment_no') ?? 0) > 0 ? ' · Rev ${r['amendment_no']}' : ''}',
          title: jStr(r, 'vendor_name') ?? 'No vendor',
          subtitle: [jStr(r, 'p2p_number'), jStr(r, 'purpose_label'), jStr(r, 'charged_to')].whereType<String>().join(' · '),
          trailing: Padding(
              padding: const EdgeInsets.only(left: 8),
              child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 150), child: poStatusCell(r))),
          meta: [
            if (r['po_date'] != null) (awaiting ? 'Sent to Accounts' : 'PO date', fmtDate(r['po_date'])),
            if (!awaiting) ('Delivery', r['expected_delivery'] != null ? fmtDate(r['expected_delivery']) : 'Not set'),
            if (!awaiting && r['days_to_due'] != null) ('Due', _dueText(r)),
            if (showProgress)
              (
                'Delivered',
                '${pct.round()}% · ${r['ordered_qty'] != null && r['delivered_qty'] != null ? '${fmtQty(r['delivered_qty'])} / ${fmtQty(r['ordered_qty'])} ${jStr(r, 'unit') ?? ''}' : '${r['lines_complete']} of ${r['lines']} lines'}'
              ),
            if (jStr(r, 'buyer_name') != null) ('Purchaser', '${r['buyer_name']}'),
            if (r['total_value'] != null) ('Value', money(r['total_value'])),
            if (r['last_activity'] != null) ('Last activity', fmtDate(r['last_activity'])),
          ],
          onTap: () => _open(r),
        );
      },
    );
  }

  String _dueText(Json r) {
    final d = jInt(r, 'days_to_due')!;
    return d < 0 ? 'late by ${-d} ${d == -1 ? 'day' : 'days'}' : d == 0 ? 'Due today' : 'In $d ${d == 1 ? 'day' : 'days'}';
  }
}

const _grnHex = {'draft': 0xFFF59E0B, 'completed': 0xFF16A34A, 'reversed': 0xFF94A3B8};
const _grnLabel = {'draft': 'In inspection', 'completed': 'Completed', 'reversed': 'Reversed'};
const _eventHex = {'grn': 0xFF2563EB, 'rtv': 0xFFDC2626, 'invoice': 0xFF16A34A, 'service_entry': 0xFF7C3AED};

/// One purchase order of PO Tracking: Items · Receipts · Approval · Documents · Timeline.
class PoTrackingDetailScreen extends StatefulWidget {
  const PoTrackingDetailScreen({super.key, required this.row});
  final Json row;

  @override
  State<PoTrackingDetailScreen> createState() => _PoTrackingDetailScreenState();
}

class _PoTrackingDetailScreenState extends State<PoTrackingDetailScreen> {
  late Json _row = widget.row;
  late String _tab = _row['handoff_id'] != null && jStr(_row, 'stage') == 'approved' ? 'accounts' : 'items';
  Json? _po;
  String? _poError;
  Json? _history;
  String? _historyError;
  List<Json>? _grns;
  String? _grnError;
  List<(String, String, String?, int)>? _events;
  String _eventsNote = '';
  Json? _doc;
  int _rev = 0;

  int get _poId => jInt(widget.row, 'po_id')!;

  @override
  void initState() {
    super.initState();
    _loadPo();
    if (_row['stage'] == null) _refreshRow();
  }

  void _loadPo() {
    Api.get('/p2p/purchase-orders/$_poId').then((d) {
      if (mounted) {
        setState(() {
          _po = asJson(d);
          _poError = null;
        });
      }
    }).catchError((e) {
      if (mounted) setState(() => _poError = ApiClient.describe(e));
    });
    Api.get('/p2p/po-reports/$_poId/history').then((d) {
      if (mounted) setState(() => _history = asJson(d));
    }).catchError((e) {
      if (mounted) setState(() => _historyError = ApiClient.describe(e));
    });
  }

  /// The PO's row of All POs again (its status changes after an Accounts or purchaser action).
  Future<void> _refreshRow() async {
    final number = jStr(_row, 'po_number') ?? jStr(_po, 'po_number');
    if (number == null) return;
    try {
      final d = asJson(await Api.get('/p2p/po-reports/tracking', query: {'search': number, 'limit': 20}));
      final hit = jList(d, 'rows').where((r) => jInt(r, 'po_id') == _poId).firstOrNull;
      if (hit != null && mounted) setState(() => _row = hit);
    } catch (_) {/* keep the row we have */}
  }

  void _changed() {
    setState(() {
      _rev++;
      _grns = null;
      _events = null;
    });
    _loadPo();
    _refreshRow();
    if (_tab == 'receipts' || _tab == 'timeline') _openTab(_tab);
  }

  void _openTab(String t) {
    setState(() => _tab = t);
    if (t == 'receipts' && _grns == null && Perm.can('store', 'grn', 'view')) _loadGrns();
    if (t == 'timeline' && _events == null) _loadTimeline();
    if (t == 'documents' && _doc == null) {
      Api.get('/managed-documents/p2p_purchase_order/$_poId').then((d) {
        if (mounted) setState(() => _doc = asJson(d));
      }).catchError((_) {
        if (mounted) setState(() => _doc = {});
      });
    }
  }

  Future<void> _loadGrns() async {
    setState(() => _grnError = null);
    try {
      final g = (await Api.list('/p2p/goods-receipts', query: {'purchase_order_id': _poId})).rows;
      if (mounted) setState(() => _grns = g);
    } catch (e) {
      if (mounted) setState(() => _grnError = ApiClient.describe(e));
    }
  }

  Future<void> _loadTimeline() async {
    final row = _row;
    final out = <(String, String, String?, int)>[];
    final notes = <String>[];
    final po = _po;
    if (po?['created_at'] != null) out.add(('${po!['created_at']}', 'PO drafted', jStr(po, 'created_by_name') != null ? 'by ${po['created_by_name']}' : null, 0xFF94A3B8));
    try {
      final a = asJson(await Api.get('/approvals/entity/p2p_purchase_order/$_poId'));
      final all = [...jList(a, 'history').reversed, if (a['current'] is Map) asJson(a['current'])];
      for (final r in all) {
        out.add(('${r['submitted_at']}', (jInt(r, 'revision') ?? 1) > 1 ? 'Sent for approval again (#${r['revision']})' : 'Sent for approval',
            jStr(r, 'requester_name') != null ? 'by ${r['requester_name']}' : null, 0xFFF59E0B));
        for (final s in jList(r, 'steps')) {
          if (s['decided_at'] == null) continue;
          final st = jStr(s, 'status');
          final verb = st == 'approved' ? 'approved' : st == 'rejected' ? 'rejected' : st == 'returned' ? 'returned it' : st;
          out.add(('${s['decided_at']}', '${s['stage_name']}: $verb',
              [jStr(s, 'decided_by_name') ?? jStr(s, 'approver_name'), if (jStr(s, 'comment') != null) '"${s['comment']}"'].whereType<String>().join(' — '),
              st == 'approved' ? 0xFF16A34A : 0xFFDC2626));
        }
      }
    } catch (e) {
      notes.add(ApiClient.describe(e));
    }
    if (row['p2p_request_id'] != null) {
      try {
        for (final a in asList(await Api.get('/p2p/requests/${row['p2p_request_id']}/audit'))) {
          final summary = jStr(a, 'summary') ?? '';
          final action = jStr(a, 'action');
          if (a['performed_at'] != null && (summary.contains('${row['po_number']}') || action == 'short_closed' || action == 'closed')) {
            out.add(('${a['performed_at']}', action == 'short_closed' ? 'Requisition short-closed' : action == 'closed' ? 'Requisition closed' : 'Requisition note',
                summary, 0xFF64748B));
          }
        }
      } catch (e) {
        notes.add(ApiClient.describe(e));
      }
    }
    for (final l in jList(_history, 'lines')) {
      for (final e in jList(l, 'events')) {
        if (e['date'] == null) continue;
        final st = jStr(e, 'status');
        out.add(('${e['date']}', '${e['label']} ${e['document_number']}',
            '${l['item_name']}: ${e['quantity']}${jStr(l, 'unit') != null ? ' ${l['unit']}' : ''}${st != null ? ' · ${jStr(e, 'type') == 'grn' ? _grnLabel[st] ?? st : st}' : ''}',
            _eventHex[jStr(e, 'type')] ?? 0xFF6B7280));
      }
    }
    out.sort((a, b) => (parseDate(a.$1) ?? DateTime(0)).compareTo(parseDate(b.$1) ?? DateTime(0)));
    if (mounted) {
      setState(() {
        _events = out;
        _eventsNote = notes.join(' ');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final row = _row;
    final seeDoc = P2pAccess.feat('purchase_orders', 'po_document', 'view');
    final handoffId = jInt(row, 'handoff_id');
    final tabs = [
      ('items', 'Items', null as int?),
      ('receipts', 'Receipts', null),
      ('approval', 'Approval', null),
      if (handoffId != null) ('accounts', 'Accounts', null),
      if (seeDoc) ('documents', 'Documents', null),
      ('timeline', 'Timeline', null),
    ];
    final stage = jStr(row, 'stage') ?? '';
    final poPortalNo = jStr(row, 'po_number') ?? jStr(_po, 'po_number');
    final poNumber = poPortalNo == null ? 'PO' : poLabel(poPortalNo, jStr(row, 'tally_po_number') ?? jStr(_po, 'tally_po_number'));
    final canReupload = P2pAccess.can('purchase_orders', 'create') && P2pAccess.can('purchase_orders', 'edit');
    final rfqId = jInt(_po, 'rfq_id');
    final bar = detailActions(context, [
      if (row['p2p_request_id'] != null)
        secondaryBtn('Open requisition & this PO', () async {
          await openScreen(context, PrDetailScreen(prId: jInt(row, 'p2p_request_id')!, contextKey: 'po-approval', poId: _poId));
          _changed();
        }),
      if (stage == 'reupload' && canReupload)
        primaryBtn('Upload corrected Tally PO', rfqId == null
            ? null
            : () async {
                final done = await reuploadTallyPo(context,
                    poId: _poId, rfqId: rfqId, poNumber: poNumber, currentTallyNo: jStr(_po, 'external_ref'));
                if (!done || !context.mounted) return;
                showSnack(context, 'The corrected Tally PO was uploaded. It now goes to the purchaser for the terms pages.');
                _changed();
              }),
    ]);
    return SubPage(
      title: poNumber,
      actions: bar.header,
      bottom: bar.bottom,
      body: RefreshIndicator(
        onRefresh: () async => _changed(),
        child: ListView(padding: const EdgeInsets.only(top: 12, bottom: 24), children: [
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              if (stage.isNotEmpty) poStatusCell(row),
              const SizedBox(height: 4),
              Hint('${jStr(row, 'vendor_name') ?? jStr(_po, 'vendor_name') ?? 'No vendor'} · PO date ${fmtDate(row['po_date'] ?? _po?['po_date'])} · '
                  'due ${(row['expected_delivery'] ?? _po?['expected_delivery']) != null ? fmtDate(row['expected_delivery'] ?? _po?['expected_delivery']) : 'not set'}'),
              if (row['p2p_number'] != null || row['purpose_label'] != null)
                Hint([if (row['p2p_number'] != null) 'Requisition ${row['p2p_number']}', jStr(row, 'purpose_label'), jStr(row, 'charged_to')]
                    .whereType<String>()
                    .join(' · ')),
            ]),
          ),
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              PoVendorActions(key: ValueKey('pva-$_poId-$_rev-$stage'), poId: _poId, poNumber: poNumber, onChanged: _changed),
            ]),
          ),
          SegmentRow(underline: true, items: tabs, selected: _tab, onTap: _openTab),
          if (_poError != null) Padding(padding: const EdgeInsets.symmetric(vertical: 16), child: ErrorBanner(_poError!)),
          ..._body(row, stage),
        ]),
      ),
    );
  }

  List<Widget> _body(Json row, String stage) {
    switch (_tab) {
      case 'accounts':
        final hid = jInt(row, 'handoff_id');
        if (hid == null) return const [];
        return [PoAccountsSection(key: ValueKey('acc-$_rev'), handoffId: hid, poId: _poId, onChanged: _changed)];
      case 'receipts':
        if (!Perm.can('store', 'grn', 'view')) {
          return const [
            Padding(
              padding: EdgeInsets.symmetric(vertical: 16),
              child: Text('The goods receipts of this PO are not shown because your role has no View on Store › GRN. '
                  'Ask an admin to add it in Organization › Role & Permissions.'),
            ),
          ];
        }
        if (_grnError != null) {
          return [Padding(padding: const EdgeInsets.symmetric(vertical: 16), child: ErrorView(_grnError!, onRetry: _loadGrns))];
        }
        if (_grns == null) return [const LoadingView()];
        if (_grns!.isEmpty) return [const Padding(padding: EdgeInsets.symmetric(vertical: 16), child: Text('Nothing has been received against this PO yet.'))];
        return [
          for (final g in _grns!)
            RecordCard(
              code: jStr(g, 'grn_number'),
              title: fmtDate(g['received_date']),
              trailing: Pill(_grnLabel[jStr(g, 'status')] ?? '${g['status']}', Color(_grnHex[jStr(g, 'status')] ?? 0xFF64748B)),
              meta: [
                ('Received', fmtQty(jList(g, 'items').fold<double>(0, (a, i) => a + jD(i, 'received_quantity')))),
                if (jStr(g, 'status') != 'draft')
                  ('Accepted', fmtQty(jList(g, 'items').fold<double>(0, (a, i) => a + jD(i, 'accepted_quantity')))),
                if (jStr(g, 'vendor_invoice_number') != null) ('Vendor invoice', '${g['vendor_invoice_number']}'),
              ],
            ),
        ];
      case 'approval':
        final portalNo = jStr(row, 'po_number') ?? jStr(_po, 'po_number');
        final number = portalNo == null ? 'this PO' : poLabel(portalNo, jStr(row, 'tally_po_number') ?? jStr(_po, 'tally_po_number'));
        if (stage == 'buyer_terms' || stage == 'reupload') {
          return [
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(stage == 'buyer_terms'
                  ? "Waiting for the purchaser's terms pages — saving them sends this PO for approval."
                  : 'Returned in approval for a mistake in the Tally PO — Accounts upload a corrected one, then the purchaser checks the terms pages.'),
            ),
            EngineApprovalSection(key: ValueKey('ap-$_rev'), entityType: 'p2p_purchase_order', entityId: _poId, title: 'Earlier approval of $number'),
          ];
        }
        if (stage == 'draft') {
          return [const Padding(padding: EdgeInsets.symmetric(vertical: 16), child: Text('This PO is still a draft — it has not been sent for approval.'))];
        }
        return [EngineApprovalSection(key: ValueKey('ap-$_rev'), entityType: 'p2p_purchase_order', entityId: _poId, title: 'Approval of $number', onChanged: _changed)];
      case 'documents':
        final doc = _doc;
        if (doc == null) return [const LoadingView()];
        final name = 'PO-${row['po_number']}'.replaceAll(RegExp(r'[^A-Za-z0-9._-]+'), '-');
        return [
          DetailSection('Purchase order document', children: [
            if (doc['document'] == null) const Text('No document has been made for this purchase order yet.'),
            secondaryBtn('Download Word document', () => openApiFile(context, '/managed-documents/p2p_purchase_order/$_poId/docx', '$name.docx'),
                icon: Icons.description_outlined),
          ]),
        ];
      case 'timeline':
        if (_events == null) return [const LoadingView()];
        return [
          if (_eventsNote.isNotEmpty) Padding(padding: const EdgeInsets.symmetric(vertical: 16), child: Hint('Some steps are missing: $_eventsNote')),
          if (_events!.isEmpty) const Padding(padding: EdgeInsets.symmetric(vertical: 16), child: Text('Nothing has happened on this PO yet.')),
          for (final e in _events!)
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Container(
                    width: 10, height: 10, margin: const EdgeInsets.only(top: 5, right: 10),
                    decoration: BoxDecoration(color: Color(e.$4), shape: BoxShape.circle)),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('${e.$2} · ${fmtDate(e.$1)}', style: const TextStyle(fontWeight: FontWeight.w600, color: Brand.heading)),
                    if (e.$3 != null && e.$3!.isNotEmpty) Hint(e.$3!),
                  ]),
                ),
              ]),
            ),
        ];
      default:
        final po = _po;
        if (po == null) return [if (_poError == null) const LoadingView()];
        final items = jList(po, 'items');
        if (items.isEmpty) return [const Padding(padding: EdgeInsets.symmetric(vertical: 16), child: Text('This purchase order has no lines.'))];
        final summary = {for (final l in jList(_history, 'lines')) if (l['summary'] is Map) jInt(l, 'po_item_id'): asJson(l['summary'])};
        return [
          if (_historyError != null)
            Hint('Delivered / open quantities are not shown: $_historyError'),
          for (final it in items)
            Builder(builder: (_) {
              final s = summary[jInt(it, 'id')];
              return RecordCard(
                code: jStr(it, 'item_code'),
                title: '${it['item_name']}',
                meta: [
                  ('Ordered', '${fmtQty(it['quantity'])} ${jStr(it, 'unit') ?? ''}'),
                  if (s != null) ('Delivered', fmtQty(s['delivered_qty'])),
                  if (s != null) ('Open', stage == 'short_closed' ? '${fmtQty(s['open_qty'])} written off' : fmtQty(s['open_qty'])),
                  if (row['total_value'] != null) ('Line total', money(it['line_total'])),
                ],
              );
            }),
        ];
    }
  }
}