"""Brand im Outliner unter Geschichte/Brand bearbeiten. Delay ist die Zeit ab Buchzündung.

Jede Zeile setzt einen verschiebbaren Actor ohne Kollision. L = Lohfeuer, Z = Zungen.
Spalten: Sekunden, Bezeichnung, Modell, X, Y, Z, Drehung, Breite, Tiefe, Höhe in cm.
"""


def brand(part):
    def group(level, folder, rows, house=False):
        for delay, label, shape, x, y, z, yaw, width, depth, height in rows:
            model = 'SM_Brand_Lohfeuer' if shape == 'L' else 'SM_Brand_Zungen'
            row = part(level, 'Brand/'+folder, model, 'WardInferno', x, y, z, yaw,
                       (width/40., depth/9., height/25.), False, label=label)
            row['tags'].append(f'Delay={delay:.1f}')
            if house:
                row['tags'].append('BurningHouse')

    # Floor z406, book at (6260, -1225). Fan out behind the book so the
    # approach and the retreat west from (6260, -1077) remain clear.
    # Shelf faces are at x6926 and y-874. Keep the whole flame base in front.
    group('upper', 'Büro Dr. Vess/Bannkreis', [
        (2.0, 'Buch und Schädel',    'Z', 6283,-1251,406,  76,  96,36, 84),
        (2.3, 'Linke Blutspur',      'L', 6364,-1356,406, -52, 164,45,138),
        (2.5, 'Rechte Blutspur',     'Z', 6390,-1172,406,  26, 163,45, 96),
        (2.8, 'Äußerer Kerzenring',  'L', 6532,-1450,406, -18, 220,58,202),
        (3.0, 'Kerzen am Regal',     'Z', 6588,-1057,406,  14, 205,51,138),
        (3.2, 'Kerzen am Fenster',   'L', 6092,-1493,406,  -9, 185,52,143),
        (3.4, 'Patientenakten',      'L', 6336, -926,406,   2, 248,51,211),
        (3.7, 'Versuchsakten',       'L', 6860,-1273,406,  88, 263,63,257),
    ])
    group('upper', 'Büro Dr. Vess/Archiv', [
        (3.1, 'Ledersofa',           'L', 5497,-1458,406,  -3, 202,56,142),
        (3.2, 'Zerrissene Blätter',  'Z', 5468,-1061,407,  26,  94,36, 74),
        (3.5, 'Präparate',           'Z', 5104,-1508,483,   0, 121,43,145),
        (3.7, 'Regalreihe',          'L', 5305, -900,406,   2, 222,45,218),
        (3.9, 'Kerzen am Tisch',     'L', 4701,-1256,483,  -8, 126,41,125),
        (4.0, 'Kartonstapel',        'Z', 4081,-1044,406,  44, 140,59,135),
        (4.4, 'Fallarchiv',          'L', 4001,-1334,406,  89, 269,61,243),
        (4.8, 'Schreibtischkante',   'Z', 4516,-1246,483,   9,  86,34, 86),
        (5.0, 'Akten am Ausgang',    'L', 4242, -902,406,   0, 209,53,191),
    ])

    # Galerieweg west of the benches. The bridge and the staircase keep
    # the centreline at x=3500 open even at full flame width.
    group('upper', 'Station/Flur', [
        (4.2, 'Westlicher Türrahmen','Z', 4377, -763,406,   3, 133,34,171),
        (4.6, 'Aushang',             'L', 5156, -751,406,   0, 237,48,212),
        (5.1, 'Stoffwand',           'Z', 5587, -696,406,  27, 154,39,180),
        (5.4, 'Rollstuhl',           'L', 4390,    3,406,  32, 124,60,144),
        (5.8, 'Sitzbank',            'Z', 4142,  -91,406,   0, 163,48,122),
        (6.2, 'Decken am Pfeiler',   'L', 4012,  157,406,  21, 129,52,174),
        (6.5, 'Wäschewagen',         'Z', 5264,  719,406,   9, 129,58,136),
        (6.7, 'Trennwand',           'L', 2622,  819,406,  36, 172,49,202),
        (6.9, 'Koffergruppe',        'Z', 2960, 1382,406, -24, 136,54,115),
        (7.2, 'Fensterbank West',    'L', 2680, 1455,406,   0, 220,58,252),
        (7.5, 'Wand an Zelle 26',    'Z', 3936, 1172,406,  89, 178,42,146),
    ])
    group('upper', 'Hofbrücke', [
        (6.6, 'Heizung links',       'L', 3251, 1774,406,  90, 184,47,193),
        (6.8, 'Lederkoffer',         'Z', 3708, 1808,406,  48,  96,48,116),
        (7.0, 'Fensterrahmen',       'Z', 3768, 2082,406,  88, 132,34,204),
        (7.3, 'Heizung rechts',      'L', 3747, 2291,406,  90, 214,53,162),
        (7.6, 'Wäsche und Decken',   'L', 3282, 2350,406,  77, 141,57,171),
    ])

    group('eg', 'Rotunde/Treppenabsatz', [
        (7.0, 'Gitter am Podest',    'Z', 3224, 2700,406,  87, 136,37,115),
        (7.5, 'Geländer rechts',     'L', 3774, 2763,406,  90, 137,52,168),
        (7.9, 'Galerie West',        'L', 3028, 2772,406, -21, 205,64,251),
        (8.2, 'Galerie Ost',         'Z', 4230, 2960,406,  48, 134,54,179),
        (8.9, 'Südempore',           'Z', 4010, 3946,406, -25, 149,51,204),
        (9.1, 'Bogen im Westen',     'L', 2813, 3807,406,  47, 190,56,231),
    ])
    # Flames on treads start at the actual step height, not at the floor below.
    group('eg', 'Rotunde/Treppenlauf', [
        (7.6, 'Stufe 21', 'L', 3691, 2964.5, 356,   7, 47,28,143),
        (7.9, 'Stufe 17', 'Z', 3312, 3088.5, 6+400*17/24, -18, 60,29,116),
        (8.2, 'Stufe 14', 'L', 3304, 3181.5, 6+400*14/24,   5, 56,28, 93),
        (8.6, 'Stufe 08', 'Z', 3693, 3367.5, 6+400*8/24,   -9, 52,26,135),
        (8.9, 'Stufe 03', 'L', 3316, 3522.5, 56,  12, 72,32,104),
    ])
    group('eg', 'Rotunde/Eingang', [
        (7.8, 'Wäsche an der Arkade','Z', 4028, 2883,  6,  26, 139,52,156),
        (8.2, 'Werkzeugwagen',       'L', 2731, 2960,  6,  43, 149,48,182),
        (8.5, 'Gepäck am Treppenfuß','L', 3055, 3665,  6,  30, 147,59,169),
        (8.8, 'Rollstuhl am Tor',    'Z', 3907, 3782,  6,  28, 116,54,127),
        (9.0, 'Wartebank West',      'L', 2868, 4099,  6,   1, 234,62,220),
        (9.3, 'Wartebank Ost',       'Z', 4156, 4103,  6,  -1, 181,47,153),
        (9.6, 'Linke Laibung',       'Z', 3192, 4294,  6,  89, 116,37,131),
        (9.9, 'Rechte Laibung',      'L', 3811, 4269,  6,  92, 103,38,205),
    ])

    group('upper', 'Oststation', [
        ( 7.7, 'Flurschirm',       'L', 6180,  151,406, -12,178,42,162),
        ( 8.6, 'Apothekenschrank', 'L', 6457,  343,406,   0,270,53,232),
        ( 9.5, 'Ausgabetisch',     'Z', 6541,  908,483,  90,147,35,135),
        (10.3, 'Decken in Zelle 26','Z',4089, 1196,406,  78,114,52,124),
        (11.4, 'Flur an Zelle 28', 'L', 5375,  801,406,  -1,121,39,180),
    ])
    group('upper', 'Weststation', [
        ( 8.8, 'Schirm im Quergang','Z',2020,  221,406,  -7,159,44,153),
        ( 9.6, 'Vorratslager',     'L', 1494,  982,406,  41,173,68,185),
        (10.5, 'Wäsche im Flur',   'Z',  747,  458,406, -11,113,49,135),
        (11.1, 'Leichenhalle',     'L', 1881, -827,406,  16,140,51,178),
        (11.8, 'Bank am Westgang', 'L', -634,  796,406,  88,208,55,167),
        (12.2, 'Personalspinde',   'Z', -669,-1079,406,  90,228,39,211),
        (12.6, 'Dienstplan',       'L', -157,-1230,483,  -4, 96,42,126),
    ])
    group('eg', 'Ostflügel', [
        ( 9.3, 'Wäsche im Ostflur', 'L', 5478,3164,6, 32,135,58,162),
        (10.0, 'Wagen an Zelle 17', 'Z', 5712,3666,6,  4,185,52,136),
        (10.6, 'Badehaus',          'L', 6486,1626,6, 17,119,53,187),
        (11.5, 'Stoffwand im Gang', 'Z', 7113,3307,6, 87,151,46,129),
        (12.1, 'Gepäck am Nordende','L', 7584, 416,6,-19,153,67,218),
        (12.8, 'Sofa im Aufenthalt','Z', 5549, 582,6,  1,186,53,143),
        (13.5, 'Medizinschränke',   'L', 5070, 656,6, 90,198,46,205),
    ])
    group('eg', 'Westflügel', [
        (10.2, 'Gang an Zelle 21', 'Z', 2099,3698,6,  0,103,34,136),
        (10.7, 'Wäsche am Westgang','L', 725,3164,6,  7,139,62,162),
        (11.0, 'Wartebank',        'L',  384,4097,6,  1,174,56,182),
        (11.4, 'Kisten beim Hausmeister','Z',1020,5147,6,-21,162,63,134),
        (12.1, 'Stoffwand im Behandlungsraum','L',1540,2161,6,94,153,54,201),
        (12.5, 'Überwachung',      'Z',  823, 434,6,-45,128,56,138),
        (12.9, 'Wäsche bei Zelle 01','L',2208,1194,6, -8,146,52,193),
        (13.7, 'Rollstuhl im Querflur','Z',3431,1401,6,21,121,54,126),
        (14.2, 'Sitzbank im Norden','L',3924, 101,6,  2,194,61,169),
    ])
    group('basement', 'Keller', [
        (10.5, 'Schalttafel',     'Z',1485,3351,-394,  1,198,48,176),
        (11.2, 'Werkzeugwagen',  'L',2048,3599,-394, 28,114,52,131),
        (11.9, 'Aussonderung',   'Z', 942,3870,-317,  7,106,38,103),
        (12.8, 'Aktenwand',      'L', 546,4220,-394, 89,246,52,242),
        (13.4, 'Archivkartons',  'L',1353,4530,-394,-26,163,72,187),
        (14.8, 'Schränke im Süden','Z',737,4666,-394, 0,216,49,189),
    ])

    # Front of the actual clinic. Sills at 76, coping at 459/909, porch roof at 464.
    group('eg', 'Klinik/Fenster', [
        (3.3, 'Westflügel 21',     'Z',1870,4213, 75,  0,147,30,162),
        (2.9, 'Westflügel 22',     'L',2331,4215, 75, -3,143,32,220),
        (3.1, 'Ostflügel 14',      'Z',4647,4214, 75,  3,117,37,154),
        (3.6, 'Ostflügel 15',      'L',5060,4214, 75,  0,188,30,223),
        (3.5, 'Laub am Westtor',   'L',3016,4294,  6, -8,158,73,137),
        (3.8, 'Laub am Osttor',    'Z',4014,4312,  6, 12, 98,54,104),
    ], house=True)
    group('eg', 'Klinik/Dachstuhl', [
        (3.2, 'Tordach West',      'L',3276,4356,464,  4,218,78,201),
        (3.6, 'Tordach Mitte',     'Z',3421,4329,464, -7,103,54,102),
        (2.8, 'Tordach Ost',       'L',3752,4339,464, -4,172,78,146),
        (3.4, 'Attika Westflügel', 'Z',2200,4196,458,  3,321,58,162),
        (3.2, 'Attika Ostflügel',  'L',4709,4200,458, -3,361,61,237),
        (3.7, 'Rotunde West',      'L',2770,4196,908,  0,424,65,283),
        (3.9, 'Rotunde Westgrat',  'Z',3060,4202,908, -1,203,48,151),
        (3.5, 'Rotunde Uhr',       'Z',3630,4195,908,  1,237,62,171),
        (3.8, 'Rotunde Ost',       'L',4124,4198,908, -2,407,74,250),
    ], house=True)
