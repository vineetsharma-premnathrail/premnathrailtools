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
import 'store_common.dart';
import 'store_inward.dart' show openBeforePoForm, BeforePoDetailScreen;
import 'store_quick_add.dart';
import 'store_widgets.dart';
import '../../ui/po_no.dart';

// GRN & Quality check (portal: store/grn, grn/new, grn/[id]) — the same
// goods-receipts API as the P2P GRN pages.

/// Plant unit (and store) a PO's goods come to.
String _poUnit(Json po) {
  final units = po['pr_delivery_units'] is List ? (po['pr_delivery_units'] as List).join(', ') : '';
  final unit = po['delivery_unit'] ?? (units.isEmpty ? null : units);
  final s = [unit, po['ship_to_store_name']].where((x) => x != null && '$x'.isNotEmpty).join(' · ');
  return s;
}

/// What the PO's goods are bought for (project, line projects, Inhouse).
String _poProject(Json po, {bool long = false}) {
  final p = po['pr_project'];
  if (p is Map && p['code'] != null) return '${p['code']} — ${txt(p['name'])}';
  final lines = po['pr_line_projects'] is List ? (po['pr_line_projects'] as List).join(', ') : '';
  if (lines.isNotEmpty) return lines;
  final charged = '${po['pr_charged_to'] ?? ''}'.trim();
  if (long) {
    if (charged.isNotEmpty && charged != po['pr_purpose'] && charged.toLowerCase() != 'inhouse') return charged;
    return po['pr_inhouse'] == true ? 'Inhouse — no project' : 'No project';
  }
  if (po['pr_inhouse'] == true) return 'Inhouse';
  return charged;
}

// Item types a GRN puts into stock (a service is confirmed on a service entry, never here).
const _standardTypes = ['material', 'service', 'asset', 'consumable', 'tool_equipment'];
const _grnTypes = ['material', 'consumable', 'tool_equipment', 'asset'];
bool _grnTypeFits(Object? t) => !_standardTypes.contains(t ?? '') || _grnTypes.contains(t ?? '');
// A PR line typed by hand carries its technical details in its name ("Name — details").
const _manualSep = ' — ';

const _grnLabel = {'draft': 'Pending quality check', 'completed': 'Completed', 'reversed': 'Reversed'};
const _grnColor = {'draft': cAmber, 'completed': cGreen, 'reversed': cRed};
const _poLabel = {'issued': 'Awaiting Delivery', 'acknowledged': 'Awaiting Delivery', 'partially_fulfilled': 'Partially Received'};

/// Store keepers and the Purchase team can both record a goods receipt.
bool get isPurchaseTeam => Perm.isAdmin || userApps().any((a) => a == 'store' || a == 'purchase');

class GrnTab extends StatefulWidget {
  const GrnTab({super.key});

  @override
  State<GrnTab> createState() => _GrnTabState();
}

