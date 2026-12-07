import 'dart:async';

import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'quality_common.dart';

/// Inspection types that exist while Quality is live for incoming inspection only.
const _liveLotTypes = ['incoming', 'stock_reinspection', 'sales_return'];

/// Quality Reports — defect Pareto (portal reports/page.tsx). Only the live
/// basis is offered: failed characteristics on lots (NCRs are not live yet).
class ReportsTab extends StatefulWidget {
  const ReportsTab({super.key});

  @override
  State<ReportsTab> createState() => _ReportsTabState();
}

class _ReportsTabState extends State<ReportsTab> {
  static const _basis = 'lot_results';
  DateTime? _from = DateTime(DateTime.now().year, 1, 1);
  DateTime? _to;
  int? _itemId;
  String? _itemLabel;
  final _vendor = TextEditingController();
  Timer? _debounce;
  String _source = '';
  List<Json> _rows = [];
  num _total = 0;
  bool _loading = true;
  String _error = '';
  int _token = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _vendor.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final t = ++_token;
    setState(() {
      _loading = true;
      _error = '';
    });
    try {
      final r = await Api.get('/quality/analysis/defect-pareto', query: {
        'basis': _basis,
        'date_from': _from == null ? null : apiDate(_from!),
        'date_to': _to == null ? null : apiDate(_to!),
        'item_id': _itemId,
        'vendor': _vendor.text.trim(),
        'source': _source,
      });
      if (!mounted || t != _token) return;
      setState(() {
        _rows = r is Map ? rowsOf(r['rows']) : <Json>[];
        _total = r is Map ? (asNum(r['total']) ?? 0) : 0;
        _loading = false;
      });
    } catch (e) {
      if (!mounted || t != _token) return;
      setState(() {
        _error = ApiClient.describe(e);
        _loading = false;
      });
    }
  }

  /// Portal: each filter in one wrapped row, with its own width.
  Widget _box(double width, Widget child) => SizedBox(width: width, child: child);

  @override
  Widget build(BuildContext context) {
    var max = 1;
    for (final r in _rows) {
      final c = asInt(r['count']) ?? 0;
      if (c > max) max = c;
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 32),
        children: [
          const PageHeader('Quality Reports', eyebrow: 'Quality Module'),
          if (_error.isNotEmpty) Padding(padding: const EdgeInsets.only(bottom: 8), child: ErrorBanner(_error)),
          DetailSection('Defect Pareto', children: [
            Wrap(spacing: 12, runSpacing: 10, children: [
              _box(
                220,
                const AppSelect<String>(
                  label: 'Count',
                  value: _basis,
                  clearable: false,
                  options: [Option('lot_results', 'Failed characteristics on lots')],
                  onChanged: _noop,
                ),
              ),
              _box(
                160,
                DateField(
                    label: 'From',
                    value: _from,
                    onChanged: (d) {
                      setState(() => _from = d);
                      _load();
                    }),
              ),
              _box(
                160,
                DateField(
                    label: 'To',
                    value: _to,
                    onChanged: (d) {
                      setState(() => _to = d);
                      _load();
                    }),
              ),
              _box(
                300,
                AppSelect<int>(
                  label: 'Item',
                  hint: 'All items',
                  value: _itemId,
                  valueLabel: _itemLabel,
                  loadOptions: loadQualityItems,
                  onChanged: (o) {
                    setState(() {
                      _itemId = o?.value;
                      _itemLabel = o?.label;
                    });
                    _load();
                  },
                ),
              ),
              _box(
                240,
                AppTextField(
                  label: 'Vendor',
                  controller: _vendor,
                  // Filters as you type (portal), after a short pause.
                  onChanged: (_) {
                    _debounce?.cancel();
                    _debounce = Timer(const Duration(milliseconds: 350), _load);
                  },
                ),
              ),
              _box(
                220,
                AppSelect<String>(
                  label: 'Inspection type',
                  value: _source,
                  clearable: false,
                  options: [const Option('', 'All'), for (final t in _liveLotTypes) Option(t, lbl(inspectionTypeLabels, t))],
                  onChanged: (o) {
                    setState(() => _source = o?.value ?? '');
                    _load();
                  },
                ),
              ),
            ]),
            const SizedBox(height: 10),
            Text(
                '${fmtNumber(_total)} occurrence(s). Highlighted rows are the "vital few" — the defect codes that make up '
                'the first 80% — where a CAPA pays off most.',
                style: const TextStyle(fontSize: 12.5, color: Brand.muted)),
            const SizedBox(height: 10),
            WebTable<Json>(
              rows: _loading ? const [] : _rows,
              loading: _loading,
              emptyText: _error.isNotEmpty ? 'The defect Pareto could not be built — see the message above.' : 'No defects in this selection.',
              rowEdge: (r) => r['vital_few'] == true ? qAccent : null,
              columns: [
                WebColumn<Json>('Defect code', minWidth: 200, flex: 2, cell: (r) => '${txt(r['code'])} — ${txt(r['name'])}', link: true),
                WebColumn<Json>('Category', cell: (r) => str(r['category']).isEmpty ? null : humanize(r['category'])),
                WebColumn<Json>('Count', width: 80, numeric: true, cell: (r) => '${asInt(r['count']) ?? 0}'),
                WebColumn<Json>('', width: 220, cell: (r) => _bar(r, max)),
                WebColumn<Json>('%', width: 80, numeric: true, cell: (r) => '${txt(r['percent'])}%'),
                WebColumn<Json>('Cumulative %', width: 120, numeric: true, cell: (r) => '${txt(r['cumulative_percent'])}%'),
                WebColumn<Json>('Quantity', width: 100, numeric: true, cell: (r) => r['quantity']),
              ],
            ),
          ]),
        ],
      ),
    );
  }

  static void _noop(Option<String>? _) {}

  Widget _bar(Json r, int max) {
    final vital = r['vital_few'] == true;
    final count = asInt(r['count']) ?? 0;
    return ClipRRect(
      borderRadius: BorderRadius.circular(6),
      child: LinearProgressIndicator(
        value: count / max,
        minHeight: 10,
        backgroundColor: const Color(0x0F0F172A),
        color: vital ? qAccent : const Color(0xFFA8A29E),
      ),
    );
  }
}
