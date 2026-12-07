import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../ui/form.dart';
import '../../ui/perms.dart';
import '../../ui/web_controls.dart' show WebButton, WebButtonKind;

/// Shared bits of the Organization module (only used inside this folder).

/// Organization tabs in portal nav order - registry keys
/// (`organization:<tab>:<action>`), same as _lib/useRequireOrgTab.ts.
const orgTabKeys = [
  'info',
  'branches',
  'department',
  'users',
  'roles',
  'workflows',
  'delegations',
  'security',
  'audit_logs',
  'access_reviews',
  'grc',
  'monitor',
  'cockpit',
];

/// Portal filterTabsByAccess('organization', ...): the server's tab_access
/// list when the user has one, otherwise (admins) every tab.
bool orgTabVisible(String key) {
  if (Perm.isAdmin) return true;
  final ta = Perm.user['tab_access'];
  if (ta is Map && ta['organization'] is List) {
    return (ta['organization'] as List).contains(key);
  }
  return Perm.can('organization', key, 'view');
}

/// can(user, 'organization', tab, action).
bool orgCan(String tab, String action) => Perm.can('organization', tab, action);

int? asInt(Object? v) => v is int ? v : (v is num ? v.toInt() : (v is String ? int.tryParse(v) : null));

String str(Object? v) => v == null ? '' : v.toString();

List<Json> jsonList(Object? v) =>
    v is List ? v.whereType<Map>().map((m) => Map<String, dynamic>.from(m)).toList() : <Json>[];

Json jsonMap(Object? v) => v is Map ? Map<String, dynamic>.from(v) : <String, dynamic>{};

/// Active users from /users/directory as select options (name + email).
Future<List<Option<int>>> loadUserOptions(String search) async {
  final rows = (await Api.list('/users/directory')).rows;
  final q = search.toLowerCase();
  return [
    for (final u in rows)
      if (q.isEmpty ||
          str(u['name']).toLowerCase().contains(q) ||
          str(u['email']).toLowerCase().contains(q))
        Option<int>(asInt(u['id'])!, str(u['name']),
            subtitle: [str(u['email']), str(u['department'])].where((s) => s.isNotEmpty).join(' · ')),
  ];
}

Future<List<Option<int>>> loadRoleOptions(String search) async {
  final rows = (await Api.list('/roles')).rows;
  final q = search.toLowerCase();
  return [
    for (final r in rows)
      if (q.isEmpty || str(r['name']).toLowerCase().contains(q)) Option<int>(asInt(r['id'])!, str(r['name'])),
  ];
}

Future<List<Option<int>>> loadDepartmentOptions(String search) async {
  final rows = (await Api.list('/organization/departments')).rows;
  final q = search.toLowerCase();
  return [
    for (final d in rows)
      if (q.isEmpty || str(d['name']).toLowerCase().contains(q))
        Option<int>(asInt(d['id'])!, str(d['name']), subtitle: str(d['code']).isEmpty ? null : str(d['code'])),
  ];
}

Future<List<Option<int>>> loadBranchOptions(String search) async {
  final rows = (await Api.list('/organization/branches')).rows;
  final q = search.toLowerCase();
  return [
    for (final b in rows)
      if (q.isEmpty || str(b['name']).toLowerCase().contains(q))
        Option<int>(asInt(b['id'])!, str(b['name']), subtitle: str(b['code']).isEmpty ? null : str(b['code'])),
  ];
}

/// Small outlined pill button (portal secondaryBtnStyle).
class PillButton extends StatelessWidget {
  const PillButton(this.label, {super.key, required this.onPressed, this.icon, this.danger = false});
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final bool danger;

  // Portal secondary / danger pill button; no icon unless one is passed.
  @override
  Widget build(BuildContext context) => WebButton(label,
      icon: icon, onPressed: onPressed, kind: danger ? WebButtonKind.danger : WebButtonKind.secondary);
}

/// Multi-pick chips with a "+ Add" icon button (portal UserChipsPicker).
class ChipsPicker extends StatelessWidget {
  const ChipsPicker({
    super.key,
    required this.label,
    required this.selected,
    required this.onChanged,
    required this.loadOptions,
  });
  final String label;

  /// id -> label
  final Map<int, String> selected;
  final ValueChanged<Map<int, String>> onChanged;
  final Future<List<Option<int>>> Function(String) loadOptions;

  @override
  Widget build(BuildContext context) {
    // Label above (form.dart style); chips, then the Add picker on its own line.
    return LabeledField(
      label: label,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        if (selected.isNotEmpty) ...[
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final e in selected.entries)
                Container(
                  padding: const EdgeInsets.only(left: 10, right: 2),
                  decoration: BoxDecoration(
                    color: const Color(0x14FF7A45),
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: const Color(0xFFFFC3A8)),
                  ),
                  child: Row(mainAxisSize: MainAxisSize.min, children: [
                    Text(e.value, style: const TextStyle(fontSize: 12.5, color: Color(0xFFC2410C), fontWeight: FontWeight.w600)),
                    IconButton(
                      tooltip: 'Remove',
                      visualDensity: VisualDensity.compact,
                      iconSize: 14,
                      icon: const Icon(Icons.close_rounded, color: Color(0xFFC2410C)),
                      onPressed: () => onChanged(Map.of(selected)..remove(e.key)),
                    ),
                  ]),
                ),
            ],
          ),
          const SizedBox(height: 8),
        ],
        AppSelect<int>(
          label: 'Add',
          value: null,
          loadOptions: loadOptions,
          onChanged: (o) {
            if (o == null) return;
            onChanged(Map.of(selected)..[o.value] = o.label);
          },
        ),
      ]),
    );
  }
}

