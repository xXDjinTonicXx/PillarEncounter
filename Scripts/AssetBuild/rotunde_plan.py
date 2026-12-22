"""Render the ground-floor plan from the same centimetre data as the Unreal layout."""
from html import escape
import json
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'SourceAssets' / 'Rotunde' / 'Layout.json'
OUTPUT = ROOT / 'Docs' / 'Rotunde_EG.svg'

INK, MUTED, COPPER = '#18373d', '#486366', '#a44522'
PAPER, GLASS = '#f9f7f0', '#3b8288'
FILL = {
    'cell':'#fffefa', 'service':'#e7e2d5', 'bath':'#d7e8e7', 'living':'#efe0c7',
    'yard':'#dde6d6', 'lobby':'#f1e4ce', 'torture':'#ead7cb', 'corridor':'#f1efe6',
    'stairs':'#eee9df', 'surveillance':'#dae4e4', 'shaft':'#e6e8e4',
}

# Local coordinates have the same orientation as the supplied layout.
# Each symbol's half extents are also used to keep room names off furniture.
SYMBOLS = {
    'tub': (93,41, '<rect x="-93" y="-41" width="186" height="82" rx="33"/>'
             '<rect x="-80" y="-29" width="160" height="58" rx="25" fill="#e1edeb"/>'
             '<circle cx="-62" cy="0" r="4"/><path d="M-91 0h18"/>'),
    'sink': (35,52, '<rect x="-34" y="-53" width="68" height="52" rx="12"/>'
              '<ellipse cy="-32" rx="24" ry="15"/><path d="M0 -3v-16"/>'),
    'wc': (24,78, '<rect x="-23" y="-20" width="46" height="18" rx="4"/>'
           '<ellipse cy="-48" rx="21" ry="28"/><ellipse cy="-48" rx="12" ry="18"/>'),
    'bed': (50,105, '<rect x="-50" y="-105" width="100" height="210" rx="9"/>'
             '<rect x="-37" y="-95" width="74" height="36" rx="8"/>'
             '<path d="M-49 -45H49V99H-49Z" fill="#dbe4e0"/><path d="M-49 -28H49"/>'),
    'sofa': (106,43, '<rect x="-105" y="-43" width="210" height="86" rx="15"/>'
              '<path d="M-86 40V-23H86V40M0 39V-23" fill="none"/>'),
    'bench': (92,25, '<rect x="-92" y="-25" width="184" height="50" rx="4"/>'
               '<path d="M-91 -10H91M-91 8H91M-72 -24V24M72 -24V24"/>'),
    'camera': (22,70, '<path d="M-10 -52L-20 -70H20L10 -52Z" fill="#a44522"/>'
               '<rect x="-15" y="-48" width="30" height="41" rx="5" fill="#a44522"/>'),
    'column': (35,35, f'<circle r="33" fill="{INK}"/><circle r="16"/>'),
    'lantern': (24,24, '<circle r="20" fill="#f3e3b8"/><path d="M-14 -14L14 14M14 -14L-14 14"/>'),
    'partition': (84,6, '<path d="M-84 0H84" stroke-width="11"/>'),
    'desk': (37,74, '<rect x="-37" y="-74" width="74" height="148" rx="4"/>'
             '<path d="M-22 0h26M-20 -17h-9v34h9Z" fill="#bad1ce"/>'),
    'cabinet': (27,52, '<rect x="-27" y="-52" width="54" height="104" rx="3"/>'
                '<path d="M-27 52L27 0L-27 -52" fill="none"/>'),
    'table': (60,37, '<rect x="-60" y="-37" width="120" height="74" rx="14"/>'),
    'chair': (33,33, '<rect x="-27" y="-27" width="54" height="54" rx="13"/>'
              '<path d="M-34 -21V21" stroke-width="9"/>'),
    'workbench': (94,35, '<rect x="-94" y="-35" width="188" height="70"/>'
                  '<path d="M-94 18H94M-29 18V35M29 18V35"/>'),
    'trolley': (108,36, '<rect x="-107" y="-35" width="214" height="70" rx="11"/>'
                '<rect x="-91" y="-26" width="182" height="52" rx="8" fill="#e1e6e2"/>'),
    'autopsy': (110,40, '<rect x="-110" y="-40" width="220" height="80" rx="11"/>'
                '<path d="M-74 -38V38M-48 -26H90M-48 26H90M-48 -9H90M-48 9H90"/>'),
    'fountain': (140,140, '<circle r="140"/><circle r="119" fill="#aacecb"/>'
                 '<circle r="84" fill="none" stroke="#f8faf2"/><circle r="36"/>'
                 '<path d="M0 -105V-54M105 0H54M0 105V54M-105 0H-54"/>'),
    'tree': (112,112, '<path d="M-84 -32Q-95 -86 -37 -82Q-6 -121 33 -86Q84 -95 84 -40'
             'Q127 -14 89 32Q97 84 41 83Q6 123 -35 90Q-90 97 -88 39Q-132 5 -84 -32Z" '
             'stroke="#6f8f75" fill="#bdd2b8"/><path d="M-50 -54L0 0L42 -38M-66 16L0 0L12 69'
             'M0 0L56 30M0 0L-35 45" stroke="#7d9d80" fill="none"/><circle r="9" fill="#668369"/>'),
}

