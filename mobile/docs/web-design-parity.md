# Web design parity spec (portal → Flutter)

Source of truth: the Next.js portal in `frontend/src`. Every value below is copied from code; `file:line` points at the
exact place to re-check. Paths are relative to `frontend/src/`. The Windows app should copy the desktop layout and the
Android app the phone-width layout (`feedback_app_design_matches_web`).

Conversion notes for Flutter:
- CSS `blur(Npx)` in `backdrop-filter` → `ImageFilter.blur(sigmaX: N, sigmaY: N)` (CSS blur radius is the standard deviation).
- CSS `box-shadow: x y B S c` → `BoxShadow(offset: Offset(x, y), blurRadius: B, spreadRadius: S, color: c)`.
  `inset` shadows have no direct equivalent: draw a 1px top line instead (see GLASS.innerHighlight).
- Hex-alpha suffixes used in code: `1a` = 10 %, `14` = 8 %, `26` = 15 %, `33` = 20 %.
- `rgba(r,g,b,a)` → `Color.fromRGBO(r,g,b,a)`.

---

## 1. Design tokens (`lib/theme.ts`)

### 1.1 Colours

| Group | Token | Value | Line |
|---|---|---|---|
| BRAND | primary | `#FF7A45` | theme.ts:19 |
| | primaryHover | `#FF6A2A` | :20 |
| | primaryActive | `#E85A1F` | :21 |
| | primarySoft | `#FFF2EB` | :22 |
| | primaryGlow | `#FFD8C7` | :23 |
| | primaryBorder | `#FFC3A8` | :24 |
| TEXT | heading | `#0F172A` | :28 |
| | body | `#1E293B` | :29 |
| | secondary | `#334155` | :30 |
| | muted | `#64748B` | :31 |
| | white | `#FFFFFF` | :32 |
| BG | bg1 / bg2 / bg3 / bg4 | `#EEF2FF` / `#F8FAFC` / `#FFF7F2` / `#FFFFFF` | :36-39 |
| BORDER | light / normal / strong | `rgba(15,23,42,.10)` / `.18` / `.28` | :43-45 |
| SUCCESS | primary, hover, light, border, text | `#16A34A #15803D #F0FDF4 #BBF7D0 #166534` | :48 |
| DANGER | same order | `#DC2626 #B91C1C #FEF2F2 #FECACA #991B1B` | :49 |
| WARNING | same order | `#F59E0B #D97706 #FFFBEB #FDE68A #92400E` | :50 |
| INFO | same order | `#2563EB #1D4ED8 #EFF6FF #BFDBFE #1E40AF` | :51 |
| PURPLE | same order | `#7C3AED #6D28D9 #F5F3FF #DDD6FE #5B21B6` | :52 |
| COLORS (alias) | cyan | `#06b6d4` | :143 |

Off-token neutrals used everywhere (warm "stone" greys, hard-coded in components):
`#57534e` (secondary button text, filter labels, sub-tab text), `#78716c` (inactive tab text, dialog body, icon colour),
`#a8a29e` (faint timestamps), `#1f1108` (dialog/dropdown title ink), `#44403c`, `#fafaf9`/`#faf9f7` (hover row tint),
`#e2e8f0` (sheet LINE), `#f8fafc`, `#fcfcfd` (sheet side column), `#C2410C` (accessible dark orange: active chip fill,
focus ring, selected option text), `#ea580c` (P2P "+ New" button).

### 1.2 Glass, shadows, gradients

| Token | Value | Line |
|---|---|---|
| GLASS.white | `rgba(255,255,255,.08)` | theme.ts:55 |
| GLASS.surface | `rgba(255,255,255,.12)` | :56 |
| GLASS.card | `rgba(255,255,255,.16)` | :57 |
| GLASS.strong | `rgba(255,255,255,.22)` | :58 |
| GLASS.border | `rgba(255,255,255,.24)` | :59 |
| GLASS.highlight | `rgba(255,255,255,.45)` | :60 |
| GLASS.shadow | `rgba(0,0,0,.18)` | :61 |
| GLASS.innerHighlight | `inset 0 1px 0 rgba(255,255,255,.35)` | :62 |
| GLASS.blur / blurStrong / blurLight | `blur(12px)` / `blur(16px)` / `blur(8px)` | :63-65 |
| SHADOWS.sm / md / lg | `rgba(15,23,42,.10)` / `.18` / `.30` | :69-71 |
| SHADOWS.glowOrange | `rgba(255,122,69,.28)` | :72 |
| SHADOWS.glass(false) | `0 12px 32px rgba(15,23,42,.16), 0 2px 6px rgba(15,23,42,.08), inset 0 1px 0 rgba(255,255,255,.35)` | :75-80 |
| SHADOWS.glass(true) (hover) | `0 20px 44px rgba(15,23,42,.22), 0 2px 6px rgba(15,23,42,.08), inset 0 1px 0 rgba(255,255,255,.35)` | :75-80 |
| GRADIENTS.primary | `linear-gradient(135deg, #FF7A45, #FF6A2A)` | :115 |
| GRADIENTS.page | `linear-gradient(160deg, #EEF2FF 0%, #FFF7F2 55%, #F8FAFC 100%)` | :116 |

### 1.3 CONTROL scale (every input, dropdown trigger, date field, button) — theme.ts:89-100

| Key | Value |
|---|---|
| height | 34 (= padY 8 + line 16 + padY 8 + 2 × 1px border) |
| heightSm | 28 (padYSm 5) |
| padY / padYSm | 8 / 5 |
| padX | 12 |
| radius | 10 |
| fontSize / fontSizeSm | 13 / 12 |
| lineHeight | 16px |

### 1.4 Radii (RADII, theme.ts:147-156)
`sm 8, md 12, lg 10, xl 18, 2xl 20, 3xl 22, 4xl 26, pill 9999`.
Values actually seen on surfaces: sidebar 22, glass Section/Card 22 (RADII['3xl']), list table card 18, FormSheet 18,
ConfirmDialog 18, DetailCard 18, dashboard panels 16, ModuleCard 15, notification panel 14, dropdown list 12,
table wrap 12, controls 10, sidebar nav item 10, error banner 10, popover 10.

### 1.5 Z layers (theme.ts:105-112)
`sticky 1, sheet 150, tour 2000, popover 3000, blocker 10000, lock 100000`. ConfirmDialog 200 (ConfirmDialog.tsx:48),
MessageDialog 300 (MessageDialog.tsx:162), mobile top bar 50, sidebar drawer 60, drawer backdrop 55 (globals.css:630-644).

---

## 2. Fonts and type scale

- Family: **Inter** (Google, latin subset) applied via `inter.className` on `<body>` (app/layout.tsx:2,6,23). The class
  beats the `body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, ... }` fallback (globals.css:29).
  Buttons/inputs inherit it (globals.css:505). Smoothing: antialiased (globals.css:20).
- Default body text colour `#111827` (globals.css:28); components set their own.
- Numbers in tables: `font-variant-numeric: tabular-nums` (ui.tsx:150) → Flutter `FontFeature.tabularFigures()`.

