"""Procedural product illustrations (SVG) used by the catalog generator.

Each product type has a small drawing function; `render()` wraps it in a soft
backdrop and produces four different views (front, back/angled, close-up, pair).
"""

import math

COLORS = {
    # name: (main, dark, light)
    "Midnight Black": ("#2b2d33", "#15161a", "#6b6f7b"),
    "Graphite": ("#4a4d55", "#26282d", "#9a9ea8"),
    "Titanium Grey": ("#8d9097", "#55585f", "#d4d6db"),
    "Silver": ("#c9ccd2", "#8b8f98", "#f1f2f5"),
    "Starlight White": ("#f1ede4", "#bdb7a8", "#fffdf8"),
    "Ocean Blue": ("#2f6fb5", "#1b4577", "#8fbbe8"),
    "Navy Blue": ("#24477a", "#142a4a", "#7e9cc9"),
    "Forest Green": ("#2f7a52", "#184a31", "#8cc7a6"),
    "Sunset Orange": ("#e8832e", "#a8541a", "#f7c493"),
    "Coral Red": ("#d8473f", "#8f2923", "#f3a09b"),
    "Rose Gold": ("#d9a79a", "#a06f63", "#f5d9d1"),
    "Lavender": ("#8e7ccf", "#5a4a96", "#cfc5f0"),
    "Sand Gold": ("#c9a45c", "#8a6c2c", "#ecd9a8"),
}


def _grad(gid, c1, c2, vertical=True):
    x2, y2 = ("0", "1") if vertical else ("1", "0")
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')


def phone(c, side):
    main, dark, light = c
    out = [f'<rect x="288" y="168" width="224" height="464" rx="38" fill="{dark}"/>']
    if side == "front":
        out.append(f'<rect x="298" y="178" width="204" height="444" rx="30" fill="url(#scr)"/>')
        out.append('<rect x="372" y="192" width="56" height="16" rx="8" fill="#0d0d10"/>')
        for r in range(4):
            for col in range(4):
                x, y = 318 + col * 44, 250 + r * 56
                out.append(f'<rect x="{x}" y="{y}" width="34" height="34" rx="9" fill="#ffffff" opacity="{0.35 + 0.12 * ((r + col) % 3)}"/>')
        out.append('<rect x="326" y="556" width="148" height="44" rx="22" fill="#ffffff" opacity="0.28"/>')
    else:
        out.append(f'<rect x="294" y="174" width="212" height="452" rx="34" fill="url(#body)"/>')
        out.append(f'<rect x="312" y="192" width="96" height="96" rx="26" fill="{dark}"/>')
        for cx, cy in ((336, 216), (384, 216), (360, 264)):
            out.append(f'<circle cx="{cx}" cy="{cy}" r="16" fill="#0d0d10" stroke="{light}" stroke-width="3"/>')
        out.append(f'<circle cx="400" cy="400" r="22" fill="{light}" opacity="0.6"/>')
    return "".join(out), (main, light)


def laptop(c, side):
    main, dark, light = c
    out = []
    if side == "front":
        out.append(f'<rect x="205" y="212" width="390" height="250" rx="16" fill="{dark}"/>')
        out.append('<rect x="218" y="225" width="364" height="224" rx="7" fill="url(#scr)"/>')
        out.append('<rect x="250" y="260" width="150" height="14" rx="7" fill="#fff" opacity="0.55"/>')
        out.append('<rect x="250" y="288" width="240" height="10" rx="5" fill="#fff" opacity="0.3"/>')
        out.append('<rect x="250" y="316" width="190" height="10" rx="5" fill="#fff" opacity="0.3"/>')
        out.append('<circle cx="400" cy="219" r="3" fill="#000"/>')
    else:
        out.append(f'<rect x="205" y="212" width="390" height="250" rx="16" fill="url(#body)"/>')
        out.append(f'<circle cx="400" cy="337" r="30" fill="{light}" opacity="0.7"/>')
    out.append(f'<path d="M160 470 H640 L612 508 Q608 516 598 516 H202 Q192 516 188 508 Z" fill="{main}"/>')
    out.append(f'<rect x="352" y="470" width="96" height="10" rx="5" fill="{dark}" opacity="0.55"/>')
    return "".join(out), (main, light)


