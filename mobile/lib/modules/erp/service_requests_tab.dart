import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/ph_icons.dart';
import '../../ui/web_controls.dart' show FilterButton;
import '../../ui/widgets.dart';
import 'erp_common.dart';
import 'sr_detail.dart';
import 'sr_form.dart';

/// Service › Service Requests (portal: app/dashboard/erp/service-requests/page.tsx)
/// - "Service Request Registry": count chips, search, Filters sheet, Export,
/// Import and "+ New Service Request".
class ServiceRequestsTab extends StatefulWidget {
  const ServiceRequestsTab({super.key});

  @override
  State<ServiceRequestsTab> createState() => _ServiceRequestsTabState();
}

class _ServiceRequestsTabState extends State<ServiceRequestsTab> {
  final _list = GlobalKey<ApiListViewState>();

  String _status = 'all';
  String _priority = 'all';
  String _serviceType = 'all';
  bool _overdue = false;

  /// Status picked from a count chip: narrows the loaded rows on screen only.
  String _chip = '';
  String _search = '';

  // Last server rows (after the overdue filter) - chip taps reuse them.
  List<Json> _rows = [];
  bool _chipOnly = false;
  final Map<int, Json> _machines = {};
  bool _machinesLoaded = false;

  bool get _canCreate => ErpPerm.hasErp('sr_create');
  bool get _canExport => Perm.can('erp', 'service_requests', 'export');
  bool get _canImport => Perm.can('erp', 'service_requests', 'import') && _canCreate;

  int get _activeFilters =>
      [_status, _priority, _serviceType].where((v) => v != 'all').length +
      (_overdue ? 1 : 0) +
      (_chip.isNotEmpty && _status == 'all' ? 1 : 0);

  Future<ApiPage> _load(int page, String search) async {
    if (_chipOnly) {
      _chipOnly = false;
      return ApiPage(_visible(_rows));
    }
    _search = search;
    final res = await Future.wait([
      Api.list('/erp/service-requests', query: {
        'search': search,
        'status': _status == 'all' ? null : _status,
        'priority': _priority == 'all' ? null : _priority,
        'service_type': _serviceType == 'all' ? null : _serviceType,
        'limit': 1000,
      }),
      if (!_machinesLoaded) Api.list('/erp/projects', query: {'limit': 5000}),
    ]);
    if (res.length > 1) {
      _machines
        ..clear()
        ..addEntries(res[1].rows.where((p) => p['id'] is int).map((p) => MapEntry(p['id'] as int, p)));
      _machinesLoaded = true;
    }
    var rows = res[0].rows;
    if (_overdue) {
      final today = apiDate(DateTime.now());
      rows = rows.where((sr) {
        final d = (sr['expected_completion_date'] ?? '').toString();
        return d.isNotEmpty &&
            d.substring(0, d.length < 10 ? d.length : 10).compareTo(today) < 0 &&
            !['closed', 'cancelled'].contains(sr['status']);
      }).toList();
    }
    if (mounted) setState(() => _rows = rows);
    return ApiPage(_visible(rows));
  }

  List<Json> _visible(List<Json> rows) => _chip.isEmpty ? rows : rows.where((r) => r['status'] == _chip).toList();

  void _reload() => _list.currentState?.reload();

  void _refilter() {
    _chipOnly = true;
    _reload();
  }

  void _pickChip(String value) {
    if (_status == value) {
      setState(() => _status = 'all');
      _reload();
      return;
    }
    if (_chip == value) {
      setState(() => _chip = '');
      _refilter();
      return;
    }
    if (_status != 'all') {
      setState(() {
        _status = 'all';
        _chip = value;
      });
      _reload();
      return;
    }
    setState(() => _chip = value);
    _refilter();
  }

  void _clearChips() {
    final server = _status != 'all';
    setState(() {
      _status = 'all';
      _chip = '';
    });
    server ? _reload() : _refilter();
  }

  void _clearFilters() {
    setState(() {
      _status = 'all';
      _priority = 'all';
      _serviceType = 'all';
      _overdue = false;
      _chip = '';
    });
    _reload();
  }