class _GrnTabState extends State<GrnTab> {
  List<Json> _grns = const [];
  List<Json> _upcoming = const [];
  bool _loading = true;
  Object? _error;
  late String _bucket = isPurchaseTeam ? 'upcoming' : 'pending';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      // Sorted by number, A → Z (tables sort by code ascending).
      final g = (await Api.list('/p2p/goods-receipts')).rows
        ..sort((a, b) => '${a['grn_number']}'.compareTo('${b['grn_number']}'));
      final u = isPurchaseTeam
          ? ((await Api.list('/p2p/goods-receipts/pending-purchase-orders')).rows
            ..sort((a, b) => '${a['po_number']}'.compareTo('${b['po_number']}')))
          : <Json>[];
      if (mounted) {
        setState(() {
          _grns = g;
          _upcoming = u;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e;
          _loading = false;
        });
      }
    }
  }

  Future<void> _new([int? poId]) async {
    final g = await openGrnForm(context, poId: poId);
    if (g != null && mounted) {
      _load();
      openThen(context, GrnDetailScreen(grnId: toInt(g['id'])!), _load);
    }
  }

  /// + New Goods Receipt: from the portal's PO list, or a PO made outside the
  /// portal (Tally / vendor) typed by hand — saved as a Before PO receipt.
  Future<void> _pickSource() async {
    if (!canFeature('grn', 'before_po', 'create')) return _new();
    final choice = await choiceDialog(context,
        title: 'Purchase order',
        message: 'From PO list: an approved purchase order in the portal.\n\n'
            'PO not in list: the PO was made in Tally or sent by the vendor — type its PO number and date, and attach it.',
        choices: const [('manual', 'PO not in list'), ('list', 'From PO list')]);
    final pick = choice == null ? null : choice == 'manual';
    if (pick == null || !mounted) return;
    if (!pick) return _new();
    final r = await openBeforePoForm(context, poNotInList: true);
    if (r != null && mounted) {
      _load();
      openScreen(context, BeforePoDetailScreen(receiptId: toInt(r['id'])!));
    }
  }

  @override
  Widget build(BuildContext context) {
    final buckets = [
      if (isPurchaseTeam) ('upcoming', 'Upcoming', _upcoming.length),
      ('pending', 'Pending quality check', _grns.where((g) => g['status'] == 'draft').length),
      ('completed', 'Completed', _grns.where((g) => g['status'] == 'completed').length),
      ('all', 'All', _grns.length),
    ];
    final rows = _bucket == 'pending'
        ? _grns.where((g) => g['status'] == 'draft').toList()
        : _bucket == 'completed'
            ? _grns.where((g) => g['status'] == 'completed').toList()
            : _grns;
    const empty = {
      'upcoming': 'No approved purchase orders are awaiting delivery — issued POs appear here until their goods arrive.',
      'pending': 'No goods receipts are waiting for a quality check.',
      'completed': 'No completed goods receipts yet.',
      'all': 'No goods receipts recorded yet — receive a delivery from the Upcoming tab or + New Goods Receipt.',
    };
    final canReceive = isPurchaseTeam && can('grn', 'create');
    final wide = !webNarrow(context);
    final pending = <Json, List<Json>>{
      for (final po in _upcoming) po: [for (final it in jsonList(po['items'])) if (numOr0(it['pending_quantity']) > 0) it],
    };
    return RefreshIndicator(
        onRefresh: _load,
        child: ListView(padding: const EdgeInsets.only(bottom: 32), children: [
          StorePageHeader('Goods Receipt (GRN) & Quality check',
              subtitle:
                  'Record goods that arrive against a purchase order. Items flagged for a quality check wait for Quality; the rest go straight into Free stock.',
              actions: [if (canReceive) HeaderButton('+ New Goods Receipt', onPressed: _pickSource)]),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: SegmentPills(
              labels: [for (final b in buckets) b.$2],
              counts: [for (final b in buckets) _loading ? null : b.$3],
              index: buckets.indexWhere((b) => b.$1 == _bucket).clamp(0, buckets.length - 1),
              onChanged: (i) => setState(() => _bucket = buckets[i].$1),
            ),
          ),
          if (_loading) const LoadingView(),
          if (_error != null && !_loading) ErrorView(_error!, onRetry: _load),
          if (!_loading && _error == null && _bucket == 'upcoming') ...[
            if (_upcoming.isEmpty) EmptyView(empty['upcoming']!),
            if (wide && _upcoming.isNotEmpty)
              WebTable<Json>(
                rows: _upcoming,
                onRowTap: canReceive ? (po) => _new(toInt(po['id'])) : null,
                columns: [
                  WebColumn('PO Number', cell: (po) => poCell(po['po_number'], po['tally_po_number'], link: true), width: 130, link: true),
                  WebColumn('PR Number', cell: (po) => po['p2p_number'] ?? '', width: 130),
                  WebColumn('PO Date', cell: (po) => po['po_date'] == null ? '' : fmtDate(po['po_date']), width: 110),
                  WebColumn('Vendor', cell: (po) => txt(po['vendor_name']), flex: 1, minWidth: 170),
                  WebColumn('Unit', cell: _poUnit, width: 150),
                  WebColumn('Project', cell: (po) => _poProject(po), width: 170),
                  WebColumn('Expected Delivery',
                      cell: (po) => po['expected_delivery'] == null ? '' : fmtDate(po['expected_delivery']), width: 140),
                  WebColumn('Pending from Vendor',
                      cell: (po) => [
                            for (final it in pending[po]!)
                              '${txt(it['item_name'])}: ${fmtQ(it['pending_quantity'])} of ${fmtQ(it['quantity'], it['unit'])}'
                          ].join('\n'),
                      flex: 1,
                      minWidth: 220,
                      maxLines: 4),
                  WebColumn('Status',
                      cell: (po) => pill(_poLabel[po['status']] ?? humanize(po['status']),
                          po['status'] == 'partially_fulfilled' ? cAmber : cBlue),
                      width: 150),
                  if (canReceive)
                    WebColumn('', cell: (po) => po['has_po_document'] == true
                        ? WebButton('View PO', small: true, onPressed: () => _openPoCopy(context, po))
                        : const SizedBox.shrink(), width: 100),
                    WebColumn('', cell: (po) => WebButton('Receive →', small: true, onPressed: () => _new(toInt(po['id']))), width: 120),
                ],
              )
            else
            for (final po in _upcoming)
              RecordCard(
                code: txt(poLabel(po['po_number'], po['tally_po_number'])),
                title: txt(po['vendor_name']),
                subtitle: [
                  if (po['p2p_number'] != null) 'PR ${po['p2p_number']}',
                  if (po['po_date'] != null) 'PO ${fmtDate(po['po_date'])}',
                  if (po['expected_delivery'] != null) 'Expected ${fmtDate(po['expected_delivery'])}',
                ].join(' · '),
                trailing: pill(_poLabel[po['status']] ?? humanize(po['status']),
                    po['status'] == 'partially_fulfilled' ? cAmber : cBlue),
                meta: [
                  // Which plant the goods come to and what they are bought for.
                  if (_poUnit(po).isNotEmpty) ('Unit', _poUnit(po)),
                  if (_poProject(po).isNotEmpty) ('Project', _poProject(po)),
                  for (final it in pending[po]!)
                    (txt(it['item_name']), '${fmtQ(it['pending_quantity'])} of ${fmtQ(it['quantity'], it['unit'])}'),
                ],
                onTap: canReceive ? () => _new(toInt(po['id'])) : null,
              ),
          ],
          if (!_loading && _error == null && _bucket != 'upcoming') ...[
            if (rows.isEmpty) EmptyView(empty[_bucket]!),
            if (wide && rows.isNotEmpty)
              WebTable<Json>(
                rows: rows,
                onRowTap: (g) => openThen(context, GrnDetailScreen(grnId: toInt(g['id'])!), _load),
                columns: [
                  WebColumn('GRN No.', cell: (g) => txt(g['grn_number']), width: 140, link: true),
                  WebColumn('Vendor', cell: (g) => txt(g['vendor_name']), flex: 1, minWidth: 180),
                  WebColumn('PO Number', cell: (g) => poCell(g['po_number'], g['tally_po_number']), width: 140),
                  WebColumn('PO Date', cell: (g) => g['po_date'] == null ? '' : fmtDate(g['po_date']), width: 110),
                  WebColumn('Received Date', cell: (g) => g['received_date'] == null ? '' : fmtDate(g['received_date']), width: 130),
                  WebColumn('Status',
                      cell: (g) => pill(_grnLabel[g['status']] ?? humanize(g['status']), _grnColor[g['status']] ?? cGrey),
                      width: 170),
                ],
              )
            else
            for (final g in rows)
              RecordCard(
                code: txt(g['grn_number']),
                title: txt(g['vendor_name']),
                subtitle: [
                  if (g['po_number'] != null) 'PO ${poLabel(g['po_number'], g['tally_po_number'])}',
                  if (g['po_date'] != null) fmtDate(g['po_date']),
                ].join(' · '),
                trailing: pill(_grnLabel[g['status']] ?? humanize(g['status']), _grnColor[g['status']] ?? cGrey),
                meta: [('Received Date', fmtDate(g['received_date']))],
                onTap: () => openThen(context, GrnDetailScreen(grnId: toInt(g['id'])!), _load),
              ),
          ],
        ]),
    );
  }
}

class _Heat {
  final heat = TextEditingController();
  final qty = TextEditingController();
  final tc = TextEditingController();
  DateTime? expiry;
  MultipartFile? tcFile;
}

class _GrnLine {
  _GrnLine(this.po);
  final Json po;
  final received = TextEditingController();
  final invoice = TextEditingController();
  final serials = TextEditingController();
  // Why more than the PO's pending quantity arrived (required then, owner 2026-12-09).
  final overReason = TextEditingController();
  int? binId;
  final heats = <_Heat>[_Heat()];

  /// Item Master item Store gives a PO line with no item code (typed by hand on the PR).
  int? linkItemId;

  /// Quality check asked on this line: null = the Item Master flag; and who checks it.
  bool? qc;
  int? inspectorId;

  bool get noCode => po['store_item_id'] == null;
  Json? get picked => linkItemId == null ? null : StoreData.itemById[linkItemId];

  /// Batch / serial / expiry rules: the PO line's item, else the item picked here.
  bool flag(String key) => noCode ? (picked?[key] == true) : (po[key] == true);

  bool get quality =>
      qc ?? (noCode ? (picked?['inspection_on_receipt'] == true) : (po['inspection_on_receipt'] == true));

  bool get isAsset => po['category'] == 'asset';
}

List<String> _splitSerials(String s) =>
    s.split(RegExp(r'[\n,;]+')).map((x) => x.trim()).where((x) => x.isNotEmpty).toList();

const _docKeys = [
  'gate_entry_number',
  'vendor_invoice_number',
  'delivery_challan_number',
  'eway_bill_number',
  'vehicle_number',
  'transporter_name',
  'lr_number',
];

