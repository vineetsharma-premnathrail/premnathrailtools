import 'dart:async';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'hr_common.dart';

// Portal: app/dashboard/hr/me/attendance/page.tsx + components/hr/time/MyTimeEvaluation.tsx

const _otLabels = {'pending': 'OT pending', 'approved': 'OT approved', 'rejected': 'OT rejected', 'cancelled': 'OT cancelled'};
const _otHex = {'pending': '#F59E0B', 'approved': '#16A34A', 'rejected': '#DC2626', 'cancelled': '#78716C'};

// ── Phone (GPS) punch ──
// The position is read once, at the moment of Check in / Check out (no
// tracking). The server checks it again against HR's punch locations
// (backend services/geo_punch.py): inside one → counts at once; outside →
// a reason is required and the reporting manager approves it.
const _maxAccuracyM = 50;
typedef _Fix = ({double latitude, double longitude, double accuracyM});

Json _fixJson(_Fix f) => {'latitude': f.latitude, 'longitude': f.longitude, 'accuracy_m': f.accuracyM};

/// Day status label; an absent day covered by a leave request still waiting
/// for approval reads "Absent (leave pending)".
String _dayLabel(Json d, {String empty = 'Not marked'}) {
  if (d['leave_pending'] == true) return 'Absent (leave pending)';
  final s = str(d['status']);
  return attLabels[s] ?? (s.isEmpty ? empty : s);
}

String _punchWhere(Json p) {
  if (p['source'] != 'gps') return str(p['device_id']).isEmpty ? '—' : str(p['device_id']);
  final where = str(p['location_name']).isNotEmpty
      ? '${p['distance_m'] ?? '?'} m from ${p['location_name']}'
      : 'No punch location set up';
  return p['accuracy_m'] != null ? '$where (±${toNum(p['accuracy_m']).round()} m)' : where;
}

/// Attendance correction (regularisation) request form. True when sent.
Future<bool> showCorrectionForm(BuildContext context, {Json? day, void Function(String msg)? onDone}) async {
  DateTime? date = dateOf(day?['date']);
  var status = 'present';
  String? inT = textOrNull(str(day?['check_in_time']));
  String? outT = textOrNull(str(day?['check_out_time']));
  final reason = TextEditingController();
  return showFormSheet(
    context,
    title: 'Request an attendance correction',
    saveLabel: 'Submit request',
    builder: (ctx, setS) => [
      const HintText('Corrections can be requested for the last 60 days. Your reporting manager (or HR) approves them.'),
      DateField(label: 'Date', required: true, value: date, lastDate: DateTime.now(), onChanged: (d) => setS(() => date = d)),
      AppSelect<String>(
        label: 'Correct status',
        required: true,
        value: status,
        options: const [
          Option('present', 'Present'),
          Option('half_day', 'Half day'),
          Option('on_duty', 'On duty (outside office)'),
          Option('work_from_home', 'Work from home'),
        ],
        onChanged: (o) => setS(() => status = o?.value ?? 'present'),
      ),
      TimeField(
          label: 'Check-in',
          required: status == 'present' || status == 'half_day',
          value: inT,
          onChanged: (v) => setS(() => inT = v)),
      TimeField(label: 'Check-out', value: outT, onChanged: (v) => setS(() => outT = v)),
      AppTextField(label: 'Reason', controller: reason, required: true, hint: 'e.g. Forgot to check in; was at vendor site'),
    ],
    onSave: () async {
      final missing = <String>[];
      if (date == null) missing.add('Pick the date to correct.');
      if (reason.text.trim().isEmpty) missing.add('Explain what happened (e.g. forgot to check in, client visit).');
      if ((status == 'present' || status == 'half_day') && (inT ?? '').isEmpty) {
        missing.add('Enter the time you actually checked in.');
      }
      if (missing.isNotEmpty) throw missing.join(' ');
      final r = mapOf(await Api.post('/hr/attendance/regularizations', data: {
        'attendance_date': apiDate(date!),
        'requested_status': status,
        'check_in': inT,
        'check_out': outT,
        'reason': reason.text.trim(),
      }));
      onDone?.call('${r['request_no']} was sent to ${str(r['approver_name']).isEmpty ? 'HR' : r['approver_name']} for approval.');
    },
  );
}

