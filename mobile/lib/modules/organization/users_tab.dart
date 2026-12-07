import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../ui/form.dart';
import '../../ui/web_controls.dart' show FilterButton;
import '../../ui/widgets.dart';
import 'org_common.dart';
import 'user_detail.dart';

/// Approval-routing flags shown on the Users list (portal organization/users).
const userListApprovalFlags = <(String, String)>[
  ('is_partner', 'Director'),
  ('is_director', 'Senior manager'),
  ('is_department_head', 'Department Head'),
  ('is_plant_head', 'Plant Head'),
  ('is_project_head', 'Project Head'),
  ('is_purchase_head', 'Purchase Head'),
  ('is_finance_manager', 'Finance Manager'),
  ('is_purchase_manager', 'Purchase Manager'),
  ('is_store_manager', 'Store Manager'),
  ('is_production_manager', 'Production Manager'),
  ('is_design_manager', 'Design Manager'),
  ('is_rnd_manager', 'R&D Manager'),
  ('is_project_manager', 'Project Manager'),
];

/// Organization › Users - copy of frontend/src/app/dashboard/organization/users
/// (search + table, row → user). Status filter and Sync from Microsoft kept
/// behind the Filter button / a header action.
class OrgUsersTab extends StatefulWidget {
  const OrgUsersTab({super.key});

  @override
  State<OrgUsersTab> createState() => _OrgUsersTabState();
}

class _OrgUsersTabState extends State<OrgUsersTab> {
  List<Json>? _users;
  Map<String, String> _appLabels = {};
  Object? _error;
  String _status = 'All Users';
  String _search = '';
  bool _syncing = false;

  @override
  void initState() {
    super.initState();
    _load();
    Api.list('/modules').then((p) {
      if (!mounted) return;
      setState(() => _appLabels = {for (final m in p.rows) str(m['key']): str(m['label'])});
    }).catchError((_) {});
  }

  Future<void> _load() async {
    setState(() => _error = null);
    try {
      final p = await Api.list('/users');
      if (mounted) setState(() => _users = p.rows);
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _sync() async {
    final ok = await confirmDialog(context,
        title: 'Sync users from Microsoft (Entra ID)?',
        message: 'This pulls the latest names, emails, designations and departments from Microsoft Entra ID and adds '
            'new joiners. New people get no module access until you give them a role.',
        confirmLabel: 'Sync now');
    if (!ok || !mounted) return;
    setState(() => _syncing = true);
    try {
      final data = (await Api.dio.post('/users/sync-azure',
              options: Options(receiveTimeout: const Duration(seconds: 120))))
          .data;
      if (mounted) setState(() => _users = ApiPage.from(data).rows);
    } catch (e) {
      if (mounted) showMessage(context, 'Microsoft sync failed', ApiClient.describe(e), danger: true);
    } finally {
      if (mounted) setState(() => _syncing = false);
    }
  }

  String _appLabel(String a) => a == 'p2p' ? 'Procurement' : (_appLabels[a] ?? a);

  @override
  Widget build(BuildContext context) {
    final users = _users;
    if (users == null) {
      return _error != null ? ErrorView(_error!, onRetry: _load) : const LoadingView();
    }
    final active = users.where((u) => u['is_active'] == true).length;
    final counts = {'All Users': users.length, 'Active Users': active, 'Inactive Users': users.length - active};
    final q = _search.trim().toLowerCase();
    final shown = users.where((u) {
      if (_status == 'Active Users' && u['is_active'] != true) return false;
      if (_status == 'Inactive Users' && u['is_active'] == true) return false;
      if (q.isEmpty) return true;
      return str(u['name']).toLowerCase().contains(q) || str(u['email']).toLowerCase().contains(q);
    }).toList();

    final header = <Widget>[
      PageHeader('Users',
          eyebrow: 'Organization',
          subtitle: '$tapWord a user to open their page — approval roles (Purchase Head, Department Head…) are set there. '
              'Module access comes from Organization › Role & Permissions.',
          actions: [
            if (orgCan('users', 'create'))
              HeaderButton(_syncing ? 'Syncing…' : 'Sync from Microsoft',
                  primary: false, busy: _syncing, onPressed: _syncing ? null : _sync),
          ]),
      Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Row(children: [
          Flexible(
            child: SearchField(
                hint: 'Search by name or email...', maxWidth: 320, onChanged: (v) => setState(() => _search = v)),
          ),
          const SizedBox(width: 8),
          FilterButton(
            active: _status == 'All Users' ? 0 : 1,
            onClear: () => setState(() => _status = 'All Users'),
            builder: (ctx, setS) => [
              AppSelect<String>(
                label: 'Status',
                value: _status,
                clearable: false,
                options: [for (final t in counts.keys) Option(t, '$t (${counts[t]})')],
                onChanged: (o) {
                  setState(() => _status = o?.value ?? 'All Users');
                  setS(() {});
                },
              ),
            ],
          ),
        ]),
      ),
    ];

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          ...header,
          WebTable<Json>(
            rows: shown,
            emptyText: 'No users match your search.',
            onRowTap: _open,
            columns: [
              WebColumn<Json>('User', cell: (u) => u['name'], minWidth: 160),
              WebColumn<Json>('Email', cell: (u) => u['email'], minWidth: 200),
              WebColumn<Json>('Department', cell: (u) => u['department']),
              WebColumn<Json>('Branch', cell: (u) => u['branch_name']),
              WebColumn<Json>('Role', minWidth: 140, cell: (u) {
                final roleNames = (u['role_names'] is List) ? (u['role_names'] as List).map(str).toList() : <String>[];
                return u['role'] == 'admin' ? 'Admin' : (roleNames.isNotEmpty ? roleNames.join(', ') : 'No extra role');
              }),
              WebColumn<Json>('Modules', minWidth: 160, cell: (u) {
                final apps = (u['apps'] is List) ? (u['apps'] as List).map(str).where((a) => a != 'purchase').toList() : <String>[];
                return u['role'] == 'admin' ? 'All' : (apps.isEmpty ? 'None' : apps.map(_appLabel).join(', '));
              }),
              WebColumn<Json>('Approval Roles', minWidth: 150, cell: (u) {
                final flags = [for (final (k, l) in userListApprovalFlags) if (u[k] == true) l];
                return flags.isEmpty ? null : flags.join(', ');
              }),
              WebColumn<Json>('Status', width: 100, cell: (u) => StatusBadge(u['is_active'] == true ? 'Active' : 'Inactive',
                  color: u['is_active'] == true ? const Color(0xFF047857) : const Color(0xFF64748B))),
            ],
          ),
        ],
      ),
    );
  }

  Future<void> _open(Json u) async {
    await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => UserDetailScreen(userId: asInt(u['id'])!, name: str(u['name']))));
    if (mounted) _load();
  }
}