Future<Json?> openGrnForm(BuildContext context, {int? poId}) async {
  if (!isPurchaseTeam) {
    showMessage(context, 'Cannot record a goods receipt',
        'Only Store or Purchase users can record a goods receipt — ask an admin to give you Store access.',
        danger: true);
    return null;
  }
  List<Json> pos;
  List<Json> locations = const [];
  try {
    pos = (await Api.list('/p2p/goods-receipts/pending-purchase-orders')).rows
      ..sort((a, b) => '${a['po_number']}'.compareTo('${b['po_number']}'));
    try {
      locations = await StoreData.locations();
    } catch (_) {}
  } catch (e) {
    if (context.mounted) await showMessage(context, 'Failed to load purchase orders', ApiClient.describe(e), danger: true);
    return null;
  }
  if (!context.mounted) return null;
  int? po = poId;
  int? loc;
  DateTime received = DateTime.now();
  final remarks = TextEditingController();
  final docs = {for (final k in _docKeys) k: TextEditingController()};
  DateTime? invoiceDate;
  DateTime? challanDate;
  // Goods came with a tax invoice or a delivery challan — only that document's fields are sent.
  String docType = 'invoice';
  MultipartFile? docFile;
  var lines = <_GrnLine>[];
  List<Json> bins = const [];
  final canTc = canFeature('grn', 'mill_tc', 'create');
  Json? saved;
  Json? selected() {
    for (final p in pos) {
      if (toInt(p['id']) == po) return p;
    }
    return null;
  }

  int? binsFor;

  void buildLines() {
    final sel = selected();
    lines = [for (final it in jsonList(sel?['items'])) _GrnLine(it)];
    // Fill the receiving store from the PO: a Before-PO receipt's store first (its goods sit there), else the ship-to.
    if (loc == null && sel != null) {
      final ship = toInt(sel['pre_po_store_location_id']) ?? toInt(sel['ship_to_location_id']);
      if (ship != null && locations.any((l) => toInt(l['id']) == ship)) loc = ship;
    }
  }

  buildLines();

  Widget heatBox(_GrnLine l, _Heat h, bool expiry, StateSetter setS) => Container(
        key: ObjectKey(h),
        padding: const EdgeInsets.all(8),
        decoration: BoxDecoration(
            border: Border.all(color: Brand.border), borderRadius: BorderRadius.circular(10), color: Colors.white),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          AppTextField(label: 'Heat / batch no.', required: true, controller: h.heat),
          const SizedBox(height: 8),
          AppTextField(
              label: 'Qty',
              required: true,
              controller: h.qty,
              keyboardType: AppTextField.number,
              onChanged: (_) => setS(() {})),
          const SizedBox(height: 8),
          AppTextField(label: 'Mill TC no.', controller: h.tc),
          if (expiry) ...[
            const SizedBox(height: 8),
            DateField(label: 'Expiry date', value: h.expiry, onChanged: (d) => setS(() => h.expiry = d)),
          ],
          if (canTc)
            Row(children: [
              Expanded(child: Hint(h.tcFile == null ? 'No TC scan attached' : 'TC scan: ${h.tcFile!.filename}')),
              TextButton(
                  onPressed: () async {
                    final f = await Files.pickFile(extensions: const ['pdf', 'jpg', 'jpeg', 'png']);
                    if (f != null) setS(() => h.tcFile = f);
                  },
                  child: const Text('Attach TC')),
            ]),
          if (l.heats.length > 1)
            Align(
                alignment: Alignment.centerRight,
                child: TextButton(onPressed: () => setS(() => l.heats.remove(h)), child: const Text('Remove'))),
        ]),
      );

  Widget lineBox(_GrnLine l, StateSetter setS) {
    final it = l.po;
    final pending = numOr0(it['pending_quantity']);
    final now = parseNum(l.received.text) ?? 0;
    final inv = parseNum(l.invoice.text);
    final variance = inv != null && l.received.text.isNotEmpty ? num.parse((now - inv).toStringAsFixed(3)) : null;
    final heatSum = l.heats.fold<num>(0, (a, h) => a + (parseNum(h.qty.text) ?? 0));
    return Opacity(
      key: ObjectKey(l),
      opacity: pending <= 0 ? 0.5 : 1,
      child: LineBox(
        title: '${it['item_code'] != null ? '${it['item_code']} — ' : ''}${txt(it['item_name'])}',
        children: [
          if (it['make'] != null || it['part_code'] != null)
            Hint([
              if (it['make'] != null) 'Make ${it['make']}',
              if (it['part_code'] != null) 'Part ${it['part_code']}',
            ].join(' · ')),
          if (it['specification'] != null && '${it['specification']}'.trim().isNotEmpty) Hint('${it['specification']}'),
          if (it['order_project_number'] != null)
            Hint(
                'Project ${it['order_project_number']}${it['order_project_element_no'] != null ? ' · ${it['order_project_element_no']}' : ''}'),
          if (numOr0(it['pre_po_unsettled_qty']) > 0)
            Hint(
                '${fmtQ(it['pre_po_unsettled_qty'], it['unit'])} already in stock via ${it['pre_po_receipt_number'] ?? 'a Before PO receipt'} — receiving it here settles it, stock is not added again',
                color: const Color(0xFFB45309)),
          // A PO line typed by hand on the requisition: Store gives it its Item Master item here.
          if (l.noCode && pending > 0) ...[
            const Hint(
                'No item code yet (typed by hand on the requisition) — pick its Item Master item or add a new one, then receive it.',
                color: Color(0xFFB45309)),
            ItemSelect(
              label: 'Item code',
              required: false,
              activeOnly: true,
              value: l.linkItemId,
              where: (x) => _grnTypeFits(x['item_type']),
              onChanged: (x) => setS(() => l.linkItemId = toInt(x?['id'])),
            ),
            if (can('items', 'create'))
            Align(
              alignment: Alignment.centerLeft,
              child: PillButton('New item code', icon: Icons.add_rounded, onPressed: () async {
                final name = txt(it['item_name']);
                final at = name.indexOf(_manualSep);
                final made = await openQuickAddItem(context,
                    allowedTypes: _grnTypeFits,
                    initialName: at < 0 ? name : name.substring(0, at),
                    initialSpec: at < 0 ? null : name.substring(at + _manualSep.length),
                    initialCategory: it['pr_item_category']?.toString(),
                    initialUom: it['unit']?.toString(),
                    subtitle: 'Item code for "$name" — the rest of its details are completed later in the Item Master.');
                if (made != null) setS(() => l.linkItemId = toInt(made['id']));
              }),
            ),
          ],
          Wrap(spacing: 16, runSpacing: 6, children: [
            MiniFact('Unit', txt(it['unit'])),
            MiniFact('Ordered Qty', fmtQ(it['quantity'])),
            MiniFact('Already Received', fmtQ(it['received_quantity'])),
            MiniFact('Pending', pending > 0 ? fmtQ(pending) : 'Received', bold: true, color: pending > 0 ? cAmber : cGreen),
          ]),
          if (pending > 0) ...[
            AppTextField(
                label: 'Invoice Qty',
                controller: l.invoice,
                keyboardType: AppTextField.number,
                hint: 'As billed',
                onChanged: (_) => setS(() {})),
            AppTextField(
                label: 'Received Now',
                required: true,
                controller: l.received,
                keyboardType: AppTextField.number,
                onChanged: (_) => setS(() {})),
            if (now > 0 && pending - now > 1e-9) Hint('Short by ${fmtQ(pending - now)} — stays pending from vendor', color: cAmber),
            if (now > pending + 1e-9) ...[
              Hint('${fmtQ(now - pending)} more than pending (${fmtQ(pending)}) — give the reason', color: cAmber),
              AppTextField(
                  label: 'Reason for extra quantity',
                  required: true,
                  controller: l.overReason,
                  hint: 'e.g. vendor sent a spare, kept for the build'),
            ],
            if (variance != null)
              MiniFact('Variance',
                  variance == 0 ? 'Matches' : (variance < 0 ? 'Short ${fmtQ(-variance)}' : 'Excess ${fmtQ(variance)}'),
                  bold: true, color: variance == 0 ? cGreen : (variance < 0 ? cRed : cAmber)),
            AppSelect<int>(
              label: bins.isEmpty ? 'Bin (no bins)' : 'Bin',
              enabled: bins.isNotEmpty,
              value: l.binId,
              options: [
                for (final b in bins)
                  if (toInt(b['id']) != null)
                    Option(toInt(b['id'])!, '${txt(b['code'])}${b['name'] != null ? ' — ${b['name']}' : ''}'),
              ],
              onChanged: (o) => setS(() => l.binId = o?.value),
            ),
            // Quality check asked per line (pre-ticked from the Item Master) and who checks it.
            if (now > 0 && !l.isAsset) ...[
              CheckField(
                  label: 'Quality check needed', value: l.quality, onChanged: (v) => setS(() => l.qc = v)),
              if (l.quality) ...[
                AppSelect<int>(
                  label: 'Who checks it? (any department)',
                  required: true,
                  value: l.inspectorId,
                  valueLabel: StoreData.userName(l.inspectorId),
                  loadOptions: (s) async {
                    final q = s.toLowerCase();
                    final rows = [...await StoreData.directory()]
                      ..sort((a, b) => '${a['department'] ?? ''}${a['name']}'.compareTo('${b['department'] ?? ''}${b['name']}'));
                    return [
                      for (final u in rows)
                        if (toInt(u['id']) != null &&
                            '${u['name']} ${u['department'] ?? ''} ${u['designation'] ?? ''}'.toLowerCase().contains(q))
                          Option(toInt(u['id'])!, txt(u['name']),
                              subtitle: [u['designation'], u['department']]
                                  .where((x) => x != null && '$x'.isNotEmpty)
                                  .join(' · ')),
                    ];
                  },
                  onChanged: (o) => setS(() => l.inspectorId = o?.value),
                ),
                const Hint('Goes to Quality stock — it can be issued only after the check.'),
              ],
            ],
            if (l.flag('batch_controlled') && now > 0) ...[
              const Caps('Batch-tracked — heat / batch numbers from the mill TC'),
              for (final h in l.heats) heatBox(l, h, l.flag('expiry_controlled'), setS),
              Row(children: [
                TextButton(onPressed: () => setS(() => l.heats.add(_Heat())), child: const Text('+ Another heat')),
                Expanded(
                    child: Hint('Heats total ${fmtQ(heatSum)} of ${fmtQ(now)} received',
                        color: (heatSum - now).abs() > 1e-6 ? cRed : cGreen)),
              ]),
            ],
            if (l.flag('serial_controlled') && now > 0)
              AppTextField(
                  label: 'Serial numbers — one per unit (${_splitSerials(l.serials.text).length} of ${fmtQ(now)})',
                  controller: l.serials,
                  maxLines: 4,
                  hint: 'One per line, as on the name plate, e.g. ENG-45821',
                  onChanged: (_) => setS(() {})),
          ],
        ],
      ),
    );
  }

  final ok = await showFormSheet(
    context,
    title: 'Record Goods Receipt',
    saveLabel: 'Save Goods Receipt',
    builder: (ctx, setS) {
      final sel = selected();
      if (loc != null && binsFor != loc) {
        binsFor = loc;
        BinSerialPicker.binsOf(loc!).then((b) => setS(() => bins = b));
      }
      return [
        const Hint(
            "Goods received against a purchase order — count what arrived. Items flagged 'Quality check on receipt' go to Quality; everything else goes straight into stock."),
        const FormHeading('Receipt'),
        AppSelect<int>(
          label: 'Purchase Order',
          required: true,
          value: po,
          options: [
            for (final p in pos)
              if (toInt(p['id']) != null)
                Option(toInt(p['id'])!,
                    '${txt(poLabel(p['po_number'], p['tally_po_number']))} — ${p['vendor_name'] ?? 'No vendor'}${p['p2p_number'] != null ? ' (${p['p2p_number']})' : ''}'),
          ],
          onChanged: (o) => setS(() {
            po = o?.value;
            buildLines();
          }),
        ),
        // The approved PO copy (owner, 2026-12-09): check what was ordered before receiving.
        if (sel != null && sel['has_po_document'] == true)
          Align(
            alignment: Alignment.centerLeft,
            child: WebButton('View approved PO', small: true, onPressed: () => _openPoCopy(context, sel)),
          ),
        LocationSelect(
          label: 'Store Location',
          value: loc,
          onChanged: (l) {
            setS(() {
              loc = toInt(l?['id']);
              bins = const [];
              binsFor = null;
              for (final x in lines) {
                x.binId = null;
              }
            });
          },
        ),
        DateField(
            label: 'Received Date', required: true, value: received, onChanged: (d) => setS(() => received = d ?? received)),
        if (sel != null) ...[
          // Who asked for these goods and what for, so the material goes to the right person / project.
          const FormHeading('Purchase Requisition'),
          Wrap(spacing: 16, runSpacing: 8, children: [
            if (sel['p2p_number'] != null) MiniFact('Requisition', txt(sel['p2p_number'])),
            if (sel['pr_requested_by'] != null || sel['pr_department'] != null)
              MiniFact('Requested by',
                  [sel['pr_requested_by'], sel['pr_department']].where((x) => x != null && '$x'.isNotEmpty).join(' · ')),
            MiniFact('Project', _poProject(sel, long: true)),
            if (sel['pr_delivery_units'] is List && (sel['pr_delivery_units'] as List).isNotEmpty)
              MiniFact('Deliver to', (sel['pr_delivery_units'] as List).join(', ')),
            if (sel['pr_required_date'] != null) MiniFact('Required by', fmtDate(sel['pr_required_date'])),
            MiniFact('Expected delivery', () {
              final dates = [for (final i in jsonList(sel['items'])) if (i['delivery_date'] != null) '${i['delivery_date']}']
                ..sort();
              final d = sel['expected_delivery'] ?? (dates.isEmpty ? null : dates.last);
              return d == null ? 'Not set on the PO' : fmtDate(d);
            }()),
            if (sel['pr_priority'] == 'urgent') MiniFact('Priority', 'Urgent', color: cRed, bold: true),
          ]),
          const FormHeading('Vendor Documents'),
          ChoicePills<String>(
            label: 'Goods came with',
            options: const [Option('invoice', 'Tax Invoice'), Option('challan', 'Delivery Challan')],
            value: docType,
            onChanged: (v) => setS(() => docType = v),
          ),
          if (docType == 'invoice') ...[
            AppTextField(label: 'Vendor Invoice No.', controller: docs['vendor_invoice_number'], hint: 'As on the bill'),
            DateField(label: 'Invoice Date', value: invoiceDate, onChanged: (d) => setS(() => invoiceDate = d)),
          ] else ...[
            AppTextField(label: 'Delivery Challan No.', controller: docs['delivery_challan_number']),
            DateField(label: 'Challan Date', value: challanDate, onChanged: (d) => setS(() => challanDate = d)),
          ],
          AppTextField(label: 'E-way Bill No.', controller: docs['eway_bill_number'], hint: '12 digits'),
          AppTextField(label: 'Vehicle No.', controller: docs['vehicle_number'], hint: 'MH12AB1234'),
          AppTextField(label: 'Transporter', controller: docs['transporter_name']),
          AppTextField(label: 'LR No.', controller: docs['lr_number']),
          Row(children: [
            Expanded(
              child: Text(
                docFile == null
                    ? '${docType == 'invoice' ? 'Invoice' : 'Challan'} file (PDF or photo) — none attached'
                    : docFile!.filename ?? 'File attached',
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 13, color: Brand.body),
              ),
            ),
            if (docFile != null)
              IconButton(
                  tooltip: 'Remove file',
                  icon: const Icon(Icons.close_rounded, size: 20),
                  onPressed: () => setS(() => docFile = null)),
            PillButton(docFile == null ? 'Attach' : 'Change', icon: Icons.attach_file_rounded, onPressed: () async {
              final f = await Files.pickFile(extensions: const ['pdf', 'jpg', 'jpeg', 'png']);
              if (f != null) setS(() => docFile = f);
            }),
          ]),
          Hint(docType == 'invoice'
              ? 'A vendor invoice number can be received only once per vendor. The gate entry number is generated automatically.'
              : "Goods sent on a challan — the vendor's invoice follows later. The gate entry number is generated automatically."),
        ],
        const FormHeading('Remarks'),
        AppTextField(label: 'Remarks', controller: remarks, maxLines: 3, hint: 'Condition on arrival, packing, etc.'),
        const FormHeading('Blind Receipt'),
        const Hint(
            "Count the goods and enter what actually arrived — the Invoice Qty is what the vendor's bill says, and the difference shows as Variance. Anything less than pending stays open on the PO and Purchase is notified of the balance due from the vendor. Items flagged 'Quality check on receipt' in the Item Master wait in Quality stock under an inspection lot; every other item goes straight into Free stock when this receipt is saved."),
        if (sel != null) ...[
          FormHeading('Line Items (${lines.length})'),
          Wrap(spacing: 8, runSpacing: 8, children: [
            PillButton('Invoice qty = pending',
                icon: Icons.done_all_rounded,
                onPressed: () => setS(() {
                      for (final l in lines) {
                        if (numOr0(l.po['pending_quantity']) > 0) l.invoice.text = '${l.po['pending_quantity']}';
                      }
                    })),
            // Add a new item to the Item Master without leaving this goods receipt.
            if (can('items', 'create'))
              PillButton('New item code',
                  icon: Icons.add_rounded,
                  onPressed: () => openQuickAddItem(ctx,
                      allowedTypes: _grnTypeFits,
                      subtitle:
                          'Quick add from this goods receipt — the rest of its details are completed later in the Item Master.')),
          ]),
          for (final l in lines) lineBox(l, setS),
        ],
      ];
    },
    onSave: () async {
      if (po == null) throw 'Select a purchase order.';
      if (loc == null) {
        throw "Pick the store the goods were received into — the GRN puts them into that store's stock.";
      }
      if (docType == 'invoice' && docs['vendor_invoice_number']!.text.trim().isNotEmpty && invoiceDate == null) {
        throw 'Enter the vendor invoice date too — it is printed next to the invoice number on the bill.';
      }
      for (final l in lines) {
        if (l.noCode && (parseNum(l.received.text) ?? 0) > 0 && l.linkItemId == null) {
          throw "'${txt(l.po['item_name'])}' has no item code yet (typed by hand on the requisition). Pick its Item Master item on the line, or use 'New item code' to add it, then save.";
        }
      }
      final items = <Json>[];
      for (final l in lines) {
        final q = parseNum(l.received.text) ?? 0;
        if (q <= 0) continue;
        final qc = l.isAsset ? null : l.quality;
        if (qc == true && l.inspectorId == null) {
          throw "'${txt(l.po['item_name'])}' is ticked for a quality check — pick the person who checks it, or untick the quality check.";
        }
        final serials = l.flag('serial_controlled') ? _splitSerials(l.serials.text) : <String>[];
        final batches = l.flag('batch_controlled')
            ? <Json>[
                for (final h in l.heats)
                  if (h.heat.text.trim().isNotEmpty || h.qty.text.trim().isNotEmpty)
                    {
                      'heat_number': h.heat.text.trim(),
                      'quantity': parseNum(h.qty.text) ?? 0,
                      'tc_number': blankToNull(h.tc.text),
                      'expiry_date': h.expiry == null ? null : apiDate(h.expiry!),
                    }
              ]
            : <Json>[];
        final name = txt(l.po['item_name']);
        if (l.flag('serial_controlled') && serials.length != q) {
          throw "'$name' is serial-numbered — enter ${fmtQ(q)} serial number(s), one per unit (${serials.length} entered).";
        }
        if (l.flag('batch_controlled')) {
          if (batches.isEmpty) {
            throw "'$name' is batch-tracked — add the vendor's heat / batch number(s) with their quantities and mill TC number.";
          }
          final sum = batches.fold<num>(0, (a, b) => a + (b['quantity'] as num));
          if ((sum - q).abs() > 1e-6) {
            throw "'$name': the heats add up to ${fmtQ(sum)} but ${fmtQ(q)} is received — they must match.";
          }
        }
        final over = q > numOr0(l.po['pending_quantity']) + 1e-9;
        if (over && l.overReason.text.trim().isEmpty) {
          throw "'$name': you are receiving ${fmtQ(q)}, more than the ${fmtQ(l.po['pending_quantity'])} pending on the PO — write the reason for the extra quantity on that line.";
        }
        items.add({
          'po_item_id': l.po['id'],
          'received_quantity': q,
          if (over) 'over_receipt_reason': l.overReason.text.trim(),
          if (l.noCode && l.linkItemId != null) 'store_item_id': l.linkItemId,
          'invoice_quantity': parseNum(l.invoice.text),
          'bin_id': l.binId,
          'quality_check': ?qc,
          if (qc == true) 'quality_inspector_id': l.inspectorId,
          'serials': serials,
          'batches': batches,
        });
      }
      if (items.isEmpty) throw 'Enter a received quantity for at least one item.';
      // Only the chosen document (invoice or challan) is sent; the other one's fields are dropped.
      final dropped = docType == 'invoice' ? 'delivery_challan_number' : 'vendor_invoice_number';
      saved = jsonMap(await Api.post('/p2p/goods-receipts', data: {
        'purchase_order_id': po,
        'store_location_id': loc,
        'received_date': apiDate(received),
        'remarks': blankToNull(remarks.text),
        for (final e in docs.entries)
          if (e.key != dropped && e.key != 'gate_entry_number' && e.value.text.trim().isNotEmpty)
            e.key: e.value.text.trim(),
        if (docType == 'invoice' && invoiceDate != null) 'vendor_invoice_date': apiDate(invoiceDate!),
        if (docType == 'challan' && challanDate != null) 'delivery_challan_date': apiDate(challanDate!),
        'items': items,
      }));
    },
  );
  if (!ok || saved == null) return null;
  // The invoice / challan file and mill TC scans go up after the GRN exists; a failed upload doesn't undo it.
  String? docFailed;
  if (docFile != null) {
    try {
      await uploadMultipart('/p2p/goods-receipts/${saved!['id']}/attachments', docFile!, fields: {'doc_type': docType});
    } catch (e) {
      docFailed = ApiClient.describe(e);
    }
  }
  final failed = <String>[];
  for (final gl in jsonList(saved!['items'])) {
    for (final l in lines.where((l) => l.po['id'] == gl['po_item_id'])) {
      for (final b in jsonList(gl['batches'])) {
        for (final h in l.heats) {
          if (h.tcFile != null && h.heat.text.trim().toLowerCase() == '${b['heat_number']}'.toLowerCase()) {
            try {
              await uploadMultipart('/store/batches/${b['id']}/tc', h.tcFile!);
            } catch (_) {
              failed.add('${b['heat_number']}');
            }
          }
        }
      }
    }
  }
  if ((failed.isNotEmpty || docFailed != null) && context.mounted) {
    await messageDialog(
        context,
        'File Not Uploaded',
        [
          if (docFailed != null)
            "GRN ${txt(saved!['grn_number'])} is saved, but the ${docType == 'invoice' ? 'invoice' : 'challan'} file \"${docFile?.filename ?? ''}\" couldn't be uploaded ($docFailed) — open the GRN and add it under Vendor Documents.",
          if (failed.isNotEmpty)
            "GRN ${txt(saved!['grn_number'])} is saved, but the mill TC for heat ${failed.join(', ')} couldn't be uploaded — attach it from Store › Batches.",
        ].join('\n\n'));
  }
  return saved;
}

