import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/widgets.dart';
import 'org_common.dart';
import 'role_detail.dart';

/// Organization › Role & Permissions - the list of roles (portal
/// organization/roles/page.tsx). A role is a named bundle of module › tab ›
/// action grants; users get access by holding one or more roles.
class OrgRolesTab extends StatefulWidget {
  const OrgRolesTab({super.key});

  @override
  State<OrgRolesTab> createState() => _OrgRolesTabState();
}

class _OrgRolesTabState extends State<OrgRolesTab> {
  final _list = GlobalKey<ApiListViewState>();

  Future<void> _open(int? id) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => RoleDetailScreen(roleId: id)));
    _list.currentState?.reload();
  }

  @override
  Widget build(BuildContext context) {
    return ApiListView(
      key: _list,
      searchHint: 'Search roles…',
      emptyText: 'No roles yet — use + New Role to add the first one.',
      header: PageHeader('Role & Permissions',
          eyebrow: 'Organization',
          subtitle: "A role is a job's access — which modules, tabs and actions (view, create, edit, delete, approve…) it "
              'allows. Give users one or more roles; their access is everything their roles allow. Each role sets, per '
              "module, whether Edit and Delete apply to all records or only the user's own.",
          actions: [
            if (orgCan('roles', 'create')) HeaderButton('+ New Role', onPressed: () => _open(null)),
          ]),
      load: (page, search) async {
        final rows = (await Api.list('/roles')).rows;
        final q = search.toLowerCase();
        return ApiPage(rows
            .where((r) =>
                q.isEmpty || str(r['name']).toLowerCase().contains(q) || str(r['description']).toLowerCase().contains(q))
            .toList());
      },
      columns: [
        WebColumn<Json>('Role', cell: (r) => r['name'], link: true, minWidth: 180),
        WebColumn<Json>('Description', cell: (r) => r['description'], flex: 2, minWidth: 240),
        WebColumn<Json>('Type', width: 150, cell: (r) {
          final isDefault = r['is_default'] == true;
          final active = r['is_active'] == true;
          if (!isDefault && active) return null;
          return Wrap(spacing: 6, runSpacing: 4, children: [
            if (isDefault) const StatusBadge('Everyone', color: Color(0xFF047857)),
            if (!active) const StatusBadge('Inactive', color: Brand.muted),
          ]);
        }),
        WebColumn<Json>('Users', width: 90, numeric: true, cell: (r) => r['is_default'] == true ? 'All' : str(r['user_count'])),
      ],
      onRowTap: (r, reload) => _open(asInt(r['id'])),
    );
  }
}