  void _setFilter(VoidCallback change) {
    setState(() {
      change();
      _chip = '';
    });
    _reload();
  }

  /// The Filter popover fields (portal FilterMenu): they apply at once.
  List<Widget> _filterFields(BuildContext ctx, StateSetter setS) => [
        AppSelect<String>(
          label: 'Status',
          value: _status != 'all' ? _status : (_chip.isEmpty ? 'all' : _chip),
          clearable: false,
          options: [
            const Option('all', 'All Statuses'),
            for (final e in srStatusLabels.entries) Option(e.key, e.value),
          ],
          onChanged: (o) {
            _setFilter(() => _status = o?.value ?? 'all');
            setS(() {});
          },
        ),
        AppSelect<String>(
          label: 'Priority',
          value: _priority,
          clearable: false,
          options: const [Option('all', 'All Priorities'), Option('standard', 'Standard'), Option('urgent', 'Urgent')],
          onChanged: (o) {
            _setFilter(() => _priority = o?.value ?? 'all');
            setS(() {});
          },
        ),
        AppSelect<String>(
          label: 'Service Type',
          value: _serviceType,
          clearable: false,
          options: [const Option('all', 'All Service Types'), for (final (k, l) in serviceTypes) Option(k, l)],
          onChanged: (o) {
            _setFilter(() => _serviceType = o?.value ?? 'all');
            setS(() {});
          },
        ),
        AppSelect<bool>(
          label: 'Overdue',
          value: _overdue,
          clearable: false,
          options: const [Option(false, 'All requests'), Option(true, 'Overdue only')],
          onChanged: (o) {
            _setFilter(() => _overdue = o?.value ?? false);
            setS(() {});
          },
        ),
      ];

  Future<void> _export() async {
    final params = <String, dynamic>{
      'search': _search,
      'status': _status != 'all' ? _status : (_chip.isEmpty ? null : _chip),
      'priority': _priority == 'all' ? null : _priority,
      'service_type': _serviceType == 'all' ? null : _serviceType,
    }..removeWhere((k, v) => v == null || v == '');
    showSnack(context, 'Preparing the Excel file…');
    try {
      await Files.downloadAndOpen('/erp/service-requests/export', 'service_requests.xlsx', query: params);
    } catch (e) {
      if (mounted) {
        showMessage(context, 'Export failed', '${ApiClient.describe(e)}\nCheck your connection and try Export again.',
            danger: true);
      }
    }
  }