def headphones(c, side):
    main, dark, light = c
    return (
        f'<path d="M248 470 C248 215 552 215 552 470" fill="none" stroke="{dark}" stroke-width="30" stroke-linecap="round"/>'
        f'<path d="M262 450 C262 250 538 250 538 450" fill="none" stroke="{light}" stroke-width="6" opacity="0.5" stroke-linecap="round"/>'
        f'<rect x="206" y="430" width="84" height="160" rx="38" fill="{main}"/>'
        f'<rect x="510" y="430" width="84" height="160" rx="38" fill="{main}"/>'
        f'<ellipse cx="248" cy="510" rx="26" ry="62" fill="{dark}" opacity="0.55"/>'
        f'<ellipse cx="552" cy="510" rx="26" ry="62" fill="{dark}" opacity="0.55"/>'
    ), (main, light)


def earbuds(c, side):
    main, dark, light = c
    return (
        f'<rect x="290" y="390" width="220" height="160" rx="68" fill="{main}"/>'
        f'<path d="M290 450 H510" stroke="{dark}" stroke-width="4" opacity="0.5"/>'
        f'<circle cx="400" cy="500" r="8" fill="{light}"/>'
        f'<g fill="{light}"><ellipse cx="335" cy="300" rx="34" ry="42"/><rect x="321" y="320" width="22" height="80" rx="11"/>'
        f'<ellipse cx="465" cy="300" rx="34" ry="42"/><rect x="457" y="320" width="22" height="80" rx="11"/></g>'
        f'<g fill="{dark}" opacity="0.35"><circle cx="335" cy="296" r="14"/><circle cx="465" cy="296" r="14"/></g>'
    ), (main, light)


def charger(c, side):
    main, dark, light = c
    return (
        f'<rect x="352" y="250" width="14" height="52" rx="4" fill="{light}"/><rect x="434" y="250" width="14" height="52" rx="4" fill="{light}"/>'
        f'<rect x="290" y="300" width="220" height="230" rx="34" fill="{main}"/>'
        f'<rect x="318" y="440" width="164" height="54" rx="27" fill="{dark}"/>'
        f'<rect x="340" y="456" width="44" height="22" rx="11" fill="#0d0d10"/><rect x="416" y="456" width="44" height="22" rx="11" fill="#0d0d10"/>'
        f'<circle cx="400" cy="370" r="26" fill="{light}" opacity="0.55"/>'
    ), (main, light)


def powerbank(c, side):
    main, dark, light = c
    out = [f'<rect x="268" y="196" width="264" height="408" rx="36" fill="{main}"/>',
           f'<rect x="268" y="196" width="264" height="408" rx="36" fill="none" stroke="{dark}" stroke-width="4" opacity="0.4"/>',
           f'<rect x="356" y="212" width="88" height="16" rx="8" fill="{dark}"/>']
    for i in range(4):
        out.append(f'<rect x="{318 + i * 46}" y="520" width="34" height="12" rx="6" fill="{light}" opacity="{1 if i < 3 else 0.35}"/>')
    out.append(f'<rect x="318" y="300" width="164" height="12" rx="6" fill="{light}" opacity="0.6"/>')
    out.append(f'<rect x="318" y="328" width="110" height="10" rx="5" fill="{light}" opacity="0.35"/>')
    return "".join(out), (main, light)


def watch(c, side):
    main, dark, light = c
    return (
        f'<rect x="334" y="150" width="132" height="500" rx="46" fill="{dark}"/>'
        f'<rect x="286" y="288" width="228" height="224" rx="64" fill="{main}"/>'
        f'<rect x="302" y="304" width="196" height="192" rx="50" fill="#0d0d10"/>'
        f'<circle cx="400" cy="400" r="62" fill="none" stroke="{light}" stroke-width="12" opacity="0.9"/>'
        f'<circle cx="400" cy="400" r="40" fill="none" stroke="#fff" stroke-width="8" opacity="0.5" stroke-dasharray="90 160"/>'
        f'<rect x="512" y="372" width="14" height="48" rx="7" fill="{dark}"/>'
    ), (main, light)


