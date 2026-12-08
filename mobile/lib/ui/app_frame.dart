import 'dart:io' show Platform;
import 'dart:ui' show ImageFilter;

import 'package:flutter/material.dart';

import 'ph_icons.dart';

import '../api/api.dart';
import '../auth/app_lock.dart';
import '../auth/auth_service.dart';
import 'form.dart';
import '../modules.dart';
import '../modules/home/alerts_screen.dart';
import '../modules/home/my_approvals_screen.dart';
import '../theme.dart';
import '../update/app_updater.dart';
import '../update/update_screen.dart';
import '../update/windows_updater.dart';
import '../desktop/windows_shell.dart';
import 'web_kit.dart';
import 'widgets.dart';

// ── Portal shell (dashboard/layout.tsx + Sidebar.tsx) ─────────────────────────
//
// Wider than 900 px (Windows app): the glass sidebar (216 px) beside the
// page, 16 px around and between, no top bar. 900 px and narrower (phone):
// a glass top bar (menu + logo) and the same sidebar sliding in from the
// left over a dark backdrop. The page background is painted once under every
// screen (WebBackground in main.dart). Spec: docs/web-design-parity.md 3-5.

/// Module whose screens are open; pushed record pages (SubPage) use it to
/// keep the sidebar item highlighted and as their eyebrow text.
final ValueNotifier<ErpModule?> currentModule = ValueNotifier<ErpModule?>(null);

/// True when the window is wide enough for the sidebar beside the page.
bool isWideShell(BuildContext context) => MediaQuery.sizeOf(context).width > Web.shellBreakpoint;

/// Every logged-in screen sits in this: sidebar + page (wide) or top bar +
/// slide-in sidebar + page (phone).
class WebShell extends StatelessWidget {
  const WebShell({super.key, required this.current, required this.child, this.dashboard = true, this.fab, this.bottom});

  /// Module highlighted in the sidebar; null with [dashboard] = Dashboard.
  final ErpModule? current;

  /// Highlight Dashboard when [current] is null (false on My Approvals etc.).
  final bool dashboard;
  final Widget child;
  final Widget? fab;
  final Widget? bottom;

  @override
  Widget build(BuildContext context) {
    final user = AuthService.instance.user ?? const <String, dynamic>{};
    final modules = modulesFor(user);
    final wide = isWideShell(context);
    final sidebar = WebSidebar(
      user: user,
      modules: modules,
      current: current,
      dashboardActive: current == null && dashboard,
    );
    if (wide) {
      // A sticky action bar (Approve / Reject ...) belongs to the page: it
      // sits under the page content, right-aligned and at most 560 wide,
      // never as a full-window strip under the sidebar.
      final page = bottom == null
          ? child
          : Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(child: child),
                Container(
                  margin: const EdgeInsets.only(top: 10),
                  padding: const EdgeInsets.only(top: 12),
                  decoration: const BoxDecoration(
                    border: Border(top: BorderSide(color: Web.line)),
                  ),
                  alignment: Alignment.centerRight,
                  child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 560), child: bottom),
                ),
              ],
            );
      return Scaffold(
        floatingActionButton: fab,
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                SizedBox(width: 216, child: sidebar),
                const SizedBox(width: 16),
                Expanded(
                  child: Padding(padding: const EdgeInsets.all(5), child: page),
                ),
              ],
            ),
          ),
        ),
      );
    }
    return Scaffold(
      appBar: const _PhoneTopBar(),
      drawerScrimColor: const Color.fromRGBO(15, 15, 15, .45),
      drawer: Drawer(
        width: 216,
        backgroundColor: Colors.transparent,
        elevation: 0,
        shape: const RoundedRectangleBorder(),
        child: SafeArea(
          child: Padding(padding: const EdgeInsets.symmetric(vertical: 16), child: sidebar),
        ),
      ),
      floatingActionButton: fab,
      // Phone: the action bar is a white strip along the bottom edge.
      bottomNavigationBar: bottom == null
          ? null
          : SafeArea(
              child: Container(
                padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
                decoration: const BoxDecoration(
                  color: Colors.white,
                  border: Border(top: BorderSide(color: Web.line)),
                ),
                child: bottom,
              ),
            ),
      body: Padding(padding: const EdgeInsets.all(5), child: child),
    );
  }
}

/// Phone top bar (layout.tsx:77-87): glass, menu button, logo. The bell
/// lives in each page's tab row, as in the portal.
class _PhoneTopBar extends StatelessWidget implements PreferredSizeWidget {
  const _PhoneTopBar();

  @override
  Size get preferredSize => const Size.fromHeight(63);