# A few pieces of furniture have a mesh transform but no dedicated map icon.
FURNITURE = {
    'K/SM_Bench':'bench', 'SM_EG_Duschwand':'partition', 'I/Desk_Office_Oak':'desk',
    'I/Cabinet_Medical_Glass':'cabinet', 'I/Chair_Office_Swivel_Green':'chair',
    'SM_CoffeeTable':'table', 'SM_Workbench':'workbench', 'SM_ToolCart':'table',
    'I/Morgue_Trolley_Covered':'trolley', 'I/Autopsy_Table_Porcelain':'autopsy',
    'SM_EG_Laterne':'lantern',
}


def text(x, y, label, size, color=INK, anchor='middle', weight=600, attrs=''):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {attrs}>{escape(str(label))}</text>')


def wall(x, y, x2, y2, kind, rooms=()):
    """Draw hinged doors toward the adjacent room, independent of edge order."""
    dx,dy = x2-x,y2-y
    length = hypot(dx,dy)
    if not length:
        return ''
    angle = degrees(atan2(dy,dx))
    w = f'{length:g}'
    line = f'M0 0H{w}'
    if kind == 'door':
        # The swing is symbolic. In the game the door opens away from the player.
        mx,my = (x+x2)/2,(y+y2)/2
        side = 1
        for a,b,c,d,zone,_ in rooms:
            if zone in ('corridor','lobby','yard') or not (a-20<=mx<=c+20 and b-20<=my<=d+20):
                continue
            if min(abs(a-mx),abs(c-mx),abs(b-my),abs(d-my)) < 22:
                side = 1 if dx*(b+d-2*my) >= dy*(a+c-2*mx) else -1
                break
        drawing = (f'<g transform="scale(1 {side})"><path d="M0 0V{w}" stroke-width="8"/>'
                   f'<path d="M0 {w} A{w} {w} 0 0 0 {w} 0" stroke="{MUTED}" stroke-width="4"/></g>')
    elif kind in ('window','glass'):
        drawing = (f'<path d="{line}" stroke="{GLASS}" stroke-width="20"/>'
                   f'<path d="{line}" stroke="#e8f4f2" stroke-width="10"/>')
        if kind == 'window':
            drawing += f'<path d="M{length/2:g} -10v20" stroke="{GLASS}" stroke-width="7"/>'
    elif kind == 'gate':
        drawing = (f'<path d="{line}" stroke="{COPPER}" stroke-width="15"/>'
                   f'<path d="M0 -21v42M{length/2:g} -21v42M{w} -21v42" stroke="{COPPER}" stroke-width="10"/>')
    elif kind == 'arch':
        drawing = f'<path d="{line}" stroke="{MUTED}" stroke-width="5" stroke-dasharray="22 14"/>'
    elif kind == 'rail':
        drawing = f'<path d="{line}" stroke-width="9"/><path d="{line}" stroke="{PAPER}" stroke-dasharray="4 60" stroke-width="6"/>'
    elif kind == 'grille':
        drawing = (f'<g stroke="{COPPER}"><path d="{line}" stroke-width="9"/>'
                   f'<path d="{line}" stroke-width="29" stroke-dasharray="7 24"/>'
                   f'<path d="M0 -16v32M{w} -16v32" stroke-width="19"/></g>')
    elif kind in ('stair','step'):
        drawing = f'<path d="{line}" stroke="{MUTED}" stroke-width="4"/>'
    else:
        drawing = f'<path d="{line}" stroke-width="22" stroke-linecap="square"/>'
    return f'<g transform="translate({x:g} {y:g}) rotate({angle:.5f})" fill="none" stroke="{INK}">{drawing}</g>'


