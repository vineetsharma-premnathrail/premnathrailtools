import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import 'crm_common.dart';

/// Why a requirement is sent to R&D again (portal: CHANGE_REASON_LABEL).
const changeReasonLabels = {
  'customer_changed': 'Customer changed requirement',
  'bd_correction': "Correction of BD's mistake",
  'other': 'Other',
};

/// Null when the reason (and its note for "Other") is complete, else the message to show.
String? changeReasonError(String? reason, String note) {
  if (reason == null || reason.isEmpty) {
    return "Pick why the requirement is being sent again — Customer changed requirement, Correction of BD's mistake "
        'or Other. R&D sees it with the new revision.';
  }
  if (reason == 'other' && note.trim().length < 10) {
    return 'You picked Other — write the reason in the note (at least 10 characters) so R&D understands why it was sent again.';
  }
  return null;
}

/// Reason select + note: same fields in the change sheet and the re-send sheet.
List<Widget> changeReasonFields({
  required String? reason,
  required TextEditingController note,
  required ValueChanged<String?> onReason,
}) =>
    [
      AppSelect<String>(
        label: 'Reason',
        required: true,
        value: reason,
        options: [for (final e in changeReasonLabels.entries) Option(e.key, e.value)],
        onChanged: (o) => onReason(o?.value),
      ),
      AppTextField(
        label: reason == 'other' ? 'Note' : 'Note (optional)',
        required: reason == 'other',
        controller: note,
        maxLines: 3,
        hint: reason == 'other' ? 'Why is the requirement being sent again?' : 'Anything R&D should know about this change',
      ),
    ];

/// The Customer Requirement was sent to R&D (Sent to R&D locks it in Edit): it is the record's
/// requirement-movement list holds an R&D request that was not taken back.
bool requirementLockedBySend(List<Json>? moves, Object? sentAt) {
  if (moves != null) {
    return moves.any((m) => m['rnd_request'] is Map && (m['rnd_request'] as Map)['status'] != 'withdrawn');
  }
  return sentAt != null;
}

String _norm(Object? s) => str(s).trim();