| Role | Size / weight / extras | Source |
|---|---|---|
| Dashboard greeting h1 | 26 / 700, line-height 1.2, TEXT.heading | dashboard/page.tsx:353 |
| List page title h1 | 24 / 700, TEXT.heading | store/page.tsx:137; p2p/page.tsx:114 |
| Detail page title h1 | 22 / 700 | store/[id]/page.tsx:293 |
| Detail eyebrow ("Store & Inventory · Item Master") | 11.5 / 600, letter-spacing .05em, UPPERCASE, TEXT.muted | store/[id]/page.tsx:290 |
| FormSheet / FormPage title | 20 / 700, `#0f172a` | FormSheet.tsx:177, :227 |
| DetailSummary h2 | 20 / 700 | ui.tsx:369 |
| ConfirmDialog / MessageDialog title | 16 / 700, `#1f1108` | ConfirmDialog.tsx:83 |
| Side-panel record number | 16 / 700 | P2PRequestSidePanel.tsx:99 |
| SheetSection heading h4 | 15 / 700 | FormSheet.tsx:128 |
| Body / table cell | 13 (CONTROL.fontSize) | ui.tsx:144 |
| Detail row value | 13.5, line 20px | ui.tsx:395 |
| Dialog message | 13.5, line-height 1.6, `#78716c` | ConfirmDialog.tsx:84 |
| Sheet label | 12.5 / 600, `#334155`, margin-bottom 6 | FormSheet.tsx:27 |
| Hint / caption | 12, `#64748b` | FormSheet.tsx:28 |
| Field label (caps) | 11 / 600, letter-spacing .04em, UPPERCASE, TEXT.muted, mb 6 | ui.tsx:220 |
| Section title (caps) | 12 / 600, .05em, UPPERCASE, TEXT.secondary, mb 14 | ui.tsx:229 |
| Card title (caps) | 11.5 / 600, .05em, UPPERCASE, TEXT.heading | ui.tsx:249 |
| Dashboard section label | 11 / 600, .08em, (text already caps), TEXT.muted | dashboard/page.tsx:264 |
| Sidebar "NAVIGATION" | 10 / 600, .08em, TEXT.muted | Sidebar.tsx:217-220 |
| Table header | 11 / 700, .04em, UPPERCASE, TEXT.muted (list pages: 600 weight, .05em) | ui.tsx:130-134; store/page.tsx:202 |
| Pill | 11 / 700, line 16px | ui.tsx:340 |
| Info-row label (caps) | 10.5 / 600, .04em | ui.tsx:258 |

Phone (≤640px) bumps (globals.css:792-798): field-label 12.5, section-title 13, card-title 12.5, info-row-label 11.5,
info-row-value 14; inputs/selects/textareas 16px (globals.css:784-786, iOS zoom guard — optional for Android).

---

## 3. App shell — desktop (> 900px)

### 3.1 Shell container (dashboard/layout.tsx:45-56)
`display:flex; height:100vh; overflow:hidden; padding:16; gap:16`. Children left→right: sidebar (fixed width), `<main>`.

### 3.2 Background
- `.animated-gradient-bg` (globals.css:213-218): `linear-gradient(287deg, #c50a0a05 0%, #faf6f0 30%, #fdfcfa 60%, #ffffff 100%)`.
  `#c50a0a05` = `rgba(197,10,10,0.02)` (almost transparent). **Animation: none** (the `gradientAngleLoop` keyframes at :208
  exist but are switched off). 287deg ≈ "towards the left, slightly up": the near-transparent stop is at the right/bottom-right.
- Under it, `body` gradient (globals.css:27): `linear-gradient(160deg, #eef2ff 0%, #fff7f2 55%, #f8fafc 100%)`.
- Overall impression: warm ivory/off-white page (`#faf6f0` → `#fdfcfa` → white), not a saturated backdrop.

### 3.3 Colour blobs (dashboard/layout.tsx:69-75)
Container: `position:absolute; inset:0; overflow:hidden; pointer-events:none; z-index:-1`. Each blob: circle,
`background: radial-gradient(circle, COLOR, transparent 70%)`, `filter: blur(8px)`, no animation (`.bg-blob` animation none, globals.css:233).

| # | Position | Size | Colour |
|---|---|---|---|
| 1 | top -10 %, left 15 % | 460 × 460 | `rgba(255,122,69,0.48)` orange |
| 2 | bottom -15 %, left 35 % | 500 × 500 | `rgba(232,90,31,0.34)` deep orange |
| 3 | top 20 %, right 5 % | 400 × 400 | `rgba(99,102,241,0.28)` indigo |
| 4 | top 55 %, left 5 % | 360 × 360 | `rgba(16,185,129,0.30)` green |
| 5 | top 5 %, right 25 % | 320 × 320 | `rgba(236,72,153,0.26)` pink |

**Caveat (verify on a screenshot before copying):** `.app-shell` is `position:relative` with no z-index and no other
stacking-context property, so by CSS paint order the `z-index:-1` blob layer paints *under* the shell's own gradient,
which is opaque from its 30 % stop on. The blobs should therefore show only faintly where the gradient is still
translucent (right / bottom-right edge). If the Flutter build draws them at full strength the app will look more
colourful than the portal. Recommended: draw the blobs, then the gradient on top with the same stops, and compare
against the live portal.

### 3.4 Sidebar panel (Sidebar.tsx:128-166)
Outer wrapper (shadow only): `width 216` (collapsed 72), `position:sticky; top:16; height: calc(100vh - 32px)`,
`border-radius 22`, `box-shadow: -1px 1px 0 rgba(15,23,42,.14), -4px 5px 3px rgba(15,23,42,.10), -20px 26px 22px -6px rgba(15,23,42,.25)`
(offset shadow down-left), width transition `.28s cubic-bezier(.4,0,.2,1)`.
Inner `<aside>`: `padding 14px 14px` (collapsed `14px 12px`), `background GLASS.card rgba(255,255,255,.16)`,
`backdrop-filter blur(12px)`, `border 1px solid rgba(15,23,42,.12)`, radius 22, overflow hidden, column flex.
Top sheen line: 1px tall, `linear-gradient(90deg, transparent, rgba(255,255,255,.45), transparent)` (Sidebar.tsx:169).

### 3.5 Main panel (dashboard/layout.tsx:95)
`<main>`: `flex:1; min-width:0; padding:5; overflow:auto`. **No glass/background of its own** — the page content sits
directly on the background; glass comes from the cards inside each page. Page-level scroll is avoided: the tallest table
shrinks to fit the window and scrolls internally with a pinned header (hooks/useFitPageTable.ts, desktop only, min table
height 220).

Scrollbars (globals.css:459-483): 10px, transparent track with 10px margin, thumb `rgba(100,116,139,.35)` with 3px
transparent border (looks ~4px), fully rounded; hover `rgba(100,116,139,.6)`. Sidebar list scrollbar 4px, thumb
`rgba(15,23,42,.15)` (globals.css:680-689).

---

## 4. App shell — phone (≤ 900px)

Breakpoints in use:

