"""Generate the upper and basement plans from Layout.json, in Unreal centimetres.

Run with Python after rotunde_layout.py. Pass --png DIRECTORY for PNG previews
with the optional resvg-py package. SVG export needs only the standard library.
"""
import argparse
import json
from math import cos, radians, sin
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from rotunde_plan import (COPPER, FURNITURE, INK, MUTED, PAPER, ROOT, SOURCE,
                          SYMBOLS, room_name, stair_label, text, wall, zone_shape)

FLOORS = {
    'upper': ('OG', 'Obergeschoss', '1. Obergeschoss'),
    'basement': ('KG', 'Keller', 'Kellergeschoss'),
}

# Icon extents and orientation correspond to the mesh footprint and local yaw.
ITEMS = {
    **FURNITURE,
    'SM_EG_Spinde': 'lockers', 'SM_Lift_Rahmen': 'lift',
    'SM_EG_Aktenregal': 'shelf', 'SM_EG_Vorratsregal': 'shelf',
    'SM_EG_Apotheke': 'shelf', 'K/SM_Diesel': 'generator',
    'K/SM_Binding': 'seal', 'I/MorgueCooler_Bank_3x3_Open': 'cooler',
    'SM_Sofa': 'sofa', 'SM_Waschbecken': 'sink', 'I/Cabinet_Morgue_Glass': 'cabinet',
    'SM_Vess_Gebeine': 'bones', 'I/Box_Cardboard_Rotten': 'crate',
    'I/Cart_Medicine': 'table', 'I/Morgue_Cart_ExamTrays': 'table',
}
MARKS = {
    **SYMBOLS,
    'lockers': (66, 30, '<rect x="-66" y="-30" width="132" height="60"/>'
                '<path d="M-22 -30V30M22 -30V30M-66 -18H66"/>'),
    'lift': (130, 35, '<path d="M-130 0V-35H130V0Z" fill="#dbe4e0"/>'
             '<path d="M-110 -35V0M110 -35V0M0 -35V0M-90 -17H-20M20 -17H90"/>'),
    'shelf': (79, 28, '<rect x="-79" y="-28" width="158" height="56"/>'
              '<path d="M-79 -17H79M-26 -17V28M26 -17V28"/>'),
    'generator': (47, 85, f'<rect x="-43" y="-82" width="86" height="164" rx="8" fill="{COPPER}"/>'
                  '<path d="M3 -57L-28 9H-6L-14 56L29 -9H6L20 -57Z" stroke="none"/>'),
    'seal': (350, 350, f'<g stroke="{COPPER}" stroke-width="11" fill="none">'
             '<circle r="345"/><circle r="319"/>'
             '<path d="M0 -301L177 244L-287 -93H287L-177 244Z"/></g>'),
    'cooler': (206, 93, '<rect x="0" y="-92" width="205" height="184" rx="5"/>'
               '<path d="M0 -31H205M0 31H205M175 -92V92M190 -74V-48M190 -13V13M190 48V74"/>'),
    'crate': (32, 32, '<rect x="-32" y="-32" width="64" height="64" rx="4"/>'
              '<path d="M-32 0H32M-14 -12H14V12H-14Z"/>'),
    'bones': (32, 24, f'<g stroke="{COPPER}" stroke-width="8" stroke-linecap="round">'
              '<path d="M-24 -16L24 16M-24 16L24 -16"/>'
              '<path d="M-29 -12l-1 -1M-22 -20l-1 -1M-29 12l-1 1M-22 20l-1 1'
              'M29 12l1 1M22 20l1 1M29 -12l1 -1M22 -20l1 -1" stroke-width="11"/></g>'),
}


def dimension(span, transform, zoom):
    label = f'{span/zoom/100:.2f} m'.replace('.', ',')
    ticks = ''.join(f'M{x} -12v24' for x in range(500*zoom, int(span), 500*zoom))
    return (f'<g transform="{transform}">'
            f'<path d="M0 0H{span:g}M0 -55V81M{span:g} -55V81{ticks}" stroke="{MUTED}" stroke-width="3"/>'
            f'<path d="M-21 21l42 -42M{span-21:g} 21l42 -42" stroke="{INK}" stroke-width="7"/>'
            f'<rect x="{span/2-215:g}" y="-49" width="430" height="98" fill="{PAPER}"/>'
            + text(span/2, 22, label, 65, MUTED) + '</g>')


