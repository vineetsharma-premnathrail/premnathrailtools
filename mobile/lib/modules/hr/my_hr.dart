import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../ui/form.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'assets.dart';
import 'attendance.dart';
import 'documents.dart';
import 'employees.dart';
import 'hr_common.dart';
import 'leave.dart';
import 'travel.dart';
import 'visitors.dart';

// Portal: app/dashboard/hr/me/** + components/hr/MyHrTabs.tsx

/// My HR with its own pill row: Profile, Leave, Attendance, Travel,
/// My Assets, Visitors. (Expense claims left HR - old claims are in Finance.)
class MyHrPage extends StatefulWidget {
  const MyHrPage({super.key});

  @override
  State<MyHrPage> createState() => _MyHrPageState();
}

class _MyHrPageState extends State<MyHrPage> {
  int _tab = 0;
  static const _labels = ['Profile', 'Leave', 'Attendance', 'Travel', 'My Assets', 'Visitors'];

  @override
  Widget build(BuildContext context) {
    final Widget page = switch (_tab) {
      1 => const MyLeavePage(),
      2 => const MyAttendancePage(),
      3 => const MyTravelPage(),
      4 => const MyAssetsPage(),
      5 => const VisitorsPage(),
      _ => const MyProfilePage(),
    };
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      SubTabs(labels: _labels, index: _tab, onChanged: (i) => setState(() => _tab = i)),
      Expanded(child: KeyedSubtree(key: ValueKey(_tab), child: page)),
    ]);
  }
}

const _personalFields = [
  'personal_email', 'personal_phone', 'current_address', 'permanent_address',
  'emergency_contact_name', 'emergency_contact_phone', 'emergency_contact_relation', 'blood_group', 'marital_status',
];
const _bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];
const _marital = {'single': 'Single', 'married': 'Married', 'divorced': 'Divorced', 'widowed': 'Widowed', 'other': 'Other'};

/// My HR › Profile.
class MyProfilePage extends StatefulWidget {
  const MyProfilePage({super.key});

  @override
  State<MyProfilePage> createState() => _MyProfilePageState();
}

class _MyProfilePageState extends State<MyProfilePage> {
  Json? _me;
  Object? _error;
  String? _notice;
  // Owner, 2026-12-09: no self-edit - the employee sends HR a change request.
  List<Json> _changes = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final me = mapOf(await Api.get('/hr/employees/me'));
      List<Json> changes = const [];
      try {
        changes = (await Api.list('/hr/profile-changes/me')).rows;
      } catch (_) {/* the profile still shows; the request list is extra */}
      if (mounted) setState(() { _me = me; _changes = changes; _error = null; });
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _edit() async {
    final me = _me!;
    final c = {for (final k in _personalFields) k: TextEditingController(text: str(me[k]))};
    String? blood = textOrNull(str(me['blood_group']));
    String? marital = textOrNull(str(me['marital_status']));
    final reason = TextEditingController();
    final ok = await showFormSheet(context,
        title: 'Request a Change',
        saveLabel: 'Send to HR',
        builder: (ctx, setS) => [
              const HintText('Change what is wrong and give the reason — HR approves it, then your record is updated. For department, designation, manager or ID numbers, ask HR.'),
              const Caps('Personal'),
              AppTextField(label: 'Personal Email', controller: c['personal_email'], hint: 'name@gmail.com', keyboardType: TextInputType.emailAddress),
              AppTextField(label: 'Personal Phone', controller: c['personal_phone'], hint: '+91 98765 43210', keyboardType: TextInputType.phone),
              AppSelect<String>(label: 'Blood Group', value: blood, options: [for (final b in _bloodGroups) Option(b, b)], onChanged: (o) => setS(() => blood = o?.value)),
              AppSelect<String>(label: 'Marital Status', value: marital, options: optionsOf(_marital), onChanged: (o) => setS(() => marital = o?.value)),
              const Caps('Addresses'),
              AppTextField(label: 'Current Address', controller: c['current_address'], maxLines: 3),
              AppTextField(label: 'Permanent Address', controller: c['permanent_address'], maxLines: 3),
              Align(
                alignment: Alignment.centerLeft,
                child: LinkAction('Same as current', () => setS(() => c['permanent_address']!.text = c['current_address']!.text)),
              ),
              const Caps('Emergency Contact'),
              AppTextField(label: 'Name', controller: c['emergency_contact_name']),
              AppTextField(label: 'Relation', controller: c['emergency_contact_relation'], hint: 'Spouse / Father'),
              AppTextField(label: 'Emergency Phone', controller: c['emergency_contact_phone'], keyboardType: TextInputType.phone),
              const Caps('Reason'),
              AppTextField(label: 'Why is this changing?', required: true, controller: reason, maxLines: 3, hint: 'e.g. new mobile number, moved house'),
              const HintText('Nothing changes until HR approves the request.'),
            ],
        onSave: () async {
          c['blood_group'] = TextEditingController(text: blood ?? '');
          c['marital_status'] = TextEditingController(text: marital ?? '');
          final p = <String>[];
          final email = c['personal_email']!.text.trim();
          if (email.isNotEmpty && !RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(email)) {
            p.add('Personal email is not a valid email address (e.g. name@gmail.com).');
          }
          for (final k in const [('personal_phone', 'Personal phone'), ('emergency_contact_phone', 'Emergency contact phone')]) {
            final v = c[k.$1]!.text.trim();
            if (v.isNotEmpty && !RegExp(r'^\+?[0-9][0-9\s-]{6,18}$').hasMatch(v)) {
              p.add('${k.$2} should contain digits only, optionally starting with + and the country code.');
            }
          }
          if (p.isNotEmpty) throw p.join(' ');
          final payload = <String, dynamic>{};
          for (final k in _personalFields) {
            if (c[k]!.text != str(me[k])) payload[k] = textOrNull(c[k]!.text);
          }
          if (payload.isEmpty) throw 'Nothing has changed yet — change a field, then send the request.';
          if (reason.text.trim().isEmpty) throw 'Write the reason for the change, so HR knows why (e.g. new mobile number, moved house).';
          await Api.post('/hr/profile-changes/me', data: {'changes': payload, 'reason': reason.text.trim()});
        });
    if (ok && mounted) {
      setState(() => _notice = "Your request went to HR. Your details change once HR approves it — you'll get a notification either way.");
      _load();
    }
  }