| px | What changes | Source |
|---|---|---|
| ≤ 900 | Shell becomes column, sidebar → drawer, top bar appears, page scrolls normally, form/table fitting off | globals.css:611-650; useFitPageTable.ts; FormSheet.tsx:245 |
| ≤ 1024 | `.ui-cols` side-by-side panes stack to 1 column; `.grid-3/.grid-4` → 2 columns | globals.css:584-586, :770-773 |
| < 1180 | List + detail split view becomes a right-side drawer | POTrackingList.tsx:47 |
| ≤ 640 | Toolbars stack full width; module tabs icon-only; `.grid-*` → 1 column; label size bumps | globals.css:576-579, :654-657, :775-777, :792-798 |
| ≤ 600 | Dashboard row meta (requester · date) hidden | dashboard/page.tsx:480 |
| 641-1399 | Module tab icons hidden (labels only) | globals.css:959-961 |
| ≥ 1100 | FormPage two columns scroll independently | globals.css:919-931 |

### 4.1 Shell (globals.css:611-650)
`.app-shell`: padding 0, gap 0, `flex-direction: column`, height auto, min-height 100vh, overflow visible.
`.dashboard-main`: padding 5px.

### 4.2 Mobile top bar (dashboard/layout.tsx:77-87)
`display:flex` (hidden > 900), `position:sticky; top:0; z-index:50`, `padding 12px 16px`, gap 12, align center,
`background GLASS.strong rgba(255,255,255,.22)`, `backdrop-filter blur(12px)`, `border-bottom 1px solid rgba(255,255,255,.24)`.
Total height ≈ 63 (12 + 38 + 12 + 1).
- Menu button: 38 × 38, radius 10, `border 1px solid rgba(255,255,255,.24)`, `background rgba(255,255,255,.5)`,
  Phosphor `List` icon 20px, colour `#3a2416`.
