import 'dart:async';

import 'package:flutter/material.dart';
import 'dart:io' show Platform;

import 'package:geolocator/geolocator.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/app_frame.dart';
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
typedef _Fix = ({double latitude, double longitude, double accuracyM, bool isMocked});

// is_mocked: Android says a fake-location app gave the position; the server refuses those punches.
Json _fixJson(_Fix f) =>
    {'latitude': f.latitude, 'longitude': f.longitude, 'accuracy_m': f.accuracyM, 'is_mocked': f.isMocked};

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

const _punchStatus = {
  'verified': ('Counts', '#16A34A'),
  'pending': ('Waiting for manager', '#F59E0B'),
  'rejected': ('Rejected — does not count', '#DC2626'),
};
const _sourceLabels = {'biometric': 'Machine', 'gps': 'Phone', 'manual': 'Entered by HR'};

String _hoursText(Object? minutes) {
  if (minutes == null) return '—';
  final m = toNum(minutes).round();
  return '${m ~/ 60}h ${(m % 60).toString().padLeft(2, '0')}m';
}

/// My Attendance › day view (portal "Attendance · date" sheet): status,
/// every punch with where and whether it counts, and correction requests.
class MyAttendanceDayScreen extends StatelessWidget {
  const MyAttendanceDayScreen({super.key, required this.date, required this.todayIso, this.employeeCode, this.onCorrection});
  final String date;
  final String todayIso;

  /// Employee ID from the month payload (machine User ID must match it).
  final String? employeeCode;

  /// Opens the correction form for this day (null = not allowed).
  final void Function(Json day)? onCorrection;

