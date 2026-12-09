import 'package:flutter/material.dart';
import '../../ui/ph_icons.dart';

import '../../modules.dart';
import '../../theme.dart';
import '../../ui/web_kit.dart';
import 'dashboard_kit.dart';

/// "YOUR APPLICATIONS" (frontend/src/app/dashboard/page.tsx:486-527 and
/// components/ModuleCard.tsx, compact variant). Spec: web-design-parity.md 6.4.

/// Portal order of the live cards (page.tsx LIVE_APPS; "accounts" = our
/// `finance` key); Organization follows when the user may see it.
const dashLiveKeys = ['erp', 'rnd', 'crm', 'p2p', 'store', 'quality', 'projects', 'finance', 'hr'];

/// The planned roll-out, under "Coming soon" (page.tsx UPCOMING_APPS).
const dashUpcomingKeys = ['production', 'maintenance', 'electrical', 'hydraulic', 'design'];

/// One line per module for the compact cards (page.tsx SHORT).
const _short = {
  'erp': 'Machines, service requests, contracts',
  'rnd': 'Requirements, prototypes, engineering tools',
  'crm': 'Organizations, inquiries, tenders, follow-ups',
  'p2p': 'Requisitions, vendors, RFQs, orders',
  'store': 'Items, stock, issues, transfers',
  'quality': 'Incoming inspection of purchased items',
  'production': 'BOM, work orders, shop floor',
  'maintenance': 'Plant equipment, breakdowns, spares',
  'design': 'Drawings, revisions, change notices',
  'electrical': 'RRV electrical jobs, wiring, testing',
  'hydraulic': 'Systems, circuits, calculations',
  'projects': 'Projects, milestones, my tasks',
  'finance': 'Ledger, payables, receivables, banking',
  'hr': 'Leave, attendance, travel, assets',
  'organization': 'Company, users, roles, approval workflows',
};

/// Icon-tile background per module (page.tsx `iconBg`, same hue as the
/// bar gradient, not always the icon colour).
Color _iconBg(String key) => switch (key) {
      'erp' => const Color.fromRGBO(255, 122, 69, .14),
      'rnd' => const Color.fromRGBO(59, 130, 246, .12),
      'crm' => const Color.fromRGBO(16, 185, 129, .12),
      'p2p' => const Color.fromRGBO(14, 165, 233, .12),
      'store' => const Color.fromRGBO(168, 85, 247, .12),
      'quality' => const Color.fromRGBO(13, 148, 136, .12),
      'production' => const Color.fromRGBO(71, 85, 105, .12),
      'maintenance' => const Color.fromRGBO(180, 83, 9, .12),
      'design' => const Color.fromRGBO(79, 70, 229, .12),
      'electrical' => const Color.fromRGBO(202, 138, 4, .12),
      'hydraulic' => const Color.fromRGBO(3, 105, 161, .12),
      'projects' => const Color.fromRGBO(99, 102, 241, .12),
      'finance' => const Color.fromRGBO(245, 158, 11, .12),
      'hr' => const Color.fromRGBO(236, 72, 153, .12),
      'organization' => const Color.fromRGBO(100, 116, 139, .12),
      _ => const Color.fromRGBO(255, 122, 69, .14),
    };

/// Card title on the portal ("Finance & Accounts" where the app menu says
/// "Finance & Accounting").
String dashTitle(ErpModule m) => m.key == 'finance' ? 'Finance & Accounts' : m.title;

/// The live and upcoming cards this user sees, in portal order. [hasApp]
/// answers `user.apps.includes(app)` (the portal checks it per card).
({List<ErpModule> live, List<ErpModule> upcoming}) dashModules(List<ErpModule> visible, bool Function(String app) hasApp) {
  final byKey = {for (final m in visible) m.key: m};
  ErpModule? pick(String key) {
    final m = byKey[key];
    if (m == null) return null;
    // Maintenance is also visible to Production supervisors in the menu, but
    // the Dashboard card needs the Maintenance app itself (portal byApp()).
    if (key == 'maintenance' && !hasApp('maintenance')) return null;
    return m;
  }

  return (
    live: [
      for (final k in dashLiveKeys) ?pick(k),
      ?pick('organization'),
    ],
    upcoming: [for (final k in dashUpcomingKeys) ?pick(k)],
  );
}