  Future<void> _cancelChange(Json c) async {
    final yes = await confirmDialog(context,
        title: 'Cancel this change request?', message: 'HR will no longer see it, and your details stay as they are.',
        confirmLabel: 'Cancel Request', danger: true);
    if (!yes || !mounted) return;
    final ok = await runAction(context, () => Api.post('/hr/profile-changes/me/${c['id']}/cancel'));
    if (ok && mounted) _load();
  }

  Widget _changeBanner(Json c) {
    final pending = c['status'] == 'pending';
    final lines = [
      for (final x in (c['changes'] as List? ?? const []))
        '${(x as Map)['label']}: ${str(x['old']).isEmpty ? '—' : x['old']} → ${str(x['new']).isEmpty ? '—' : x['new']}',
    ].join('\n');
    final head = pending
        ? 'Change request waiting for HR'
        : c['status'] == 'approved'
            ? 'Your last change request was approved'
            : 'Your last change request was rejected';
    final note = !pending && str(c['decision_comment']).isNotEmpty ? '\nHR: ${c['decision_comment']}' : '';
    return padded(Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      c['status'] == 'rejected' ? WarnBanner('$head\n$lines$note') : NoticeBanner('$head\n$lines$note'),
      if (pending)
        Align(alignment: Alignment.centerLeft, child: WebButton('Cancel Request', small: true, onPressed: () => _cancelChange(c))),
    ]));
  }

  @override
  Widget build(BuildContext context) {
    final me = _me;
    if (me == null) return _error != null ? ErrorView(_error!, onRetry: _load) : const LoadingView();
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
        // Portal profile page: the name as the page title, then the summary card.
        PageHeader(str(me['name']).isEmpty ? 'My Profile' : str(me['name']),
            eyebrow: 'My HR',
            actions: [
              if (Perm.can('hr', 'me', 'edit') && me['has_profile'] == true && !_changes.any((c) => c['status'] == 'pending'))
                headerButton('Request a Change', _edit, primary: false),
            ]),
        employeeHeader(me),
        if (_notice != null) padded(NoticeBanner(_notice!)),
        if (_changes.where((c) => c['status'] != 'cancelled').firstOrNull case final c?) _changeBanner(c),
        if (me['has_profile'] != true)
          padded(const WarnBanner(
              "HR hasn't completed your employee record yet, so only the details from your Microsoft account are shown. Once HR creates it you can request changes to your personal details here; for anything else contact HR.")),
        ...profileSections(me, hr: false),
        const DocumentsSection(base: '/hr/employees/me', hrMode: false),
      ]),
    );
  }
}