  Future<void> _import() async {
    // Portal BulkImportDialog: a popup that closes only with X.
    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => Dialog(
        backgroundColor: Colors.white,
        insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(Control.cardRadius)),
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: 620, maxHeight: MediaQuery.sizeOf(ctx).height * 0.85),
          child: _ImportSheet(onImported: _reload),
        ),
      ),
    );
  }

  Future<void> _create() async {
    final created = await showSrForm(context);
    if (created != null && mounted) {
      _reload();
      await Navigator.of(context).push(MaterialPageRoute(builder: (_) => SrDetailScreen(srId: created)));
      _reload();
    }
  }

  @override
  Widget build(BuildContext context) {
    final base = _rows;
    int count(String s) => base.where((r) => r['status'] == s).length;
    bool on(String s) => _status == s || _chip == s;
    final filters = _activeFilters;
    return ApiListView(
      key: _list,
      load: _load,
      searchHint: 'SR#, title, serial, client...',
      emptyText: 'No service requests found.',
      header: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          PageHeader(
            'Service Request Registry',
            chips: [
              CountChip('Requests', base.length,
                  rightGap: 0,
                  color: const Color(0xFF3B82F6),
                  selected: _status == 'all' && _chip.isEmpty,
                  onTap: _clearChips),
              CountChip('Open', count('open'),
                  rightGap: 0, color: const Color(0xFFEA580C), selected: on('open'), onTap: () => _pickChip('open')),
              CountChip('In progress', count('in_progress'),
                  rightGap: 0,
                  color: const Color(0xFFCA8A04),
                  selected: on('in_progress'),
                  onTap: () => _pickChip('in_progress')),
              CountChip('Closed', count('closed'),
                  rightGap: 0, color: const Color(0xFF16A34A), selected: on('closed'), onTap: () => _pickChip('closed')),
            ],
            actions: [
              if (_canExport) HeaderButton('Export', primary: false, icon: Ph.downloadSimple, onPressed: _export),
              if (_canImport) HeaderButton('Import', primary: false, onPressed: _import),
              if (_canCreate) HeaderButton('+ New Service Request', onPressed: _create),
            ],
          ),
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Wrap(spacing: 8, runSpacing: 8, children: [
              FilterButton(active: filters, onClear: _clearFilters, builder: _filterFields),
              if (filters > 0) SmallButton('Clear filters', onPressed: _clearFilters),
            ]),
          ),
        ],
      ),
      columns: [
        WebColumn<Json>('SR Number', cell: (sr) => txt(sr['request_number']), width: 130, link: true, sortKey: 'request_number'),
        WebColumn<Json>('Machine Serial', cell: (sr) => _machines[sr['project_id']]?['serial_number'], width: 140),
        WebColumn<Json>('Client & Site', cell: (sr) {
          final p = _machines[sr['project_id']];
          final client = (p?['client_company'] ?? '').toString();
          final site = (p?['site_name'] ?? '').toString();
          if (client.isEmpty && site.isEmpty) return null;
          return Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
            if (client.isNotEmpty)
              Text(client,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Web.ink)),
            if (site.isNotEmpty)
              Text(site,
                  maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Brand.muted)),
          ]);
        }, minWidth: 180, flex: 1.4),
        WebColumn<Json>('Issue Summary', cell: (sr) => sr['issue_title'], minWidth: 200, flex: 2, sortKey: 'issue_title'),
        WebColumn<Json>('Priority', cell: (sr) => _PriorityText(sr['priority']), width: 100),
        WebColumn<Json>('Status', cell: (sr) => SrStatusPill(sr['status']), width: 140, sortKey: 'status'),
        WebColumn<Json>('Opening Date', cell: (sr) => fmtDate(sr['opened_at']), width: 120, sortKey: 'opened_at'),
        WebColumn<Json>('Closing Date', cell: (sr) => sr['closed_at'] == null ? 'Open' : fmtDate(sr['closed_at']), width: 120),
        WebColumn<Json>('Age', cell: (sr) {
          final closed = sr['closed_at'] != null;
          final tat = daysBetween(sr['opened_at'] ?? sr['created_at'], sr['closed_at']);
          if (tat == null) return null;
          return Text(dayText(tat),
              style: TextStyle(
                  fontSize: 13,
                  fontWeight: closed ? FontWeight.w600 : FontWeight.w500,
                  color: closed ? Web.ink : const Color(0xFFB45309)));
        }, width: 100),
        WebColumn<Json>('Warranty', cell: (sr) {
          final p = _machines[sr['project_id']];
          return p == null || p['warranty_start_date'] == null || p['warranty_end_date'] == null
              ? 'No'
              : '${fmtDate(p['warranty_start_date'])} → ${fmtDate(p['warranty_end_date'])}';
        }, minWidth: 190),
      ],
      onRowTap: (sr, reload) async {
        await Navigator.of(context).push(MaterialPageRoute(builder: (_) => SrDetailScreen(srId: sr['id'] as int)));
        reload();
      },
    );
  }
}

/// Priority as the portal shows it in tables: capitals in the priority colour.
class _PriorityText extends StatelessWidget {
  const _PriorityText(this.priority);
  final Object? priority;

  @override
  Widget build(BuildContext context) => Text(priorityLabel(priority).toUpperCase(),
      style: TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.w700,
          letterSpacing: .3,
          color: priorityHex[priority] ?? priorityHex['standard']));
}

/// Bulk import (portal: BulkImportDialog kind="service-requests").
class _ImportSheet extends StatefulWidget {
  const _ImportSheet({required this.onImported});
  final VoidCallback onImported;

  @override
  State<_ImportSheet> createState() => _ImportSheetState();
}

class _ImportSheetState extends State<_ImportSheet> {
  MultipartFile? _file;
  bool _busy = false;
  String? _error;
  Json? _result;