/// The module cards in the portal's auto-fill grid: columns at least
/// max(240, (width - 48) / 5) wide, so 5 on a wide desktop, 1 on a phone.
class ModuleGrid extends StatelessWidget {
  const ModuleGrid({super.key, required this.modules, required this.onOpen});
  final List<ErpModule> modules;
  final void Function(ErpModule m) onOpen;

  @override
  Widget build(BuildContext context) {
    return AutoGrid(
      minWidth: (w) {
        final fifth = (w - 48) / 5;
        return fifth > 240 ? fifth : 240;
      },
      children: [for (final m in modules) ModuleCardTile(module: m, onTap: () => onOpen(m))],
    );
  }
}

/// ModuleCard compact: light accent gradient, 28 px icon tile with an
/// accent-tinted 3-layer shadow, title 13.5/700, two-line description, round
/// arrow. Mouse hover lifts it 3 px and turns the arrow to the accent; a press
/// shrinks it (scale .97).
class ModuleCardTile extends StatelessWidget {
  const ModuleCardTile({super.key, required this.module, required this.onTap});
  final ErpModule module;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final key = module.key;
    final accent = webModuleAccent(key);
    final tint = Color.lerp(Colors.white, accent, .10)!; // color-mix(accent 10%, #fff)
    final tintHover = Color.lerp(Colors.white, accent, .18)!;
    const radius = 15.0;
    return DashTap(
      radius: radius,
      lift: 3,
      pressScale: .97,
      pressLift: 1,
      semanticLabel: '${dashTitle(module)}. ${module.description}',
      onTap: onTap,
      builder: (context, hover) {
        final reduce = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
        final d = reduce ? Duration.zero : const Duration(milliseconds: 250);
        return AnimatedContainer(
          duration: d,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(radius),
            boxShadow: hover
                ? const [BoxShadow(offset: Offset(0, 6), blurRadius: 18, color: Color.fromRGBO(15, 23, 42, .10))]
                : const [BoxShadow(offset: Offset(0, 2), blurRadius: 8, color: Color.fromRGBO(15, 23, 42, .05))],
          ),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(radius),
            child: AnimatedContainer(
              duration: d,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(radius),
                border: Border.all(color: const Color(0xFFE5E7EB)),
                // 160deg: from the top, leaning to the right.
                gradient: LinearGradient(
                  begin: const Alignment(-.34, -1),
                  end: const Alignment(.34, 1),
                  colors: [hover ? tintHover : tint, Colors.white],
                  stops: [0, hover ? .55 : .45],
                ),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Row(
                          children: [
                            _IconTile(icon: webModuleIcon(key), accent: accent, bg: _iconBg(key), under: tint),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(dashTitle(module),
                                  style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: Colors.black)),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(_short[key] ?? module.description,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 12, height: 1.4, color: Color(0xFF475569))),
                      ],
                    ),
                  ),
                  const SizedBox(width: 10),
                  _Arrow(accent: accent, hover: hover, duration: d),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _IconTile extends StatelessWidget {
  const _IconTile({required this.icon, required this.accent, required this.bg, required this.under});
  final IconData icon;
  final Color accent;
  final Color bg;

  /// Card background behind the tile (the translucent tile colour is laid on
  /// it, so the shadow cannot show through the tile).
  final Color under;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 28,
      height: 28,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: Color.alphaBlend(bg, under),
        borderRadius: BorderRadius.circular(8),
        boxShadow: [
          BoxShadow(offset: const Offset(-1, 1), color: accent.withValues(alpha: .35)),
          BoxShadow(offset: const Offset(-3, 4), blurRadius: 3, color: accent.withValues(alpha: .30)),
          BoxShadow(offset: const Offset(-8, 11), blurRadius: 10, spreadRadius: -3, color: accent.withValues(alpha: .50)),
        ],
      ),
      child: Icon(icon, size: 20, color: accent),
    );
  }
}

class _Arrow extends StatelessWidget {
  const _Arrow({required this.accent, required this.hover, required this.duration});
  final Color accent;
  final bool hover;
  final Duration duration;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: duration,
      width: 22,
      height: 22,
      alignment: Alignment.center,
      transform: Matrix4.translationValues(hover ? 3 : 0, 0, 0),
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: hover ? const Color.fromRGBO(255, 255, 255, .9) : Colors.white,
        border: Border.all(color: const Color(0xFFE2E8F0)),
      ),
      child: Icon(Ph.arrowRight, size: 12, color: hover ? accent : Brand.secondary),
    );
  }
}
