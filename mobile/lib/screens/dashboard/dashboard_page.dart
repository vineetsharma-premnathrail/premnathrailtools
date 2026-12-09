import 'package:flutter/material.dart';
import 'package:intl/intl.dart' hide TextDirection;

import '../../ui/ph_icons.dart';

import '../../api/api.dart';
import '../../modules.dart';
import '../../modules/home/my_approvals_screen.dart';
import '../../modules/home/my_tasks_screen.dart';
import '../../record_router.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/web_kit.dart';
import '../../ui/widgets.dart';
import 'dashboard_kit.dart';
import 'dashboard_modules.dart';
import '../../ui/po_no.dart';

/// The Dashboard home - the portal's frontend/src/app/dashboard/page.tsx:
/// greeting + bell, the KPI strip, "NEEDS YOUR ACTION" and "YOUR
/// APPLICATIONS". Each block loads on its own: one failing never blanks the
/// others. Spec: mobile/docs/web-design-parity.md section 6.
///
/// Calls (same as the portal page): GET /approvals/inbox, /approvals/returned,
/// /pm-ongoing/my, /home/summary and, for Procurement users,
/// /p2p/purchase-orders/to-send-to-vendor.
class DashboardPage extends StatefulWidget {
  const DashboardPage({super.key, required this.user, required this.modules});
  final Map<String, dynamic> user;
  final List<ErpModule> modules;

  @override
  State<DashboardPage> createState() => _DashboardPageState();
}

const _actionRows = 5;
const _approvalsPath = '/dashboard/approvals';
const _tasksPath = '/dashboard/projects/my-tasks';

const _danger = Color(0xFFDC2626);
const _dangerText = Color(0xFF991B1B);

const _weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const _months = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

String _greeting(DateTime now) {
  if (now.hour < 12) return 'Good morning';
  if (now.hour < 17) return 'Good afternoon';
  return 'Good evening';
}

/// en-IN long date: "Monday, 7 December 2026".
String _longDate(DateTime d) => '${_weekdays[d.weekday - 1]}, ${d.day} ${_months[d.month - 1]} ${d.year}';

final _gbDate = DateFormat('dd/MM/yyyy');

/// The portal's formatDate (en-GB: 05/12/2026); an em dash when empty.
/// "a · b" from the non-empty parts (an empty date is left out, not "—").
String _dotJoin(List<Object?> parts) =>
    parts.map((p) => p?.toString().trim() ?? '').where((p) => p.isNotEmpty).join(' · ');

String _formatDate(Object? v) {
  final d = parseDate(v);
  return d == null ? '' : _gbDate.format(d);
}

bool _yes(Object? v) => v == true;

int _daysLate(Object? due) {
  final s = due is String && due.length >= 10 ? due.substring(0, 10) : null;
  final d = s == null ? null : DateTime.tryParse(s);
  if (d == null) return 0;
  final now = DateTime.now();
  final today = DateTime(now.year, now.month, now.day);
  return (today.difference(d).inHours / 24).round();
}

/// "Could not load {what}" + the server's real reason + what to do.
String _loadError(String what, Object e) {
  var why = ApiClient.describe(e).trim();
  if (why.isNotEmpty && !RegExp(r'[.!?]$').hasMatch(why)) why = '$why.';
  return 'Could not load $what. $why Reload the Dashboard; if it keeps failing, tell your administrator the server may be down.';
}

class _Kpi {
  const _Kpi({required this.key, required this.label, required this.count, required this.hint, required this.href});
  final String key;
  final String label;
  final int? count;
  final String hint;
  final String href;
}

class _DashboardPageState extends State<DashboardPage> {
  List<Json>? _approvals;
  String _approvalsErr = '';
  List<Json>? _tasks;
  String _tasksErr = '';

  /// My requests an approver returned for changes (work for me until I submit them again).
  List<Json>? _returned;
  String _returnedErr = '';