/// My HR › Attendance.
class MyAttendancePage extends StatefulWidget {
  const MyAttendancePage({super.key});

  @override
  State<MyAttendancePage> createState() => _MyAttendancePageState();
}

class _MyAttendancePageState extends State<MyAttendancePage> {
  final _now = DateTime.now();
  late int _year = _now.year;
  late int _month = _now.month;
  late int _tYear = _now.year;
  late int _tMonth = _now.month;
  Json? _today;
  Json? _monthData;
  List<Json> _regs = [];
  Json? _time;
  Object? _error;
  String? _notice;
  String? _punchError;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _loadAll();
  }

  Future<void> _loadAll() async {
    await Future.wait([_loadToday(), _loadMonth(), _loadRegs(), _loadTime()]);
  }

  Future<void> _guard(Future<void> Function() f) async {
    try {
      await f();
    } catch (e) {
      if (mounted) setState(() => _error = e);
    }
  }

  Future<void> _loadToday() => _guard(() async {
        final d = mapOf(await Api.get('/hr/attendance/me/today'));
        if (mounted) setState(() => _today = d);
      });
  Future<void> _loadMonth() => _guard(() async {
        final d = mapOf(await Api.get('/hr/attendance/me/month', query: {'year': _year, 'month': _month}));
        if (mounted) setState(() => _monthData = d);
      });
  Future<void> _loadRegs() => _guard(() async {
        final d = (await Api.list('/hr/attendance/regularizations/me')).rows;
        if (mounted) setState(() => _regs = d);
      });
  Future<void> _loadTime() => _guard(() async {
        final d = mapOf(await Api.get('/hr/time-evaluation/me', query: {'year': _tYear, 'month': _tMonth}));
        if (mounted) setState(() => _time = d);
      });

  /// Reads the phone's position once (fresh GPS fix, high accuracy, 20 s).
  /// Null when the employee stopped (Cancel, or went to Settings) - that is
  /// not an error. Throws a plain-English String when the position can't be read.
  Future<_Fix?> _readPosition(String button) async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      if (!mounted) return null;
      final open = await confirmDialog(context,
          title: 'Turn on location',
          message: "Your phone's location is turned off, so attendance cannot be marked. "
              'Turn on Location, then come back and press $button again.',
          confirmLabel: 'Open location settings');
      if (open) await Geolocator.openLocationSettings();
      return null;
    }
    var perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) perm = await Geolocator.requestPermission();
    if (perm == LocationPermission.denied) {
      throw 'Location was not allowed, so attendance cannot be marked. Press $button again and choose '
          '"While using the app" when the phone asks.';
    }
    if (perm == LocationPermission.deniedForever) {
      if (!mounted) return null;
      final open = await confirmDialog(context,
          title: 'Allow location for this app',
          message: 'Location is blocked for Premnath ERP, so attendance cannot be marked. In Settings open '
              'Permissions › Location, choose "Allow only while using the app" and turn on "Use precise location". '
              'Then come back and press $button again.',
          confirmLabel: 'Open app settings');
      if (open) await Geolocator.openAppSettings();
      return null;
    }
    if (await Geolocator.getLocationAccuracy() == LocationAccuracyStatus.reduced) {
      if (!mounted) return null;
      final open = await confirmDialog(context,
          title: 'Turn on precise location',
          message: 'This app may only use your approximate location, which is not accurate enough to mark attendance. '
              'In Settings open Permissions › Location and turn on "Use precise location", then press $button again.',
          confirmLabel: 'Open app settings');
      if (open) await Geolocator.openAppSettings();
      return null;
    }
    final Position pos;
    try {
      pos = await Geolocator.getCurrentPosition(
        locationSettings: AndroidSettings(accuracy: LocationAccuracy.high, timeLimit: const Duration(seconds: 20)),
      );
    } on TimeoutException {
      throw 'Your phone took too long to find its location. Turn on location (GPS), step near a window or outside, '
          'and press $button again.';
    } on LocationServiceDisabledException {
      throw "Your phone's location was turned off. Turn on Location and press $button again.";
    } on PermissionDeniedException {
      throw 'Location is not allowed for this app, so attendance cannot be marked. Allow location for Premnath ERP '
          'in Settings › Apps and press $button again.';
    } catch (_) {
      throw 'Your phone could not find its location. Turn on location and "Use precise location" for this app, '
          'then press $button again.';
    }
    return (latitude: pos.latitude, longitude: pos.longitude, accuracyM: (pos.accuracy * 10).round() / 10);
  }

  Future<void> _savePunch(bool isIn, _Fix fix, String? reason) async {
    final res = mapOf(await Api.post(isIn ? '/hr/attendance/me/check-in' : '/hr/attendance/me/check-out',
        data: {..._fixJson(fix), 'reason': reason}));
    final punch = mapOf(res['punch']);
    final day = mapOf(res['day']);
    final what = isIn ? 'Check-in' : 'Check-out';
    final at = str(punch['time']).isNotEmpty ? str(punch['time']) : str(isIn ? day['check_in_time'] : day['check_out_time']);
    if (mounted) {
      setState(() {
        _today = res;
        _punchError = null;
        _notice = punch['status'] == 'pending'
            ? '$what at $at was sent to your reporting manager for approval. It counts in your attendance once approved.'
            : '$what at $at${str(punch['location_name']).isEmpty ? '' : ' at ${punch['location_name']}'} saved.';
      });
    }
    _loadMonth();
  }

  /// Outside every punch location: the reason popup (portal "Check in
  /// outside the punch locations" sheet). Cancel just closes it.
  Future<void> _outsidePunch(bool isIn, _Fix fix, Json check) async {
    final reason = TextEditingController();
    final mapUrl = 'https://www.google.com/maps?q=${fix.latitude},${fix.longitude}';
    await showFormSheet(
      context,
      title: '${isIn ? 'Check in' : 'Check out'} outside the punch locations',
      saveLabel: 'Send for approval',
      builder: (ctx, setS) => [
        const HintText('Your reporting manager approves this punch. It counts in your attendance once approved.'),
        WarnBanner(str(check['message']).isNotEmpty
            ? str(check['message'])
            : 'You are outside every punch location. Type the reason (e.g. customer site visit) - your reporting manager approves the punch.'),
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            onPressed: () async {
              try {
                await Files.openUrl(mapUrl);
              } catch (_) {
                if (ctx.mounted) showSnack(ctx, 'The map could not be opened - no maps app or browser on this phone handles the link.', error: true);
              }
            },
            icon: const Icon(Icons.map_outlined, size: 18),
            label: const Text('See on map'),
          ),
        ),
        AppTextField(
            label: 'Reason', controller: reason, required: true, maxLines: 2, hint: 'e.g. Commissioning at customer site, Nagpur'),
      ],
      onSave: () async {
        final r = reason.text.trim();
        if (r.isEmpty) throw 'Type the reason you are outside the punch locations (e.g. customer site visit).';
        if (r.length > 500) throw 'Keep the reason under 500 characters - it is now ${r.length}.';
        await _savePunch(isIn, fix, r);
      },
    );
  }

  Future<void> _punch(bool isIn) async {
    final button = isIn ? 'Check in' : 'Check out';
    setState(() { _busy = true; _notice = null; _punchError = null; });
    try {
      final fix = await _readPosition(button);
      if (fix == null || !mounted) return;
      if (fix.accuracyM > _maxAccuracyM) {
        setState(() => _punchError =
            'Your location is only accurate to about ${fix.accuracyM.round()} m; it must be $_maxAccuracyM m or better. '
            'Turn on precise location (GPS), step outside or near a window, wait a few seconds and press $button again.');
        return;
      }
      final check = mapOf(await Api.post('/hr/attendance/me/geo-check', data: _fixJson(fix)));
      if (!mounted) return;
      if (check['inside'] != true) {
        await _outsidePunch(isIn, fix, check);
        return;
      }
      await _savePunch(isIn, fix, null);
    } catch (e) {
      if (mounted) setState(() => _punchError = ApiClient.describe(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _correction([Json? day]) async {
    await showCorrectionForm(context, day: day, onDone: (m) {
      if (mounted) setState(() => _notice = m);
    });
    _loadRegs();
  }

  Future<void> _cancelReg(Json r) async {
    final yes = await confirmDialog(context,
        title: 'Cancel this correction request?',
        message: '${r['request_no']} for ${fmtDate(r['attendance_date'])} will be withdrawn.',
        confirmLabel: 'Withdraw request',
        danger: true);
    if (!yes || !mounted) return;
    final ok = await runAction(context, () => Api.post('/hr/attendance/regularizations/${r['id']}/cancel', data: {}),
        success: '${r['request_no']} was cancelled.');
    if (ok) _loadRegs();
  }

  Future<void> _claimOt(Json d) async {
    final reason = await promptDialog(context,
        title: 'Claim ${hhmm(d['ot_minutes'])} h overtime',
        message: 'For ${fmtDate(d['date'])}. Your reporting manager approves it; only approved hours go to payroll.',
        label: 'What you worked on',
        confirmLabel: 'Send claim');
    if (reason == null || !mounted) return;
    if (reason.trim().length < 3) {
      showSnack(context, 'Say what the overtime was for (at least a few words) so your manager can approve it.', error: true);
      return;
    }
    try {
      final ot = mapOf(await Api.post('/hr/time-evaluation/overtime/me', data: {'work_date': d['date'], 'reason': reason.trim()}));
      if (mounted) setState(() => _notice = '${ot['request_no']} sent to your reporting manager for ${hhmm(ot['claimed_minutes'])} h overtime.');
      _loadTime();
    } catch (e) {
      if (mounted) showSnack(context, ApiClient.describe(e), error: true);
    }
  }

  Widget _todayCard() {
    final t = _today;
    if (t == null) return const LoadingView();
    final d = mapOf(t['day']);
    final shift = t['shift'] is Map ? mapOf(t['shift']) : null;
    Widget? action;
    if (t['on_leave'] == true) {
      action = const Text("You're on approved leave today.", style: TextStyle(color: Brand.muted));
    } else if (t['can_check_in'] == true && Perm.can('hr', 'me', 'create')) {
      action = FilledButton(onPressed: _busy ? null : () => _punch(true), child: Text(_busy ? 'Saving…' : 'Check in'));
    } else if (t['can_check_out'] == true && Perm.can('hr', 'me', 'edit')) {
      action = FilledButton(onPressed: _busy ? null : () => _punch(false), child: Text(_busy ? 'Saving…' : 'Check out'));
    } else if (str(d['check_out_time']).isNotEmpty) {
      action = const Text('Done for today', style: TextStyle(color: Brand.success, fontWeight: FontWeight.w600));
    }
    final late = d['late_minutes'];
    final pending = rowsOf(t['punches']).where((p) => p['status'] == 'pending').toList();
    final canPunch = t['on_leave'] != true && (t['can_check_in'] == true || t['can_check_out'] == true);
    return DetailSection('Today · ${fmtDate(t['date'])}', children: [
      Text('${_dayLabel(d)}${str(d['holiday_name']).isEmpty ? '' : ' · ${d['holiday_name']}'}',
          style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: Brand.heading)),
      const SizedBox(height: 4),
      HintText(shift != null
          ? '${shift['name']}: ${shift['start_time']}–${shift['end_time']} (${shift['grace_minutes']} min grace)'
          : 'No shift assigned — late marks are not calculated. HR sets your shift in your employee profile.'),
      const SizedBox(height: 10),
      Row(children: [
        Expanded(
          child: FieldRow('Check-in', Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(str(d['check_in_time']).isEmpty ? '--:--' : str(d['check_in_time']),
                style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
            if (late != null && str(d['check_in_time']).isNotEmpty)
              toNum(late) > 0 ? HrPill('Late by ${numTxt(late)} min', '#DC2626') : const HrPill('On time', '#16A34A'),
          ])),
        ),
        Expanded(
          child: FieldRow('Check-out', Text(str(d['check_out_time']).isEmpty ? '--:--' : str(d['check_out_time']),
              style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800))),
        ),
      ]),
      if (_punchError != null) ...[const SizedBox(height: 8), ErrorBanner(_punchError!)],
      if (action != null) ...[const SizedBox(height: 8), action],
      for (final p in pending)
        Padding(
          padding: const EdgeInsets.only(top: 8),
          child: Text(
              "${p['direction'] == 'out' ? 'Check-out' : 'Check-in'} at ${p['time']} is waiting for your reporting manager's approval "
              '(${_punchWhere(p)}). It counts once approved.',
              style: const TextStyle(fontSize: 12.5, color: Color(0xFFB45309))),
        ),
      if (canPunch) ...[
        const SizedBox(height: 8),
        const HintText("Your phone's location is read once, when you press the button. Allow location for this app when the phone asks."),
      ],
    ]);
  }

  Widget _timeSection() {
    final t = _time;
    if (t == null) return const SizedBox.shrink();
    final rules = mapOf(t['rules']);
    final tot = mapOf(t['totals']);
    final days = rowsOf(t['days']).where((d) => (str(d['status']).isNotEmpty && d['status'] != 'unmarked') || d['has_punches'] == true).toList();
    final canClaim = Perm.can('hr', 'me', 'create');
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      BlockTitle('Time evaluation & overtime',
          trailing: MonthBar(year: _tYear, month: _tMonth, onChanged: (y, m) {
            setState(() { _tYear = y; _tMonth = m; });
            _loadTime();
          })),
      padded(HintText(
          'Overtime = work beyond ${hhmm(rules['ot_daily_threshold_minutes'])} h a day or ${hhmm(rules['ot_weekly_threshold_minutes'])} h a week (Factories Act s.59), after a ${numTxt(rules['rest_interval_minutes'])}-minute rest interval. Claim it here; only approved hours go to payroll.')),
      TileGrid([
        StatTile(label: 'Worked', value: hhmm(tot['worked_minutes'])),
        StatTile(label: 'Planned', value: hhmm(tot['planned_minutes'])),
        StatTile(label: 'Short', value: '${hhmm(tot['short_minutes'])} (${numTxt(tot['short_days'])} d)'),
        StatTile(label: 'Late', value: '${numTxt(tot['late_days'])} day(s)'),
        StatTile(label: 'Early leaving', value: '${numTxt(tot['early_days'])} day(s)'),
        StatTile(label: 'OT worked', value: hhmm(tot['ot_minutes'])),
        StatTile(label: 'OT approved', value: hhmm(tot['ot_approved_minutes'])),
        StatTile(label: 'OT pending', value: hhmm(tot['ot_pending_minutes'])),
      ]),
      if (days.isEmpty) const EmptyView('No attendance this month yet.'),
      for (final d in days)
        RecordCard(
          title: '${fmtDate(d['date'])} · ${_dayLabel(d, empty: '—')}'
              '${d['day_kind'] != 'working' && d['has_punches'] == true ? ' · off-day work' : ''}',
          subtitle: '${str(d['check_in_time']).isEmpty ? '--' : d['check_in_time']} – ${str(d['check_out_time']).isEmpty ? '--' : d['check_out_time']}'
              '${d['missing_check_out'] == true ? ' · no check-out' : ''}',
          trailing: str(d['ot_status']).isEmpty
              ? null
              : HrPill('${_otLabels[str(d['ot_status'])] ?? d['ot_status']}${d['ot_status'] == 'approved' && d['ot_approved_minutes'] != null ? ' ${hhmm(d['ot_approved_minutes'])}' : ''}',
                  _otHex[str(d['ot_status'])] ?? '#64748B'),
          meta: [
            ('Planned', toNum(d['planned_minutes']) > 0 ? hhmm(d['planned_minutes']) : '—'),
            ('Worked', toNum(d['worked_minutes']) > 0 ? '${hhmm(d['worked_minutes'])}${d['has_punches'] != true ? ' (assumed)' : ''}' : '—'),
            ('Short', toNum(d['short_minutes']) > 0 ? hhmm(d['short_minutes']) : '—'),
            ('Late', toNum(d['late_minutes']) > 0 ? '${numTxt(d['late_minutes'])} min' : '—'),
            ('Early', toNum(d['early_minutes']) > 0 ? '${numTxt(d['early_minutes'])} min' : '—'),
            ('Overtime', toNum(d['ot_minutes']) > 0 ? '${hhmm(d['ot_minutes'])}${toNum(d['ot_weekly_minutes']) > 0 ? ' (48 h week)' : ''}' : '—'),
          ],
          onTap: canClaim && toNum(d['ot_minutes']) > 0 && (str(d['ot_status']).isEmpty || d['ot_status'] == 'cancelled')
              ? () => _claimOt(d)
              : null,
        ),
      if (canClaim) padded(const HintText('Tap a day with unclaimed overtime to claim it.')),
    ]);
  }

  @override
  Widget build(BuildContext context) {
    final canCreate = Perm.can('hr', 'me', 'create');
    final todayIso0 = str(_today?['date']);
    return RefreshIndicator(
      onRefresh: _loadAll,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 88),
        children: [
          PageHeader('My Attendance',
              subtitle: 'Check in and out, see your month, and ask for a correction if a day is wrong.',
              actions: [if (canCreate) headerButton('Request correction', () => _correction(), primary: false)]),
          if (_error != null) padded(ErrorBanner(ApiClient.describe(_error!))),
          if (_notice != null) padded(NoticeBanner(_notice!)),
          _todayCard(),
          Center(
            child: MonthBar(year: _year, month: _month, onChanged: (y, m) {
              setState(() { _year = y; _month = m; _monthData = null; });
              _loadMonth();
            }),
          ),
          padded(AttendanceLegend(counts: _monthData == null ? null : mapOf(_monthData!['counts']))),
          if (_monthData == null)
            const LoadingView()
          else
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              child: AttendanceCalendar(
                year: _year,
                month: _month,
                days: rowsOf(_monthData!['days']),
                onDayTap: (d) {
                  if (canCreate && str(d['date']).compareTo(todayIso0) <= 0 && d['source'] != 'leave') _correction(d);
                },
              ),
            ),
          padded(const Padding(padding: EdgeInsets.only(top: 6), child: HintText('Tap a past day to ask for a correction.'))),
          const BlockTitle('My correction requests'),
          if (_regs.isEmpty)
            padded(const HintText('No correction requests yet — tap a past day in the calendar above, or use Request correction.')),
          for (final r in _regs)
            RecordCard(
              code: str(r['request_no']),
              title: '${fmtDate(r['attendance_date'])} → ${attLabels[str(r['requested_status'])] ?? r['requested_status']}',
              subtitle: str(r['reason']),
              trailing: statusPill(r['status'], requestStatusLabels, requestStatusHex),
              meta: [
                ('Times', '${str(r['check_in_time']).isEmpty ? '--' : r['check_in_time']} – ${str(r['check_out_time']).isEmpty ? '--' : r['check_out_time']}'),
                if (str(r['decision_remarks']).isNotEmpty) ('Decision', '“${r['decision_remarks']}”'),
              ],
              onTap: r['can_cancel'] == true ? () => _cancelReg(r) : null,
            ),
          _timeSection(),
        ],
      ),
    );
  }
}