  @override
  Widget build(BuildContext context) {
    final top = MediaQuery.paddingOf(context).top;
    return ClipRect(
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: Web.blur, sigmaY: Web.blur),
        child: Container(
          height: 63 + top,
          padding: EdgeInsets.fromLTRB(16, 12 + top, 16, 12),
          decoration: const BoxDecoration(
            color: Web.glassStrong,
            border: Border(bottom: BorderSide(color: Web.glassBorder)),
          ),
          child: Row(
            children: [
              Tooltip(
                message: 'Menu',
                child: Material(
                  color: const Color.fromRGBO(255, 255, 255, .5),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10),
                    side: const BorderSide(color: Web.glassBorder),
                  ),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(10),
                    onTap: () => Scaffold.of(context).openDrawer(),
                    child: const SizedBox(
                      width: 38,
                      height: 38,
                      child: Icon(Ph.list, size: 20, color: Color(0xFF3A2416)),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Image.asset(
                'assets/logo.png',
                width: 130,
                height: 26,
                fit: BoxFit.contain,
                alignment: Alignment.centerLeft,
                semanticLabel: 'Premnath Rail',
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// The bell (NotificationBell): 36 px white circle, red unread badge; opens
/// Alerts. Re-reads the count after Alerts is closed.
class AlertsBell extends StatefulWidget {
  const AlertsBell({super.key});

  @override
  State<AlertsBell> createState() => _AlertsBellState();
}

class _AlertsBellState extends State<AlertsBell> {
  int _count = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await Api.get('/notifications/unread-count');
      final c = data is Map ? data['count'] : null;
      if (mounted && c is int) setState(() => _count = c);
    } catch (_) {
      // The badge is a hint only; the Alerts screen shows the real error.
    }
  }

  @override
  Widget build(BuildContext context) {
    return RoundNavButton(
      icon: Ph.bell,
      tooltip: 'Notifications',
      size: 36,
      iconSize: 17,
      white: true,
      badge: _count,
      onPressed: () async {
        await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AlertsScreen()));
        _load();
      },
    );
  }
}

/// One tab of a module's sub-nav (portal: StoreNav, CrmNav ...).
class ModuleTab {
  const ModuleTab({required this.label, required this.builder, this.icon, this.visible = true});
  final String label;
  final IconData? icon;

  /// Permission result - hidden tabs are left out (portal hides them too).
  final bool visible;
  final WidgetBuilder builder;
}

/// A module's main screen in the portal shell: the module's tab row (with
/// the gear / bell cluster on the right) above the selected tab's page
/// (portal rule: sub-nav renders above the page header).
class ModuleScaffold extends StatefulWidget {
  const ModuleScaffold({
    super.key,
    required this.module,
    required this.tabs,
    this.initialTab = 0,
    this.topActions = const [],
  });
  final ErpModule module;
  final List<ModuleTab> tabs;
  final int initialTab;

  /// Extra round buttons left of the bell (e.g. the module Settings gear).
  final List<Widget> topActions;

  @override
  State<ModuleScaffold> createState() => _ModuleScaffoldState();

  /// Switches the enclosing module to the tab with this label (dashboard
  /// cards jump to their list, as in the portal). False when not found.
  static bool goToTab(BuildContext context, String label) {
    final s = context.findAncestorStateOfType<_ModuleScaffoldState>();
    return s?._goTo(label) ?? false;
  }
}

class _ModuleScaffoldState extends State<ModuleScaffold> {
  late int _index = widget.initialTab;
  final _selectedTabKey = GlobalKey();

  /// Bumped by Refresh / F5: the open tab is rebuilt from scratch, so it
  /// loads its data again (every tab loads in initState).
  int _reload = 0;

  Future<void> _refresh() async {
    setState(() => _reload++);
    // Let the spinner turn briefly; the tab shows its own loading state.
    await Future<void>.delayed(const Duration(milliseconds: 400));
  }

  int? _shownIndex;

  @override
  void initState() {
    super.initState();
    currentModule.value = widget.module;
  }

  @override
  void dispose() {
    // Back on the Dashboard / My Approvals: their pages are not in this
    // module (eyebrow and sidebar highlight must not stay on it).
    if (currentModule.value == widget.module) currentModule.value = null;
    super.dispose();
  }

  bool _goTo(String label) {
    final tabs = widget.tabs.where((t) => t.visible).toList();
    final i = tabs.indexWhere((t) => t.label.toLowerCase() == label.toLowerCase());
    if (i < 0) return false;
    setState(() => _index = i);
    return true;
  }

  @override
  Widget build(BuildContext context) {
    final tabs = widget.tabs.where((t) => t.visible).toList();
    if (_index >= tabs.length) _index = 0;
    if (_shownIndex != _index) {
      final first = _shownIndex == null;
      _shownIndex = _index;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        final ctx = _selectedTabKey.currentContext;
        if (ctx != null && ctx.mounted) {
          Scrollable.ensureVisible(
            ctx,
            alignment: 0.5,
            duration: first ? Duration.zero : const Duration(milliseconds: 250),
            curve: Curves.easeOut,
          );
        }
      });
    }
    final narrow = MediaQuery.sizeOf(context).width <= Web.narrow;
    return WebShell(
      current: widget.module,
      child: RefreshShortcut(
        onRefresh: _refresh,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Tab row (StoreNav.tsx:122-193): caps tabs with an orange
            // underline, gear / bell cluster on the right.
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              decoration: const BoxDecoration(
                border: Border(bottom: BorderSide(color: Color.fromRGBO(0, 0, 0, .08))),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: [
                          for (var i = 0; i < tabs.length; i++) ...[
                            if (i > 0) const SizedBox(width: 4),
                            _NavTab(
                              key: i == _index ? _selectedTabKey : null,
                              tab: tabs[i],
                              selected: i == _index,
                              iconOnly: narrow && tabs[i].icon != null && tabs.length > 2,
                              onTap: () => setState(() => _index = i),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.only(left: 12, bottom: 8),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        for (final a in widget.topActions) ...[_roundAction(a), const SizedBox(width: 8)],
                        RefreshButton(onRefresh: _refresh),
                        const SizedBox(width: 8),
                        const AlertsBell(),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: tabs.isEmpty
                  ? EmptyView(
                      'You have no tabs of ${widget.module.title} yet. Ask your admin to give your role access.',
                      icon: widget.module.icon,
                    )
                  : KeyedSubtree(
                      key: ValueKey('$_index/$_reload'),
                      child: Builder(builder: tabs[_index].builder),
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Module top actions (settings gear etc.) as the portal's 34 px round
/// buttons (NavSettingsGear). A plain IconButton is converted; anything
/// else is shown as given.
Widget _roundAction(Widget a) {
  if (a is IconButton && a.icon is Icon) {
    final data = (a.icon as Icon).icon;
    final isGear = data == Icons.settings_outlined || data == Icons.settings || data == Icons.tune;
    return RoundNavButton(
      icon: isGear ? Ph.gear : (data ?? Ph.dotsThree),
      tooltip: a.tooltip ?? '',
      onPressed: a.onPressed,
    );
  }
  return a;
}

/// A module tab: UPPERCASE 12.5 / 600, stone grey; active orange with a
/// 2 px orange underline; light hover tint (globals.css:662-669).
class _NavTab extends StatefulWidget {
  const _NavTab({super.key, required this.tab, required this.selected, required this.onTap, this.iconOnly = false});
  final ModuleTab tab;
  final bool selected;
  final bool iconOnly;
  final VoidCallback onTap;

  @override
  State<_NavTab> createState() => _NavTabState();
}

class _NavTabState extends State<_NavTab> {
  bool _mouse = false;
  bool _focus = false;

  /// Hover look also marks keyboard focus (Tab), so the nav is not mouse-only.
  bool get _hover => _mouse || _focus;

  @override
  Widget build(BuildContext context) {
    final fg = widget.selected ? Web.primaryHover : Web.stone500;
    final label = Text(
      widget.tab.label.toUpperCase(),
      maxLines: 1,
      style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, letterSpacing: .25, color: fg),
    );
    return Semantics(
      selected: widget.selected,
      button: true,
      label: widget.tab.label,
      child: MouseRegion(
        cursor: SystemMouseCursors.click,
        onEnter: (_) => setState(() => _mouse = true),
        onExit: (_) => setState(() => _mouse = false),
        child: FocusableActionDetector(
          onShowFocusHighlight: (v) => setState(() => _focus = v),
          actions: {ActivateIntent: CallbackAction<ActivateIntent>(onInvoke: (_) => widget.onTap())},
          child: GestureDetector(
            behavior: HitTestBehavior.opaque,
            onTap: widget.onTap,
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 150),
              padding: const EdgeInsets.fromLTRB(14, 10, 14, 8),
              decoration: BoxDecoration(
                color: _hover && !widget.selected ? const Color.fromRGBO(217, 217, 217, .22) : Colors.transparent,
                borderRadius: const BorderRadius.vertical(top: Radius.circular(10)),
                border: Border(
                  bottom: BorderSide(color: widget.selected ? Web.primaryHover : Colors.transparent, width: 2),
                ),
              ),
              child: widget.iconOnly
                  ? Tooltip(
                      message: widget.tab.label,
                      child: Icon(widget.tab.icon, size: 16, color: fg),
                    )
                  : Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (widget.tab.icon != null) ...[
                          Icon(widget.tab.icon, size: 15, color: fg),
                          const SizedBox(width: 6),
                        ],
                        label,
                      ],
                    ),
            ),
          ),
        ),
      ),
    );
  }
}

/// A record / sub screen in the portal shell (detail page, form page,
/// report): eyebrow with the module name, title 22 / 700, the screen's own
/// buttons, then "← Back" last at the top-right (store/[id]/page.tsx:270-301).
class SubPage extends StatelessWidget {
  const SubPage({
    super.key,
    required this.title,
    required this.body,
    this.actions = const [],
    this.fab,
    this.bottom,
    this.onRefresh,
    this.eyebrow,
  });

  /// Small uppercase line above the title (e.g. "Incoming lot"); defaults to
  /// the module name.
  final String? eyebrow;
  final String title;
  final Widget body;
  final List<Widget> actions;
  final Widget? fab;

  /// Reloads the page: a Refresh button in the header (wide window) and F5 /
  /// Ctrl+R, like the Dashboard and module screens.
  final Future<void> Function()? onRefresh;

  /// Sticky action bar at the bottom (Approve / Reject, Submit ...).
  final Widget? bottom;

  /// Header (portal 7.7): eyebrow + title, then the actions and "← Back"
  /// top-right with 8 px between them; the bell on a wide window. At 640 px
  /// and narrower the actions drop to a row under the title so the title
  /// never breaks mid-word.
  Widget _subHeader(BuildContext context, ErpModule? module, bool canPop) {
    final narrow = MediaQuery.sizeOf(context).width <= Web.narrow;
    final titleBlock = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        if (eyebrow != null || module != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text(
              (eyebrow ?? module!.title).toUpperCase(),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 11.5,
                fontWeight: FontWeight.w600,
                letterSpacing: .6,
                color: Brand.muted,
              ),
            ),
          ),
        Text(
          title,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 22, height: 1.25, fontWeight: FontWeight.w700, color: Brand.heading),
        ),
      ],
    );
    final back = canPop ? WebButton('← Back', onPressed: () => Navigator.of(context).maybePop()) : null;
    if (narrow) {
      return Padding(
        padding: const EdgeInsets.fromLTRB(4, 4, 4, 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: titleBlock),
                if (back != null) ...[const SizedBox(width: 10), back],
              ],
            ),
            if (actions.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 10),
                child: Wrap(spacing: 8, runSpacing: 8, children: actions),
              ),
          ],
        ),
      );
    }
    return Padding(
      padding: const EdgeInsets.fromLTRB(4, 4, 4, 14),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Expanded(child: titleBlock),
          for (final a in actions) ...[const SizedBox(width: 8), a],
          if (back != null) ...[const SizedBox(width: 10), back],
          if (onRefresh != null) ...[const SizedBox(width: 10), RefreshButton(onRefresh: onRefresh!)],
          const SizedBox(width: 10),
          const AlertsBell(),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    // Pages opened from the sidebar outside any module (My Approvals) carry
    // no module eyebrow, even while the module page underneath closes.
    final route = ModalRoute.of(context)?.settings.name;
    final module = route == _approvalsRoute ? null : currentModule.value;
    final canPop = Navigator.of(context).canPop();
    final shell = WebShell(
      current: module,
      dashboard: false,
      fab: fab,
      bottom: bottom,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _subHeader(context, module, canPop),
          Expanded(child: body),
        ],
      ),
    );
    return onRefresh == null ? shell : RefreshShortcut(onRefresh: onRefresh!, child: shell);
  }
}