  Future<void> _template() async {
    try {
      await Files.downloadAndOpen('/erp/service-requests/import/template', 'service_request_import_template.xlsx');
    } catch (e) {
      if (mounted) setState(() => _error = ApiClient.describe(e));
    }
  }

  Future<void> _pick() async {
    try {
      final f = await Files.pickFile(extensions: ['xlsx']);
      if (f != null) setState(() => _file = f);
    } catch (e) {
      setState(() => _error = ApiClient.describe(e));
    }
  }

  Future<void> _upload() async {
    if (_file == null) {
      setState(() => _error = 'Choose the filled Excel file (.xlsx) first.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final form = FormData()..files.add(MapEntry('file', _file!));
      final r = await Api.dio.post('/erp/service-requests/import',
          data: form,
          options: Options(
              contentType: 'multipart/form-data',
              sendTimeout: const Duration(minutes: 3),
              receiveTimeout: const Duration(minutes: 3)));
      final data = r.data is Map ? Map<String, dynamic>.from(r.data as Map) : <String, dynamic>{};
      setState(() {
        _result = data;
        _file = null;
      });
      if ((data['created'] as List? ?? const []).isNotEmpty) widget.onImported();
    } catch (e) {
      setState(() => _error = ApiClient.describe(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _result;
    List<Map> rows(String k) => (r?[k] as List? ?? const []).whereType<Map>().toList();
    return Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(24, 16, 12, 8),
            child: Row(children: [
              const Expanded(
                child: Text('Import Service Requests',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: Brand.heading)),
              ),
              IconButton(
                  tooltip: 'Close',
                  icon: const Icon(Ph.x, size: 18),
                  onPressed: _busy ? null : () => Navigator.pop(context)),
            ]),
          ),
          const Divider(height: 1),
          Flexible(
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(24, 16, 24, 20),
              children: [
                const Text(
                    'Download the template, fill one row per service request, then upload it. '
                    'Duplicates are skipped and never overwritten; no emails are sent for imported requests.',
                    style: TextStyle(color: Brand.muted)),
                const SizedBox(height: 12),
                Wrap(spacing: 8, runSpacing: 8, children: [
                  SmallButton('Download template', icon: Icons.download_rounded, onPressed: _template),
                  SmallButton(_file == null ? 'Choose Excel file' : (_file!.filename ?? 'file.xlsx'),
                      icon: Ph.paperclip, onPressed: _busy ? null : _pick),
                ]),
                const SizedBox(height: 12),
                Align(
                  alignment: Alignment.centerLeft,
                  child: WebButton(_busy ? 'Importing…' : 'Import',
                      kind: WebButtonKind.primary, busy: _busy, onPressed: _busy ? null : _upload),
                ),
                if (_error != null) ...[const SizedBox(height: 12), ErrorBanner(_error!)],
                if (r != null) ...[
                  const SizedBox(height: 16),
                  Text(
                      '${rows('created').length} saved · ${rows('existing').length} duplicate(s) (not saved)'
                      '${rows('errors').isNotEmpty ? ' · ${rows('errors').length} with problems (not saved)' : ''}',
                      style: const TextStyle(fontWeight: FontWeight.w700, color: Brand.heading)),
                  const SizedBox(height: 8),
                  for (final x in rows('created'))
                    _ResultRow('Row ${x['row']} · Saved', '${txt(x['ref'])} — ${txt(x['name'])}', Brand.success),
                  for (final x in rows('existing'))
                    _ResultRow('Row ${x['row']} · Duplicate — not saved', '${txt(x['key'])}: ${txt(x['reason'])}',
                        const Color(0xFFB45309)),
                  for (final x in rows('errors'))
                    _ResultRow('Row ${x['row']} · Problem — not saved', '${txt(x['key'])}: ${txt(x['reason'])}', Brand.danger),
                ],
              ],
            ),
          ),
        ],
    );
  }
}

class _ResultRow extends StatelessWidget {
  const _ResultRow(this.title, this.text, this.color);
  final String title;
  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: color)),
          Text(text, style: const TextStyle(fontSize: 13, color: Brand.body)),
        ]),
      );
}