  /// My approved POs still to send to the vendor (Procurement users only).
  List<Json> _toSend = const [];

  List<Json>? _cards;
  List<String> _unavailable = const [];
  String _summaryErr = '';

  bool _showUpcoming = false;
  int _loadId = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _guard(
    int id,
    Future<dynamic> Function() call,
    void Function(dynamic data) ok,
    void Function(String msg)? fail,
    String what,
  ) async {
    try {
      final data = await call();
      if (!mounted || id != _loadId) return;
      setState(() => ok(data));
    } catch (e) {
      if (!mounted || id != _loadId) return;
      setState(() => fail?.call(_loadError(what, e)));
    }
  }

  Future<void> _load() {
    final id = ++_loadId;
    return Future.wait([
      _guard(
        id,
        () => Api.get('/approvals/inbox'),
        (d) {
          _approvals = ApiPage.from(d).rows;
          _approvalsErr = '';
        },
        (m) => _approvalsErr = m,
        'your approvals',
      ),
      _guard(
        id,
        () => Api.get('/approvals/returned'),
        (d) {
          _returned = ApiPage.from(d).rows;
          _returnedErr = '';
        },
        (m) => _returnedErr = m,
        'your returned requests',
      ),
      if (Perm.hasApp('p2p'))
        _guard(
          id,
          () => Api.get('/p2p/purchase-orders/to-send-to-vendor'),
          // A PO now goes to the store by itself on approval; only "Send to vendor" is left to do here.
          (d) => _toSend = ApiPage.from(d).rows.where((po) => !po.containsKey('to_send') || _yes(po['to_send'])).toList(),
          (_) => _toSend = const [],
          'your approved purchase orders',
        ),
      _guard(
        id,
        () => Api.get('/pm-ongoing/my', query: {'include_closed': false}),
        (d) {
          _tasks = ApiPage.from(d).rows;
          _tasksErr = '';
        },
        (m) => _tasksErr = m,
        'your tasks',
      ),
      _guard(
        id,
        () => Api.get('/home/summary'),
        (d) {
          final map = d is Map ? d : const {};
          _cards = ApiPage.from(map['cards']).rows;
          _unavailable = (map['unavailable'] is List
              ? (map['unavailable'] as List).map((e) => '$e').toList()
              : <String>[]);
          _summaryErr = '';
        },
        (m) => _summaryErr = m,
        'the summary cards',
      ),
    ]);
  }

  /// My own work only (My Tasks "Given to me" + "My tasks in others' milestones");
  /// milestones I gave to someone else are their work, not mine.
  List<Json> get _myOpenTasks {
    final rows = (_tasks ?? const <Json>[])
        .where((t) => _yes(t['mine']) || (_yes(t['has_my_subtask']) && !_yes(t['given_by_me'])))
        .toList();
    rows.sort((a, b) {
      final o = (_yes(b['is_overdue']) ? 1 : 0) - (_yes(a['is_overdue']) ? 1 : 0);
      if (o != 0) return o;
      return _dueKey(a).compareTo(_dueKey(b));
    });
    return rows;
  }

  String _dueKey(Json t) {
    final d = t['due_date'];
    return d is String && d.isNotEmpty ? d : '9999';
  }

  // ── Opening things ────────────────────────────────────────────────────────

  Future<void> _afterReturn(Future<void> open) async {
    await open;
    if (mounted) _load();
  }

  void _openApprovals() => _afterReturn(openScreen(context, const MyApprovalsScreen()));

  void _openTasks() => _afterReturn(openScreen(context, const MyTasksScreen()));

  /// A record from its portal path: the app's own screen when there is one,
  /// else [fallback] (the list it belongs to).
  Future<void> _openLink(String? link, VoidCallback fallback) async {
    if (link == null || link.isEmpty) return fallback();
    var opened = false;
    final ok = await runAction(context, () async => opened = await openPortalLink(context, link));
    if (!mounted) return;
    if (ok && !opened) fallback();
    // Opened (or the reason it could not open is on screen): refresh what may have changed.
    if (opened) _load();
  }