/// Route name of My Approvals opened from the sidebar (highlights its item).
const _approvalsRoute = 'my-approvals';

/// "+ New ..." button (portal primary create button: orange gradient pill,
/// white 13 / 600), floating at the bottom-right of the page.
class CreateFab extends StatelessWidget {
  const CreateFab({super.key, required this.label, required this.onPressed});
  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      gradient: Web.primaryGradient,
      borderRadius: BorderRadius.circular(10),
      boxShadow: const [BoxShadow(offset: Offset(0, 4), blurRadius: 12, color: Color.fromRGBO(255, 122, 69, .35))],
    ),
    child: Material(
      type: MaterialType.transparency,
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: onPressed,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                '+',
                style: TextStyle(color: Colors.white, fontSize: 17, height: 1, fontWeight: FontWeight.w600),
              ),
              const SizedBox(width: 6),
              Text(
                label,
                style: const TextStyle(color: Colors.white, fontSize: 13.5, fontWeight: FontWeight.w600),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

// ── Sidebar (components/Sidebar.tsx) ─────────────────────────────────────────

/// The portal sidebar: 216 px glass panel, logo, NAVIGATION, the nav list
/// box (Dashboard, My Approvals, live modules, UPCOMING group) and the user
/// chip with the profile popup.
class WebSidebar extends StatefulWidget {
  const WebSidebar({
    super.key,
    required this.user,
    required this.modules,
    required this.current,
    required this.dashboardActive,
  });
  final Map<String, dynamic> user;
  final List<ErpModule> modules;
  final ErpModule? current;
  final bool dashboardActive;

  @override
  State<WebSidebar> createState() => _WebSidebarState();
}

class _WebSidebarState extends State<WebSidebar> {
  late bool _upcomingOpen = widget.current?.upcoming ?? false;

  /// Closes the phone drawer (if open), then opens [screen] on top of the
  /// Dashboard - like following a sidebar link in the portal.
  void _open(Widget? screen, {bool same = false}) {
    final nav = Navigator.of(context);
    final scaffold = Scaffold.maybeOf(context);
    if (scaffold != null && scaffold.isDrawerOpen) scaffold.closeDrawer();
    if (same) return;
    nav.popUntil((r) => r.isFirst);
    // Leaving a module: clear it now (the closing module page only clears it
    // after its exit animation, too late for the page being opened).
    if (screen == null || screen is! ModuleScaffold) currentModule.value = null;
    if (screen != null) {
      nav.push(
        MaterialPageRoute(
          settings: RouteSettings(name: screen is MyApprovalsScreen ? _approvalsRoute : null),
          builder: (_) => screen,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final live = widget.modules.where((m) => !m.upcoming).toList();
    final upcoming = widget.modules.where((m) => m.upcoming).toList();
    final isApprover = AuthService.instance.user?['is_approver'] == true;
    return SizedBox.expand(
      child: GlassBox(
        radius: 22,
        // Offset shadow down-left (Sidebar.tsx:128-166), painted outside the
        // panel only (GlassBox) so the glass stays ivory, not grey.
        shadow: const [
          BoxShadow(offset: Offset(-1, 1), color: Color.fromRGBO(15, 23, 42, .14)),
          BoxShadow(offset: Offset(-4, 5), blurRadius: 3, color: Color.fromRGBO(15, 23, 42, .10)),
          BoxShadow(offset: Offset(-20, 26), blurRadius: 22, spreadRadius: -6, color: Color.fromRGBO(15, 23, 42, .25)),
        ],
        borderColor: Web.panelBorder,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(6, 0, 6, 12),
              child: Align(
                alignment: Alignment.centerLeft,
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: Image.asset(
                    'assets/logo.png',
                    width: 118,
                    height: 26,
                    fit: BoxFit.cover,
                    alignment: Alignment.centerLeft,
                    semanticLabel: 'Premnath Rail',
                  ),
                ),
              ),
            ),
            const Padding(
              padding: EdgeInsets.fromLTRB(6, 0, 6, 8),
              child: Text(
                'NAVIGATION',
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, letterSpacing: .8, color: Brand.muted),
              ),
            ),
            Expanded(
              child: Container(
                clipBehavior: Clip.antiAlias,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: Web.panelBorder),
                ),
                child: Stack(
                  children: [
                    ListView(
                      padding: const EdgeInsets.fromLTRB(5, 5, 5, 22),
                      children: [
                        _SideItem(
                          icon: webModuleIcon('dashboard'),
                          label: 'Dashboard',
                          active: widget.dashboardActive,
                          onTap: () => _open(null, same: widget.dashboardActive),
                        ),
                        if (isApprover)
                          _SideItem(
                            icon: webModuleIcon('approvals'),
                            label: 'My Approvals',
                            active: ModalRoute.of(context)?.settings.name == _approvalsRoute,
                            onTap: () => _open(const MyApprovalsScreen()),
                          ),
                        for (final m in live)
                          _SideItem(
                            icon: webModuleIcon(m.key),
                            label: m.menuLabel,
                            active: widget.current == m,
                            onTap: () => _open(m.screen(m), same: widget.current == m),
                          ),
                        if (upcoming.isNotEmpty) ...[
                          InkWell(
                            borderRadius: BorderRadius.circular(8),
                            onTap: () => setState(() => _upcomingOpen = !_upcomingOpen),
                            child: Padding(
                              padding: const EdgeInsets.fromLTRB(11, 10, 11, 4),
                              child: Row(
                                children: [
                                  AnimatedRotation(
                                    turns: _upcomingOpen ? 0 : -.25,
                                    duration: const Duration(milliseconds: 150),
                                    child: const Icon(Ph.caretDown, size: 11, color: Brand.muted),
                                  ),
                                  const SizedBox(width: 6),
                                  Text(
                                    'UPCOMING (${upcoming.length})',
                                    style: const TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.w700,
                                      letterSpacing: .8,
                                      color: Brand.muted,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          if (_upcomingOpen)
                            for (final m in upcoming)
                              _SideItem(
                                icon: webModuleIcon(m.key),
                                label: m.menuLabel,
                                active: widget.current == m,
                                onTap: () => _open(m.screen(m), same: widget.current == m),
                              ),
                        ],
                      ],
                    ),
                    // Bottom fade over the list (Sidebar.tsx).
                    const Positioned(
                      left: 0,
                      right: 0,
                      bottom: 0,
                      height: 22,
                      child: IgnorePointer(
                        child: DecoratedBox(
                          decoration: BoxDecoration(
                            gradient: LinearGradient(
                              begin: Alignment.topCenter,
                              end: Alignment.bottomCenter,
                              colors: [Color(0x00FFFFFF), Color.fromRGBO(255, 255, 255, .85)],
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 8),
            UserChip(user: widget.user),
          ],
        ),
      ),
    );
  }
}

/// Sidebar nav item: 36 px, radius 10, 13 px; active = orange gradient,
/// white 600 text, soft orange shadow; hover = light orange tint and a
/// 4 px nudge right (globals.css:677-702).
class _SideItem extends StatefulWidget {
  const _SideItem({required this.icon, required this.label, required this.active, required this.onTap});
  final IconData icon;
  final String label;
  final bool active;
  final VoidCallback onTap;

  @override
  State<_SideItem> createState() => _SideItemState();
}

class _SideItemState extends State<_SideItem> {
  bool _mouse = false;
  bool _focus = false;

  /// Hover look also marks keyboard focus (Tab), so the nav is not mouse-only.
  bool get _hover => _mouse || _focus;

  @override
  Widget build(BuildContext context) {
    final active = widget.active;
    final fg = active ? Colors.white : Brand.secondary;
    return Padding(
      padding: const EdgeInsets.only(bottom: 3),
      child: Semantics(
        button: true,
        selected: active,
        label: widget.label,
        child: MouseRegion(
          cursor: SystemMouseCursors.click,
          onEnter: (_) => setState(() => _mouse = true),
          onExit: (_) => setState(() => _mouse = false),
          child: FocusableActionDetector(
            onShowFocusHighlight: (v) => setState(() => _focus = v),
            actions: {ActivateIntent: CallbackAction<ActivateIntent>(onInvoke: (_) => widget.onTap())},
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: widget.onTap,
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                curve: const Cubic(.34, 1.56, .64, 1),
                height: 36,
                padding: const EdgeInsets.fromLTRB(10, 0, 6, 0),
                transform: Matrix4.translationValues(_hover && !active ? 4 : 0, 0, 0),
                decoration: BoxDecoration(
                  gradient: active ? Web.primaryGradient : null,
                  color: active ? null : (_hover ? const Color.fromRGBO(255, 122, 69, .10) : Colors.transparent),
                  borderRadius: BorderRadius.circular(10),
                  boxShadow: active
                      ? const [BoxShadow(offset: Offset(0, 2), blurRadius: 6, color: Color.fromRGBO(224, 98, 31, .3))]
                      : null,
                ),
                child: Row(
                  children: [
                    Icon(widget.icon, size: 15, color: fg),
                    const SizedBox(width: 9),
                    Expanded(
                      child: Text(
                        widget.label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: active ? FontWeight.w600 : FontWeight.w500,
                          color: fg,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

String initialsOf(String name) {
  final parts = name.trim().split(RegExp(r'\s+')).where((p) => p.isNotEmpty).toList();
  if (parts.isEmpty) return '?';
  return (parts.first[0] + (parts.length > 1 ? parts[1][0] : '')).toUpperCase();
}

String _roleLabel(Map<String, dynamic> user) {
  final role = ((user['role'] as String?) ?? '').replaceAll('_', ' ');
  if (role.isEmpty) return '';
  return role[0].toUpperCase() + role.substring(1);
}

/// Round orange-gradient avatar with the person's initials.
class _Avatar extends StatelessWidget {
  const _Avatar({required this.name, this.size = 28, this.fontSize = 11, this.shadow = false});
  final String name;
  final double size;
  final double fontSize;
  final bool shadow;

  @override
  Widget build(BuildContext context) => Container(
    width: size,
    height: size,
    alignment: Alignment.center,
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      gradient: Web.primaryGradient,
      boxShadow: shadow
          ? const [BoxShadow(offset: Offset(0, 4), blurRadius: 12, color: Color.fromRGBO(0, 0, 0, .3))]
          : null,
    ),
    child: Text(
      initialsOf(name),
      style: TextStyle(color: Colors.white, fontSize: fontSize, fontWeight: FontWeight.w600),
    ),
  );
}

/// User chip at the bottom of the sidebar (Sidebar.tsx:470-532); opens the
/// profile popup above it.
class UserChip extends StatelessWidget {
  const UserChip({super.key, required this.user});
  final Map<String, dynamic> user;

  Future<void> _openProfile(BuildContext context) {
    final box = context.findRenderObject() as RenderBox?;
    final screen = MediaQuery.sizeOf(context);
    final origin = box?.localToGlobal(Offset.zero) ?? Offset(16, screen.height - 80);
    final left = origin.dx.clamp(8.0, screen.width - 268);
    final bottom = (screen.height - origin.dy + 6).clamp(8.0, screen.height - 100);
    return showGeneralDialog<void>(
      context: context,
      // A menu: closes on an outside tap (popups with forms never do).
      barrierDismissible: true,
      barrierLabel: 'Close profile',
      barrierColor: Colors.transparent,
      transitionDuration: const Duration(milliseconds: 150),
      pageBuilder: (ctx, _, _) => Stack(
        children: [
          Positioned(
            left: left,
            bottom: bottom,
            width: 260,
            child: ConstrainedBox(
              constraints: BoxConstraints(maxHeight: (screen.height - bottom - 16).clamp(200.0, 600.0)),
              child: _ProfileCard(user: user),
            ),
          ),
        ],
      ),
      transitionBuilder: (ctx, a, _, child) => FadeTransition(opacity: a, child: child),
    );
  }

  @override
  Widget build(BuildContext context) {
    final name = (user['name'] as String?) ?? '';
    return ClipRRect(
      borderRadius: BorderRadius.circular(12),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: Web.blurLight, sigmaY: Web.blurLight),
        child: Material(
          color: Web.glassSurface,
          child: InkWell(
            onTap: () => _openProfile(context),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
              child: Row(
                children: [
                  Stack(
                    clipBehavior: Clip.none,
                    children: [
                      _Avatar(name: name),
                      Positioned(
                        right: -1,
                        bottom: -1,
                        child: Container(
                          width: 9,
                          height: 9,
                          decoration: BoxDecoration(
                            color: const Color(0xFF22C55E),
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.white, width: 2),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Brand.heading),
                        ),
                        Text(
                          _roleLabel(user),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 10, color: Brand.muted),
                        ),
                      ],
                    ),
                  ),
                  const Icon(Ph.caretUp, size: 12, color: Brand.muted),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// The portal's user-chip popup: name, role, email, designation,
/// department, Logout.
class _ProfileCard extends StatelessWidget {
  const _ProfileCard({required this.user});
  final Map<String, dynamic> user;

  @override
  Widget build(BuildContext context) {
    final name = (user['name'] as String?) ?? '';
    final role = _roleLabel(user);
    // Sidebar.tsx:369-466: white, radius 20, glass shadow, dark header.
    return Material(
      color: Colors.transparent,
      child: Container(
        clipBehavior: Clip.antiAlias,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          boxShadow: Web.glassShadow,
        ),
        child: SafeArea(
          top: false,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  decoration: const BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: [Color(0xFF1E293B), Color(0xFF0F172A)],
                    ),
                  ),
                  padding: const EdgeInsets.fromLTRB(16, 20, 16, 18),
                  child: Row(
                    children: [
                      _Avatar(name: name, size: 44, fontSize: 15, shadow: true),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              name,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 16),
                            ),
                            if (role.isNotEmpty) ...[
                              const SizedBox(height: 4),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
                                decoration: BoxDecoration(
                                  color: Colors.white.withValues(alpha: 0.12),
                                  borderRadius: BorderRadius.circular(20),
                                ),
                                child: Text(role, style: const TextStyle(color: Color(0xFFCBD5E1), fontSize: 11)),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                _InfoRow(Icons.mail_outline_rounded, 'Email', user['email']),
                _InfoRow(Icons.work_outline_rounded, 'Designation', user['designation']),
                _InfoRow(Icons.apartment_outlined, 'Department', user['department']),
                const _AppLockActions(),
                // Windows app: its own updater (installer from the Windows app page).
                if (Platform.isWindows)
                  WindowsUpdateRow(onRestart: WindowsShell.instance.restartToUpdate)
                else
                  const _AppUpdateRow(),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                  child: WebButton(
                    'Logout',
                    kind: WebButtonKind.danger,
                    icon: Icons.logout_rounded,
                    expand: true,
                    onPressed: () {
                      Navigator.of(context).popUntil((r) => r.isFirst);
                      AuthService.instance.signOut();
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow(this.icon, this.label, this.value);
  final IconData icon;
  final String label;
  final Object? value;

  @override
  Widget build(BuildContext context) {
    // An empty Designation / Department is left out, not shown as "—".
    if (value is! String || (value as String).trim().isEmpty) return const SizedBox.shrink();
    final text = value as String;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      child: Row(
        children: [
          Icon(icon, size: 18, color: const Color(0xFF334155)),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Caps(label),
                const SizedBox(height: 2),
                Text(
                  text,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.w600, color: Brand.heading),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Profile › "App update": this phone's version, a dot when a newer
/// version is waiting; opens the App update screen.
class _AppUpdateRow extends StatelessWidget {
  const _AppUpdateRow();

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: AppUpdater.instance,
      builder: (context, _) {
        final up = AppUpdater.instance;
        final r = up.latest;
        final value = up.hasUpdate && r != null
            ? 'Version ${r.versionName.isEmpty ? r.versionCode : r.versionName} available'
            : (up.currentLabel.isEmpty ? 'Check for updates' : up.currentLabel);
        return InkWell(
          onTap: () {
            final nav = Navigator.of(context);
            nav.pop(); // close the profile popup
            nav.push(MaterialPageRoute(builder: (_) => const UpdateScreen()));
          },
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
            child: Row(
              children: [
                Badge(
                  isLabelVisible: up.hasUpdate,
                  smallSize: 8,
                  backgroundColor: Brand.primary,
                  child: const Icon(Icons.system_update_rounded, size: 18, color: Color(0xFF334155)),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Caps('App update'),
                      const SizedBox(height: 2),
                      Text(
                        value,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          color: up.hasUpdate ? Brand.primaryActive : Brand.heading,
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right_rounded, color: Brand.muted),
              ],
            ),
          ),
        );
      },
    );
  }
}

/// Portal user-chip popup: Lock now, Change app password - plus the phone's
/// fingerprint unlock switch. Shown only when the portal's app lock is on.
/// Equal-height, single-line pill buttons in the profile popup.
final ButtonStyle _lockBtnStyle = OutlinedButton.styleFrom(
  minimumSize: const Size(0, 34),
  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
  padding: const EdgeInsets.symmetric(horizontal: 16),
  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
);

class _AppLockActions extends StatelessWidget {
  const _AppLockActions();

  Future<void> _change(BuildContext context) async {
    final lock = AppLock.instance;
    String current = '', next = '', again = '';
    final saved = await showFormSheet(
      context,
      title: 'Change app password',
      saveLabel: 'Save',
      builder: (ctx, setS) => [
        AppTextField(
          label: 'Current app password',
          required: true,
          obscureText: true,
          textInputAction: TextInputAction.next,
          onChanged: (v) => current = v,
        ),
        AppTextField(
          label: 'New app password',
          required: true,
          obscureText: true,
          textInputAction: TextInputAction.next,
          onChanged: (v) => next = v,
          helperText: 'At least ${lock.minLength} characters',
        ),
        AppTextField(label: 'Type it again', required: true, obscureText: true, onChanged: (v) => again = v),
      ],
      onSave: () async {
        requireField(current, 'Current app password');
        if (next.length < lock.minLength) {
          throw 'The new app password must be at least ${lock.minLength} characters.';
        }
        if (next != again) {
          throw 'The two new passwords are not the same - type them again.';
        }
        await lock.setPassword(next, current: current);
      },
    );
    if (saved && context.mounted) showSnack(context, 'App password changed.');
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: AppLock.instance,
      builder: (context, _) {
        final lock = AppLock.instance;
        if (!lock.enabled || !lock.hasPassword) return const SizedBox.shrink();
        return Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Same height, one line each: "Lock now" only as wide as its
              // text, "Change app password" takes the rest.
              Row(
                children: [
                  OutlinedButton(
                    style: _lockBtnStyle,
                    onPressed: () {
                      Navigator.of(context).pop();
                      runAction(context, lock.lockNow);
                    },
                    child: const Text('Lock now', maxLines: 1),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: OutlinedButton(
                      style: _lockBtnStyle,
                      onPressed: () => _change(context),
                      child: const FittedBox(fit: BoxFit.scaleDown, child: Text('Change password', maxLines: 1)),
                    ),
                  ),
                ],
              ),
              FutureBuilder<bool>(
                future: lock.biometricAvailable(),
                builder: (context, snap) {
                  if (snap.data != true) return const SizedBox.shrink();
                  return SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    secondary: const Icon(Icons.fingerprint_rounded),
                    title: Text('Unlock with ${AppLock.bioName}'),
                    subtitle: Text(
                      lock.biometricEnabled
                          ? 'On - the app password is kept in this ${AppLock.deviceWord}\'s secure storage.'
                          : 'Turns on the next time you unlock with your app password.',
                    ),
                    value: lock.biometricEnabled,
                    onChanged: (v) async {
                      if (v) {
                        final pw = await promptDialog(
                          context,
                          title: 'Unlock with ${AppLock.bioName}',
                          message: 'Enter your app password once to turn this on.',
                          label: 'App password',
                          confirmLabel: 'Turn on',
                          obscure: true,
                        );
                        if (pw == null || pw.isEmpty || !context.mounted) {
                          return;
                        }
                        // Check it with the server before keeping it.
                        final ok = await runAction(context, () => lock.unlock(pw));
                        if (ok) await lock.enableBiometric(pw);
                      } else {
                        await lock.disableBiometric();
                      }
                    },
                  );
                },
              ),
            ],
          ),
        );
      },
    );
  }
}
