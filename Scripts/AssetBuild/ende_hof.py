"""Der Wald beginnt direkt am Haupttor. Sämtliche Teile liegen unter Geschichte/Vorplatz."""
from random import Random


def courtyard(part):
    center, start = 3500, 4400
    folder = 'Torblick'
    rand = Random()
    u, pick = rand.uniform, rand.choice

    # Connect the two recessed wings to the path. Leave both moving leaves free.
    def trim(mesh, label, x, y, z, scale, yaw=0, **extra):
        part('eg', 'Vorplatz/Eingang', 'SM_EG_'+mesh, 'DawnView',
             x, y, z, yaw, scale, False, label=label, **extra)

    for x, width in ((2415,1470), (5790,3880)):
        trim('Beton_3850x1050', 'Sockel am Seitenflügel', x,4300,6,
             (width/3850,200/1050,1))
    for side in (-1,1):
        trim('Saeule', 'Torpfeiler', center+side*290,4452,6, (.94,.94,458/380))
        trim('Dachrand', 'Gesims am Seitenflügel', center+side*675,4214,402,
             (650/400,1,.76))
        trim('Laubfall', 'Verwehtes Laub', center+side*494,4300,6, (.86,.92,1), side*8)
        trim('Laubfall', 'Laub am Pfeiler', center+side*342,4518,6, (.58,.7,1), side*43)
    trim('Dachrand', 'Torgesims', center,4442,464, (736/400,110/48,.74))
    trim('Uhr', 'Turmuhr', center,4212,669, (1.92,1.92,1.4), -90, pitch=90)

    # Cold glancing light on the plaster. The fire provides the warm moving light.
    for name,x,y,z,power,radius,clr in [
        ('Mondschein',     3040,5010,1120,48, 1940,(.42,.67,1.)),
        ('Streiflicht',    4260,4580, 477, 7,  910,(.31,.53,.85)),
        ('Westfenster',    2000,4650, 498,11, 1040,(.36,.62,.91)),
        ('Ostfenster',     5090,4670, 413, 9,  985,(.37,.57,.91)),
        ('Torlaibung',     3478,4670, 348, 2,  603,(.47,.65,.87))]:
        part('eg','Vorplatz/Licht','@point','DawnLight',x,y,z,
             label=name,power=power,radius=radius,color=clr)

    def tree(asset,x,y,z,yaw=0,scale=1,solid=False):
        tag='DawnGround' if solid else 'DawnView'
        part('eg','Vorplatz/'+folder,'SM_Ende_'+asset,tag,center+x,start+y,6+z,yaw,scale,solid)
    # Keep terrain out of the occupied Hausmeister room (x < 1680, y < 5740).
    # All three path layers share the same transform so tracks stay embedded.
    path_scale = (1818/3100,1,1)
    tree('Boden',0,0,0,scale=path_scale,solid=True)
    tree('Spuren',0,0,0,scale=path_scale)
    tree('Geroell',0,0,0,scale=path_scale)
    trim('Laub_1300x2100', 'Waldrand West', 750,8700,5, (1900/1300,5920/2100,1))
    trim('Laub_1300x2100', 'Waldrand Ost', 6520,8030,5, (2440/1300,7260/2100,1))
    trim('Laub_1300x2100', 'Waldrand Süd', 3500,10320,4, (3640/1300,2680/2100,1))
    rand.seed(4763)
    for side in (-1,1):
        for x,y,h in [(518,925,1.08),(385,1410,.81),(720,1640,1.3),(303,1950,1.19),
                      (1017,1940,1.13),(1440,1360,1.44),(1640,2470,.99)]:
            tree(pick(['WaldBirke','WaldErle','WaldEiche']),side*x,y,-12,u(0,359),h)
        for i in range(47):
            y=u(180,2650)
            tree('WaldGras',side*u(146 if y<2050 else 20,602),y,u(-6,3),u(0,359),u(.54,1.26))
        for i in range(20):
            tree('WaldDorn',side*u(282,1700),u(825,2850),-11,u(0,359),u(.42,1.06))
        for i in range(47):
            y=u(1570,6730)
            x=u(1190 if y<2350 else 0,3250)
            tree(pick(['WaldBirke','WaldErle','WaldEiche']),x*side,y,-61,u(0,359),u(.89,2.1))
    for i in range(18):
        tree(pick(['WaldBirke','WaldErle','WaldEiche']),u(-1230,1250),u(2700,5580),-134,u(0,359),u(1.11,1.76))
    for x,y,z,power,radius in [(-260,868,734,23,1630),(513,2096,1085,76,2160)]:
        part('eg','Vorplatz/'+folder,'@point','DawnLight',center+x,start+y,z,
             label='Nachtlicht im Wald',power=power,radius=radius,color=(.38,.68,1.))