def camera(c, side):
    main, dark, light = c
    out = [f'<rect x="326" y="252" width="150" height="62" rx="12" fill="{dark}"/>',
           f'<rect x="196" y="296" width="408" height="250" rx="30" fill="{dark}"/>',
           f'<rect x="196" y="296" width="408" height="60" rx="30" fill="{main}" opacity="0.5"/>']
    if side == "front":
        out += [f'<circle cx="400" cy="430" r="104" fill="#1a1a1f" stroke="{main}" stroke-width="10"/>',
                f'<circle cx="400" cy="430" r="76" fill="#0b0b0e"/>',
                f'<circle cx="400" cy="430" r="50" fill="url(#scr)" opacity="0.85"/>',
                f'<circle cx="376" cy="406" r="14" fill="#fff" opacity="0.7"/>']
    else:
        out += [f'<rect x="228" y="326" width="344" height="190" rx="12" fill="url(#scr)"/>',
                f'<rect x="256" y="356" width="120" height="12" rx="6" fill="#fff" opacity="0.5"/>']
    out += [f'<circle cx="548" cy="278" r="16" fill="{light}"/>', f'<rect x="224" y="268" width="60" height="20" rx="8" fill="{light}" opacity="0.8"/>']
    return "".join(out), (main, light)


def drone(c, side):
    main, dark, light = c
    out = [f'<path d="M320 380 L210 290 M480 380 L590 290 M320 420 L210 520 M480 420 L590 520" stroke="{dark}" stroke-width="22" stroke-linecap="round"/>']
    for cx, cy in ((200, 280), (600, 280), (200, 530), (600, 530)):
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="78" ry="14" fill="{light}" opacity="0.55"/><circle cx="{cx}" cy="{cy}" r="12" fill="{dark}"/>')
    out.append(f'<rect x="318" y="340" width="164" height="120" rx="48" fill="{main}"/>')
    out.append(f'<circle cx="400" cy="475" r="30" fill="{dark}"/><circle cx="400" cy="475" r="16" fill="#0b0b0e"/><circle cx="394" cy="469" r="5" fill="#fff" opacity="0.7"/>')
    return "".join(out), (main, light)


def controller(c, side):
    main, dark, light = c
    return (
        f'<circle cx="262" cy="470" r="86" fill="{main}"/><circle cx="538" cy="470" r="86" fill="{main}"/>'
        f'<rect x="232" y="300" width="336" height="210" rx="100" fill="{main}"/>'
        f'<rect x="232" y="300" width="336" height="50" rx="25" fill="{light}" opacity="0.18"/>'
        f'<circle cx="320" cy="410" r="34" fill="{dark}"/><circle cx="480" cy="460" r="34" fill="{dark}"/>'
        f'<circle cx="320" cy="410" r="20" fill="{light}" opacity="0.5"/><circle cx="480" cy="460" r="20" fill="{light}" opacity="0.5"/>'
        f'<path d="M262 348 v48 M238 372 h48" stroke="{dark}" stroke-width="16" stroke-linecap="round" transform="translate(0 10)"/>'
        f'<g fill="{light}"><circle cx="522" cy="372" r="11"/><circle cx="552" cy="400" r="11" opacity="0.8"/><circle cx="492" cy="400" r="11" opacity="0.8"/><circle cx="522" cy="428" r="11"/></g>'
        f'<circle cx="400" cy="380" r="12" fill="{dark}"/>'
    ), (main, light)


def console(c, side):
    main, dark, light = c
    return (
        f'<rect x="300" y="170" width="200" height="460" rx="70" fill="{dark}"/>'
        f'<rect x="330" y="170" width="140" height="460" rx="52" fill="{main}"/>'
        f'<rect x="392" y="200" width="16" height="400" rx="8" fill="{light}" opacity="0.55"/>'
        f'<circle cx="400" cy="560" r="12" fill="{dark}"/><rect x="372" y="590" width="56" height="10" rx="5" fill="{dark}" opacity="0.6"/>'
    ), (main, light)


