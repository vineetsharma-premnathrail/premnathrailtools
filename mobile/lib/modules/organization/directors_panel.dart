import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/files.dart';
import '../../ui/form.dart';
import '../../ui/perms.dart';
import '../../ui/widgets.dart';
import 'info_edit.dart';
import 'org_common.dart';

// Portal: components/organization/CompanyPartnersPanel.tsx (Organization ›
// Info › Directors). The flag stays is_partner; users see "Directors"
// (2026-12-02). Each Director may hold a signature image and the company one
// stamp image - both printed on every page of a PO the Director approves.

const _red = Color(0xFFB91C1C);

Future<Uint8List?> _image(String path) async {
  try {
    final r = await Api.dio.get<List<int>>(path, options: Options(responseType: ResponseType.bytes));
    final b = r.data;
    return b == null || b.isEmpty ? null : Uint8List.fromList(b);
  } on DioException catch (e) {
    final s = e.response?.statusCode;
    if (s == 404 || s == 403) return null;
    rethrow;
  }
}

/// Picks a PNG / JPG (up to 2 MB). Null when the user stopped.
Future<MultipartFile?> _pickImage(BuildContext context) async {
  final f = await Files.pickFile(extensions: ['png', 'jpg', 'jpeg']);
  if (f == null) return null;
  if (f.length > 2 * 1024 * 1024) {
    if (context.mounted) {
      showMessage(context, 'Image too large', '${f.filename} is ${(f.length / 1024 / 1024).toStringAsFixed(1)} MB; the image can be at most 2 MB. '
          'Crop it or save it at a lower resolution.', danger: true);
    }
    return null;
  }
  return f;
}

/// Directors in hierarchy order with their depth.
List<(Json, int)> _treeOrder(List<Json> partners) {
  final ids = {for (final p in partners) asInt(p['id'])};
  final kids = <int?, List<Json>>{};
  for (final p in partners) {
    final rt = asInt(p['reports_to_id']);
    final parent = rt != null && ids.contains(rt) ? rt : null;
    (kids[parent] ??= []).add(p);
  }
  final out = <(Json, int)>[];
  final seen = <int?>{};
  void walk(int? parent, int depth) {
    for (final p in kids[parent] ?? const <Json>[]) {
      final id = asInt(p['id']);
      if (seen.contains(id)) continue;
      seen.add(id);
      out.add((p, depth));
      walk(id, depth + 1);
    }
  }

  walk(null, 0);
  for (final p in partners) {
    if (!seen.contains(asInt(p['id']))) out.add((p, 0));
  }
  return out;
}

class DirectorsPanel extends StatefulWidget {
  const DirectorsPanel({super.key, required this.partners, this.error, required this.reload});
  final List<Json> partners;
  final String? error;
  final VoidCallback reload;

  @override
  State<DirectorsPanel> createState() => _DirectorsPanelState();
}

class _DirectorsPanelState extends State<DirectorsPanel> {
  late List<Json> _partners = widget.partners;
  final _sig = <int, Uint8List>{};
  Uint8List? _stamp;
  bool _stampLoaded = false;
  String? _stampError;
  bool _busy = false;

  bool get _canEdit => Perm.canFeature('organization', 'info', 'partners', 'edit');

  @override
  void initState() {
    super.initState();
    if (_canEdit) {
      _loadStamp();
      _loadSignatures();
    }
  }

  Future<void> _loadStamp() async {
    try {
      final info = jsonMap(await Api.get('/organization/company/stamp/info'));
      final img = info['has_stamp'] == true ? await _image('/organization/company/stamp') : null;
      if (mounted) setState(() { _stamp = img; _stampLoaded = true; _stampError = null; });
    } catch (e) {
      if (mounted) {
        final s = e is DioException ? e.response?.statusCode : null;
        setState(() {
          _stampLoaded = true;
          if (s != 404 && s != 403) _stampError = 'Could not load the company stamp: ${ApiClient.describe(e)}';
        });
      }
    }
  }

  Future<void> _loadSignatures() async {
    for (final p in _partners.where((p) => p['has_signature'] == true)) {
      final id = asInt(p['id']) ?? 0;
      try {
        final img = await _image('/organization/company/partners/$id/signature');
        if (img != null && mounted) setState(() => _sig[id] = img);
      } catch (_) {}
    }
  }

