import 'dart:math' as math;

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:msal_auth/msal_auth.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api/api_client.dart';
import '../auth/auth_service.dart';
import '../config.dart';
import '../theme.dart';

// The portal's login page (frontend/src/app/login/page.tsx:176-316): a warm
// gradient with six soft colour blobs, one ivory card, the orange login
// button. Owner rule: the app says "Login", not "Sign in".

const _cardBg = Color(0xFFFCFAF7);
const _warmInk = Color(0xFF2E1C10);
const _warmText = Color(0xFF7A5A42);
const _warmMuted = Color(0xFFA8825F);
const _warmLink = Color(0xFFC07038);

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  bool _busy = false;
  String? _error;

  late final _legalLinks = <String, TapGestureRecognizer>{
    'Privacy Policy': TapGestureRecognizer()..onTap = () => _open('/legal/privacy-policy'),
    'Terms of Use': TapGestureRecognizer()..onTap = () => _open('/legal/terms-of-use'),
    'Permissions': TapGestureRecognizer()..onTap = () => _open('/legal/permissions'),
  };

  @override
  void dispose() {
    for (final r in _legalLinks.values) {
      r.dispose();
    }
    super.dispose();
  }

  Future<void> _open(String path) async {
    final url = '${AppConfig.portalUrl}$path';
    var ok = false;
    try {
      ok = await launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);
    } catch (_) {
      ok = false;
    }
    if (!ok && mounted) {
      setState(() => _error = 'The page could not be opened from here. Open $url in your browser.');
    }
  }

  Future<void> _signIn() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await AuthService.instance.signIn();
    } on MsalUserCancelException {
      // User closed the Microsoft page; nothing to report.
    } on MsalException catch (e) {
      // The raw Microsoft text (library codes) goes to the log only.
      debugPrint('Microsoft login failed: ${e.message}');
      _error = 'Microsoft login did not finish. Try again with your company account (@premnathrail.com); '
          'if it keeps failing, tell your administrator.';
    } catch (e) {
      _error = ApiClient.describe(e);
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final missing = AppConfig.missingSettings;
    final phone = MediaQuery.sizeOf(context).width <= Web.narrow;
    final notice = missing.isNotEmpty
        ? 'This copy of the app is not set up correctly (missing settings). '
            'Install the latest version from the portal or tell your administrator.'
        : _error;
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: Stack(
        fit: StackFit.expand,
        children: [
          const _LoginBackground(),
          SafeArea(
            // Scrolls when the card is taller than the screen (small phone,
            // landscape, large system font, an error box).
            child: LayoutBuilder(
              builder: (context, box) => SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: ConstrainedBox(
                  constraints: BoxConstraints(minHeight: math.max(0, box.maxHeight - 48)),
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 480),
                      child: _card(phone, notice, missing.isNotEmpty),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _card(bool phone, String? notice, bool setupMissing) {
    return Container(
      width: double.infinity,
      padding: EdgeInsets.all(phone ? 24 : 48),
      decoration: BoxDecoration(
        color: _cardBg,
        borderRadius: BorderRadius.circular(30),
        boxShadow: const [
          BoxShadow(offset: Offset(-1, 1), blurRadius: 0, color: Color.fromRGBO(40, 25, 10, .35)),
          BoxShadow(offset: Offset(-4, 5), blurRadius: 3, color: Color.fromRGBO(40, 25, 10, .32)),
          BoxShadow(offset: Offset(-25, 32), blurRadius: 26, spreadRadius: -6, color: Color.fromRGBO(40, 25, 10, .7)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 220,
            height: 48,
            padding: const EdgeInsets.all(3),
            clipBehavior: Clip.antiAlias,
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              boxShadow: const [
                BoxShadow(offset: Offset(-1, 1), blurRadius: 0, color: Color.fromRGBO(224, 98, 31, .35)),
                BoxShadow(offset: Offset(-3, 4), blurRadius: 3, color: Color.fromRGBO(224, 98, 31, .30)),
                BoxShadow(offset: Offset(-8, 11), blurRadius: 10, spreadRadius: -3, color: Color.fromRGBO(224, 98, 31, .50)),
              ],
            ),
            child: Image.asset('assets/logo.png', fit: BoxFit.contain, semanticLabel: 'Premnathrail'),
          ),
          const SizedBox(height: 28),
          const Text(
            'PREMNATHRAIL PORTAL',
            style: TextStyle(
                fontSize: 13, letterSpacing: 13 * .16, fontWeight: FontWeight.w600, color: Brand.secondary),
          ),
          const SizedBox(height: 13),
          const Text(
            'Welcome back',
            style: TextStyle(fontSize: 32, height: 1.2, letterSpacing: -.32, fontWeight: FontWeight.w700, color: _warmInk),
          ),
          const SizedBox(height: 10),
          const Text(
            'Login with your Microsoft account to continue.',
            style: TextStyle(fontSize: 16, height: 1.5, color: _warmText),
          ),
          const SizedBox(height: 30),
          if (notice != null) _NoticeBox(notice),
          _LoginButton(busy: _busy, enabled: !setupMissing, onPressed: _signIn),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 17, vertical: 15),
            decoration: BoxDecoration(
              color: const Color.fromRGBO(255, 255, 255, .5),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: const Color.fromRGBO(255, 255, 255, .7)),
            ),
            child: Row(
              children: const [
                Icon(Icons.info_outline_rounded, size: 17, color: _warmLink),
                SizedBox(width: 11),
                Expanded(
                  child: Text('Use your official work email address to log in.',
                      style: TextStyle(fontSize: 14, height: 1.4, color: Color(0xFF8A6547))),
                ),
              ],
            ),
          ),
          Container(
            height: 1,
            margin: const EdgeInsets.only(top: 30, bottom: 18),
            color: const Color.fromRGBO(180, 120, 80, .25),
          ),
          SizedBox(
            width: double.infinity,
            child: Text.rich(
              TextSpan(
                style: const TextStyle(fontSize: 12.5, height: 1.6, color: _warmMuted),
                children: [
                  const TextSpan(text: 'By using Premnathrail Portal, you agree to the '),
                  _link('Privacy Policy'),
                  const TextSpan(text: ', '),
                  _link('Terms of Use'),
                  const TextSpan(text: ', and '),
                  _link('Permissions'),
                  const TextSpan(text: '.'),
                ],
              ),
              textAlign: TextAlign.center,
            ),
          ),
          const SizedBox(height: 9),
          const SizedBox(
            width: double.infinity,
            child: Text('© 2026 Premnathrail. All rights reserved.',
                textAlign: TextAlign.center, style: TextStyle(fontSize: 12.5, color: _warmMuted)),
          ),
        ],
      ),
    );
  }

  TextSpan _link(String text) => TextSpan(
        text: text,
        recognizer: _legalLinks[text],
        style: const TextStyle(color: _warmLink, fontWeight: FontWeight.w600),
      );
}