def mouse(c, side):
    main, dark, light = c
    return (
        f'<rect x="316" y="196" width="168" height="348" rx="84" fill="{main}"/>'
        f'<path d="M400 196 V340" stroke="{dark}" stroke-width="6"/><path d="M316 340 H484" stroke="{dark}" stroke-width="5" opacity="0.5"/>'
        f'<rect x="390" y="246" width="20" height="54" rx="10" fill="{dark}"/><rect x="396" y="256" width="8" height="18" rx="4" fill="{light}"/>'
        f'<rect x="316" y="196" width="168" height="348" rx="84" fill="none" stroke="{light}" stroke-width="4" opacity="0.6"/>'
    ), (main, light)


def keyboard(c, side):
    main, dark, light = c
    out = [f'<rect x="130" y="316" width="540" height="230" rx="24" fill="{dark}"/>']
    for r in range(4):
        for k in range(13):
            out.append(f'<rect x="{152 + k * 40}" y="{336 + r * 38}" width="32" height="30" rx="6" fill="{main if (r + k) % 7 else light}"/>')
    out.append(f'<rect x="232" y="488" width="270" height="34" rx="8" fill="{main}"/>')
    out.append(f'<rect x="152" y="488" width="72" height="34" rx="8" fill="{light}"/><rect x="510" y="488" width="138" height="34" rx="8" fill="{light}"/>')
    return "".join(out), (main, light)


def speaker(c, side):
    main, dark, light = c
    out = [f'<rect x="290" y="226" width="220" height="340" rx="78" fill="{main}"/>',
           f'<ellipse cx="400" cy="238" rx="96" ry="22" fill="{light}"/>',
           f'<ellipse cx="400" cy="238" rx="64" ry="12" fill="{dark}" opacity="0.5"/>']
    for r in range(8):
        for k in range(5):
            out.append(f'<circle cx="{332 + k * 34}" cy="{300 + r * 30}" r="5" fill="{dark}" opacity="0.45"/>')
    out.append(f'<rect x="352" y="560" width="96" height="8" rx="4" fill="{light}"/>')
    return "".join(out), (main, light)


def bulb(c, side):
    main, dark, light = c
    angles = [-2.5133, -1.8850, -1.2566, -0.6283, 0.0, 0.6283, 2.5133, 3.1416]
    rays = "".join(
        f'<line x1="{400 + 170 * math.cos(a):.0f}" y1="{330 + 170 * math.sin(a):.0f}" x2="{400 + 205 * math.cos(a):.0f}" '
        f'y2="{330 + 205 * math.sin(a):.0f}" stroke="{light}" stroke-width="8" stroke-linecap="round" opacity="0.7"/>'
        for a in angles)
    return (
        rays + f'<circle cx="400" cy="330" r="132" fill="url(#glow)"/>'
        f'<path d="M352 440 Q400 420 448 440 L440 500 H360 Z" fill="{light}" opacity="0.8"/>'
        f'<rect x="356" y="496" width="88" height="18" rx="6" fill="{dark}"/><rect x="362" y="516" width="76" height="18" rx="6" fill="{main}"/><rect x="372" y="536" width="56" height="22" rx="10" fill="{dark}"/>'
        f'<path d="M370 300 Q400 360 430 300" stroke="#fff" stroke-width="6" fill="none" opacity="0.6"/>'
    ), (main, light)


def plug(c, side):
    main, dark, light = c
    return (
        f'<rect x="286" y="286" width="228" height="228" rx="44" fill="{light}"/>'
        f'<rect x="286" y="286" width="228" height="228" rx="44" fill="none" stroke="{main}" stroke-width="6"/>'
        f'<circle cx="400" cy="400" r="78" fill="{main}" opacity="0.18"/>'
        f'<rect x="360" y="360" width="14" height="48" rx="6" fill="{dark}"/><rect x="426" y="360" width="14" height="48" rx="6" fill="{dark}"/><circle cx="400" cy="438" r="9" fill="{dark}"/>'
        f'<circle cx="480" cy="316" r="8" fill="#3ddc84"/>'
    ), (main, light)


