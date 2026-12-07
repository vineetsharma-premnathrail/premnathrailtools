import 'package:flutter/material.dart';

import '../auth/auth_service.dart';
import '../modules.dart';
import '../ui/app_frame.dart';
import 'dashboard/dashboard_page.dart';

/// Logged-in home = the portal Dashboard inside the portal shell
/// (WebShell: sidebar beside the page on a wide window, top bar + slide-in
/// menu on a phone).
class HomeShell extends StatelessWidget {
  const HomeShell({super.key});

  @override
  Widget build(BuildContext context) {
    final user = AuthService.instance.user ?? const <String, dynamic>{};
    final modules = modulesFor(user);
    return WebShell(
      current: null,
      child: DashboardPage(user: user, modules: modules),
    );
  }
}
