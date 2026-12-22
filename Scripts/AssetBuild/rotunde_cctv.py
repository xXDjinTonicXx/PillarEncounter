"""Kameras im Outliner unter Geschichte/Leitstelle verschieben oder drehen.

Die beiden Tags Index und Room bestimmen Reihenfolge und Anzeigenamen.
"""


def cameras(part):
    # Fester Blickwinkel von 90 Grad. Position in cm, danach Yaw und Pitch.
    stations = [
        ('eg',       'EINGANG',      3890, 3570,  296,  137, -18),
        ('eg',       'WESTFLUR',     2330, 3150,  303,  157,  -9),
        ('eg',       'ZELLE 21',     1735, 4130,  302,  -44, -26),
        ('eg',       'HAUSMEISTER',  1500, 5280,  303,  163, -15),
        ('eg',       'NORDGANG',     1370,   82,  276,   13, -10),
        ('eg',       'OSTFLUR',      6920, 3620,  309, -167,  -8),
        ('eg',       'TREPPENHALLE', 3350, 2660,  664,   79, -33),
        ('upper',    'STATION 01',   5805,  682,  706, -163,  -7),
        ('upper',    'SCHWESTERN',    215, -570,  696, -119,  -9),
        ('upper',    'WESTTREPPE',     78, 1575,  695,   83, -46),
        ('basement', 'KELLER',        960, 3740, -117,  -19, -11),
        ('upper',    'ZELLE 27',     4450, 1430,  692,  -51, -19),
        ('upper',    'AUFZUG',       2380, -145,  693,  -43,  -9),
        ('upper',    'DR. VESS',     5610, -953,  698,  -21, -15),
    ]
    for index, (level, room, x, y, z, yaw, pitch) in enumerate(stations, 1):
        row = part(level, 'Leitstelle', '@marker', 'WardMonitor', x, y, z, yaw,
                   pitch=pitch, label=f'Kamera {index:02} · {room}')
        row['tags'].extend([f'Index={index:02}', f'Room={room}'])