def furniture(layout):
    explicit = {(x, y): (yaw, name) for x, y, yaw, name in layout['icons'] if name in MARKS}
    for (x, y), (yaw, name) in explicit.items():
        yield x, y, yaw, name, 1, 1
    for actor in layout['actors']:
        x, y, _ = actor['p']
        name = ITEMS.get(actor['name'])
        if name=='lift' and 'LiftDeparture' not in actor['tags']:continue
        if name and (x, y) not in explicit:
            sx, sy, _ = actor['scale']
            yield x, y, actor['yaw'], name, sx, sy


def legend(width, y, kinds, zoom):
    entries = [('wall', 'Wand'), ('door', 'Tür'), ('window', 'Fenster'), ('column', 'Säule'),
               ('arch', 'Durchgang'), ('rail', 'Geländer'), ('shelf', 'Regal'), ('generator', 'Generator')]
    entries = [(k, label) for k, label in entries if k in kinds]
    yield f'<g id="legende" transform="translate(0 {y:g})">'
    yield f'<path d="M0 0H{width:g}" stroke="{INK}" stroke-width="4"/>'
    for i, (kind, label) in enumerate(entries):
        x = i*(width-1450)/len(entries)
        if kind in MARKS:
            yield f'<use xlink:href="#icon-{kind}" transform="translate({x+88:g} 217)"/>'
        else:
            y1 = 172 if kind == 'door' else 217
            yield wall(x+18, y1, x+155, y1, kind)
        yield text(x+222, 240, label, 63, INK, 'start', 500)
    yield f'<g transform="translate({width-1080:g} 159)">'
    yield f'<path d="M0 0H1000V42H0Z" fill="none" stroke="{INK}" stroke-width="5"/>'
    yield f'<path d="M0 0h250v42H0ZM500 0h250v42H500Z" fill="{INK}"/>'
    for x in (0, 500, 1000):
        label = f'{x/zoom/100:g}'.replace('.', ',') + (' m' if x == 1000 else '')
        yield text(x, 133, label, 57, MUTED)
    yield '</g></g>'


