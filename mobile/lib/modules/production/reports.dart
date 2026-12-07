import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'prod_common.dart';
import 'work_orders.dart';

/// Production › Reports - portal reports/page.tsx + WipReportSection.tsx.
class ReportsTab extends StatefulWidget {
  const ReportsTab({super.key});

  @override
  State<ReportsTab> createState() => _ReportsTabState();
}

class _ReportsTabState extends State<ReportsTab> {
  DateTime _from = DateTime.now().subtract(const Duration(days: 29));
  DateTime _to = DateTime.now();
  DateTime _asOf = DateTime.now();
  Json? _report;
  Json? _wip;
  Object? _error;
  Object? _wipError;
  bool _loading = true;

  bool get _seeCosts => ProdPerm.feat('reports', 'costs', 'view');
  bool get _canExport => ProdPerm.can('reports', 'export');

  @override
  void initState() {
    super.initState();
    _load();
    if (_seeCosts) _loadWip();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final d = mapOf(await Api.get('/production/reports', query: {'date_from': apiDate(_from), 'date_to': apiDate(_to)}));
      if (mounted) {
        setState(() {
        _report = d;
        _error = null;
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

  Future<void> _loadWip() async {
    try {
      final d = mapOf(await Api.get('/production/reports/wip', query: {'as_of': apiDate(_asOf)}));
      if (mounted) {
        setState(() {
        _wip = d;
        _wipError = null;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _wipError = e);
    }
  }

  void _openWo(Object? id) {
    final i = idOf(id);
    if (i != null) openScreen(context, WorkOrderDetail(id: i));
  }

  Widget _export(String file, List<String> header, List<List<Object?>> rows) => _canExport
      ? WebButton('Export CSV',
          small: true, onPressed: rows.isEmpty ? null : () => runAction(context, () => shareCsv(file, header, rows)))
      : const SizedBox.shrink();

  @override
  Widget build(BuildContext context) {
    final r = _report;
    final range = r == null ? '' : '${r['date_from']}_to_${r['date_to']}';
    final costs = rowsOf(r?['costs']);
    final est = costs.fold<num>(0, (s, c) => s + n(c['estimated_total_cost']));
    final act = costs.fold<num>(0, (s, c) => s + n(c['actual_total_cost']));
    return RefreshIndicator(
      onRefresh: () async {
        await _load();
        if (_seeCosts) await _loadWip();
      },
      child: ListView(
        padding: const EdgeInsets.only(bottom: 32),
        children: [
          const PageHeader('Production Reports', eyebrow: 'Production Module'),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Wrap(spacing: 12, runSpacing: 8, children: [
              SizedBox(
                width: 180,
                child: DateField(label: 'From', value: _from, required: true, onChanged: (d) {
                  if (d != null) setState(() => _from = d);
                  _load();
                }),
              ),
              SizedBox(
                width: 180,
                child: DateField(label: 'To', value: _to, required: true, onChanged: (d) {
                  if (d != null) setState(() => _to = d);
                  _load();
                }),
              ),
            ]),
          ),
          if (_error != null) Padding(padding: const EdgeInsets.only(bottom: 12), child: ErrorBanner(ApiClient.describe(_error!))),
          if (_loading) const LoadingView(),
          if (r != null && !_loading) ...[
            KpiGrid([
              KpiCard('Output', fq(r['total_output']), sub: '${fmtDate(r['date_from'])} – ${fmtDate(r['date_to'])}'),
              KpiCard('Scrap', fq(r['total_scrap']),
                  sub: r['scrap_rate_percent'] != null ? '${r['scrap_rate_percent']}% scrap rate' : 'No bookings'),
              if (_seeCosts) ...[
                KpiCard('Orders Finished', '${costs.length}', sub: 'Completed or closed in range'),
                KpiCard('Cost Variance', est != 0 ? signedInr(act - est) : '—',
                    sub: est != 0 ? '${inr(act)} actual vs ${inr(est)} estimated' : 'No finished orders'),
              ],
            ]),
            DetailSection('Finished Goods Output (${rowsOf(r['output']).length})',
                action: _export('production_output_$range.csv', ['Item Code', 'Item', 'UOM', 'Quantity', 'Work Orders'],
                    [for (final o in rowsOf(r['output'])) [o['item_code'], o['item_name'], o['uom'], o['quantity'], o['work_orders']]]),
                children: [
                  WebTable<Json>(
                    rows: rowsOf(r['output']),
                    emptyText: 'No finished goods were received in this range.',
                    columns: [
                      WebColumn<Json>('Item', cell: (o) => '${txt(o['item_code'])} — ${txt(o['item_name'])}', minWidth: 220, flex: 2),
                      WebColumn<Json>('Quantity', cell: (o) => '${fq(o['quantity'])} ${o['uom'] ?? ''}'.trim(), numeric: true, width: 130),
                      WebColumn<Json>('Work Orders', cell: (o) => o['work_orders'], minWidth: 200, flex: 2),
                    ],
                  ),
                ]),
            if (_seeCosts)
              DetailSection('Work Order Cost — Estimated vs Actual (${costs.length})',
                  action: _export(
                      'production_cost_$range.csv',
                      ['WO Number', 'Product', 'Planned', 'Completed', 'Scrapped', 'Estimated Cost', 'Actual Cost', 'Variance', 'Variance %', 'Cost per Unit'],
                      [
                        for (final c in costs)
                          [c['wo_number'], c['product_name'], c['quantity_planned'], c['quantity_completed'], c['quantity_scrapped'], c['estimated_total_cost'], c['actual_total_cost'], c['variance'], c['variance_percent'], c['cost_per_unit']]
                      ]),
                  children: [
                    WebTable<Json>(
                      rows: costs,
                      emptyText: 'No work orders were completed in this range.',
                      onRowTap: (c) => _openWo(c['work_order_id']),
                      columns: [
                        WebColumn<Json>('WO Number', cell: (c) => txt(c['wo_number']), width: 130, link: true),
                        WebColumn<Json>('Product', cell: (c) => c['product_name'], minWidth: 180, flex: 2),
                        WebColumn<Json>('Built / Planned',
                            cell: (c) => '${fq(c['quantity_completed'])} / ${fq(c['quantity_planned'])}', numeric: true, width: 130),
                        WebColumn<Json>('Scrap', cell: (c) => fq(c['quantity_scrapped']), numeric: true, width: 90),
                        WebColumn<Json>('Estimated', cell: (c) => inr(c['estimated_total_cost']), numeric: true, width: 130),
                        WebColumn<Json>('Actual', cell: (c) => inr(c['actual_total_cost']), numeric: true, width: 130),
                        WebColumn<Json>('Variance',
                            cell: (c) => Text(
                                '${signedInr(c['variance'])}${c['variance_percent'] != null ? ' (${c['variance_percent']}%)' : ''}',
                                textAlign: TextAlign.right,
                                style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: n(c['variance']) > 0 ? cRed : cGreen)),
                            numeric: true,
                            width: 160),
                        WebColumn<Json>('Cost / Unit', cell: (c) => c['cost_per_unit'] != null ? inr(c['cost_per_unit']) : '—', numeric: true, width: 120),
                      ],
                    ),
                  ]),
            DetailSection('Workstation Utilization (${rowsOf(r['utilization']).length})',
                action: _export('production_utilization_$range.csv', ['Workstation', 'Hours Logged', 'Capacity Hours', 'Utilization %', 'Good Qty', 'Scrap Qty'], [
                  for (final u in rowsOf(r['utilization']))
                    [u['workstation_name'], u['hours_logged'], u['capacity_hours'], u['utilization_percent'], u['qty_good'], u['qty_scrap']]
                ]),
                children: [
                  const Hint('Hours booked ÷ (daily capacity × working days, Monday–Saturday).'),
                  const SizedBox(height: 8),
                  WebTable<Json>(
                    rows: rowsOf(r['utilization']),
                    emptyText: 'No workstations or time bookings in this range.',
                    columns: [
                      WebColumn<Json>('Workstation', cell: (u) => u['workstation_name'], minWidth: 180, flex: 2),
                      WebColumn<Json>('Hours Logged', cell: (u) => fq(u['hours_logged']), numeric: true, width: 120),
                      WebColumn<Json>('Capacity', cell: (u) => fq(u['capacity_hours']), numeric: true, width: 110),
                      WebColumn<Json>('Utilization',
                          cell: (u) => u['utilization_percent'] == null
                              ? '—'
                              : Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
                                  Bar(n(u['utilization_percent']), color: n(u['utilization_percent']) > 100 ? cRed : cBlue),
                                  const SizedBox(height: 2),
                                  Text('${u['utilization_percent']}%', style: const TextStyle(fontSize: 11, color: Brand.muted)),
                                ]),
                          width: 140),
                      WebColumn<Json>('Good', cell: (u) => fq(u['qty_good']), numeric: true, width: 90),
                      WebColumn<Json>('Scrap',
                          cell: (u) => Text(fq(u['qty_scrap']),
                              textAlign: TextAlign.right,
                              style: TextStyle(fontSize: 13, color: n(u['qty_scrap']) > 0 ? cRed : Brand.body)),
                          numeric: true,
                          width: 90),
                    ],
                  ),
                ]),
          ],
          if (_seeCosts) _wipSection(),
        ],
      ),
    );
  }

  Widget _wipSection() {
    final w = _wip;
    final rows = rowsOf(w?['rows']);
    return DetailSection('Work in Progress${w != null ? ' · ${inr(w['total_wip'])}' : ''}', children: [
      const Hint(
          'Material issued (net of returns) + labour booked − cost already received into stock, for every work order not yet delivered on the date. Finance adds this to Store stock as closing stock at period end; it clears when the order delivers its last unit.'),
      const SizedBox(height: 8),
      SizedBox(
        width: 180,
        child: DateField(label: 'As of', value: _asOf, required: true, onChanged: (d) {
          if (d != null) setState(() => _asOf = d);
          _loadWip();
        }),
      ),
      if (_wipError != null) errorLine(_wipError!),
      if (w != null && rowsOf(w['by_rrv_build']).isNotEmpty)
        Padding(
          padding: const EdgeInsets.only(top: 8),
          child: Wrap(spacing: 6, runSpacing: 6, children: [
            for (final b in rowsOf(w['by_rrv_build']))
              Pill('RRV ${b['rrv_build_number']}: ${inr(b['wip_value'])} (${b['orders']} order${n(b['orders']) == 1 ? '' : 's'})', cBlue),
          ]),
        ),
      if (w != null) ...[
        const SizedBox(height: 8),
        WebTable<Json>(
          rows: rows,
          emptyText: 'No work in progress on this date.',
          onRowTap: (x) => _openWo(x['work_order_id']),
          columns: [
            WebColumn<Json>('WO Number', cell: (x) => txt(x['wo_number']), width: 130, link: true),
            WebColumn<Json>('Product',
                cell: (x) =>
                    '${txt(x['product_code'])} — ${txt(x['product_name'])}${x['rrv_build_number'] != null ? ' · ${x['rrv_build_number']}' : ''}',
                minWidth: 200,
                flex: 2),
            WebColumn<Json>('Built / Planned',
                cell: (x) => '${fq(x['quantity_completed'])} / ${fq(x['quantity_planned'])}', numeric: true, width: 130),
            WebColumn<Json>('Material', cell: (x) => inr(x['material_cost']), numeric: true, width: 120),
            WebColumn<Json>('Labour', cell: (x) => inr(x['labour_cost']), numeric: true, width: 120),
            WebColumn<Json>('Received to Stock', cell: (x) => inr(x['cost_relieved']), numeric: true, width: 150),
            WebColumn<Json>('WIP',
                cell: (x) => Text(inr(x['wip_value']),
                    textAlign: TextAlign.right,
                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Brand.heading)),
                numeric: true,
                width: 130),
            WebColumn<Json>('Status', cell: (x) => woStatusPill(x['status']), width: 130),
          ],
        ),
      ],
    ]);
  }
}