def zone_shape(a, b, c, d, kind):
    w,h = c-a,d-b
    if kind == 'lobby':
        shape = f'ellipse cx="{(a+c)/2:g}" cy="{(b+d)/2:g}" rx="{w/2:g}" ry="{h/2:g}"'
    else:
        shape = f'rect x="{a:g}" y="{b:g}" width="{w:g}" height="{h:g}"'
    output = f'<{shape} fill="{FILL.get(kind,PAPER)}"/>'
    if kind in ('yard','bath','shaft'):
        output += f'<{shape} fill="url(#{kind})"/>'
    return output


def stair_label(room, level='ground'):
    """Arrows point along each run as seen when leaving the current floor."""
    a,b,c,d = room[:4]
    target = 'KG' if level == 'upper' else '1. OG'
    direction = 1 if level == 'upper' else -1
    size = 52 if level == 'basement' else 72
    half_width = 92 if level == 'basement' else 120 if level == 'ground' else 76
    paper = FILL['stairs']
    # Keep the text upright and clear of both rails on the 2.60 m flights.
    return (f'<g transform="translate({(a+c)/2:g} {(b+d)/2:g})">'
            f'<title>Treppe zum {target}</title>'
            f'<rect x="{-half_width}" y="-45" width="{half_width*2}" height="90" fill="{paper}"/>'
            + text(0, size*.34, target, size, weight=700)
            + f'<path transform="scale(1 {direction})" d="M0 50V225M-38 187L0 225L38 187" '
              f'stroke="{paper}" fill="none" stroke-width="31" stroke-linejoin="round"/>'
              f'<path transform="scale(1 {direction})" d="M0 50V225M-38 187L0 225L38 187" '
              f'stroke="{COPPER}" fill="none" stroke-width="13" stroke-linejoin="round"/></g>')