const _qualityOptions = [Option('passed', 'Passed'), Option('failed', 'Failed'), Option('partial', 'Partially Accepted')];
const _returnReasons = [
  Option('quality_rejection', 'Rejected in quality check'),
  Option('damaged', 'Damaged in transit / on receipt'),
  Option('wrong_item', 'Wrong item supplied'),
  Option('excess', 'Excess quantity supplied'),
  Option('other', 'Other'),
];

class _Inspect {
  _Inspect(Json it)
      : accepted = TextEditingController(text: '${it['accepted_quantity'] ?? it['received_quantity'] ?? 0}'),
        rejected = TextEditingController(text: '${it['rejected_quantity'] ?? 0}'),
        status = it['quality_status'] != null && it['quality_status'] != 'pending' ? '${it['quality_status']}' : 'passed',
        reason = TextEditingController(text: it['rejection_reason']?.toString() ?? '');
  final TextEditingController accepted;
  final TextEditingController rejected;
  String status;
  final TextEditingController reason;
  final rejectedSerials = <String>[];
}

class GrnDetailScreen extends StatefulWidget {
  const GrnDetailScreen({super.key, required this.grnId});
  final int grnId;

  @override
  State<GrnDetailScreen> createState() => _GrnDetailScreenState();
}

class _GrnDetailScreenState extends State<GrnDetailScreen> {
  Json? _grn;
  List<Json> _returns = const [];
  Object? _error;
  bool _busy = false;
  List<String> _stockNotes = const [];
  final Map<int, _Inspect> _rows = {};

