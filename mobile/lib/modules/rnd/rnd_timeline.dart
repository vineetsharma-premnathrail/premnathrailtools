import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'rnd_common.dart';

/// Timeline of an R&D requirement or Prototype / Research project - read only,
/// newest first, grouped by day with search and type chips (portal:
/// RndProjectHistory).
class RndTimeline extends StatefulWidget {
  const RndTimeline({super.key, required this.path, this.errorPrefix});

  /// GET endpoint of the history list.
  final String path;
  final String? errorPrefix;

  static const kinds = <String, (String, String)>{
    'milestone': ('Milestone', '#2563EB'),
    'task': ('Task', '#7C3AED'),
    'project': ('Project', '#78716c'),
    'requirement': ('Requirement', '#78716c'),
    'revision': ('Revision', '#2563EB'),
    'review': ('Review', '#16A34A'),
    'response': ('Response', '#0D9488'),
    'offer': ('Technical Offer', '#D97706'),
    'document': ('Document', '#475569'),
  };

  @override
  State<RndTimeline> createState() => _RndTimelineState();
}

class _RndTimelineState extends State<RndTimeline> {
  String _search = '';
  String? _kind;

  (String, String) _meta(String kind) => RndTimeline.kinds[kind] ?? (humanize(kind), '#78716c');

  String _dayLabel(String day) {
    if (day.isEmpty) return 'Undated';
    final today = todayIso();
    final yesterday = apiDate(DateTime.now().subtract(const Duration(days: 1)));
    if (day == today) return 'Today';
    if (day == yesterday) return 'Yesterday';
    return fmtDate(day);
  }

  @override
  Widget build(BuildContext context) {
    return ApiLoader<List<Json>>(
      load: () async => jsonList(await Api.get(widget.path)),
      builder: (ctx, entries, reload) {
        if (entries.isEmpty) {
          return ListView(children: const [EmptyView('Nothing on the timeline yet.', icon: Icons.history_rounded)]);
        }
        final sorted = [...entries]
          ..sort((a, b) => (str(b, 'performed_at') ?? '').compareTo(str(a, 'performed_at') ?? ''));
        final kindsPresent = <String>{for (final e in sorted) str(e, 'kind') ?? ''}..remove('');
        final q = _search.trim().toLowerCase();
        final shown = sorted.where((e) {
          if (_kind != null && e['kind'] != _kind) return false;
          if (q.isEmpty) return true;
          return [e['summary'], e['performed_by'], _meta(str(e, 'kind') ?? '').$1]
              .any((v) => (v ?? '').toString().toLowerCase().contains(q));
        }).toList();
        final children = <Widget>[
          Padding(
            padding: const EdgeInsets.only(top: 12, bottom: 4),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 520),
              child: SearchField(hint: 'Search the timeline…', onChanged: (v) => setState(() => _search = v)),
            ),
          ),
          if (kindsPresent.length > 1)
            ChipBar(
              children: [
                CountChip('All', sorted.length, selected: _kind == null, onTap: () => setState(() => _kind = null)),
                for (final k in kindsPresent.toList()..sort())
                  CountChip(
                    _meta(k).$1,
                    sorted.where((e) => e['kind'] == k).length,
                    selected: _kind == k,
                    color: hexColor(_meta(k).$2),
                    onTap: () => setState(() => _kind = _kind == k ? null : k),
                  ),
              ],
            ),
          if (shown.isEmpty)
            const EmptyView('Nothing matches — clear the search or pick another type.', icon: Icons.search_off_rounded),
        ];
        String? lastDay;
        for (final e in shown) {
          final local = parseDate(e['performed_at']);
          final day = local == null ? '' : apiDate(local);
          if (day != lastDay) {
            lastDay = day;
            children.add(Padding(padding: const EdgeInsets.only(top: 12, bottom: 6), child: Caps(_dayLabel(day))));
          }
          children.add(_entry(e));
        }
        return ListView(padding: const EdgeInsets.only(bottom: 24), children: children);
      },
    );
  }

  Widget _entry(Json e) {
    final k = _meta(str(e, 'kind') ?? '');
    final at = fmtDateTime(e['performed_at']);
    final time = at.contains(', ') ? at.split(', ').last : '';
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: Brand.border),
        ),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      str(e, 'performed_by') ?? 'System',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Brand.heading),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Pill(k.$1, hexColor(k.$2)),
                  if (time.isNotEmpty) ...[
                    const SizedBox(width: 8),
                    Text(time, style: const TextStyle(fontSize: 11.5, color: Brand.muted)),
                  ],
                ],
              ),
              const SizedBox(height: 6),
              Text(str(e, 'summary') ?? '', style: const TextStyle(fontSize: 13, color: Brand.body)),
            ],
          ),
        ),
      ),
    );
  }
}