def securitycam(c, side):
    main, dark, light = c
    return (
        f'<rect x="384" y="430" width="32" height="80" rx="10" fill="{dark}"/><ellipse cx="400" cy="520" rx="86" ry="20" fill="{dark}"/>'
        f'<rect x="286" y="282" width="228" height="170" rx="56" fill="{light}"/>'
        f'<rect x="286" y="282" width="228" height="170" rx="56" fill="none" stroke="{main}" stroke-width="6"/>'
        f'<circle cx="400" cy="366" r="62" fill="#15161a"/><circle cx="400" cy="366" r="42" fill="url(#scr)"/><circle cx="384" cy="350" r="10" fill="#fff" opacity="0.65"/>'
        f'<circle cx="492" cy="310" r="7" fill="#ff5252"/>'
    ), (main, light)


DRAWERS = {
    "phone": phone, "laptop": laptop, "headphones": headphones, "earbuds": earbuds, "charger": charger,
    "powerbank": powerbank, "watch": watch, "camera": camera, "drone": drone, "controller": controller,
    "console": console, "mouse": mouse, "keyboard": keyboard, "speaker": speaker, "bulb": bulb,
    "plug": plug, "securitycam": securitycam,
}

SCALE = {"earbuds": 1.3, "charger": 1.25, "mouse": 1.25, "plug": 1.35, "securitycam": 1.25, "bulb": 1.1, "speaker": 1.1, "controller": 1.1, "watch": 1.05}

BACKDROPS = [("#f3efe6", "#e4ddcf"), ("#eaeff7", "#d7e0ee"), ("#efeaf5", "#ddd4ea"), ("#e8f1ec", "#d3e3da"), ("#f6ece6", "#ead9cd")]


def render(kind, color_name, view, seed=0):
    """Return SVG markup for one view (0=front, 1=back/angled, 2=close-up, 3=pair) of a product."""
    c = COLORS.get(color_name, COLORS["Graphite"])
    drawer = DRAWERS[kind]
    bg1, bg2 = BACKDROPS[(seed + view) % len(BACKDROPS)]
    side = "back" if view == 1 else "front"
    art, (accent, light) = drawer(c, side)
    k = SCALE.get(kind, 1.0)
    if k != 1.0:
        art = f'<g transform="translate(400 420) scale({k}) translate(-400 -420)">{art}</g>'
    defs = (_grad("bg", bg1, bg2) + _grad("body", c[2], c[0]) + _grad("scr", c[0], c[2])
            + f'<radialGradient id="glow"><stop offset="0" stop-color="#fff6c8"/><stop offset="1" stop-color="{c[2]}"/></radialGradient>'
            + '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="18" stdDeviation="16" flood-color="#1b1917" flood-opacity="0.22"/></filter>')
    if view == 0:
        body = f'<g filter="url(#sh)">{art}</g>'
    elif view == 1:
        body = f'<g transform="rotate(-9 400 400)" filter="url(#sh)">{art}</g>'
    elif view == 2:
        body = f'<g transform="translate(-260 -330) scale(1.65)" filter="url(#sh)">{art}</g>'
    else:
        other, _ = drawer(COLORS[list(COLORS)[(seed + 3) % len(COLORS)]], "front")
        body = (f'<g transform="translate(-150 40) scale(.78)" opacity="0.92">{other}</g>'
                f'<g transform="translate(110 -10) scale(.9)" filter="url(#sh)">{art}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" role="img">'
            f'<defs>{defs}</defs><rect width="800" height="800" fill="url(#bg)"/>'
            f'<circle cx="650" cy="150" r="170" fill="{c[2]}" opacity="0.16"/><circle cx="120" cy="690" r="130" fill="{c[0]}" opacity="0.08"/>'
            f'<ellipse cx="400" cy="660" rx="210" ry="22" fill="#1b1917" opacity="0.08"/>{body}</svg>')