  ErpModule? _moduleOf(String href) {
    final seg = Uri.tryParse(href)?.pathSegments.where((s) => s.isNotEmpty).toList() ?? const [];
    if (seg.length < 2) return null;
    for (final m in widget.modules) {
      if (m.key == seg[1]) return m;
    }
    return null;
  }

  Future<void> _openCard(_Kpi k) async {
    if (k.key == 'approvals') return _openApprovals();
    if (k.key == 'tasks') return _openTasks();
    final m = _moduleOf(k.href);
    void toModule() {
      if (m != null) {
        _afterReturn(openScreen(context, m.screen(m)));
      } else {
        showSnack(context, 'This list is not in the app yet - open it in the web portal.');
      }
    }

    // The router has no list screen for this one; its module is the nearest page.
    if (k.href.split('?').first == '/dashboard/store/reorder') return toModule();
    try {
      final opened = await openPortalLink(context, k.href);
      if (!mounted) return;
      if (opened) {
        _load();
      } else {
        toModule();
      }
    } catch (_) {
      if (mounted) toModule();
    }
  }

  Future<void> _openModule(ErpModule m) => _afterReturn(openScreen(context, m.screen(m)));

  // ── Build ─────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final now = DateTime.now();
    final first = ((widget.user['name'] as String?) ?? '').trim().split(' ').first;
    final openTasks = _myOpenTasks;
    final overdue = openTasks.where((t) => _yes(t['is_overdue'])).length;

    final kpis = <_Kpi>[
      _Kpi(
        key: 'approvals',
        label: 'Approvals waiting',
        count: _approvals?.length,
        hint: _approvalsErr.isNotEmpty ? 'Could not load — see below' : 'Waiting for your decision',
        href: _approvalsPath,
      ),
      _Kpi(
        key: 'tasks',
        label: 'My open tasks',
        count: _tasks == null ? null : openTasks.length,
        hint: _tasksErr.isNotEmpty ? 'Could not load — see below' : (overdue > 0 ? '$overdue overdue' : 'None overdue'),
        href: _tasksPath,
      ),
      for (final c in _cards ?? const <Json>[])
        _Kpi(
          key: '${c['key']}',
          label: '${c['label'] ?? ''}',
          count: c['count'] is num ? (c['count'] as num).toInt() : null,
          hint: '${c['hint'] ?? ''}',
          href: '${c['href'] ?? ''}',
        ),
    ];

    final mods = dashModules(widget.modules, Perm.hasApp);
    final bottom = MediaQuery.viewPaddingOf(context).bottom;