  Future<void> _run(Future<void> Function() f, {String? success}) async {
    setState(() => _busy = true);
    try {
      await f();
      if (mounted && success != null) showSnack(context, success);
    } catch (e) {
      if (mounted) showMessage(context, 'Action failed', ApiClient.describe(e), danger: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _uploadStamp() async {
    final f = await _pickImage(context);
    if (f == null || !mounted) return;
    await _run(() async {
      await Api.put('/organization/company/stamp', data: FormData.fromMap({'file': f}));
      await _loadStamp();
    }, success: 'Company stamp saved.');
  }

  Future<void> _removeStamp() async {
    final ok = await confirmDialog(context,
        title: 'Remove the company stamp?',
        message: 'Purchase orders approved from now on will be printed without the stamp until a new one is added.',
        confirmLabel: 'Remove stamp',
        danger: true);
    if (!ok || !mounted) return;
    await _run(() async {
      await Api.delete('/organization/company/stamp');
      if (mounted) setState(() => _stamp = null);
    }, success: 'Company stamp removed.');
  }

  Future<void> _uploadSignature(Json p) async {
    final f = await _pickImage(context);
    if (f == null || !mounted) return;
    final id = asInt(p['id']) ?? 0;
    await _run(() async {
      final rows = jsonList(await Api.put('/organization/company/partners/$id/signature', data: FormData.fromMap({'file': f})));
      if (mounted) setState(() { _partners = rows; _sig.remove(id); });
      await _loadSignatures();
    }, success: "${p['name']}'s signature saved.");
  }

  Future<void> _removeSignature(Json p) async {
    final ok = await confirmDialog(context,
        title: "Remove ${p['name']}'s signature?",
        message: 'Purchase orders this Director approves will go out without a signature until a new one is added.',
        confirmLabel: 'Remove signature',
        danger: true);
    if (!ok || !mounted) return;
    final id = asInt(p['id']) ?? 0;
    await _run(() async {
      final rows = jsonList(await Api.delete('/organization/company/partners/$id/signature'));
      if (mounted) setState(() { _partners = rows; _sig.remove(id); });
    }, success: 'Signature removed.');
  }

  Future<void> _hierarchy() async {
    final draft = <int, int?>{for (final p in _partners) asInt(p['id']) ?? 0: asInt(p['reports_to_id'])};
    List<Json>? saved;
    final ok = await showFormSheet(
      context,
      title: 'Director hierarchy',
      saveLabel: 'Save',
      builder: (ctx, setS) => [
        const Text('Who each Director reports to. Shown here and on the HR org chart.',
            style: TextStyle(fontSize: 12.5, color: Brand.muted)),
        for (final p in _partners)
          AppSelect<int>(
            label: '${p['name']} reports to',
            value: draft[asInt(p['id'])],
            options: [
              for (final o in _partners)
                if (asInt(o['id']) != asInt(p['id'])) Option(asInt(o['id']) ?? 0, str(o['name'])),
            ],
            onChanged: (o) => setS(() => draft[asInt(p['id']) ?? 0] = o?.value),
          ),
        const Text('Leave a Director empty for Top level. This sets the reporting line only. Any one Director can still give '
            'the final approval on purchase orders.', style: TextStyle(fontSize: 12.5, color: Brand.muted)),
      ],
      onSave: () async {
        saved = jsonList(await Api.put('/organization/company/partners/hierarchy', data: {
          'lines': [for (final e in draft.entries) {'user_id': e.key, 'reports_to_id': e.value}],
        }));
      },
    );
    if (ok && saved != null && mounted) setState(() => _partners = saved!);
  }

  Widget _imageBox(Uint8List bytes, double h, double w) => Container(
        height: h,
        constraints: BoxConstraints(maxWidth: w),
        padding: const EdgeInsets.all(4),
        decoration: BoxDecoration(color: Colors.white, border: Border.all(color: Brand.border), borderRadius: BorderRadius.circular(8)),
        child: Image.memory(bytes, fit: BoxFit.contain),
      );

  @override
  Widget build(BuildContext context) {
    final mayEdit = _canEdit;
    final partners = _partners;
    final names = {for (final p in partners) asInt(p['id']): str(p['name'])};
    return DetailSection('Directors', children: [
      const Text(
        "Directors are the company's top approval level: final approvers on purchase orders, escalation contacts for overdue PM "
        'milestones, and the default signatory on letters and certificates. A Director\'s signature is printed, together with the '
        'company stamp, on every page of the purchase orders they give the final approval to.',
        style: TextStyle(fontSize: 12.5, color: Brand.muted, height: 1.4),
      ),
      if (mayEdit) ...[
        const SizedBox(height: 10),
        Wrap(spacing: 8, runSpacing: 8, children: [
          PillButton(partners.isEmpty ? 'Add directors' : 'Manage directors', icon: Icons.group_outlined, onPressed: _busy
              ? null
              : () async {
                  if (await editPartners(context, partners)) widget.reload();
                }),
          if (partners.length > 1) PillButton('Set hierarchy', icon: Icons.account_tree_outlined, onPressed: _busy ? null : _hierarchy),
        ]),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(border: Border.all(color: Brand.border), borderRadius: BorderRadius.circular(12)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Company stamp', style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: Brand.heading)),
            const Text("Printed with the approving Director's signature on every page of an approved PO.",
                style: TextStyle(fontSize: 12.5, color: Brand.muted)),
            const SizedBox(height: 8),
            if (!_stampLoaded)
              const Text('Loading…', style: TextStyle(fontSize: 12, color: Brand.muted))
            else if (_stamp != null)
              _imageBox(_stamp!, 64, 180)
            else
              const Text('No stamp yet', style: TextStyle(fontSize: 12, color: Brand.muted)),
            if (_stampError != null) Text(_stampError!, style: const TextStyle(fontSize: 12.5, color: _red)),
            const SizedBox(height: 8),
            Wrap(spacing: 8, runSpacing: 8, children: [
              PillButton(_stamp != null ? 'Replace stamp' : 'Add stamp', icon: Icons.upload_outlined, onPressed: _busy ? null : _uploadStamp),
              if (_stamp != null) PillButton('Remove', icon: Icons.delete_outline, danger: true, onPressed: _busy ? null : _removeStamp),
            ]),
            const SizedBox(height: 4),
            const Text('PNG or JPG on white paper, up to 2 MB. The white background is removed automatically.',
                style: TextStyle(fontSize: 11.5, color: Brand.muted)),
          ]),
        ),
      ],
      const SizedBox(height: 10),
      if (widget.error != null)
        ErrorBanner(widget.error!)
      else if (partners.isEmpty)
        Text('No directors set yet${mayEdit ? ' — use “Add directors” to pick them from the user list.' : '.'}',
            style: const TextStyle(fontSize: 13, color: Brand.muted))
      else
        for (final (p, depth) in _treeOrder(partners))
          Container(
            padding: EdgeInsets.fromLTRB(depth * 16.0, 10, 0, 10),
            decoration: const BoxDecoration(border: Border(top: BorderSide(color: Brand.border))),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                if (depth > 0) const Padding(padding: EdgeInsets.only(right: 6), child: Text('↳', style: TextStyle(color: Brand.muted))),
                Flexible(
                  child: Text(str(p['name']), style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: Brand.heading)),
                ),
                if (p['is_active'] == false) ...[const SizedBox(width: 8), const StatusBadge('Inactive', color: _red)],
              ]),
              if (depth > 0 && (names[asInt(p['reports_to_id'])] ?? '').isNotEmpty)
                Text('reports to ${names[asInt(p['reports_to_id'])]}', style: const TextStyle(fontSize: 12, color: Brand.muted)),
              Text([p['designation'], p['email']].map(str).where((s) => s.isNotEmpty).join(' · '),
                  style: const TextStyle(fontSize: 12.5, color: Brand.muted)),
              const SizedBox(height: 6),
              Wrap(spacing: 8, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
                if (p['has_signature'] == true)
                  _sig[asInt(p['id'])] != null
                      ? _imageBox(_sig[asInt(p['id'])]!, 36, 140)
                      : const StatusBadge('Signature saved', color: Color(0xFF15803D))
                else
                  const Text('No signature', style: TextStyle(fontSize: 12, color: Brand.muted)),
                if (mayEdit && p['is_active'] != false)
                  PillButton(p['has_signature'] == true ? 'Replace signature' : 'Add signature',
                      icon: Icons.draw_outlined, onPressed: _busy ? null : () => _uploadSignature(p)),
                if (mayEdit && p['has_signature'] == true)
                  PillButton('Remove', icon: Icons.delete_outline, danger: true, onPressed: _busy ? null : () => _removeSignature(p)),
              ]),
            ]),
          ),
    ]);
  }
}