/// The portal login background: the warm 287deg gradient and six soft blobs
/// (blob colours and positions from the page's markup, incl. the gold one).
class _LoginBackground extends StatelessWidget {
  const _LoginBackground();

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        const DecoratedBox(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              // 287deg: the near-transparent stop sits at the right / bottom-right.
              begin: Alignment(0.96, 0.29),
              end: Alignment(-0.96, -0.29),
              colors: [Color.fromRGBO(197, 10, 10, .02), Color(0xFFFAF6F0), Color(0xFFFDFCFA), Color(0xFFFFFFFF)],
              stops: [0, .30, .60, 1],
            ),
          ),
        ),
        LayoutBuilder(
          builder: (context, box) {
            final w = box.maxWidth, h = box.maxHeight;
            Widget blob(double size, Color c, {double? left, double? right, double? top, double? bottom}) => Positioned(
                  left: left,
                  right: right,
                  top: top,
                  bottom: bottom,
                  width: size,
                  height: size,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      // CSS radial-gradient(circle, c, transparent 70%): the
                      // circle reaches the farthest corner (0.707 of the box).
                      gradient: RadialGradient(radius: .7071, colors: [c, c.withValues(alpha: 0)], stops: const [0, .7]),
                    ),
                  ),
                );
            return ClipRect(
              child: Stack(
                children: [
                  blob(460, const Color.fromRGBO(255, 122, 69, .48), top: -.10 * h, left: .15 * w),
                  blob(500, const Color.fromRGBO(232, 90, 31, .34), bottom: -.15 * h, left: .35 * w),
                  blob(400, const Color.fromRGBO(99, 102, 241, .28), top: .20 * h, right: .05 * w),
                  blob(360, const Color.fromRGBO(16, 185, 129, .30), top: .55 * h, left: .05 * w),
                  blob(320, const Color.fromRGBO(236, 72, 153, .26), top: .05 * h, right: .25 * w),
                  blob(380, const Color.fromRGBO(234, 179, 8, .28), bottom: .05 * h, right: .30 * w),
                ],
              ),
            );
          },
        ),
      ],
    );
  }
}