    return RefreshShortcut(
      onRefresh: _load,
      child: RefreshIndicator(
        color: Brand.primary,
        onRefresh: _load,
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          // The portal page: padding-bottom 32; the shell paints the background
          // and gives the page its side padding.
          padding: EdgeInsets.only(bottom: 32 + bottom),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _GreetingRow(
                greeting: first.isEmpty ? _greeting(now) : '${_greeting(now)}, $first',
                date: _longDate(now),
                onRefresh: _load,
              ),
              const SizedBox(height: 20),
              AutoGrid(
                fit: true,
                minWidth: (_) => 200,
                children: [for (final k in kpis) _KpiCard(kpi: k, overdue: overdue, onTap: () => _openCard(k))],
              ),
              if (_summaryErr.isNotEmpty || _unavailable.isNotEmpty) ...[
                const SizedBox(height: 10),
                _ErrorText(
                  _summaryErr.isNotEmpty ? _summaryErr : 'Some summary cards could not be counted just now (the error is logged on the server) — reload the page; if they stay missing, tell your administrator.',
                ),
                const SizedBox(height: 16),
              ] else
                const SizedBox(height: 18),
              _actionPanel(openTasks),
              const SizedBox(height: 26),
              const _SectionLabel('YOUR APPLICATIONS'),
              const SizedBox(height: 12),
              if (mods.live.isEmpty && mods.upcoming.isEmpty) const _NoApplications(),
              ModuleGrid(modules: mods.live, onOpen: _openModule),
              if (mods.upcoming.isNotEmpty) ...[
                _ComingSoonToggle(
                  open: _showUpcoming,
                  count: mods.upcoming.length,
                  onTap: () => setState(() => _showUpcoming = !_showUpcoming),
                ),
                if (_showUpcoming) ModuleGrid(modules: mods.upcoming, onOpen: _openModule),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _actionPanel(List<Json> openTasks) {
    final approvals = _approvals;
    final returned = _returned;
    final allClear =
        _approvalsErr.isEmpty &&
        _tasksErr.isEmpty &&
        _returnedErr.isEmpty &&
        approvals != null &&
        approvals.isEmpty &&
        _tasks != null &&
        openTasks.isEmpty &&
        returned != null &&
        returned.isEmpty &&
        _toSend.isEmpty;
    final narrow = MediaQuery.sizeOf(context).width <= 600;
    const divider = Padding(
      padding: EdgeInsets.fromLTRB(0, 4, 0, 6),
      child: Divider(height: 1, thickness: 1, color: Web.borderLight),
    );

    return GlassBox(
      radius: 16,
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const _SectionLabel('NEEDS YOUR ACTION'),
          const SizedBox(height: 10),
          if (allClear)
            const _AllClear()
          else ...[
            if (_toSend.isNotEmpty) ...[
              _SubHeading('Approved POs to send to the vendor (${_toSend.length})'),
              for (final po in _toSend.take(_actionRows))
                _ActionRow(
                  onTap: () => _openLink('/dashboard/p2p/purchase-orders/${po['id']}', _openApprovals),
                  pill: const TintPill('Approved', Color(0xFF16A34A)),
                  title: _refTitle(
                    poLabel(po['po_number'], po['tally_po_number']),
                    [
                      if (_has(po['vendor_name'])) '${po['vendor_name']}',
                      if (_has(po['p2p_number'])) '${po['p2p_number']}',
                    ].join(' · '),
                  ),
                  meta: 'Send to vendor →',
                  hideMeta: narrow,
                ),
              const SizedBox(height: 10),
              divider,
            ],
            if (_returnedErr.isNotEmpty || (returned?.isNotEmpty ?? false)) ...[
              _SubHeading('Returned to you for changes${returned != null ? ' (${returned.length})' : ''}'),
              if (_returnedErr.isNotEmpty)
                _ErrorText(_returnedErr)
              else ...[
                for (final r in (returned ?? const <Json>[]).take(_actionRows))
                  _ActionRow(
                    // The request's page without "?from=approval": the requester is not coming from an approval queue.
                    onTap: () => _openLink(
                      '${r['url'] ?? _approvalsPath}'.replaceFirst(RegExp(r'[?&]from=approval'), ''),
                      _openApprovals,
                    ),
                    top: true,
                    pill: TintPill('${r['type_label'] ?? ''}', const Color(0xFFDC2626)),
                    title: _refTitle(_has(r['reference']) ? '${r['reference']}' : '', '${r['title'] ?? ''}'),
                    extra: (_has(r['return_reason_label']) || _has(r['return_comment']))
                        ? '${_has(r['return_reason_label']) ? '${r['return_reason_label']}. ' : ''}${_has(r['return_comment']) ? '"${r['return_comment']}"' : ''}'
                        : null,
                    meta:
                        _dotJoin([r['returned_by_name'], _formatDate(r['completed_at'])]),
                    hideMeta: narrow,
                  ),
                const SizedBox(height: 10),
              ],
              divider,
            ],
            _SubHeading(
              'Approvals${approvals != null ? ' (${approvals.length})' : ''}',
              action: approvals != null && approvals.length > _actionRows ? 'View all →' : null,
              onAction: _openApprovals,
            ),
            if (_approvalsErr.isNotEmpty)
              _ErrorText(_approvalsErr)
            else if (approvals == null)
              const SkeletonRows(n: 2)
            else if (approvals.isEmpty)
              const _MutedText('Nothing is waiting for your approval.')
            else ...[
              for (final a in approvals.take(_actionRows))
                _ActionRow(
                  onTap: () => _openLink(_has(a['url']) ? '${a['url']}' : null, _openApprovals),
                  pill: _TypePill('${a['type_label'] ?? ''}'),
                  title: _refTitle(_has(a['reference']) ? '${a['reference']}' : '', '${a['title'] ?? ''}'),
                  meta:
                      _dotJoin([a['requester_name'], _formatDate(a['submitted_at'])]),
                  hideMeta: narrow,
                ),
              const SizedBox(height: 10),
            ],
            divider,
            _SubHeading(
              'My tasks${_tasks != null ? ' (${openTasks.length})' : ''}',
              action: openTasks.isNotEmpty ? 'View all →' : null,
              onAction: _openTasks,
            ),
            if (_tasksErr.isNotEmpty)
              _ErrorText(_tasksErr)
            else if (_tasks == null)
              const SkeletonRows(n: 3)
            else if (openTasks.isEmpty)
              const _MutedText('No open tasks with you.')
            else
              for (final t in openTasks.take(_actionRows)) _taskRow(t),
          ],
        ],
      ),
    );
  }

  Widget _taskRow(Json t) {
    final overdue = _yes(t['is_overdue']);
    final late = overdue ? _daysLate(t['due_date']) : 0;
    final due = t['due_date'];
    final meta = _has(due)
        ? (overdue ? _dotJoin([late > 0 ? '${late}d overdue' : 'Overdue', _formatDate(due)]) : 'Due ${_formatDate(due)}')
        : 'No due date';
    return _ActionRow(
      onTap: _openTasks,
      pill: Text(
        _has(t['project_code']) ? '${t['project_code']}' : 'Project',
        maxLines: 1,
        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Brand.secondary),
      ),
      title: Text(
        '${t['title'] ?? ''}',
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(fontSize: 13, color: Brand.body),
      ),
      meta: meta,
      metaColor: overdue ? _danger : Brand.muted,
      metaBold: overdue,
      // The portal shows a task's due date on every width (only the
      // approval / PO rows drop their meta on a phone).
      hideMeta: false,
    );
  }
}