  @override
  Widget build(BuildContext context) {
    return ApiLoader<Json>(
      load: () async => mapOf(await Api.get('/hr/attendance/me/day', query: {'date': date})),
      builder: (ctx, data, reload) {
        final d = mapOf(data['day']);
        final shift = data['shift'] is Map ? mapOf(data['shift']) : null;
        final punches = rowsOf(data['punches']);
        final regs = rowsOf(data['regularizations']);
        final past = date.compareTo(todayIso) <= 0;
        final canCorrect = onCorrection != null && data['can_request_correction'] == true && past;
        final label = d['leave_pending'] == true
            ? 'Absent (leave pending)'
            : (str(d['status']).isEmpty ? 'Upcoming' : labelOf(attLabels, d['status']));
        final body = ListView(padding: const EdgeInsets.only(bottom: 24), children: [
          padded(HintText(shift != null
              ? '${shift['name']}: ${shift['start_time']}–${shift['end_time']} (${shift['grace_minutes']} min grace)'
              : 'No shift on this day')),
          DetailSection('Day', children: [
            FieldRow('Status', '$label${str(d['holiday_name']).isEmpty ? '' : ' · ${d['holiday_name']}'}'),
            Row(children: [
              Expanded(
                child: FieldRow('Check-in',
                    '${str(d['check_in_time']).isEmpty ? '--:--' : d['check_in_time']}${toNum(d['late_minutes']) > 0 ? ' · late ${numTxt(d['late_minutes'])} min' : ''}'),
              ),
              Expanded(child: FieldRow('Check-out', str(d['check_out_time']).isEmpty ? '--:--' : str(d['check_out_time']))),
            ]),
            FieldRow('Worked', _hoursText(data['worked_minutes'])),
            if (d['leave_pending'] == true)
              const Padding(
                padding: EdgeInsets.only(top: 6),
                child: Text('Your leave request for this day is still waiting for approval, so the day counts as absent until it is approved.',
                    style: TextStyle(fontSize: 12.5, color: Color(0xFFB45309))),
              ),
            if (str(d['remarks']).isNotEmpty) Padding(padding: const EdgeInsets.only(top: 6), child: HintText(str(d['remarks']))),
          ]),
          DetailSection('Punches${punches.isEmpty ? '' : ' (${punches.length})'}', children: [
            if (punches.isEmpty) ...[
              const Text('No punches on this day.', style: TextStyle(fontSize: 13, color: Brand.muted)),
              if (past)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: HintText("Punched on the biometric machine but nothing shows? The machine's User ID for you must be exactly your Employee ID"
                      '${(employeeCode ?? '').isNotEmpty ? ' ($employeeCode)' : ' (none is set on your employee record yet)'}. '
                      'Ask HR to match them; your punches are kept and appear here once they do.'),
                ),
            ],
            for (final p in punches) _punchRow(ctx, p),
          ]),
          if (regs.isNotEmpty)
            DetailSection('Correction requests', children: [
              for (final r in regs)
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
                      Text(str(r['request_no']), style: const TextStyle(fontWeight: FontWeight.w700)),
                      statusPill(r['status'], requestStatusLabels, requestStatusHex),
                    ]),
                    Text('Asked for ${labelOf(attLabels, r['requested_status'])} '
                        '(${str(r['check_in_time']).isEmpty ? '--' : r['check_in_time']} – ${str(r['check_out_time']).isEmpty ? '--' : r['check_out_time']})',
                        style: const TextStyle(fontSize: 13)),
                    if (str(r['decision_remarks']).isNotEmpty) HintText('“${r['decision_remarks']}”'),
                  ]),
                ),
            ]),
        ]);
        return SubPage(
          title: 'Attendance · ${fmtDate(date)}',
          body: body,
          bottom: canCorrect
              ? FilledButton.icon(
                  onPressed: () {
                    Navigator.pop(ctx);
                    onCorrection!(d);
                  },
                  icon: const Icon(Icons.edit_outlined, size: 18),
                  label: const Text('Request correction'),
                )
              : null,
        );
      },
    );
  }

  Widget _punchRow(BuildContext context, Json p) {
    final st = _punchStatus[str(p['status'])] ?? _punchStatus['verified']!;
    final dir = p['direction'] == 'in' ? 'In' : p['direction'] == 'out' ? 'Out' : '—';
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(border: Border.all(color: Brand.border), borderRadius: BorderRadius.circular(10)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Text(str(p['time']), style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
          const SizedBox(width: 8),
          Expanded(child: Text('$dir · ${_sourceLabels[str(p['source'])] ?? str(p['source'])}', style: const TextStyle(fontSize: 13))),
          HrPill(st.$1, st.$2),
        ]),
        const SizedBox(height: 4),
        Text(_punchWhere(p), style: const TextStyle(fontSize: 12.5, color: Brand.muted)),
        if (str(p['reason']).isNotEmpty) HintText('Reason: ${p['reason']}'),
        if (str(p['map_url']).isNotEmpty)
          Align(
            alignment: Alignment.centerLeft,
            child: LinkAction('See on map', () async {
              try {
                await Files.openUrl(str(p['map_url']));
              } catch (_) {
                if (context.mounted) showMessage(context, 'Map not opened', 'The map could not be opened - no maps app or browser on this phone handles the link.', danger: true);
              }
            }),
          ),
      ]),
    );
  }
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

  /// Windows app: the PC's location from Windows' own Location service (most
  /// laptops have no GPS, so it is a Wi-Fi estimate, often 50-500 m; a fix
  /// outside every punch location goes to the reporting manager as usual).
  Future<_Fix?> _readPositionWindows(String button) async {
    Future<bool> openSettings(String title, String message) async {
      if (!mounted) return false;
      final open = await confirmDialog(context, title: title, message: message, confirmLabel: 'Open location settings');
      if (open) await Geolocator.openLocationSettings();
      return false;
    }

    if (!await Geolocator.isLocationServiceEnabled()) {
      await openSettings('Turn on location',
          'Location is turned off in Windows, so attendance cannot be marked. In Settings › Privacy & security › '
              'Location turn on "Location services" and "Let desktop apps access your location", then press $button again.');
      return null;
    }
    var perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) perm = await Geolocator.requestPermission();
    if (perm == LocationPermission.denied || perm == LocationPermission.deniedForever) {
      await openSettings('Allow location for desktop apps',
          'Windows does not let desktop apps read the location, so attendance cannot be marked. In Settings › Privacy & '
              'security › Location turn on "Let desktop apps access your location", then press $button again.');
      return null;
    }
    Position pos;
    try {
      pos = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 25)),
      );
    } on TimeoutException {
      throw 'Windows took too long to find the location of this PC. Turn on Wi-Fi (it is used to find the location even '
          'when you are on a cable), wait a moment and press $button again - or check in from your phone.';
    } catch (_) {
      throw 'Windows could not find the location of this PC. Turn on Wi-Fi and Location in Windows Settings › Privacy & '
          'security › Location and press $button again - or check in from your phone.';
    }
    return (
        latitude: pos.latitude,
        longitude: pos.longitude,
        accuracyM: (pos.accuracy * 10).round() / 10,
        isMocked: pos.isMocked);
  }

  /// Reads the phone's position once (fresh GPS fix, high accuracy, 20 s).
  /// Null when the employee stopped (Cancel, or went to Settings) - that is
  /// not an error. Throws a plain-English String when the position can't be read.
  Future<_Fix?> _readPosition(String button) async {
    if (Platform.isWindows) return _readPositionWindows(button);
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
    Position pos;
    try {
      pos = await _position(high: true);
    } on LocationServiceDisabledException {
      throw "Your phone's location was turned off. Turn on Location and press $button again.";
    } on PermissionDeniedException {
      throw 'Location is not allowed for this app, so attendance cannot be marked. Allow location for Premnath ERP '
          'in Settings › Apps and press $button again.';
    } catch (first) {
      // GPS gave no fix: one more try with Wi-Fi / mobile-network location (portal c3ab2fbf).
      try {
        pos = await _position(high: false);
      } catch (second) {
        if (first is TimeoutException || second is TimeoutException) {
          throw 'Your phone took too long to find its location. Turn on location (GPS), step near a window or outside, '
              'and press $button again.';
        }
        throw "Your phone could not find its location. Turn on Location (GPS) in the phone's quick settings, turn on Wi-Fi "
            '(it helps find the location even when not connected), and allow precise location for this app; then press $button again.';
      }
    }
    return (
        latitude: pos.latitude,
        longitude: pos.longitude,
        accuracyM: (pos.accuracy * 10).round() / 10,
        isMocked: pos.isMocked);
  }

  /// One position reading: GPS (high accuracy, 20 s) or network location (15 s).
  Future<Position> _position({required bool high}) => Geolocator.getCurrentPosition(
        locationSettings: AndroidSettings(
          accuracy: high ? LocationAccuracy.high : LocationAccuracy.low,
          timeLimit: Duration(seconds: high ? 20 : 15),
        ),
      );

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
                if (ctx.mounted) showMessage(ctx, 'Map not opened', 'The map could not be opened - no maps app or browser on this phone handles the link.', danger: true);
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
      showMessage(context, 'Reason needed', 'Say what the overtime was for (at least a few words) so your manager can approve it.', danger: true);
      return;
    }
    try {
      final ot = mapOf(await Api.post('/hr/time-evaluation/overtime/me', data: {'work_date': d['date'], 'reason': reason.trim()}));
      if (mounted) setState(() => _notice = '${ot['request_no']} sent to your reporting manager for ${hhmm(ot['claimed_minutes'])} h overtime.');
      _loadTime();
    } catch (e) {
      if (mounted) showMessage(context, 'Overtime claim not sent', ApiClient.describe(e), danger: true);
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
      if (canClaim) padded(HintText('$tapWord a day with unclaimed overtime to claim it.')),
    ]);
  }

  @override
  Widget build(BuildContext context) {
    final canCreate = Perm.can('hr', 'me', 'create');
    final todayIso0 = str(_today?['date']);
    // No HR record attached to this account: the server's message (what to
    // ask HR) is the page's empty state, not an error.
    final noRecord = noHrRecordText(_error);
    if (noRecord != null) {
      return RefreshIndicator(
        onRefresh: () async {
          setState(() => _error = null);
          await _loadAll();
        },
        child: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
          const PageHeader('My Attendance', subtitle: 'Check in and out, see your month, and ask for a correction if a day is wrong.'),
          EmptyView(noRecord, title: 'No HR employee record'),
        ]),
      );
    }
    return RefreshIndicator(
      onRefresh: _loadAll,
      child: ListView(
        padding: const EdgeInsets.only(bottom: 24),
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
              padding: EdgeInsets.zero,
              child: AttendanceCalendar(
                year: _year,
                month: _month,
                days: rowsOf(_monthData!['days']),
                onDayTap: (d) => openScreen(
                  context,
                  MyAttendanceDayScreen(
                    date: str(d['date']),
                    todayIso: todayIso0.isEmpty ? todayIso() : todayIso0,
                    employeeCode: textOrNull(str(_monthData?['employee_code'])),
                    onCorrection: canCreate ? (day) => _correction(day) : null,
                  ),
                ),
              ),
            ),
          padded(Padding(
              padding: const EdgeInsets.only(top: 6),
              child: HintText('$tapWord a day to see its punches and details; past days can be corrected from there.'))),
          const BlockTitle('My correction requests'),
          if (_regs.isEmpty)
            padded(HintText('No correction requests yet — ${tapWord.toLowerCase()} a past day in the calendar above, or use Request correction.')),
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