def room_name(room, obstacles, locked=False, max_size=83):
    """Choose a legible label position in the room, preferring its centre."""
    a,b,c,d,kind,title = room
    if not title:
        return ''
    title = str(title).strip().upper()
    width,height = c-a,d-b
    cell = kind=='cell'
    vertical = not cell and width < 360 and height > 2*width
    span,depth = (height,width) if vertical else (width,height)
    target = 64 if cell else 83 if kind in ('lobby','yard') else 68
    units = sum(.36 if ch in 'IJLT ./' else .96 if ch in 'MW' else .74 for ch in title)
    size = min(max_size,target,(span-40)/max(1,units),depth*.44)
    if size<=0:
        return ''
    w,h = size*units/2 + 17,size*.53+10
    if locked:
        h += 50
    if vertical:
        w,h = h,w
    candidates = []
    for fx in (0,-.25,.25,-.55,.55,-.92,.92):
        for fy in (0,-.55,.55,-.92,.92):
            if kind == 'lobby' and fx*fx+fy*fy > .96:
                continue
            x = (a+c)/2+fx*max(0,width/2-w-27)
            y = (b+d)/2+fy*max(0,height/2-h-27)
            # Penalize text intersecting a wall, an icon, or an earlier label.
            score = fx*fx+fy*fy*(2 if cell else 1)
            for l,t,r,u in obstacles:
                if x+w>l and x-w<r and y+h>t and y-h<u:
                    score += 4+(min(x+w,r)-max(x-w,l))*(min(y+h,u)-max(y-h,t))/(w*h)
            candidates.append((score,x,y))
    _,x,y = min(candidates)
    obstacles.append((x-w,y-h,x+w,y+h))
    color = FILL.get(kind,PAPER)
    attrs = f'paint-order="stroke" stroke="{color}" stroke-width="16" stroke-linejoin="round"'
    if vertical:
        attrs += f' transform="rotate(-90 {x:g} {y:g})"'
    if kind=='corridor':
        return text(x,y+.34*size,title,size*.9,MUTED,weight=600,attrs='letter-spacing="8"')
    if locked:
        return (text(x,y-12,title,size,weight=700,attrs=attrs)
                + f'<g transform="translate({x:g} {y+57:g})" fill="{COPPER}">'
                '<path d="M-192 -4v-12a14 14 0 0 1 28 0v12" fill="none" stroke="#a44522" stroke-width="8"/>'
                '<rect x="-202" y="-6" width="48" height="34" rx="6"/>'
                + text(35,25,'GESPERRT',60,COPPER,weight=700,attrs='letter-spacing="4"')+'</g>')
    return text(x,y+.34*size,title,size,MUTED if cell else INK,weight=700,attrs=attrs)


def floor_plan(layout):
    """Distinguish grilles on the courtyard perimeter from the stair handrails."""
    zones = [(min(a,c),min(b,d),max(a,c),max(b,d),kind,title)
             for a,b,c,d,kind,title in layout['zones']]
    walls = []
    yards = [r[:4] for r in zones if r[4]=='yard']
    for x,y,u,v,kind in layout['walls']:
        if kind=='rail':
            for a,b,c,d in yards:
                if (y==v and y in (b,d) and a<=x<=c and a<=u<=c
                    or x==u and x in (a,c) and b<=y<=d and b<=v<=d):
                    kind = 'grille'
                    break
        walls.append((x,y,u,v,kind))
    wing_names = {'Boden Nordgang':'Nordgang','Boden West':'Westflügel','Boden Sued':'Ostflügel'}
    for actor in layout.get('actors',[]):
        x,y,z = actor['p']
        slab = layout.get('slabs',{}).get(actor['name'])
        if slab and actor['label'].startswith('Boden ') and abs(z)<100:
            _,w,h = slab
            title = wing_names.get(actor['label'],'') if w>2000 else ''
            zones.append((x-w/2,y-h/2,x+w/2,y+h/2,'corridor',title))
    return zones,walls