/// Error / setup notice (portal: rgba(220,38,38,.08), 14 radius, #991B1B 12.5).
class _NoticeBox extends StatelessWidget {
  const _NoticeBox(this.message);
  final String message;

  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.only(bottom: 18),
        padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 13),
        decoration: BoxDecoration(
          color: const Color.fromRGBO(220, 38, 38, .08),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: const Color.fromRGBO(220, 38, 38, .25)),
        ),
        child: Row(
          children: [
            const Icon(Icons.error_outline_rounded, size: 15, color: Color(0xFFDC2626)),
            const SizedBox(width: 9),
            Expanded(
              child: Text(message, style: const TextStyle(fontSize: 12.5, height: 1.4, color: Color(0xFF991B1B))),
            ),
          ],
        ),
      );
}

/// Main button: 60 high, radius 17, orange gradient, white tile with the
/// four-colour Microsoft mark, 17 / 600 white label.
class _LoginButton extends StatelessWidget {
  const _LoginButton({required this.busy, required this.enabled, required this.onPressed});
  final bool busy;
  final bool enabled;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final active = enabled && !busy;
    return Opacity(
      opacity: !enabled ? .5 : (busy ? .75 : 1),
      child: Material(
        color: Colors.transparent,
        child: Ink(
          decoration: BoxDecoration(
            gradient: Web.primaryGradient,
            borderRadius: BorderRadius.circular(17),
            boxShadow: const [
              BoxShadow(offset: Offset(-1, 1), blurRadius: 0, color: Color.fromRGBO(224, 98, 31, .40)),
              BoxShadow(offset: Offset(-4, 5), blurRadius: 4, color: Color.fromRGBO(224, 98, 31, .35)),
              BoxShadow(offset: Offset(-12, 16), blurRadius: 14, spreadRadius: -3, color: Color.fromRGBO(224, 98, 31, .55)),
            ],
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(17),
            onTap: active ? onPressed : null,
            child: SizedBox(
              height: 60,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  if (busy)
                    const SizedBox(
                        width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  else
                    Container(
                      width: 30,
                      height: 30,
                      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(8)),
                      alignment: Alignment.center,
                      child: const SizedBox(width: 17, height: 17, child: CustomPaint(painter: _MicrosoftMark())),
                    ),
                  const SizedBox(width: 13),
                  Flexible(
                    child: Text(
                      busy ? 'Logging in…' : 'Login with Microsoft',
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: Colors.white),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// The Microsoft mark: four squares (portal svg, viewBox 23).
class _MicrosoftMark extends CustomPainter {
  const _MicrosoftMark();

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width / 23;
    void sq(double x, double y, Color c) => canvas.drawRect(Rect.fromLTWH(x * s, y * s, 10 * s, 10 * s), Paint()..color = c);
    sq(1, 1, const Color(0xFFF25022));
    sq(12, 1, const Color(0xFF7FBA00));
    sq(1, 12, const Color(0xFF00A4EF));
    sq(12, 12, const Color(0xFFFFB900));
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