  bool get _seeReturns => canFeature('grn', 'return_to_vendor', 'view');
  bool _uploading = false;

  Future<void> _addFile() async {
    final g = _grn;
    if (g == null) return;
    final file = await Files.pickFile(extensions: const ['pdf', 'jpg', 'jpeg', 'png']);
    if (file == null || !mounted) return;
    setState(() => _uploading = true);
    final kind = g['vendor_invoice_number'] != null
        ? 'invoice'
        : g['delivery_challan_number'] != null
            ? 'challan'
            : 'other';
    try {
      await uploadMultipart('/p2p/goods-receipts/${g['id']}/attachments', file, fields: {'doc_type': kind});
      await _load();
    } catch (e) {
      if (mounted) showMessage(context, 'Upload failed', ApiClient.describe(e), danger: true);
    } finally {
      if (mounted) setState(() => _uploading = false);
    }
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final g = jsonMap(await Api.get('/p2p/goods-receipts/${widget.grnId}'));
      List<Json> rets = const [];
      if (_seeReturns) {
        try {
          rets = (await Api.list('/p2p/vendor-returns', query: {'goods_receipt_id': widget.grnId})).rows;
        } catch (_) {}
      }
      _rows.clear();
      for (final it in jsonList(g['items'])) {
        final id = toInt(it['id']);
        if (id != null) _rows[id] = _Inspect(it);
      }
      if (mounted) {
        setState(() {
          _grn = g;
          _returns = rets;
          _error = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  double _acceptedLeft(Json it) {
    final v = numOr0(it['accepted_quantity']) - numOr0(it['returned_quantity']);
    return v < 0 ? 0 : v;
  }

  double _rejectedLeft(Json it) {
    final v = numOr0(it['rejected_quantity']) - numOr0(it['rejected_returned_quantity']);
    return v < 0 ? 0 : v;
  }

  Future<void> _complete() async {
    final g = _grn!;
    setState(() => _busy = true);
    try {
      final items = [
        for (final it in jsonList(g['items']))
          if (it['quality_status'] == 'pending' && _rows[toInt(it['id'])] != null)
            {
              'item_id': it['id'],
              'accepted_quantity': parseNum(_rows[toInt(it['id'])]!.accepted.text) ?? 0,
              'rejected_quantity': parseNum(_rows[toInt(it['id'])]!.rejected.text) ?? 0,
              'quality_status': _rows[toInt(it['id'])]!.status,
              'rejection_reason':
                  _rows[toInt(it['id'])]!.status == 'passed' ? null : blankToNull(_rows[toInt(it['id'])]!.reason.text),
              'rejected_serials':
                  _rows[toInt(it['id'])]!.status == 'partial' ? _rows[toInt(it['id'])]!.rejectedSerials : <String>[],
            },
      ];
      final updated = jsonMap(await Api.post('/p2p/goods-receipts/${g['id']}/inspect', data: {'items': items}));
      _stockNotes = updated['stock_sync_notes'] is List
          ? (updated['stock_sync_notes'] as List).map((e) => '$e').toList()
          : const [];
      await _load();
    } catch (e) {
      if (mounted) showMessage(context, 'Quality check not saved', ApiClient.describe(e), danger: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _returnToVendor(List<Json> returnable) async {
    final g = _grn!;
    final qty = <String, TextEditingController>{};
    TextEditingController q(Json it, String src) => qty.putIfAbsent('${it['id']}:$src', () => TextEditingController());
    String? reason;
    DateTime? date;
    final vehicle = TextEditingController();
    final remarks = TextEditingController();
    Json? rtv;
    final ok = await showFormSheet(
      context,
      title: 'Return to Vendor',
      saveLabel: 'Save Return',
      builder: (ctx, setS) => [
        Hint('${txt(g['grn_number'])}${g['vendor_name'] != null ? ' · ${g['vendor_name']}' : ''} — goods going back to the vendor.'),
        const Hint(
            "Accepted goods leave stock at the PO rate and the PO opens again for the replacement; if the vendor's invoice is already booked, a debit note is raised for Finance. Rejected goods were never taken into stock — this records that they went back. Material rejected by a Quality lot goes back through its NCR."),
        FormHeading('Quantities Going Back (${returnable.length})'),
        for (final it in returnable)
          LineBox(
            key: ObjectKey(it),
            title:
                '${it['item_code'] != null ? '${it['item_code']} — ' : ''}${txt(it['item_name'])}${it['unit'] != null ? ' (${it['unit']})' : ''}',
            children: [
              Wrap(spacing: 16, children: [
                MiniFact('Accepted left', fmtQ(_acceptedLeft(it))),
                MiniFact('Rejected left', fmtQ(_rejectedLeft(it))),
              ]),
              if (_acceptedLeft(it) > 0)
                AppTextField(label: 'Return accepted', controller: q(it, 'accepted'), keyboardType: AppTextField.number),
              if (_rejectedLeft(it) > 0)
                AppTextField(label: 'Return rejected', controller: q(it, 'rejected'), keyboardType: AppTextField.number),
            ],
          ),
        const FormHeading('Return Details'),
        AppSelect<String>(
            label: 'Reason',
            required: true,
            value: reason,
            options: _returnReasons,
            onChanged: (o) => setS(() => reason = o?.value)),
        DateField(label: 'Return Date', value: date, onChanged: (d) => setS(() => date = d)),
        AppTextField(label: 'Vehicle No.', controller: vehicle, hint: 'e.g. HR55 AB 1234'),
        AppTextField(label: 'Remarks', required: reason == 'other', controller: remarks),
      ],
      onSave: () async {
        if (reason == null) throw 'Pick why the goods are going back.';
        final items = [
          for (final e in qty.entries)
            if ((parseNum(e.value.text) ?? 0) > 0)
              {
                'grn_item_id': int.parse(e.key.split(':')[0]),
                'source': e.key.split(':')[1],
                'quantity': parseNum(e.value.text),
              },
        ];
        if (items.isEmpty) throw 'Enter the quantity to return on at least one line.';
        rtv = jsonMap(await Api.post('/p2p/vendor-returns', data: {
          'goods_receipt_id': g['id'],
          'reason': reason,
          'return_date': date == null ? null : apiDate(date!),
          'vehicle_number': blankToNull(vehicle.text),
          'remarks': blankToNull(remarks.text),
          'items': items,
        }));
      },
    );
    if (ok && mounted) {
      await messageDialog(context, 'Done',
          '${txt(rtv?['rtv_number'])} saved — the goods are out of stock and the PO is open again for the replacement. ${rtv?['debit_note_message'] ?? ''}');
      _load();
    }
  }

  Future<void> _reverse() async {
    final g = _grn!;
    final reason = await promptDialog(context,
        title: 'Reverse ${txt(g['grn_number'])}?',
        message:
            'Use this only when the GRN was entered by mistake (wrong PO, wrong quantity, wrong store). The accepted stock is taken back out at the PO rate and the PO is open again. Goods that really came and must go back use Return to Vendor instead.',
        label: 'Why is it being reversed? (e.g. entered against the wrong PO)',
        confirmLabel: 'Reverse GRN');
    if (reason == null || !mounted) return;
    final ok = await runAction(context, () => Api.post('/p2p/goods-receipts/${g['id']}/reverse', data: {'reason': reason}),
        success: '${txt(g['grn_number'])} reversed — its stock was taken back out and the PO is open again.');
    if (ok) _load();
  }

  Widget _line(Json it, bool canInspect, bool isDraft) {
    final r = _rows[toInt(it['id'])];
    final editable = r != null && canInspect && isDraft && it['quality_status'] == 'pending';
    final serials = it['serial_numbers'] is List ? (it['serial_numbers'] as List).map((e) => '$e').toList() : <String>[];
    final v = toNum(it['receipt_variance']);
    final qs = it['quality_status'];
    final qsLabel = qs == 'in_quality'
        ? 'With Quality (inspection lot)'
        : _qualityOptions
            .firstWhere((o) => o.value == qs, orElse: () => Option('', qs == 'pending' ? 'Pending' : humanize(qs)))
            .label;
    final reasonText = it['rejection_reason'] ?? (qs == 'in_quality' ? it['remarks'] : null);
    final itemLink = itemPath(it['store_item_id']);
    return LineTile(
      // A finished line opens its Item Master item.
      onTap: !editable && itemLink != null ? () => openRecordLink(context, itemLink) : null,
      title:
          '${it['item_code'] != null ? '${it['item_code']} — ' : ''}${txt(it['item_name'])}${it['unit'] != null ? ' (${it['unit']})' : ''}',
      subtitle: [
        if (it['bin_code'] != null) 'Bin ${it['bin_code']}',
        if (serials.isNotEmpty) 'S/N ${serials.join(', ')}',
        if (it['order_project_number'] != null) 'Project ${it['order_project_number']}',
      ].join(' · '),
      facts: [
        MiniFact('Ordered', fmtQ(it['ordered_quantity'])),
        MiniFact('Invoice Qty', fmtQ(it['invoice_quantity'])),
        MiniFact('Received', fmtQ(it['received_quantity'])),
        if (v != null && v != 0)
          MiniFact('vs bill', v < 0 ? 'Short ${fmtQ(-v)}' : 'Excess ${fmtQ(v)}', color: v < 0 ? cRed : cAmber),
        if (!editable) MiniFact('Accepted', fmtQ(it['accepted_quantity']), color: cGreen, bold: true),
        if (!editable)
          MiniFact('Rejected', fmtQ(it['rejected_quantity']),
              color: numOr0(it['rejected_quantity']) > 0 ? cRed : Brand.muted, bold: true),
        if (numOr0(it['returned_quantity']) + numOr0(it['rejected_returned_quantity']) > 0)
          MiniFact(
              'Returned',
              [
                if (numOr0(it['returned_quantity']) > 0) '${fmtQ(it['returned_quantity'])} accepted',
                if (numOr0(it['rejected_returned_quantity']) > 0) '${fmtQ(it['rejected_returned_quantity'])} rejected',
              ].join(' · ')),
      ],
      extra: editable
          ? Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Row(children: [
                  Expanded(child: AppTextField(label: 'Accepted', controller: r.accepted, keyboardType: AppTextField.number)),
                  const SizedBox(width: 8),
                  Expanded(child: AppTextField(label: 'Rejected', controller: r.rejected, keyboardType: AppTextField.number)),
                ]),
                const SizedBox(height: 8),
                AppSelect<String>(
                    label: 'Quality Status',
                    value: r.status,
                    clearable: false,
                    options: _qualityOptions,
                    onChanged: (o) => setState(() => r.status = o?.value ?? r.status)),
                if (r.status != 'passed') ...[
                  const SizedBox(height: 8),
                  AppTextField(label: 'Rejection Reason', controller: r.reason),
                ],
                if (serials.isNotEmpty && r.status == 'partial') ...[
                  const SizedBox(height: 6),
                  Hint('$tapWord the rejected serial(s):'),
                  Wrap(spacing: 6, runSpacing: 6, children: [
                    for (final s in serials)
                      WebButton(
                        s,
                        small: true,
                        icon: r.rejectedSerials.contains(s) ? Icons.close_rounded : null,
                        kind: r.rejectedSerials.contains(s) ? WebButtonKind.danger : WebButtonKind.secondary,
                        onPressed: () => setState(() =>
                            r.rejectedSerials.contains(s) ? r.rejectedSerials.remove(s) : r.rejectedSerials.add(s)),
                      ),
                  ]),
                ],
              ]),
            )
          : Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Wrap(spacing: 8, runSpacing: 4, children: [
                pill(qsLabel, qs == 'passed' ? cGreen : (qs == 'failed' ? cRed : (qs == 'partial' ? cAmber : cGrey))),
                if (reasonText != null) Text(txt(reasonText), style: const TextStyle(fontSize: 12.5, color: Brand.muted)),
              ]),
            ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final g = _grn;
    if (g == null) {
      return SubPage(
          title: 'Goods Receipt', body: _error == null ? const LoadingView() : ErrorView(_error!, onRetry: _load));
    }
    final canInspect = canFeature('grn', 'inspection', 'approve');
    final isDraft = g['status'] == 'draft';
    final isReversed = g['status'] == 'reversed';
    final items = jsonList(g['items']);
    final returnable = items
        .where((it) =>
            ['passed', 'failed', 'partial'].contains(it['quality_status']) &&
            (_acceptedLeft(it) > 0 || _rejectedLeft(it) > 0))
        .toList();
    final canReverse = canFeature('grn', 'reverse', 'approve') && !isReversed && _returns.isEmpty;
    final pendingLines = items.any((it) => it['quality_status'] == 'pending');
    final acts = <Widget>[
        if (!isReversed && canFeature('grn', 'return_to_vendor', 'create') && returnable.isNotEmpty)
          secondaryAction('↩ Return to Vendor', () => _returnToVendor(returnable)),
        if (canReverse) secondaryAction('Reverse GRN', _busy ? null : _reverse, color: cRed),
        if (isDraft && canInspect && pendingLines)
          primaryAction(_busy ? 'Completing…' : 'Complete quality check', _busy ? null : _complete),
    ];
    return SubPage(
      title: txt(g['grn_number']),
      actions: detailActions(context, acts),
      bottom: phoneActionBar(context, acts),
      body: RefreshIndicator(
        onRefresh: _load,
        child: detailList([
          if (isReversed)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: InfoNote(
                  'This GRN was reversed: ${txt(g['reversal_reason'])}${g['reversed_by_name'] != null ? ' — by ${g['reversed_by_name']}' : ''}${g['reversed_at'] != null ? ' on ${fmtDate(g['reversed_at'])}' : ''}. Its stock was taken back out; it no longer counts as received.',
                  color: cRed),
            ),
          if (_stockNotes.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: InfoNote(
                  'Stock was not fully updated:\n${_stockNotes.map((n) => '• $n').join('\n')}\nAdd the missing item in Item Master (+ Add Item).',
                  color: cAmber),
            ),
          SummaryCard(
            title: txt(g['grn_number']),
            text:
                'Goods received${g['vendor_name'] != null ? ' from ${g['vendor_name']}' : ''} against ${g['po_number'] != null ? poLabel(g['po_number'], g['tally_po_number']) : 'the purchase order'}${g['store_location_name'] != null ? ' into ${g['store_location_name']}' : ''}.',
            badges: [pill(_grnLabel[g['status']] ?? humanize(g['status']), _grnColor[g['status']] ?? cGrey)],
            meta: [
              'Received ${fmtDate(g['received_date'])}',
              if (g['received_by_name'] != null) 'by ${g['received_by_name']}',
              if (g['status'] == 'completed' && g['inspected_by_name'] != null) 'Quality check by ${g['inspected_by_name']}',
              if (g['status'] == 'completed' && g['inspected_by_name'] == null)
                'Completed on receipt — no quality check needed for these items',
            ],
          ),
          DetailSection('Order', children: [
            FieldRow('PO Number',
                g['po_number'] == null ? null : RecLink(txt(poLabel(g['po_number'], g['tally_po_number'])), recPath('/dashboard/p2p/purchase-orders', g['purchase_order_id']))),
            FieldRow('PR Number',
                g['p2p_number'] == null ? null : RecLink(txt(g['p2p_number']), recPath('/dashboard/p2p', g['p2p_request_id']))),
            FieldRow('Vendor', g['vendor_name']),
            FieldRow('Store Location', g['store_location_name']),
          ]),
          DetailSection('Delivery Documents', children: [
            FieldRow(
                'Gate Entry',
                [g['gate_entry_number'], g['gate_entry_at'] == null ? null : fmtDateTime(g['gate_entry_at'])]
                    .where((x) => x != null)
                    .join(' · ')),
            FieldRow(
                'Vendor Invoice',
                g['vendor_invoice_number'] == null
                    ? null
                    : '${g['vendor_invoice_number']}${g['vendor_invoice_date'] != null ? ' dt. ${fmtDate(g['vendor_invoice_date'])}' : ''}'),
            FieldRow(
                'Delivery Challan',
                g['delivery_challan_number'] == null
                    ? null
                    : '${g['delivery_challan_number']}${g['delivery_challan_date'] != null ? ' dt. ${fmtDate(g['delivery_challan_date'])}' : ''}'),
            FieldRow('E-way Bill', g['eway_bill_number']),
            FieldRow('Vehicle / Transporter',
                [g['vehicle_number'], g['transporter_name']].where((x) => x != null).join(' · ')),
            FieldRow('LR No.', g['lr_number']),
            if (g['remarks'] != null) FieldRow('Remarks', g['remarks']),
            // Vendor invoice / delivery challan files: added on receipt, or later here.
            if (jsonList(g['attachments']).isNotEmpty || (can('grn', 'create') && !isReversed))
              FieldRow(
                  'Files',
                  Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    for (final a in jsonList(g['attachments']))
                      InkWell(
                        onTap: () => openApiFile(context,
                            '/p2p/goods-receipts/${g['id']}/attachments/${a['id']}/content', txt(a['filename'])),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(vertical: 6),
                          child: Row(children: [
                            const Icon(Icons.description_outlined, size: 18, color: cBlue),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(
                                  '${a['doc_type'] == 'invoice' ? 'Invoice' : a['doc_type'] == 'challan' ? 'Challan' : 'File'} · ${txt(a['filename'])}',
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(fontSize: 13.5, color: cBlue, fontWeight: FontWeight.w600)),
                            ),
                            const Icon(Icons.download_rounded, size: 18, color: Brand.muted),
                          ]),
                        ),
                      ),
                    if (can('grn', 'create') && !isReversed)
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: PillButton(_uploading ? 'Uploading…' : 'Add invoice / challan file',
                            icon: Icons.upload_rounded, onPressed: _uploading ? null : _addFile),
                      ),
                  ])),
          ]),
          DetailSection(isDraft ? 'Quality check' : 'Quality check result', children: [
            for (final it in items) _line(it, canInspect, isDraft),
            if (isDraft && items.any((it) => it['quality_status'] == 'in_quality'))
              const Hint(
                  "Lines marked “With Quality (inspection lot)” are held in Quality stock; the GRN completes once Quality makes the usage decision on their inspection lots. Items without the 'Quality check on receipt' flag are already in Free stock."),
            if (isDraft && !canInspect && pendingLines)
              const Hint(
                  "These lines still need an accepted / rejected decision. Someone with 'Approve' on Store › GRN & Quality check completes it — accepted quantity then counts as received, rejected goes back to the vendor."),
          ]),
          if (_seeReturns && _returns.isNotEmpty)
            DetailSection('Returns to Vendor', children: [
              for (final r in _returns)
                LineTile(
                  title: txt(r['rtv_number']),
                  subtitle:
                      '${fmtDate(r['return_date'])} · ${r['reason_label'] ?? _returnReasons.firstWhere((x) => x.value == r['reason'], orElse: () => Option('', txt(r['reason']))).label}',
                  facts: [
                    for (final i in jsonList(r['items']))
                      MiniFact(txt(i['item_name']), '${fmtQ(i['quantity'], i['unit'])} (${i['source']})'),
                    if (seeValues && r['total_value'] != null) MiniFact('Value', fmtMoney(r['total_value'])),
                    if (r['vehicle_number'] != null) MiniFact('Vehicle', txt(r['vehicle_number'])),
                    if (r['created_by_name'] != null) MiniFact('By', txt(r['created_by_name'])),
                  ],
                  extra: r['debit_note_message'] != null || r['remarks'] != null
                      ? Hint([
                          if (r['debit_note_message'] != null) '${r['debit_note_message']}',
                          if (r['remarks'] != null) 'Remarks: ${r['remarks']}',
                        ].join('\n'))
                      : null,
                ),
            ]),
        ]),
      ),
    );
  }
}


/// Opens the approved PO copy (the Tally PO alone) of a PO waiting for its goods receipt.
Future<void> _openPoCopy(BuildContext context, Json po) async {
  final name = 'PO-${poLabel(po['po_number'], po['tally_po_number'])}'.replaceAll(RegExp(r'[^A-Za-z0-9._-]+'), '-');
  showSnack(context, 'Opening the PO…');
  try {
    await Files.downloadAndOpen('/p2p/goods-receipts/pending-purchase-orders/${po['id']}/document', '$name.pdf',
        query: {'with_terms': false});
  } catch (e) {
    if (context.mounted) showMessage(context, 'Could not open the PO', ApiClient.describe(e), danger: true);
  }
}