bool _has(Object? v) => v != null && '$v'.trim().isNotEmpty;

/// "**REF** · title" on one line, ellipsized (13).
Widget _refTitle(String ref, String rest) {
  return Text.rich(
    TextSpan(
      children: [
        if (ref.isNotEmpty)
          TextSpan(
            text: ref,
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
        if (ref.isNotEmpty && rest.isNotEmpty) const TextSpan(text: ' · '),
        TextSpan(text: rest),
      ],
    ),
    maxLines: 1,
    overflow: TextOverflow.ellipsis,
    style: const TextStyle(fontSize: 13, color: Brand.body),
  );
}

// ── Greeting ────────────────────────────────────────────────────────────────

class _GreetingRow extends StatelessWidget {
  const _GreetingRow({required this.greeting, required this.date, required this.onRefresh});
  final String greeting;
  final String date;
  final Future<void> Function() onRefresh;

  static const _h1 = TextStyle(fontSize: 26, fontWeight: FontWeight.w700, height: 1.2, color: Brand.heading);
  static const _dateStyle = TextStyle(fontSize: 14, color: Brand.muted);

  double _width(BuildContext context, String text, TextStyle style) {
    final tp = TextPainter(
      text: TextSpan(text: text, style: DefaultTextStyle.of(context).style.merge(style)),
      maxLines: 1,
      textDirection: TextDirection.ltr,
      textScaler: MediaQuery.textScalerOf(context),
    )..layout();
    return tp.width;
  }

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Expanded(
          child: LayoutBuilder(
            builder: (context, box) {
              final h1 = Text(greeting, style: _h1);
              final d = Text(date, style: _dateStyle);
              // Name and date side by side on a baseline when they fit; the
              // date drops under the name when not (flex-wrap, row-gap 2).
              final fits = _width(context, greeting, _h1) + 14 + _width(context, date, _dateStyle) <= box.maxWidth;
              if (fits) {
                return Row(
                  crossAxisAlignment: CrossAxisAlignment.baseline,
                  textBaseline: TextBaseline.alphabetic,
                  children: [h1, const SizedBox(width: 14), d],
                );
              }
              return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [h1, const SizedBox(height: 2), d]);
            },
          ),
        ),
        const SizedBox(width: 12),
        // Refresh: a computer cannot pull down to reload (F5 does the same).
        RefreshButton(onRefresh: onRefresh, size: 36),
        const SizedBox(width: 8),
        // The bell in its glass pill (padding 4x6, radius 999).
        const GlassBox(
          radius: 999,
          highlight: false,
          shadow: Web.buttonShadow,
          padding: EdgeInsets.symmetric(horizontal: 6, vertical: 4),
          child: AlertsBell(),
        ),
      ],
    );
  }
}

