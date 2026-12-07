import 'dart:async';

import 'package:flutter/material.dart';

import '../../api/api.dart';
import '../../theme.dart';
import '../../ui/form.dart';
import '../../ui/format.dart';
import '../../ui/widgets.dart';
import 'store_common.dart';

// Quick add of an Item Master item from a receipt (portal QuickAddItemDialog):
// Before PO receipt lines and GRN lines with no item code. Only what the
// receipt needs; the item is flagged "Added at inward - needs review" and is
// completed later in the Item Master. While the name is typed the Item Master
// is searched for look-alikes so an existing item is used instead.
// Backend: GET /store/items/similar, POST /store/items { from_inward: true }.

const _matchLabel = {
  'bill_name': ("On this vendor's bill", cGreen),
  'same_name': ('Same name', cRed),
  'similar': ('Similar', cAmber),
};

/// The created (or picked existing) item, or null when cancelled.
Future<Json?> openQuickAddItem(
  BuildContext context, {
  required bool Function(Object? itemType) allowedTypes,
  String? initialName,
  String? initialType,
  String? initialCategory,
  String? initialSpec,
  String? initialUom,
  String? subtitle,
  int? vendorId,
}) async {
  Json meta;
  List<Json> categories;
  try {
    meta = await StoreData.meta();
    categories = await StoreData.categories();
  } catch (e) {
    if (context.mounted) {
      await showMessage(context, 'Could not load the item types and categories', ApiClient.describe(e), danger: true);
    }
    return null;
  }
  if (!context.mounted) return null;
  final types = [
    for (final t in jsonList(meta['item_types']))
      if (t['allowed'] != false && allowedTypes(t['value'])) Option('${t['value']}', txt(t['label'])),
  ];
  final uoms = [
    for (final u in jsonList(meta['uoms']))
      Option('${u['value']}', '${u['label']}' == '${u['value']}' ? '${u['value']}' : '${u['value']} — ${u['label']}'),
  ];
  final gstRates = meta['gst_rates'] is List ? (meta['gst_rates'] as List).map((g) => '$g').toList() : <String>[];
  String? itemType = initialType != null && initialType.isNotEmpty ? initialType : null;
  String? category;
  if (initialCategory != null) {
    for (final c in categories) {
      if (c['is_active'] != false && c['parent_id'] == null && c['name'] == initialCategory) {
        itemType ??= c['item_type']?.toString();
        if (c['item_type'] == null || c['item_type'] == itemType) category = '${c['name']}';
      }
    }
  }
  String? uom = (initialUom ?? '').trim().isEmpty ? null : initialUom!.trim().toUpperCase();
  String? gst;
  final name = TextEditingController(text: (initialName ?? '').trim());
  final spec = TextEditingController(text: (initialSpec ?? '').trim());
  final hsn = TextEditingController();
  List<Json> similar = const [];
  bool checking = false;
  String checkedFor = '';
  Timer? debounce;
  Json? result;

  void check(StateSetter setS) {
    final n = name.text.trim();
    final key = '$n|${spec.text.trim()}';
    if (key == checkedFor) return;
    checkedFor = key;
    debounce?.cancel();
    if (n.length < 3) {
      setS(() {
        similar = const [];
        checking = false;
      });
      return;
    }
    setS(() => checking = true);
    debounce = Timer(const Duration(milliseconds: 400), () async {
      try {
        final rows = (await Api.list('/store/items/similar',
                query: {'name': n, 'spec': blankToNull(spec.text), 'vendor_id': vendorId}))
            .rows;
        if (key == checkedFor) {
          setS(() {
            similar = rows;
            checking = false;
          });
        }
      } catch (_) {
        if (key == checkedFor) {
          setS(() {
            similar = const [];
            checking = false;
          });
        }
      }
    });
  }

  final ok = await showFormSheet(
    context,
    title: 'Add a new item',
    saveLabel: 'Add item',
    builder: (ctx, setS) {
      if (checkedFor.isEmpty && name.text.trim().length >= 3) {
        WidgetsBinding.instance.addPostFrameCallback((_) => check(setS));
      }
      final cats = categories
          .where((c) =>
              c['is_active'] != false && c['parent_id'] == null && (c['item_type'] == null || c['item_type'] == itemType))
          .toList()
        ..sort((a, b) => '${a['name']}'.compareTo('${b['name']}'));
      final strong = similar.any((s) => s['match'] != 'similar');
      return [
        Hint(subtitle ?? 'Quick add from this receipt — the rest of its details are completed later in the Item Master.'),
        AppSelect<String>(
            label: 'Item type',
            required: true,
            value: itemType,
            options: types,
            onChanged: (o) => setS(() {
                  itemType = o?.value;
                  category = null;
                })),
        AppSelect<String>(
            label: itemType == null ? 'Category (pick the type first)' : 'Category',
            required: true,
            enabled: itemType != null,
            value: category,
            options: [for (final c in cats) Option('${c['name']}', '${c['name']}', subtitle: c['code']?.toString())],
            onChanged: (o) => setS(() => category = o?.value)),
        if (itemType != null && cats.isEmpty)
          const Hint(
              'No category for this type yet — ask the Item Master owner to add one in Store › Settings › Categories.',
              color: cAmber),
        AppSelect<String>(
            label: 'Unit (UOM)', required: true, value: uom, options: uoms, onChanged: (o) => setS(() => uom = o?.value)),
        AppTextField(
            label: 'Item name',
            required: true,
            controller: name,
            hint: 'e.g. Hex Bolt M12 x 50',
            onChanged: (_) => check(setS)),
        AppTextField(
            label: 'Technical details',
            controller: spec,
            hint: 'Size, grade, make, rating…',
            onChanged: (_) => check(setS)),
        AppTextField(
            label: 'HSN / SAC', controller: hsn, keyboardType: TextInputType.number, hint: 'From the bill, if printed'),
        AppSelect<String>(
            label: 'GST %',
            value: gst,
            options: [for (final g in gstRates) Option(g, '$g%')],
            onChanged: (o) => setS(() => gst = o?.value)),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: similar.isEmpty ? Brand.background : (strong ? cRed : cAmber).withValues(alpha: 0.07),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
                color: similar.isEmpty ? Brand.border : (strong ? cRed : cAmber).withValues(alpha: 0.35)),
          ),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text(
              name.text.trim().length < 3
                  ? 'Type the item name — the Item Master is checked for the same item as you type.'
                  : checking
                      ? 'Checking the Item Master…'
                      : similar.isNotEmpty
                          ? 'Already in the Item Master? Use the existing item instead of adding a duplicate.'
                          : 'No similar item found — this looks new.',
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Brand.heading),
            ),
            for (final s in similar) ...[
              const Divider(height: 16),
              Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
                pill(_matchLabel[s['match']]?.$1 ?? humanize(s['match']), _matchLabel[s['match']]?.$2 ?? cGrey),
              ]),
              const SizedBox(height: 4),
              Text('${txt(s['item_code'])} — ${txt(s['item_name'])}',
                  style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: Brand.heading)),
              Text(
                  [s['category'], s['uom'], s['specification'], s['reason']]
                      .where((x) => x != null && '$x'.trim().isNotEmpty)
                      .join(' · '),
                  style: const TextStyle(fontSize: 12, color: Brand.muted)),
              Align(
                alignment: Alignment.centerLeft,
                child: allowedTypes(s['item_type'])
                    ? TextButton(
                        onPressed: () {
                          final id = toInt(s['id']);
                          if (id == null) return;
                          result = {...s};
                          StoreData.itemById[id] = {...?StoreData.itemById[id], ...s};
                          Navigator.pop(ctx, false);
                        },
                        child: const Text('Use this'))
                    : const Hint('This item type cannot be booked on this receipt.'),
              ),
            ],
          ]),
        ),
        const Hint(
            'The item gets the next item code, goes onto this receipt line, and is marked "Added at inward — needs review" until the Item Master owner completes its stock levels, quality check and ledgers.'),
      ];
    },
    onSave: () async {
      if (itemType == null) throw 'Pick the item type.';
      if (category == null) {
        throw 'Pick the category — it decides which purchaser handles this item on a requisition and how it is reported.';
      }
      if (name.text.trim().isEmpty) throw 'Type the item name.';
      if (uom == null) throw 'Pick the unit of measure the goods are counted in (NOS, KG, MTR…).';
      final item = jsonMap(await Api.post('/store/items', data: {
        'from_inward': true,
        'item_type': itemType,
        'category': category,
        'item_name': name.text.trim(),
        'uom': uom,
        'description': blankToNull(spec.text),
        'hsn_sac_code': blankToNull(hsn.text),
        'gst_rate': gst == null ? null : num.tryParse(gst!),
      }));
      final id = toInt(item['id']);
      if (id != null) StoreData.itemById[id] = item;
      StoreData.clear();
      result = item;
    },
  );
  debounce?.cancel();
  if (result != null) return result;
  return ok ? result : null;
}