- Logo: `/logo.png`, 130 × 26, radius 6, `object-fit: contain`.
- No title, no bell in the bar (the bell lives in each page's nav row).

### 4.3 Drawer + backdrop (globals.css:603-645)
- `.app-sidebar`: `position:fixed; top:0; left:0; height:100vh; z-index:60; transform: translateX(-100%)`;
  open → `translateX(0)`; `transition: transform .25s ease`.
- The Sidebar component inside is unchanged: 216 wide, radius 22, sticky `top:16`, height `100vh - 32` — so it shows as
  a floating rounded glass card 16px from top and bottom, flush to the left edge (wrapper radius forced 0 but the inner
  aside keeps 22).
- Backdrop: `position:fixed; inset:0; background rgba(15,15,15,0.45); z-index:55`; tap closes. Drawer also closes on
  every navigation (layout.tsx:30, Sidebar `onNavigate`).
- Collapsed state (72px) is remembered in localStorage `sidebar-collapsed` and applies on phone too.

---

## 5. Sidebar in detail (`components/Sidebar.tsx`)

### 5.1 Header row (:170-213)
Row: flex, gap 10 (collapsed: column, gap 8, centred), padding `0 6px`, margin-bottom 12.
- Logo: 118 × 26 (collapsed 26 × 26), radius 8, `object-fit: cover`, `object-position: left center`, width animates .28s.
- Collapse toggle: 28 × 28, radius 8, no border, margin-left auto; idle transparent + TEXT.muted; hover
  `rgba(15,23,42,.07)` + TEXT.heading; Phosphor `SidebarSimple` 18 (hover weight fill; mirrored when collapsed).

### 5.2 Section label (:215-231)
"NAVIGATION": 10 / 600, letter-spacing .08em, TEXT.muted, padding `0 6px`, margin-bottom 8; fades out when collapsed.

### 5.3 Nav list box (:233-342)
Outer box: `flex:1; border-radius 16; border 1px solid rgba(15,23,42,.12); overflow hidden`.
`<nav>`: column, gap 3, padding 5, vertical scroll.
Bottom fade: 22px tall, `linear-gradient(to bottom, rgba(255,255,255,0), rgba(255,255,255,.85))`, radius `0 0 16 16`.

Nav item (:290-335):

| Property | Value |
|---|---|
| height | 36 |
| padding | `0 6px 0 10px` (collapsed `0 8px`, centred) |
| gap icon→label | 9 |
| radius | 10 |
| font | 13; weight 500 (active 600) |
| colour | TEXT.secondary `#334155` (active `#FFFFFF`) |
| background | transparent (active `GRADIENTS.primary` 135deg `#FF7A45→#FF6A2A`) |
| shadow | none (active `0 2px 6px rgba(224,98,31,.3)`) |
| icon | Phosphor, 15px, regular weight |
| hover (desktop) | `translateX(4px)`, background `rgba(255,122,69,.10)`; icon `translateX(2px) scale(1.12)` + `drop-shadow(0 0 4px rgba(255,122,69,.8))`; transitions `.2s cubic-bezier(.34,1.56,.64,1)` (globals.css:677-702) |
| label | ellipsis; hidden when collapsed (opacity + max-width .18s/.28s) |

Order and icons (:17-38, :86-120): Dashboard `House`, My Approvals `Tray` (only approvers), Service Module `Briefcase`,
R&D `Flask`, CRM `Users`, Procurement `FileText`, Store & Inventory `Storefront`, Quality `ShieldCheck`,
Project Management `Kanban`, Finance & Accounts `CurrencyInr`, Organization `Buildings`; then the **UPCOMING** group:
Production `Factory`, Maintenance `Wrench`, Electrical `Lightning`, Hydraulic & Pneumatic `Drop`, HR & Admin
`IdentificationCard`, Design `PenNib`.

"UPCOMING (n)" disclosure (:259-276): margin `10px 0 4px`, padding `0 11px`; 10 / 700, .08em, TEXT.muted,
`CaretDown` 11 rotated -90deg when folded. Folded by default; open when current page is an upcoming module or sidebar
collapsed. Collapsed: a 1px divider `rgba(15,23,42,.12)`, margin `0 8px`.

### 5.4 Footer row (Feedback + What's New) (:344-362; globals.css:969-980)
Box: margin `8px 0`, padding 4, radius 14, `border 1px solid rgba(15,23,42,.12)`, flex gap 4; hidden when collapsed.
Each button: flex 1, padding `7px 8px`, gap 6, 12.5 / 500, `#57534e`, transparent, radius 12, centred;
icons `ChatCenteredDots` 17 / What's New icon; unseen dot 8 × 8 `#dc2626`. Hover: background `rgba(255,122,69,.1)` (globals.css:714-718).

### 5.5 User chip (:470-532)
Button: full width, flex, gap 8, padding `7px 10px` (collapsed `7px 0`), radius 12, no border,
`background GLASS.surface rgba(255,255,255,.12)`, `backdrop-filter blur(8px)`.
- Avatar: 28 × 28 circle, `GRADIENTS.primary`, initials (first letter of first two words, upper) 11 / 600 white.
- Presence dot: 9 × 9, `#22c55e`, `border 2px solid #fff`, at bottom -1 / right -1.
- Name 12 / 600 TEXT.heading (ellipsis); role 10, TEXT.muted, capitalised, underscores → spaces.
- `CaretUp` 12 TEXT.muted, rotates 180deg when menu open.

### 5.6 Profile popup (:369-466)
Portaled popover anchored to the chip (opens above when near the bottom), width 260, max-height 600,
`background #fff; radius 20; no border; box-shadow SHADOWS.glass()`. Opens on click; closes 150ms after pointer leaves.
1. Header: padding `20px 16px 18px`, `linear-gradient(135deg, #1e293b, #0f172a)` + dot grid overlay
   (`radial-gradient(rgba(255,255,255,.15) 1px, transparent 1px)`, 14 × 14, opacity .5). Avatar 44 circle, gradient,
   15 / 600, shadow `0 4px 12px rgba(0,0,0,.3)`; name 14 / 600 white; role pill: pillStyle white, background
   `rgba(255,255,255,.18)`, 10.5 / 600, capitalised.
2. Details: padding `14px 16px 8px`, gap 14. InfoRow ×3 (Email `Envelope`, Designation `Briefcase`, Department
   `Buildings`): icon tile 30 × 30 radius 8 `rgba(255,255,255,.4)` colour TEXT.secondary; label 10 / 600 .06em caps
   TEXT.muted; value 13 / 600 TEXT.heading ellipsis (Sidebar.tsx:540-567). Then the desktop-app download block.
3. Actions: padding `10px 14px 14px`. Row (gap 8, wrap): "Lock now", "Change app password" — secondary buttons with
   `border 1px solid rgba(255,255,255,.24)`, `background rgba(255,255,255,.6)`. Then full-width "Get the Android app"
   (same style), then full-width danger "Sign out" with `SignOut` 15 icon.

---

## 6. Dashboard home (`app/dashboard/page.tsx`)

Root: padding-bottom 32.

### 6.1 Greeting row (:351-361)
Flex, space-between, gap 12, margin-bottom 20. Left: baseline row, wrap, column-gap 14, row-gap 2:
h1 "Good morning|afternoon|evening, <first name>" 26 / 700 (morning < 12h, afternoon < 17h, :543-548); date
`en-IN` long format ("Monday, 7 December 2026") 14 TEXT.muted. Right: bell in a pill — padding `4px 6px`, radius 999,
`GLASS.card`, `border 1px GLASS.border`, `SHADOWS.glass()`.

### 6.2 KPI strip (:364-375)
Grid `repeat(auto-fit, minmax(200px, 1fr))`, gap 12, margin-bottom 18. Each card is a link with `panelStyle`
(:260-263: radius 16, GLASS.card, blur 12, border GLASS.border, SHADOWS.glass(), padding overridden to `12px 14px`).
Label 12.5 / 600 TEXT.secondary; count 26 / 700 line 1.2, colour `#E85A1F` when > 0 else TEXT.heading, margin `2px 0`;
hint 12 TEXT.muted (overdue hint in DANGER.primary). Cards: Approvals waiting, My open tasks, + server summary cards.
Hover: `translateY(-2px)` (.15s). Loading: shimmer block 44 × 24.

### 6.3 "NEEDS YOUR ACTION" panel (:382-470)
One column grid, gap 16, margin-bottom 26; panelStyle padding 16. Section label caps (11 / 600 .08em) mb 10.
Sub-blocks in order: Approved POs to send (P2P users), Returned to you for changes, Approvals (n) + "View all →",
My tasks (n) + "View all →". Sub-heading 13 / 700 TEXT.heading; "View all →" 12.5 / 600 `#E85A1F`.
Dividers: `border-top 1px BORDER.light`, margin `4px 0 6px`. Max 5 rows each.
Row (`rowLink` :265-267): flex, gap 10, padding `9px 10px`, radius 10, TEXT.body; hover background
`rgba(255,122,69,.08)`. Row = [type pill] [bold reference · title, 13, ellipsis, flex 1] [meta 12 TEXT.muted].
Approval type pill: 11 / 600, `#E85A1F` on `#FFF2EB`, border `1px #FFC3A8`, radius 999, padding `1px 8px`.
Overdue task meta: DANGER.primary weight 600 ("3d overdue · 04 Dec 2026").
All-clear state: centred, padding `24px 12px`, gap 6, `CheckCircle` 36 duotone `#16A34A`, "You're all caught up"
15 / 700, explanation 12.5 TEXT.muted. Errors: 12.5 DANGER.text inline `role=alert`.
Skeleton rows (:533-541): bars 18px tall, widths 92 %, 83 %, 74 % …, radius 6, shimmer
`linear-gradient(90deg, rgba(15,23,42,.06) 25%, rgba(15,23,42,.12) 50%, rgba(15,23,42,.06) 75%)`, 200 % size, 1.2s linear loop.

### 6.4 "YOUR APPLICATIONS" (:486-527)
Label caps mb 12. Grid `repeat(auto-fill, minmax(max(240px, calc((100% - 48px) / 5)), 1fr))`, gap 12 → 5 columns on a
wide desktop, fewer as width drops, 1 column below ~500px. Then a "▸ COMING SOON (n)" toggle (11 / 600 .08em `#475569`,
margin `32px 0 14px`) revealing the same grid for upcoming modules.

ModuleCard compact (`components/ModuleCard.tsx`):
- Card: radius 15, overflow hidden, `background linear-gradient(160deg, <accent 10 % mixed into #fff> 0%, #fff 45%)`,
  border `1px solid #e5e7eb`, shadow `0 2px 8px rgba(15,23,42,.05)`; hover `0 6px 18px rgba(15,23,42,.1)`,
  `translateY(-3px)`, gradient `accent 18 % → #fff 55 %`; press `translateY(-1px) scale(.97)` (:83-137).
- Body: 2-column grid `[1fr | auto]`, column gap 10, padding `14px 16px` (:106-112).
- Head: icon tile 28 × 28 radius 8, background `iconBg`, colour `iconColor`, 3-layer accent shadow
  (`-1px 1px 0 accent35%, -3px 4px 3px accent30%, -8px 11px 10px -3px accent50%`); title 13.5 / 700 `#000`; gap 8; mb 6.
- Description: 12, `#475569`, line-height 1.4, max 2 lines (compact).
- Arrow: 22 × 22 circle, white, `border 1px #e2e8f0`, `ArrowRight` 12 `#334155`; hover moves 3px right and turns accent.
- Hover "goo" blobs (accent 30 % on white, scale 0 → 1, .45s overshoot) — decorative; optional in Flutter.

Module accents (title · iconColor · iconBg) — page.tsx:33-239:

| Module | iconColor | iconBg | bar gradient |
|---|---|---|---|
| Service Module | `#FF6A2A` | `rgba(255,122,69,.14)` | `#FF7A45→#FF6A2A` |
| R&D | `#2563eb` | `rgba(59,130,246,.12)` | `#3b82f6→#60a5fa` |
| Electrical | `#ca8a04` | `rgba(202,138,4,.12)` | `#ca8a04→#eab308` |
| Hydraulic & Pneumatic | `#0369a1` | `rgba(3,105,161,.12)` | `#0369a1→#0ea5e9` |
| Project Management | `#4f46e5` | `rgba(99,102,241,.12)` | `#6366f1→#818cf8` |
| Finance & Accounts | `#d97706` | `rgba(245,158,11,.12)` | `#f59e0b→#fbbf24` |
| HR & Administration | `#db2777` | `rgba(236,72,153,.12)` | `#ec4899→#f472b6` |
| Organization | `#475569` | `rgba(100,116,139,.12)` | `#64748b→#94a3b8` |

(CRM, Procurement, Store, Quality, Production, Maintenance, Design rows are at page.tsx:60-149 — same shape; copy them
from there.) Short descriptions: `SHORT` map, page.tsx:242-258. Live order: Service, R&D, CRM, Procurement, Store,
Quality, Project Management, Finance, Organization (page.tsx:206).

### 6.5 Dashboard on phone
Same structure, single column: greeting wraps (date drops under the name), KPI cards 1 per row below 412px content
width (2 × 200 + 12 gap), action rows hide the right-hand meta ≤ 600 (:480), module cards 1 column. The bell pill stays top-right of the
greeting row.

---

## 7. Module page anatomy (example: Store › Item Master, `app/dashboard/store/page.tsx` + `components/store/StoreNav.tsx`)

Vertical order: **sub-nav (tabs + gear/help/bell cluster) → header row (title + count chips | action buttons) →
toolbar (search + Filter) → table card**. The sub-nav is always above the header (memory rule `feedback_nav_above_header`).

### 7.1 Module sub-nav (StoreNav.tsx:122-193)
Wrapper margin-bottom 24. Row: flex, gap 12, `border-bottom 1px solid rgba(0,0,0,.08)`.
- Tab strip (`.nav-tabs-scroll`): flex gap 4, no wrap, horizontal scroll with hidden scrollbar, edge fade masks 36px
  when more tabs are hidden (globals.css:936-958) and 26 × 26 round ‹ › arrows (white, `border 1px rgba(0,0,0,.12)`,
  shadow `0 2px 6px rgba(15,23,42,.12)`, glyph 18 `#44403c`).
- Tab: flex, gap 6, padding `10px 14px`, margin-bottom -1, **12.5 / 600, letter-spacing .02em, UPPERCASE**, colour
  `#78716c`, `border-bottom 2px transparent`; **active colour `#FF6A2A` + `border-bottom 2px solid #FF6A2A`**; radius
  `10 10 0 0`; hover background `rgba(217,217,217,.22)` (globals.css:662-669). Icon Phosphor 15 before the label.
- Right cluster (`.nav-cluster`, min-width 122, padding-bottom 8, gap 8): **NavSettingsGear → Tour "?" → NotificationBell**.
  - Gear (NavSettingsGear.tsx:9-16): 34 × 34 circle, `background rgba(255,255,255,.7)`, `border 1px rgba(0,0,0,.1)`,
    `Gear` 15 `#78716c`; active (on a settings page) border + icon `#FF7A45`.
  - Help (TourButton.tsx:42-66): 34 × 34 circle, same background/border, `Question` 17 `#78716c`, no shadow.
  - Bell (NotificationBell.tsx:337-376): 36 × 36 circle, `#fff`, `border 1px rgba(0,0,0,.1)`, `Bell` 17 `#57534e`;
    unread badge min 16 × 16, `#dc2626`, white 9.5 / 700, at top -2 / right -2, text "9+" above 9.
- Second row of sub-tab pills (when the active group has > 1 page) (StoreNav.tsx:166-191): margin-top 14, gap 8, wrap.
  Pill: padding `7px 14px`, radius 9999, 12.5 / 600; idle `#57534e` on `rgba(0,0,0,.04)` border `rgba(0,0,0,.08)`;
  active white on `#FF6A2A`, border `#FF6A2A`.

Notification panel (NotificationBell.tsx:378-490): absolute under the bell (top 44, right 0), width 340, white, radius 14,
`border 1px rgba(0,0,0,.08)`, shadow `0 12px 32px rgba(0,0,0,.12)`, max-height 420 scroll. Header padding `12px 16px`
("Notifications" 13 / 600 `#1f1108`; "Mark all read" 11.5 / 600 `#FF7A45`; On/Off toggle 11 / 600 bordered radius 8
padding `3px 8px`). Item: padding `10px 16px`, divider `rgba(0,0,0,.04)`, unread background `rgba(244,113,59,.04)`;
title 12.5 / 600, message 12 `#78716c`, time 10.5 `#a8a29e`.

### 7.2 Header row (store/page.tsx:135-154)
Flex, space-between, align start, gap 12, wrap, margin-bottom 8.
Left: h1 24 / 700 TEXT.heading margin `0 0 8px`, then count chips (gap 8, wrap). Variant (p2p/page.tsx:113-120):
title then chips at margin-top 10, block margin-bottom 14.
Right: action buttons, gap 10, wrap: secondary buttons (Find duplicates, Export, Import) then the **primary** "+ Add Item"
(`+` glyph 17px line-height 1, margin-right 6). P2P uses a stronger "+ New …" button: `#ea580c` fill,
`border 1px #c2410c`, white 13.5 / 600, padding `10px 14px`, radius 10 (p2p/page.tsx:21).

### 7.3 Count chips — StatChip (ui.tsx:172-191)
Pill: inline-flex, gap 6, padding `3px 12px`, radius 9999, 12 / 600 label `#57534e`; number first, 15 / 700 in the
chip colour, `toLocaleString('en-IN')`. Idle: background `rgba(255,255,255,.7)`, border `1px rgba(0,0,0,.08)`.
**Active (filter on): background = colour at 8 % (`${color}14`), border = colour.** Clicking toggles that filter;
clicking an active chip clears it. Typical colours: All/total `#3b82f6`, pending `#ea580c`, in progress `#ca8a04`,
closed `#16a34a`, needs review `#d97706`.

### 7.4 Toolbar: search + Filter (store/page.tsx:161-194)
Row: flex, gap 10, wrap, margin-bottom 16, align center.
- Search input: inputStyle, `flex: 1 1 360px; min-width 260; max-width 520`, background `rgba(255,255,255,.7)`; placeholder
  describes searchable fields. Debounced 300ms. (PO list variant: fixed width 280, right-aligned with chips on the left,
  POTrackingList.tsx:211-224.)
- **FilterMenu** (FilterMenu.tsx:63-99): one secondary button "Filter" with `FunnelSimple` 15; when any filter is on:
  border `#ff7a45`, text `#c2410c`, icon weight fill, badge min 18 × 18 radius 9 `#ff7a45` white 11 / 700 with the count.
  Panel: AnchoredPopover aligned right, min-width 300, max-height 520 (white, radius 10, `border 1px rgba(0,0,0,.08)`,
  shadow `0 12px 30px rgba(0,0,0,.12)`); padding 14, gap 10; each field = label 12 / 600 `#57534e` over a SearchableSelect
  (first option "All …"); footer: "Clear filters" (secondary, 50 % opacity when nothing to clear) left, "Done" right.
  Closes on outside click / Escape. Dependent fields appear only when the parent is chosen (Type → Category → Subcategory).
- "Clear filters" text link (when any filter/search set): transparent, `#E85A1F` 13 / 600.

### 7.5 Data table (store/page.tsx:196-240; shared styles ui.tsx:115-150)
- Card: radius 18, `GLASS.card`, blur 12, `border 1px GLASS.border`, `SHADOWS.glass()`, overflow auto; height computed so
  it ends at the bottom of `<main>` (min 260) — only the table scrolls (:44-60). (PO variant `PO_CARD`: blur 28px,
  max-height `100vh - 330`, min 120 — POTrackingShared.tsx:25-29.)
- Shared wrap alternative `TableScroll` (ui.tsx:118-125): radius 12, `border 1px BORDER.light`, background
  `rgba(255,255,255,.55)`, max-height `100vh - 320`.
- Header cell: **sticky top 0**, background **`#fdf1e6`** (warm peach), padding `12px 16px` (shared: `10px 12px`),
  11 / 600–700, .04–.05em, UPPERCASE, TEXT.muted, no wrap. No vertical borders.
- Body cell: padding `12px 16px` (shared `9px 12px`; PO `10px 8px`), 13, TEXT.body / TEXT.secondary; first column
  (code) 600 TEXT.body nowrap; secondary line under a value 11.5 TEXT.muted margin-top 2.
- Row separator: `border-top 1px solid rgba(0,0,0,.05)` (shared: BORDER.light). **No zebra striping.**
- Row height ≈ 13px text × line + 24 padding ≈ 41-44px (store); shared style ≈ 36-38px.
- Clickable row: `cursor:pointer`; hover background `rgba(244,113,59,.04)` (globals.css:851-854); press opacity .85.
  Selected row (split view): background `rgba(255,122,69,.10)`; overdue row `rgba(220,38,38,.045)` + 3px left edge
  inset `#dc2626` (due soon `#d97706`) (POTrackingList.tsx:300-302).
- Number columns right-aligned, tabular figures, nowrap (ui.tsx:149-150).
- Sorting: header text is a transparent button; active column shows ` ↑` / ` ↓` after the label (POTrackingList.tsx:276-283).
  Default sort = code/id ascending.
- Long text: TableFit (components/shared/TableFit.tsx) gives fixed layout and cuts cells with "…" (full text in tooltip);
  columns ≤ 170px natural width are never cut. A table with no marked cut column that can't fit scrolls sideways.
- Loading / empty: a single full-width row, padding 24 (PO 28), centred, 13, TEXT.muted: "Loading…" / a sentence that
  says why it is empty and what to do ("No items yet — use + Add Item to create the first one.").
- Pagination (POTrackingList.tsx:343-349): below the card, margin-top 10, space-between, 12.5 TEXT.muted
  "Showing 1–50 of 312 purchase orders" left; "← Previous" / "Next →" right using `pageBtnStyle` (ui.tsx:292-304:
  12.5 / 600, padding `6px 11px`, radius 12, `border 1px BORDER.normal`, white, `#57534e`, disabled opacity .5). Page size 50.
  Many lists load all rows instead (no pager).

### 7.6 Opening a record
Two patterns:
1. **New page** (most lists, e.g. Item Master): row tap → `router.push(recordPath(...))` (signed ref in URL).
2. **Split view** (P2P requisitions, PO tracking, PM/R&D task boards): grid `minmax(0,1fr) minmax(400px,460px)`, gap 16
   (POTrackingList.tsx:266); while open, low-value columns are dropped from the table. Side panel (P2PRequestSidePanel.tsx:246-251):
   glass card radius 18, `SHADOWS.glass()`, sticky top 12, height `100vh - 150`, min 420. Panel header padding
   `16px 18px 0`: number 16 / 700 + status pill, notes 12.5 TEXT.muted, small "Close" button top-right, small
   "Open <record>" button; then tabs; body padding `14px 18px 18px` scrolls.
   **< 1180px:** the panel becomes a right drawer: overlay `rgba(28,25,23,.35)`, panel `width min(520px, 100vw)`, full
   height, background `#fffaf5`, shadow `-12px 0 40px rgba(0,0,0,.18)` (:235-244).

### 7.7 Detail page (store/[id]/page.tsx:270-301; ui.tsx:354-398)
- Sub-nav on top (same StoreNav).
- Header row: flex space-between, wrap, gap 12, margin-bottom 20. Left: eyebrow (11.5 / 600 caps .05em TEXT.muted, mb 4)
  + h1 22 / 700 (record code). Right (gap 10): Edit (secondary), Delete (danger), **"← Back" (secondary pill, last,
  top-right)**.
- Info banner (e.g. needs review): padding `10px 14px`, radius 12, `#fffbeb` / border `#fde68a` / text `#92400e`, 13.
- Record body = one **DetailCard**: radius 18, **white** `#fff`, `border 1px #e2e8f0`, shadow `0 4px 16px rgba(15,23,42,.06)`,
  padding `22px 26px`, margin-bottom 20. DetailSummary: title 20 / 700, sentence 14 / 21px `#334155`, meta 13 `#64748b`
  with pills, bottom border `#e2e8f0`, padding-bottom 16. DetailGroup: padding `8px 0`, divider `#e2e8f0`, optional caps
  title 11.5 / 700 .05em `#64748b`. DetailRow: label column 190px 13 `#64748b`; value 13.5 / 20px `#0f172a`;
  gap 16, padding `8px 0`, wraps to label-over-value on a phone; empty shows "—".
- Edit mode = **FormPage** in place (see 8.4).

---

## 8. Components

### 8.1 Buttons (ui.tsx:31-113; globals.css:42-97, :829-868)
Base (`btnBase`): inline-flex centred, gap 6, 13 / 600, line 16, padding `8px 12px`, **min-height 34**, radius 10, nowrap.

| Kind | Fill | Border | Text | Source |
|---|---|---|---|---|
| Primary | `linear-gradient(135deg,#FF7A45,#FF6A2A)` | 1px transparent | `#fff` | ui.tsx:48-53 |
| Secondary | `#FFFFFF` | 1px `rgba(15,23,42,.18)` | `#57534e` | ui.tsx:55-60 |
| Danger | `rgba(220,38,38,.06)` | 1px `#FECACA` | `#DC2626` | ui.tsx:62-67 |
| Danger confirm (dialog) | `#dc2626` solid | transparent | `#fff` | ConfirmDialog.tsx:95 |
| Ghost / text link | transparent | none | `#E85A1F` or `#c2410c`, 13 / 600 | store/page.tsx:189-191 |
| Small (row actions) | as above | | 12; padding `5px 10px`; min-height **28**; gap 4 | ui.tsx:70-78 |
| Icon square | secondary, 34 × 34, padding 0 | | | ui.tsx:107-113 |
| Segment (2-4 choices) | idle white / active `#FFF2EB` | idle BORDER.normal / active `#FF7A45` | idle `#57534e` / active `#E85A1F` | ui.tsx:96-104 |
| Filter chip | idle white / active **`#C2410C`** | idle BORDER.normal / active transparent | idle `#57534e` / active white; radius 999; small size | ui.tsx:82-92 |
| Sheet buttons | primary solid colour (default `#2563eb`) + shadow `0 4px 12px <colour>33`; secondary white border `#e2e8f0` ink `#0f172a`; danger `#fff1f2` border `#fecdd3` text `#be123c`; padding `0 14px`; min-height 34; radius 10 | | | FormSheet.tsx:61-70 |

States:
- Resting shadow on every button without its own: `0 1px 3px rgba(15,23,42,.08), 0 1px 2px rgba(15,23,42,.04)` (globals.css:48).
- Hover (desktop): 2px ring `0 0 0 2px rgba(255,122,69,.22)` + `translateY(-1px)`; buttons styled inline keep their own
  fill/border/text (inline beats the CSS hover colour) (globals.css:51-57, :847-850). Transparent buttons: no ring, opacity .85.
- Press: `scale(.97)`; transitions .16s ease (globals.css:841, :859-862).
- Disabled: opacity .5–.7, `not-allowed` cursor.
- Keyboard focus: outline 2px `#c2410c`, offset 2 (globals.css:311-317).
- "← Back": always `secondaryBtnStyle`, text "← Back", the last button at the top-right of the header row
  (FormSheet.tsx:231; store/[id]/page.tsx:299).

### 8.2 Inputs (ui.tsx:15-28; globals.css:277-310)
`inputStyle`: full width, padding `8px 12px`, radius 10, `border 1px rgba(15,23,42,.18)`, background `#FFFFFF`, 13,
line 16, **min-height 34**, colour TEXT.body. Sheet variant `sheetInput` (FormSheet.tsx:26): border `#e2e8f0`, 13.5,
ink `#0f172a`. Placeholder `#94a3b8`-ish (browser default grey).
- Hover: border `#ffc3a8`, ring `0 0 0 2px rgba(255,122,69,.10)`.
- Focus: border `#ff7a45`, ring `0 0 0 2px rgba(255,122,69,.18)`; transitions .25s.
- Keyboard focus: outline `2px solid #c2410c`, offset 1, ring removed.
- Disabled (select trigger): background `#f5f5f4`, text `#78716c`.
- Textarea: grows vertically only; min-height ~70 in forms.
- Required marker: red `*` `#be123c` after the label (FormSheet.tsx:32). Error text under the field 12 `#b91c1c`, mt 6.

### 8.3 Select / SearchableSelect (shared/Select.tsx; erp/SearchableSelect.tsx:262-424)
No native dropdowns anywhere. Trigger = inputStyle box, flex space-between, gap 8; value text `#1f1108` (placeholder
`#78716c`, default "Select..."); `CaretDown` 14 `#78716c` rotating 180deg when open (.15s). Width defaults to the longest
option (≈ `Nch + 48px`, 6-40ch).
List (portaled, `position fixed`, z 3000): white, radius 12, `border 1px rgba(0,0,0,.08)`, shadow
`0 16px 36px rgba(0,0,0,.14)`; flips above the field near the bottom of the screen; search box for long lists.
Option: padding `9px 14px`, 13 / 500 line 16, `#1f1108`; keyboard/hover `#faf9f7`; **selected `rgba(244,113,59,.08)`,
text `#C2410C`, weight 700**; optional description line 11.5 `#78716c`; disabled opacity .45. Group header 10.5 / 700
.05em caps `#78716c`, padding `8px 14px 4px`. Empty: "No matches — try another word." 12.5. Optional sticky
"+ Add …" last row 13 / 700 `#C2410C`, top border `rgba(0,0,0,.06)`.

### 8.4 FormSheet popup (FormSheet.tsx:150-198) — every create/edit form
- Overlay: fixed, `rgba(15,23,42,.45)`, z 150, padding `24px 16px`, panel aligned **top-centre**. **No close on backdrop
  click** — only the header X, Cancel, or Escape (Escape ignored while saving).
- Panel: width 100 %, **max-width 960** (single-column forms ~560), max-height `100dvh - 48`, white, radius 18, shadow
  `0 24px 60px rgba(15,23,42,.25)`.
- Header: padding `20px 24px`, gap 14, bottom border `#e2e8f0`. Icon tile 42 × 42 radius 12 filled with `iconColor`
  (default `#2563eb`) and a white Phosphor icon 22; title 20 / 700 `#0f172a`; subtitle 13 `#64748b` mt 2; close = ghost X 20
  `#64748b` padding `6px 8px`.
- Body scrolls; header and footer fixed. `SheetColumns` (:278-285): left `flex 1 1 440px`, padding `20px 24px`, right
  border `#e2e8f0`; right side panel `flex 1 1 300px`, background `#fcfcfd`, padding `20px 24px`; wraps to stacked under ~760px.
- SheetSection: margin-bottom 22; head row gap 8 mb 12: icon 18 in section colour + h4 15 / 700.
- Footer: padding `16px 24px`, top border `#e2e8f0`, right-aligned, gap 10, wrap: **Cancel (secondary) then primary
  (e.g. "✓ Save Changes", "Saving…" while busy)**.
- Error banner at the top of the body (SheetError :139-148): padding `10px 14px`, mb 14, radius 10, background
  `rgba(220,38,38,.08)`, border `1px rgba(220,38,38,.2)`, text `#b91c1c` 13; several errors as a bullet list.
- Draft restored strip (DraftBanner.tsx:12-21): padding `8px 12px`, radius 10, `#eff6ff` / `#bfdbfe` / `#1e3a8a`, 13,
  small "Discard" button.
- File drop zone (:302-325): dashed `1.5px #cbd5e1` (drag-over `#2563eb` on `#eff6ff`), radius 12, padding `18px 12px`,
  paperclip 22 blue; file chips 12, padding `4px 10px`, radius 999, `#f1f5f9`.
- **FormPage** (full-page form for documents with lines, also edit mode): same header/footer inside a white card
  (radius 18, `border 1px #e2e8f0`, shadow `0 1px 3px rgba(15,23,42,.05)`), sub-nav above it, "← Back" in the header
  right, card height fitted to the window on desktop (> 900) so the body scrolls (FormSheet.tsx:202-240).

### 8.5 ConfirmDialog / MessageDialog (erp/ConfirmDialog.tsx; erp/MessageDialog.tsx)
Overlay `rgba(20,14,8,.35)`, centred, padding 16, fade-in .18s; panel pop-in .22s `cubic-bezier(.22,1,.36,1)` from
`scale(.94) translateY(6px)`, opacity 0 (globals.css:873-886). Panel: max-width 400 (Message 420), white, radius 18,
padding 24, shadow `0 24px 60px rgba(0,0,0,.25)`. Icon circle 44 × 44, mb 16: confirm danger `rgba(220,38,38,.1)` +
`Warning` 20 `#dc2626`; non-danger `rgba(244,113,59,.1)` + `#C2410C`; message variants success `#16a34a` (`Check`),
error `#dc2626` (`WarningCircle`), warning `#b45309` (`Warning`) on colour 10 %. Title 16 / 700 `#1f1108` mb 8;
message 13.5 / 1.6 `#78716c` mb 22. Buttons right-aligned, gap 10: Cancel (secondary, focused first for danger) +
Confirm (danger solid `#dc2626`, else primary gradient). MessageDialog: optional action button (secondary with colour
border/text) + OK in the variant colour. Load errors on list pages use MessageDialog "Failed to Load …" with "Reload".

### 8.6 Status pills (ui.tsx:338-346; colour maps)
`pillStyle(hex)`: inline-flex, 11 / 700, line 16, padding `2px 10px`, radius 9999, **background = hex at 10 %
(`${hex}1a`)**, text = darkened hex for 4.5:1 contrast (fixed map ui.tsx:313-319: `#16a34a/#22c55e/#10b981 → #166534`,
`#d97706/#f59e0b → #92400e`, `#eab308 → #854d0e`, `#94a3b8/#64748b → #475569`, `#2563eb/#3b82f6 → #1d4ed8`,
`#ff7a45 → #c2410c`; other hex darkened 5 % steps until 4.5:1). No border.

| Family | Hex | Examples |
|---|---|---|
| Success / done / active | `#16a34a`, `#15803D`, `#22c55e` | Approved, Received, Active, Paid |
| Pending / in approval / due soon | `#f59e0b`, `#d97706` | In approval, Partly received, Needs review |
| Info / open / with vendor | `#2563eb`, `#3b82f6` | Open, With vendor, Invoiced |
| Danger / rejected / overdue | `#dc2626`, `#EF4444` | Rejected, Returned (dashboard), Pending parts |
| Returned (P2P) | `#ea580c` | Returned |
| Purple | `#7c3aed`, `#8B5CF6` | Approved PO (P2P), Short-closed, Acknowledged |
| Cyan | `#0891b2`, `#06B6D4` | Awaiting PO, Scheduled |
| Neutral / draft / closed | `#94a3b8`, `#64748b`, `#78716c` (default) | Draft, Closed, Cancelled, Rev n |

Sources: POTrackingShared.tsx:85-88 (PO stages), lib/reports/palette.ts:9-13 (service requests/billing),
P2PRequestSidePanel.tsx:35-37 (line fulfilment). Priority badge: Urgent `#b91c1c` on `#fee2e2`, Standard `#475569` on
`#f1f5f9` (lib/priority.ts:31-36). Only two priorities exist.

### 8.7 Tabs
- Module tabs: see 7.1 (caps, orange underline 2px).
- In-record tabs (side panel, detail pages) (P2PRequestSidePanel.tsx:113-119): row gap 2, wrap, bottom border
  BORDER.light; tab padding `8px 12px`, 13 / 600, sentence case, idle `#78716c`, **active `#C2410C` + 2px underline `#FF7A45`**,
  transparent background.
- Segmented view switch: segmentBtnStyle (8.1), e.g. "Approved by me | My requisitions | All".

### 8.8 Cards / sections
- Glass `Section` (ui.tsx:226-233): padding 18, radius 22, GLASS.card, blur 12, border GLASS.border, SHADOWS.glass();
  caps title 12 / 600 .05em TEXT.secondary mb 14; content column gap 12. Hover (desktop): border `rgba(255,122,69,.22)`,
  shadow `0 8px 22px rgba(255,122,69,.07), 0 2px 6px rgba(15,23,42,.06)`, .2s (globals.css:325-333). No transform.
- Glass `Card` (ui.tsx:246-253): padding 16, radius 22, title 11.5 / 600 caps TEXT.heading mb 12, gap 10.
- Read-only record views use the **white DetailCard** (7.7), not glass.
- Form rows: `Row` = grid `auto-fit minmax(220px,1fr)` gap 12; `Row3` minmax 160 (ui.tsx:238-244).

### 8.9 Empty, loading, error, progress
- Empty table: centred sentence in the table (7.5). Empty page/section: glass box padding `28px 20px`, radius 16,
  title 14 / 600, text 12.5 TEXT.muted (dashboard/page.tsx:502-507).
- Loading: plain "Loading…" 13 TEXT.muted; dashboard uses shimmer skeletons (6.3). App boot: `LoadingSpinner`
  (jumping 48px square `#f08080`, shadow ellipse `#f08080` 31 % alpha, .5s loop; globals.css:376-438) on a grey page.
- Inline error banner (list pages) (POTrackingList.tsx:203-208): padding `10px 14px`, mb 16, radius 10,
  `rgba(220,38,38,.08)` / border `rgba(220,38,38,.2)` / text `#b91c1c` 13, flex space-between with a small "Try again".
- Every error text states the real reason and how to fix it (memory `feedback_real_error_messages`).
- **No toasts.** Global activity instead (GlobalActivity.tsx):
  - Any request > 300ms: 3px top progress bar, track `#FF7A45` at 15 %, a 30 %-wide sliding fill
    `linear-gradient(90deg, transparent, #FF7A45, #FF6A2A)`, 1.1s ease-in-out loop.
  - Save/approve/delete > 150ms: invisible click blocker; after 700ms a centred card: white, radius 14, padding
    `14px 18px`, border `#FFC3A8`, shadow `0 12px 32px rgba(15,23,42,.18)`; spinner 20px ring 2.5px `#FFD8C7` with
    `#FF6A2A` top, .8s; "Saving… please wait" 13.5 / 700 + hint 12 TEXT.muted; overlay `rgba(20,14,8,.12)`.
  - Uploads: bottom-right card `min(360px, 100vw - 32px)`, 16px from edges, per-file bar 6px radius 9999,
    blue `#2563EB` uploading, green `#16A34A` done, red `#DC2626` failed.
  - Success feedback = the dialog closes and the list refreshes; important results use MessageDialog success.

### 8.10 Checkbox (globals.css:102-192)
iOS-style 22 × 22, radius 7, `2px #ffc3a8` border on white; checked fill `#ff7a45`, white tick (draw-on .3s), bounce
scale 1→1.1→1 .3s; hover scale 1.05; red variant `#ef4444`.

### 8.11 Popovers (AnchoredPopover.tsx:240-251)
White, radius 10, `border 1px rgba(0,0,0,.08)`, shadow `0 12px 30px rgba(0,0,0,.12)`, 4px gap from the anchor, flips
above when < 160px room below, kept 8px inside the screen. Menus may close on outside click; popups/forms may not.

---

## 9. Phone-width differences (summary per item)

| Item | Desktop | Phone (≤ 900 unless stated) |
|---|---|---|
| Shell | 16px padding + gap, sidebar beside main, fixed 100vh, inner scroll | no padding, top bar + drawer, page scrolls as one, main padding 5 |
| Sidebar | always visible, 216 / 72 | off-canvas drawer, slide .25s, backdrop 45 % black |
| Module tabs | icon + CAPS label (icons hidden 641-1399) | ≤ 640: **icons only**, padding 10, label hidden; strip scrolls sideways |
| Gear / help / bell | right end of tab row | same place (cluster keeps min-width 122) |
| Header row | title left, actions right | wraps: actions drop under the title and wrap |
| Toolbar | search + Filter in one row | ≤ 640: each control full width; buttons share a row (`flex 1 1 auto`) |
| Count chips | inline row | wrap to several rows |
| Table | fitted card, inner scroll, sticky header | stays a table (no card list); TableFit cuts text, otherwise horizontal scroll; page scrolls (no height fitting) |
| Split view | table + 400-460 panel (≥ 1180) | right drawer `min(520, 100vw)` < 1180 |
| Side-by-side panes (`.ui-cols`) | grid | 1 column ≤ 1024 |
| Grids `.grid-2/3/4` | 2/3/4 cols | 3/4 → 2 at ≤ 1024; all → 1 at ≤ 640 |
| FormSheet | 960 max, two columns | full width minus 32px (overlay padding 16), columns stack, body scrolls, footer stays |
| FormPage | fitted to window, columns scroll separately ≥ 1100 | natural height, page scrolls |
| DetailRow | label 190 left of value | label above value (wraps) |
| Dashboard | 5-col module grid, KPI auto-fit | 1-col modules, KPI 1-2 cols, row meta hidden ≤ 600 |
| Labels | 10.5-12 caps | bumped (field 12.5, section 13, card 12.5, info label 11.5, value 14) at ≤ 640 |
| Hover effects | lift / ring / row tint | none (all gated by `(hover: hover) and (pointer: fine)`); press feedback kept (scale .97 / opacity .85) |
| Dialogs | centred, 400-420 max | same, 16px side margin |