// ── KPI strip ───────────────────────────────────────────────────────────────

class _KpiCard extends StatelessWidget {
  const _KpiCard({required this.kpi, required this.overdue, required this.onTap});
  final _Kpi kpi;
  final int overdue;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final k = kpi;
    final failed = k.hint.startsWith('Could not');
    final count = k.count;
    return DashTap(
      radius: 16,
      lift: 2,
      onTap: onTap,
      semanticLabel: '${k.label}: ${count ?? 'not loaded'}. ${k.hint}. Open the list',
      builder: (context, hover) => GlassBox(
        radius: 16,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              k.label,
              style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: Brand.secondary),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 2),
              child: SizedBox(
                height: 26 * 1.2,
                child: count != null
                    ? Text(
                        '$count',
                        style: TextStyle(
                          fontSize: 26,
                          height: 1.2,
                          fontWeight: FontWeight.w700,
                          color: count > 0 ? Brand.primaryActive : Brand.heading,
                        ),
                      )
                    : failed
                    ? const Text(
                        '!',
                        style: TextStyle(fontSize: 26, height: 1.2, fontWeight: FontWeight.w700, color: Brand.heading),
                      )
                    : const Align(alignment: Alignment.centerLeft, child: Skel(width: 44, height: 24)),
              ),
            ),
            Text(
              k.hint,
              style: TextStyle(fontSize: 12, color: k.key == 'tasks' && overdue > 0 ? _danger : Brand.muted),
            ),
          ],
        ),
      ),
    );
  }
}

// ── Needs your action ───────────────────────────────────────────────────────

class _SectionLabel extends StatelessWidget {
  const _SectionLabel(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Text(
    text,
    style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, letterSpacing: .88, color: Brand.muted),
  );
}

class _SubHeading extends StatelessWidget {
  const _SubHeading(this.text, {this.action, this.onAction});
  final String text;
  final String? action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Expanded(
            child: Text(
              text,
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Brand.heading),
            ),
          ),
          if (action != null)
            DashTap(
              radius: 6,
              onTap: onAction,
              builder: (_, _) => Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                child: Text(
                  action!,
                  style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: Brand.primaryActive),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// The approval type pill: 11/600 #E85A1F on #FFF2EB, border #FFC3A8.
class _TypePill extends StatelessWidget {
  const _TypePill(this.text);
  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 1),
      decoration: BoxDecoration(
        color: Brand.primarySoft,
        border: Border.all(color: Web.primaryBorder),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        text,
        maxLines: 1,
        softWrap: false,
        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Brand.primaryActive),
      ),
    );
  }
}