/// "Change requirement" (portal: ChangeRequirementSheet): a Customer Requirement already sent to
/// R&D changes only here - old text next to the new text, then either a new revision for R&D
/// (reason + due date) or a typo fix in the same revision (only while R&D has not accepted it).
/// True when saved.
Future<bool> showChangeRequirement(BuildContext context, {required Json inquiry, required String? latestStatus}) async {
  final items = jsonList(inquiry['additional_items']);
  final canCorrect = latestStatus == 'submitted';
  var mode = 'revision';
  final spec = TextEditingController(text: str(inquiry['product_spec']));
  final itemSpecs = [for (final it in items) TextEditingController(text: str(it['product_spec']))];
  String? reason;
  final note = TextEditingController();
  DateTime? due;
  final remarks = TextEditingController();
  final selected = <int>{};
  List<Json> clientDocs = const [];
  if (CrmPerm.it('documents', 'view')) {
    try {
      final docs = (await Api.list('/crm/documents', query: {'related_module': 'inquiry', 'related_id': inquiry['id']})).rows;
      clientDocs = docs.where((d) => d['folder_type'] == 'client').toList();
    } catch (_) {}
  }
  if (!context.mounted) return false;

  bool mainChanged() => _norm(spec.text) != _norm(inquiry['product_spec']);
  bool itemChanged(int i) => _norm(itemSpecs[i].text) != _norm(items[i]['product_spec']);

  Widget block(String label, Object? product, String oldText, TextEditingController ctrl, bool changed, StateSetter setS) =>
      Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: const Color(0x05000000),
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: changed ? const Color(0xFFF59E0B) : Brand.border),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(str(product).isEmpty ? label : '$label: ${str(product)}',
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Brand.heading)),
          const SizedBox(height: 8),
          const Text('Now sent to R&D', style: TextStyle(fontSize: 11.5, color: Brand.muted)),
          const SizedBox(height: 3),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: const Color(0xFFF1F5F9), borderRadius: BorderRadius.circular(8)),
            child: Text(oldText.isEmpty ? 'Not provided' : oldText, style: const TextStyle(fontSize: 13, color: Brand.body)),
          ),
          const SizedBox(height: 10),
          AppTextField(label: 'New Customer Requirement', controller: ctrl, maxLines: 4, onChanged: (_) => setS(() {})),
          if (changed) const Note('Changed — R&D sees the old and the new text.', color: Color(0xFFB45309), padding: EdgeInsets.only(top: 4)),
        ]),
      );

  return showFormSheet(
    context,
    title: 'Change requirement',
    saveLabel: 'Save',
    builder: (ctx, setS) {
      final isRevision = mode == 'revision';
      return [
        Note('${str(inquiry['universal_id'])} · already sent to R&D — the change is recorded and R&D is told.'),
        ChoicePills<String>(
          label: 'Type of change',
          options: const [Option('revision', 'New revision for R&D'), Option('correction', 'Fix a typo (same revision)')],
          value: mode,
          // A typo fix only while R&D has not accepted the latest revision (note below).
          onChanged: (v) {
            if (v == 'correction' && !canCorrect) return;
            setS(() => mode = v);
          },
        ),
        Note(isRevision
            ? 'R&D gets the new text as the next revision (R1, R2, …) with your reason and a new due date, and reviews it again.'
            : 'The text is corrected inside the current revision — no new revision and no new due date. R&D is told it was corrected before they accepted it.'),
        if (!canCorrect)
          const Note('A typo fix is possible only while R&D has not accepted the latest revision — send a new revision instead.'),
        const FormSection('Customer Requirement'),
        block('Product', inquiry['product'], str(inquiry['product_spec']), spec, mainChanged(), setS),
        for (var i = 0; i < items.length; i++)
          block('Additional product ${i + 1}', items[i]['product'], str(items[i]['product_spec']), itemSpecs[i], itemChanged(i), setS),
        if (isRevision) ...[
          const FormSection('Why'),
          ...changeReasonFields(reason: reason, note: note, onReason: (r) => setS(() => reason = r)),
          const FormSection('Response'),
          DateField(
            label: 'R&D due date',
            required: true,
            value: due,
            firstDate: DateTime.now().subtract(const Duration(days: 1)),
            onChanged: (d) => setS(() => due = d),
          ),
          AppTextField(label: 'Remarks to R&D (optional)', controller: remarks, maxLines: 3, hint: 'What R&D should look at again'),
          const FormSection('Reference client documents (optional)'),
          if (clientDocs.isEmpty)
            const Note('No client documents uploaded yet.')
          else
            for (final d in clientDocs)
              CheckField(
                label: str(d['file_name']),
                value: selected.contains(asInt(d['id'])),
                onChanged: (v) => setS(() => v ? selected.add(asInt(d['id'])!) : selected.remove(asInt(d['id']))),
              ),
        ],
      ];
    },
    onSave: () async {
      final isRevision = mode == 'revision';
      final anyChanged = mainChanged() || [for (var i = 0; i < items.length; i++) itemChanged(i)].any((x) => x);
      if (!anyChanged) throw 'Nothing has changed yet — edit the Customer Requirement of at least one product, or close this window.';
      if (_norm(spec.text).isEmpty) throw "The main product's Customer Requirement cannot be empty — R&D needs it to work on.";
      if (isRevision) {
        final msg = changeReasonError(reason, note.text);
        if (msg != null) throw msg;
        if (due == null) throw 'Set the R&D due date — the date R&D must reply to this new revision by.';
        if (isoDate(due).compareTo(todayIso()) < 0) throw 'The R&D due date is in the past — pick today or a later date.';
      }
      await guard(() => Api.dio.post(
            '/crm/inquiries/${inquiry['id']}/change-requirement',
            data: {
              'mode': mode,
              'product_spec': _norm(spec.text),
              // An emptied additional requirement goes as "" (clears it).
              'item_specs': [for (final c in itemSpecs) _norm(c.text)],
              if (isRevision) ...{
                'change_reason': reason,
                if (note.text.trim().isNotEmpty) 'change_note': note.text.trim(),
                'response_due_date': isoDate(due),
                if (remarks.text.trim().isNotEmpty) 'remarks': remarks.text.trim(),
                'document_ids': selected.toList(),
              },
            },
            options: Options(receiveTimeout: const Duration(minutes: 2), sendTimeout: const Duration(minutes: 2)),
          ));
    },
  );
}