def render(key, layout, slabs):
    code, _, title = FLOORS[key]
    zones = [(min(a, c), min(b, d), max(a, c), max(b, d), kind, label)
             for a, b, c, d, kind, label in layout['zones']]
    walls = layout['walls']
    left = min(min(r[0], r[2]) for r in walls + zones)
    top = min(min(r[1], r[3]) for r in walls + zones)
    width = max(max(r[0], r[2]) for r in walls + zones) - left
    height = max(max(r[1], r[3]) for r in walls + zones) - top
    # The smaller cellar is shown at twice the scale with its own metric bar.
    zoom = 2 if width < 4000 else 1
    width, height = width*zoom, height*zoom
    w, h = width + 940, height + 1710
    props = list(furniture(layout))
    kinds = {p[3] for p in props}
    # Fill the circulation areas from actual slab footprints, including the side corridors.
    floors = [a for a in layout['actors'] if a['name'] in slabs and a['label'].startswith('Boden ')]
    level = (floors[0]['p'][2] - 6) / 100
    description = ('Die Brücke führt zur Haupttreppe und zur Rotunde im Erdgeschoss. '
                   'Die Westtreppe führt in den Keller.' if key == 'upper' else
                   'Die Westtreppe führt direkt ins 1. OG. Im Erdgeschoss gibt es keinen Zugang.')
    # Show the cellar's depth independently of the flight projecting from its north wall.
    stops = [0, height]
    if key == 'basement':
        stops[1:1] = [(d-top)*zoom for a, b, c, d, kind, _ in zones if kind == 'stairs' and b == top]
    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="-400 -990 {w:g} {h:g}" width="{w/4:g}" height="{h/4:g}" '
        'font-family="Segoe UI,DejaVu Sans,Arial,sans-serif" role="img" aria-labelledby="name description">',
        f'<title id="name">Pillar Encounter · Rotunde · {title}</title>',
        f'<desc id="description">{description}</desc>',
        '<defs>',
        '<pattern id="bath" width="49" height="49" patternUnits="userSpaceOnUse">'
        '<path d="M0 49V0H49" fill="none" stroke="#accdcd" stroke-width="3"/></pattern>',
        *[f'<g id="icon-{name}" stroke="{MUTED}" stroke-width="5" stroke-linejoin="round" fill="{PAPER}">'
          f'{MARKS[name][2]}</g>' for name in sorted(kinds)],
        '</defs>',
        f'<rect x="-400" y="-990" width="{w:g}" height="{h:g}" fill="{PAPER}"/>',
        '<g id="titel">',
        f'<path d="M0 -786h98M0 -760h98M0 -734h98" stroke="{COPPER}" stroke-width="11"/>',
        text(143, -735, 'PILLAR ENCOUNTER', 62, COPPER, 'start', 700, 'letter-spacing="12"'),
        text(0, -464, 'Rotunde', 218, INK, 'start', 700, 'font-family="Georgia,DejaVu Serif,serif"'),
        f'<path d="M1230 -608v145" stroke="{MUTED}" stroke-width="4"/>',
        text(1320, -486, title, 122, INK, 'start', 400),
        text(width, -720, 'GRUNDRISS', 61, MUTED, 'end', 600, 'letter-spacing="10"'),
        text(width, -490, f'{code}  /  {level:+.2f} m'.replace('.', ',').replace('-', '−'), 108, INK, 'end'),
        f'<path d="M0 -353H{width:g}" stroke="{INK}" stroke-width="5"/>',
        '</g>',
        '<g id="masse">',
        dimension(width, 'translate(0 -164)', zoom),
        *[dimension(end-start, f'translate({width+178:g} {start:g}) rotate(90)', zoom)
          for start, end in zip(stops, stops[1:])],
        '</g>',
        f'<g transform="scale({zoom}) translate({-left:g} {-top:g})">',
        '<g id="raumflaechen">',
    ]
    for actor in floors:
        x, y, z = actor['p']
        if z != floors[0]['p'][2]:
            continue
        _, w, h = slabs[actor['name']]
        svg.append(zone_shape(x-w/2, y-h/2, x+w/2, y+h/2, 'corridor'))
    for a, b, c, d, kind, _ in zones:
        if kind != 'corridor':
            svg.append(zone_shape(a, b, c, d, 'living' if kind == 'lounge' else kind))
    svg.append('</g><g id="einrichtung">')
    obstacles = []
    for x, y, yaw, kind, sx, sy in props:
        w, h, _ = MARKS[kind]
        co, si = abs(cos(radians(yaw))), abs(sin(radians(yaw)))
        w, h = abs(sx)*w, abs(sy)*h
        w, h = w*co+h*si, w*si+h*co
        obstacles.append((x-w, y-h, x+w, y+h))
        svg.append(f'<use xlink:href="#icon-{kind}" transform="translate({x:g} {y:g}) '
                   f'rotate({yaw:g}) scale({sx:g} {sy:g})"/>')
    svg.append('</g><g id="bauteile">')
    for x, y, u, v, kind in sorted(walls, key=lambda r: r[4] == 'wall'):
        svg.append(wall(x, y, u, v, kind, zones))
        if kind not in ('stair', 'step'):
            obstacles.append((min(x, u)-11, min(y, v)-11, max(x, u)+11, max(y, v)+11))
    svg.append('</g><g id="beschriftung">')
    for room in sorted(zones, key=lambda r: (r[4] != 'stairs', r[4] == 'corridor')):
        if room[4] == 'stairs':
            svg.append(stair_label(room, key))
            obstacles.append(room[:4])
        elif room[4] == 'lounge':
            svg.append(room_name((*room[:4], 'living', room[5]), obstacles))
        else:
            svg.append(room_name(room, obstacles, False, max_size=45 if zoom==2 else 83))
            if room[4] == 'cell':
                obstacles.append(room[:4])
        if room[5] == 'Brücke':
            cx, cy = (room[0]+room[2])/2, room[3]-132
            svg.append(text(cx, cy, 'EG / ROTUNDE', 56, COPPER))
            svg.append(f'<path d="M{cx} {cy+30}v66m-25 -25l25 25l25 -25" '
                       f'fill="none" stroke="{COPPER}" stroke-width="9"/>')
    svg.append('</g></g>')
    svg.extend(legend(width, height+267, kinds | {w[4] for w in walls}, zoom))
    svg.append('</svg>')
    return '\n'.join(svg) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--png', type=Path, help='Also export raster previews into this directory')
    args = parser.parse_args()
    with SOURCE.open(encoding='utf-8-sig') as source:
        data = json.load(source)
    if args.png:
        import resvg_py
        args.png.mkdir(parents=True, exist_ok=True)
    for key, (code, filename, _) in FLOORS.items():
        output = ROOT / 'Docs' / f'Rotunde_{code}.svg'
        output.parent.mkdir(parents=True, exist_ok=True)
        svg = render(key, data[key], data['slabs'])
        output.write_text(svg, encoding='utf-8')
        if args.png:
            preview = args.png / f'Pillar-Encounter-{filename}.png'
            preview.write_bytes(resvg_py.svg_to_bytes(svg_string=svg, width=2080))