/// One row: [pill] [bold reference · title] [meta], hover tint rgba(255,122,69,.08).
class _ActionRow extends StatelessWidget {
  const _ActionRow({
    required this.onTap,
    required this.pill,
    required this.title,
    required this.meta,
    this.extra,
    this.top = false,
    this.hideMeta = false,
    this.metaColor = Brand.muted,
    this.metaBold = false,
  });
  final VoidCallback onTap;
  final Widget pill;
  final Widget title;
  final String meta;

  /// A second line under the title (the return reason).
  final String? extra;

  /// Align to the top (rows with a second line) instead of the centre.
  final bool top;
  final bool hideMeta;
  final Color metaColor;
  final bool metaBold;

  @override
  Widget build(BuildContext context) {
    return DashTap(
      radius: 10,
      onTap: onTap,
      builder: (context, hover) => AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
        decoration: BoxDecoration(
          color: hover ? const Color.fromRGBO(255, 122, 69, .08) : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(
          crossAxisAlignment: top ? CrossAxisAlignment.start : CrossAxisAlignment.center,
          children: [
            pill,
            const SizedBox(width: 10),
            Expanded(
              child: extra == null
                  ? title
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        title,
                        Padding(
                          padding: const EdgeInsets.only(top: 2),
                          child: Text(extra!, style: const TextStyle(fontSize: 12, color: Brand.secondary)),
                        ),
                      ],
                    ),
            ),
            if (!hideMeta && meta.isNotEmpty) ...[
              const SizedBox(width: 10),
              Text(
                meta,
                maxLines: 1,
                softWrap: false,
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: metaBold ? FontWeight.w600 : FontWeight.w400,
                  color: metaColor,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _MutedText extends StatelessWidget {
  const _MutedText(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Text(text, style: const TextStyle(fontSize: 12.5, color: Brand.muted)),
  );
}

class _ErrorText extends StatelessWidget {
  const _ErrorText(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Text(text, style: const TextStyle(fontSize: 12.5, color: _dangerText)),
    ),
  );
}

class _AllClear extends StatelessWidget {
  const _AllClear();

  @override
  Widget build(BuildContext context) {
    return const Padding(
      padding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      child: Column(
        children: [
          Icon(Ph.checkCircle, size: 36, color: Color(0xFF16A34A)),
          SizedBox(height: 6),
          Text(
            "You're all caught up",
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: Brand.heading),
          ),
          SizedBox(height: 6),
          Text(
            'No approvals are waiting for you, nothing was returned to you and you have no open tasks.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 12.5, color: Brand.muted),
          ),
        ],
      ),
    );
  }
}

// ── Your applications ───────────────────────────────────────────────────────

class _NoApplications extends StatelessWidget {
  const _NoApplications();

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width > Web.shellBreakpoint;
    return Align(
      alignment: Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 640),
        child: GlassBox(
          radius: 16,
          highlight: false,
          shadow: null,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 28),
          child: SizedBox(
            width: double.infinity,
            child: Column(
              children: [
                const Text(
                  'No applications assigned to you yet',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: Brand.heading),
                ),
                const SizedBox(height: 4),
                Text(
                  'Ask your administrator to give you a role in Organization › Users — the modules you can use will then appear here and in the ${wide ? 'sidebar' : 'menu'}.',
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 12.5, color: Brand.muted),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ComingSoonToggle extends StatelessWidget {
  const _ComingSoonToggle({required this.open, required this.count, required this.onTap});
  final bool open;
  final int count;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerLeft,
      child: Padding(
        padding: const EdgeInsets.only(top: 32, bottom: 14),
        child: Semantics(
          button: true,
          expanded: open,
          child: DashTap(
            radius: 6,
            onTap: onTap,
            builder: (_, _) => Text(
              '${open ? '▾' : '▸'} COMING SOON ($count)',
              style: const TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w600,
                letterSpacing: .88,
                color: Color(0xFF475569),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