/// Portal checkbox row (22 px orange box, 13 px label, muted help line) in
/// place of Material CheckboxListTile / SwitchListTile. Same named
/// parameters as those tiles; the layout ones are accepted and ignored.
class OrgCheckTile extends StatelessWidget {
  const OrgCheckTile({
    super.key,
    required this.value,
    required this.onChanged,
    required this.title,
    this.subtitle,
    this.secondary,
    this.contentPadding,
    this.controlAffinity,
    this.dense,
  });
  final bool value;
  final ValueChanged<bool?>? onChanged;
  final Widget title;
  final Widget? subtitle;
  final Widget? secondary;
  final EdgeInsetsGeometry? contentPadding;
  final ListTileControlAffinity? controlAffinity;
  final bool? dense;

  @override
  Widget build(BuildContext context) => _checkRow(value, onChanged == null ? null : () => onChanged!(!value), title, subtitle, secondary);
}

/// [OrgCheckTile] for callers written for SwitchListTile (non-null bool).
class OrgSwitchTile extends StatelessWidget {
  const OrgSwitchTile({
    super.key,
    required this.value,
    required this.onChanged,
    required this.title,
    this.subtitle,
    this.secondary,
    this.contentPadding,
    this.dense,
  });
  final bool value;
  final ValueChanged<bool>? onChanged;
  final Widget title;
  final Widget? subtitle;
  final Widget? secondary;
  final EdgeInsetsGeometry? contentPadding;
  final bool? dense;

  @override
  Widget build(BuildContext context) => _checkRow(value, onChanged == null ? null : () => onChanged!(!value), title, subtitle, secondary);
}

Widget _checkRow(bool value, VoidCallback? onTap, Widget title, Widget? subtitle, Widget? secondary) {
  final enabled = onTap != null;
  return Semantics(
    checked: value,
    enabled: enabled,
    child: InkWell(
      borderRadius: BorderRadius.circular(8),
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 22,
              height: 22,
              margin: const EdgeInsets.only(top: 1),
              decoration: BoxDecoration(
                color: value ? (enabled ? const Color(0xFFFF7A45) : const Color(0xFFFFC3A8)) : Colors.white,
                borderRadius: BorderRadius.circular(7),
                border: Border.all(color: value ? (enabled ? const Color(0xFFFF7A45) : const Color(0xFFFFC3A8)) : const Color(0xFFFFC3A8), width: 2),
              ),
              child: value ? const Icon(Icons.check_rounded, size: 15, color: Colors.white) : null,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  DefaultTextStyle.merge(
                    style: TextStyle(fontSize: 13, height: 1.35, color: enabled ? const Color(0xFF334155) : const Color(0xFF78716C)),
                    child: title,
                  ),
                  if (subtitle != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 2),
                      child: DefaultTextStyle.merge(
                        style: const TextStyle(fontSize: 11.5, color: Color(0xFF64748B)),
                        child: subtitle,
                      ),
                    ),
                ],
              ),
            ),
            if (secondary != null) ...[const SizedBox(width: 8), secondary],
          ],
        ),
      ),
    ),
  );
}

/// Portal chip button (chipBtnStyle): 30 high pill, idle white with stone
/// text, picked dark orange with white text. Drop-in for Material
/// FilterChip / ChoiceChip - the Material styling parameters are accepted
/// and ignored.
class TogglePill extends StatelessWidget {
  const TogglePill({
    super.key,
    required this.label,
    required this.selected,
    required this.onSelected,
    this.visualDensity,
    this.materialTapTargetSize,
    this.selectedColor,
    this.checkmarkColor,
    this.side,
    this.showCheckmark,
    this.labelStyle,
  });
  final Widget label;
  final bool selected;
  final ValueChanged<bool>? onSelected;
  final VisualDensity? visualDensity;
  final MaterialTapTargetSize? materialTapTargetSize;
  final Color? selectedColor;
  final Color? checkmarkColor;
  final BorderSide? side;
  final bool? showCheckmark;
  final TextStyle? labelStyle;

  @override
  Widget build(BuildContext context) {
    final enabled = onSelected != null;
    return Semantics(
      button: true,
      selected: selected,
      child: InkWell(
        borderRadius: BorderRadius.circular(999),
        onTap: enabled ? () => onSelected!(!selected) : null,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
          decoration: BoxDecoration(
            color: selected ? const Color(0xFFC2410C) : Colors.white,
            borderRadius: BorderRadius.circular(999),
            border: Border.all(color: selected ? const Color(0xFFC2410C) : const Color.fromRGBO(0, 0, 0, .10)),
          ),
          child: DefaultTextStyle.merge(
            style: TextStyle(
              fontSize: 12.5,
              height: 1.3,
              fontWeight: FontWeight.w600,
              color: selected ? Colors.white : (enabled ? const Color(0xFF57534E) : const Color(0xFFA8A29E)),
            ),
            child: label,
          ),
        ),
      ),
    );
  }
}