def render(layout):
    zones,walls = floor_plan(layout)
    width = max(max(row[0],row[2]) for row in zones+walls)
    height = max(max(row[1],row[3]) for row in zones+walls)
    count = sum(kind=='cell' for *_,kind,_ in zones)
    sheet_w,sheet_h = width+940,height+1710
    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="-400 -990 {sheet_w:g} {sheet_h:g}" width="{sheet_w/4:g}" height="{sheet_h/4:g}" '
        'font-family="Segoe UI,DejaVu Sans,Arial,sans-serif" role="img" aria-labelledby="name description">',
        '<title id="name">Pillar Encounter · Rotunde · Erdgeschoss</title>',
        f'<desc id="description">Grundriss mit {count} Zellen und gesperrtem Innenhof. '
        'Die Haupttreppe führt ins 1. OG. Der Keller ist nur von dort erreichbar.</desc>',
        '<defs>',
        '<pattern id="yard" width="72" height="72" patternUnits="userSpaceOnUse">'
        '<path d="M12 14l4 -11m0 11l9 -6M51 53l5 -10" fill="none" stroke="#b6c8b3" stroke-width="3"/></pattern>',
        '<pattern id="bath" width="49" height="49" patternUnits="userSpaceOnUse">'
        '<path d="M0 49V0H49" fill="none" stroke="#accdcd" stroke-width="3"/></pattern>',
        '<pattern id="shaft" width="52" height="52" patternUnits="userSpaceOnUse">'
        '<path d="M-1 53L53 -1M-1 1L1 -1M51 53L53 51" stroke="#8da3a0" stroke-width="6"/></pattern>',
        *[f'<g id="icon-{name}" stroke="{MUTED}" stroke-width="5" stroke-linejoin="round" fill="{PAPER}">{s}</g>'
          for name,(_,_,s) in SYMBOLS.items()],
        '</defs>',
        f'<rect x="-400" y="-990" width="{sheet_w:g}" height="{sheet_h:g}" fill="{PAPER}"/>',
        '<g id="titel">',
        f'<path d="M0 -786h98M0 -760h98M0 -734h98" stroke="{COPPER}" stroke-width="11"/>',
        text(143,-735,'PILLAR ENCOUNTER',62,COPPER,'start',700,'letter-spacing="12"'),
        text(0,-464,'Rotunde',218,INK,'start',700,'font-family="Georgia,DejaVu Serif,serif"'),
        f'<path d="M1230 -608v145" stroke="{MUTED}" stroke-width="4"/>',
        text(1320,-486,'Erdgeschoss',122,INK,'start',400),
        text(width,-720,'GRUNDRISS',61,MUTED,'end',600,'letter-spacing="10"'),
        text(width,-490,f'{count:02d} Zellen',108,INK,'end'),
        f'<path d="M0 -353H{width:g}" stroke="{INK}" stroke-width="5"/>',
        '</g>',
    ]
    # Only the physical ground floor counts towards dimensions, not the loop portal.
    svg.append('<g id="masse">')
    for span,transform in ((width,'translate(0 -164)'),(height,f'translate({width+178:g} 0) rotate(90)')):
        svg.append(f'<g transform="{transform}">')
        svg.append(f'<path d="M0 0H{span:g}M0 -55V81M{span:g} -55V81" stroke="{MUTED}" stroke-width="3"/>')
        for tick in range(500,int(span),500):
            svg.append(f'<path d="M{tick} -12v24" stroke="{MUTED}" stroke-width="3"/>')
        for x in (0,span):
            svg.append(f'<path d="M{x-21:g} 21l42 -42" stroke="{INK}" stroke-width="7"/>')
        svg.append(f'<rect x="{span/2-215:g}" y="-49" width="430" height="98" fill="{PAPER}"/>')
        svg.append(text(span/2,22,f'{span/100:.2f} m'.replace('.',','),65,MUTED))
        svg.append('</g>')
    svg.append('</g>')
    svg.append('<g id="raumflaechen">')
    order = ['corridor','yard','lobby','service','surveillance','torture','living','bath','cell','stairs','shaft']
    for room in sorted(zones,key=lambda r:order.index(r[4]) if r[4] in order else 0):
        svg.append(zone_shape(*room[:5]))
    svg.append('</g>')
    svg.append('<g id="einrichtung">')
    obstacles = []
    props = [(a['p'][0],a['p'][1],a['yaw'],FURNITURE[a['name']])
             for a in layout.get('actors',[]) if a['name'] in FURNITURE]
    for x,y,yaw,kind in props+layout['icons']:
        if kind not in SYMBOLS:
            continue
        w,h,_ = SYMBOLS[kind]
        co,si = abs(cos(radians(yaw))),abs(sin(radians(yaw)))
        w,h = w*co+h*si,w*si+h*co
        obstacles.append((x-w,y-h,x+w,y+h))
        svg.append(f'<use xlink:href="#icon-{kind}" transform="translate({x:g} {y:g}) rotate({yaw:g})"/>')
    svg.append('</g>')
    svg.append('<g id="bauteile">')
    for x,y,u,v,kind in sorted(walls,key=lambda e:e[4]=='wall'):
        svg.append(wall(x,y,u,v,kind,zones))
        if kind not in ('stair','step'):
            obstacles.append((min(x,u)-11,min(y,v)-11,max(x,u)+11,max(y,v)+11))
    svg.append('</g>')
    svg.append('<g id="beschriftung">')
    locked_yard = any(e[4]=='grille' for e in walls)
    for room in sorted(zones,key=lambda r:r[4] not in ('stairs','shaft')):
        if room[4]=='stairs':
            svg.append(stair_label(room))
            obstacles.append(room[:4])
        elif room[4]=='shaft':
            cx,cy = (room[0]+room[2])/2,(room[1]+room[3])/2
            svg.append(f'<g transform="translate({cx:g} {cy:g}) rotate(-90)">'
                       f'<rect x="-340" y="-56" width="680" height="112" fill="{FILL["shaft"]}"/>'
                       + text(0,22,'KEIN ZUGANG',66,weight=700,attrs='letter-spacing="5"')+'</g>')
            obstacles.append(room[:4])
        elif str(room[5]).lower()!='eingang':
            svg.append(room_name(room,obstacles,locked_yard and room[4]=='yard'))
    gates = [edge for edge in walls if edge[4]=='gate']
    if gates:
        x,y,u,v,_ = max(gates,key=lambda e:e[1]+e[3])
        cx,cy = (x+u)/2,max(y,v)
        svg.append(f'<g id="schleife" transform="translate({cx:g} {cy+151:g})">')
        for angle in (0,180):
            svg.append(f'<g transform="rotate({angle})"><path d="M-66 -8A68 68 0 0 1 59 -34" '
                       f'fill="none" stroke="{COPPER}" stroke-width="16"/>'
                       f'<path d="M25 -27L72 -4L74 -57Z" fill="{COPPER}"/></g>')
        svg.append(text(0,193,'Ein- und Ausgang',82,COPPER,weight=700))
        svg.append(text(0,297,'Zurück in die Rotunde',68,MUTED,weight=500))
        svg.append('</g>')
    svg.append('</g>')
    svg.append(f'<g id="legende" transform="translate(0 {height+267:g})">')
    svg.append(f'<path d="M0 0H{width:g}" stroke="{INK}" stroke-width="4"/>')
    legend = [('wall','Wand'),('door','Tür'),('window','Fenster'),('column','Säule'),
              ('arch','Durchgang'),('rail','Geländer'),('grille','Gitter')]
    if any(room[4]=='shaft' for room in zones):
        legend.append(('shaft','Schacht'))
    for index,(kind,title) in enumerate(legend):
        x = index*(width-1450)/len(legend)
        if kind=='column':
            svg.append(f'<use xlink:href="#icon-column" transform="translate({x+95:g} 218)"/>')
        elif kind=='shaft':
            svg.append(zone_shape(x+18,172,x+155,262,kind))
            svg.append(f'<rect x="{x+18:g}" y="172" width="137" height="90" fill="none" stroke="{INK}" stroke-width="6"/>')
        else:
            svg.append(wall(x+18,172 if kind=='door' else 217,x+155,172 if kind=='door' else 217,kind))
        svg.append(text(x+222,240,title,63,INK,'start',500))
    svg.append(f'<g transform="translate({width-1080:g} 159)">')
    svg.append(f'<path d="M0 0H1000V42H0Z" fill="none" stroke="{INK}" stroke-width="5"/>')
    for x in (0,500):
        svg.append(f'<path d="M{x} 0h250v42H{x}Z" fill="{INK}"/>')
    for x,label in ((0,'0'),(500,'5'),(1000,'10 m')):
        svg.append(text(x,133,label,57,MUTED))
    svg.append('</g></g></svg>')
    return '\n'.join(svg)+'\n'


if __name__ == '__main__':
    data = json.loads(SOURCE.read_text(encoding='utf-8-sig'))
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(render(data),encoding='utf-8')
    print(f'Grundriss gespeichert in {OUTPUT}')
