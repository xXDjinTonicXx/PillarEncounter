"""Upper ward and basement, hand-drawn plan in cm. All pivots are at local floor level."""


def grid_lamp(r,x,y,power=55,z=380,cold=True):
    r.pendant(x,y,z,power,720,r.cold if cold else r.warm)
    for a in r.actors[-2:]:
        a['tags']=['RotundeGrid']


def flight(r,y0,base,title):
    # Width and tread depth shrink, but all 24 rises stay at 16.67 cm.
    r.zone((0,y0-648,260,y0),'stairs',title)
    for i in range(24):
        y=y0-27*i
        r.place('SM_EG_Stufe',130,y-13.5,0,base+(i+1)*400/24,
                f'Stufe {i+1:02}',(242/430,27/31,1))
        r.line((23,y),(237,y),'step')
    r.place('SM_EG_Treppenwange',130,y0-.5,z=base,label='Unterbau',scale=(238/422,27/31,1))
    for x in (31,229):
        r.place('SM_EG_Gelaender',x,y0,z=base-.45,label='Handlauf',scale=(1,27/31,1))
        r.line((x,y0),(x,y0-648),'rail')


def west(r):
    r.group='Westtreppe/Abgang'
    flight(r,2148,-400,'zum Keller')
    # Two flights share one enclosed landing, with no opening into the EG.
    r.slabs['SM_EG_Decke_260x648']=['Decke',260,648]
    r.place('SM_EG_Decke_260x648',130,1824,z=380,label='Treppenhausdecke')
    for x in (0,260):
        r.beam((x,1500),(x,2148),'SM_EG_Wand','Treppenhaus',-20,400/380)
        r.line((x,1500),(x,2148))
    r.beam((9,2139),(251,2139),'SM_EG_Wand','Sturz',-20,400/380)
    r.sign('KELLER',130,2121,0,56,1.21)
    r.sign('KELLER',130,1482,0,338,1.22)
    r.sign('1. OG',130,1518,180,338,1.1)
    grid_lamp(r,130,2385,27,-20,False)
    grid_lamp(r,130,1820,43)


def nurses(r):
    r.group='West/Schwesternzimmer'
    r.zone((-770,-1620,360,-390),'surveillance','Schwesternzimmer')
    r.floor('Schwesternzimmer',-770,-1620,360,-390)
    r.windows((-770,-1620),(360,-1620),2)
    r.wall((-770,-1620),(-770,-390))
    r.wall((360,-1620),(360,-390))
    r.door(-205,-390,180,1130,'SCHWESTERN',True)
    for y in (-1470,-1330,-1190,-1050,-910):
        r.place('SM_EG_Spinde',-716,y,90,label='Personalspinde')
    for y in (-1300,-1080,-860):
        r.interior('Cabinet_Medical_Glass',288,y,90)
    for x in (132,266):
        r.marker(x,-456,-90)
    r.interior('Desk_Office_Oak',-160,-1240)
    r.interior('Chair_Office_Swivel_Green',-189,-1347,167)
    r.interior('Telephone_Rotary',-220,-1237,170,77,False)
    r.place('SM_Vess_Akte',-155,-1241,-173,77,'Dienstplan')
    r.place('SM_Vess_Arznei',-110,-1231,-168,77,'Ampullen')
    r.place('SM_Waschbecken',-737,-620,90,label='Waschbecken')
    r.interior('Papers_Scattered_A',-237,-1040,32,.65,False)
    r.pendant(-210,-907,power=62)


def morgue(r):
    r.group='West/Leichenhalle'
    r.zone((360,-1620,2250,120),'torture','Leichenhalle')
    r.floor('Leichenhalle',360,-1620,2250,120,'Keramik')
    r.windows((360,-1620),(2250,-1620),4)
    r.wall((360,-390),(360,120))
    r.wall((2250,-1620),(2250,120))
    r.door(1305,120,180,1890,'LEICHENHALLE',True)
    for y in (-1510,-1224,-938,-652,-366):
        r.place('I/MorgueCooler_Bank_3x3_Open',388,y,label='Kühlfächer')
    for y in (-1170,-475):
        for x in (1020,1680):
            r.interior('Autopsy_Table_Porcelain',x,y,0,label='Sektionstisch')
            r.interior('SurgicalLight_Ring',x,y,0,78,False)
            r.place('SM_EG_Ablauf',x,y+165,solid=False,label='Abfluss')
        r.interior('Morgue_Cart_ExamTrays',830,y+90,22)
        r.interior('Morgue_Trolley_Covered',2045,y,-9)
        r.pendant(1360,y,power=62,color=r.cold)
    for x in (993,1120,1475,1602,1729):
        r.interior('Cabinet_Medical_Glass',x,-1558,180)
    r.place('SM_Waschbecken',2216,-842,-90,label='Ausguss')
    r.place('SM_ToolCart',840,10,26,label='Instrumente')
    r.place('SM_MopBucket',1935,12,-32,label='Eimer und Mopp')


def stores(r):
    r.group='West/Vorratslager'
    r.zone((360,550,2250,1500),'service','Vorräte')
    r.floor('Lebensmittellager',360,550,2250,1500,'Beton')
    r.wall((360,550),(360,1500))
    r.wall((2250,550),(2250,1500))
    r.door(1305,550,0,1890,'VORRÄTE')
    r.windows((360,1500),(2250,1500),3)
    for x in (425,925,1680,2185):
        for y in (775,948,1121):
            r.place('SM_EG_Vorratsregal',x,y,90 if x<1300 else -90,label='Vorratsregal')
    for x in (595,800,1935):
        r.place('SM_Workbench',x,1437,label='Ausgabe')
    for i in range(4):
        r.interior('Box_Cardboard_Rotten',1058+86*i,1380,i*16)
    r.place('SM_Vess_Konserven',1274,1328,-14,label='Lebensmittel')
    r.place('SM_ToolCart',2060,1302,15,label='Wagen')
    for x in (670,1305,1970):
        r.pendant(x,1010,power=37)


def lab(r):
    r.group='Ost/Medikamente'
    r.zone((5900,240,7000,1500),'bath','Medikamente')
    r.floor('Apotheke',5900,240,7000,1500,'Keramik')
    r.door(5900,870,-90,1260,'MEDIKAMENTE')
    r.wall((5900,240),(7000,240))
    r.wall((7000,240),(7000,1500))
    r.windows((5900,1500),(7000,1500),2)
    for x in (6070,6223,6376,6529,6682,6835):
        r.place('SM_EG_Apotheke',x,288,180,label='Apothekenschrank')
    for y in (477,628,779,930,1081,1232):
        r.place('SM_EG_Apotheke',6950,y,-90,label='Arzneimittel')
    for y in (1050,893,736):
        r.interior('Desk_Office_Oak',6540,y,90,label='Ausgabe')
        r.place('SM_Vess_Arznei',6543,y-32,-85,77,'Arzneimittel')
    r.place('SM_Vess_Akte',6531,918,-77,77,'Rezeptbuch')
    r.interior('Chair_Office_Swivel_Green',6661,870,144)
    r.place('SM_Waschbecken',5933,580,90,label='Waschbecken')
    r.interior('Cart_Medicine',6190,1255,-27)
    for x in (6060,6180,6300):
        r.interior('Cabinet_Medical_Glass',x,1432)
    for x in (6280,6670):
        r.pendant(x,805,power=62,color=r.cold)


def office(r):
    r.group='Ost/Büro Dr. Vess'
    r.zone((3900,-1620,7000,-800),'lounge','Büro Dr. Vess')
    r.floor('Dr. Vess',3900,-1620,7000,-800)
    r.windows((3900,-1620),(7000,-1620),6)
    r.wall((3900,-1620),(3900,-800))
    r.wall((7000,-1620),(7000,-800))
    r.door(4620,-800,180,1440,'Dr. Vess',True)
    r.wall((5340,-800),(7000,-800))
    for x in (4020,4190,4360,5090,5260,5430,5600,5770,5940,6110,6280,6450,6620,6790):
        r.place('SM_EG_Aktenregal',x,-850,label='Patientenakten')
    for y in (-1010,-1180,-1350,-1520):
        r.place('SM_EG_Aktenregal',3950,y,90,label='Fallarchiv')
    for x in (4541,4697):
        r.interior('Desk_Office_Oak',x,-1260,180,label='Schreibtisch')
    r.interior('Chair_Office_Swivel_Green',4610,-1363,165)
    r.interior('Chair_Office_Swivel_Green',4536,-1130,-15)
    for name,x,y,a,title in [
        ('Buecher',4496,-1272,163,'Ritualbücher'),('Wecker',4541,-1276,163,'Wecker 02.17'),
        ('Akte',4590,-1245,-154,'Patientenakte'),('Grimorium',4656,-1242,157,'Grimorium'),
        ('Kelch',4691,-1279,181,'Kelch'),('Kerzen',4727,-1268,138,'Kerzen'),
        ('Schaedel',4752,-1244,155,'Schädel')]:
        r.place('SM_Vess_'+name,x,y,a,77,title)
    r.interior('Papers_Scattered_A',4769,-1043,18,.6,False)
    r.interior('Desk_Office_Oak',5103,-1510,180,label='Präparate')
    r.place('SM_EG_Mikroskop',5086,-1508,115,77,'Mikroskop')
    r.place('SM_Vess_Arznei',5143,-1516,179,77,'Proben')
    r.place('SM_Vess_Akte',5045,-1500,166,77,'Versuchsreihe')
    r.place('SM_Sofa',5510,-1520,180,label='Ledersofa')
    for x in (4110,4660,5320):
        r.pendant(x,-1210,power=39)
    r.group='Ost/Dr. Vess/Ritual'
    r.place('K/SM_Binding',6260,-1225,0,.98,'Bannkreis',(.68,.68,1),False)
    r.place('SM_Vess_Grimorium',6260,-1225,-26,2.4,'Ritualbuch',solid=False)
    r.place('SM_Vess_Schaedel',6275,-1260,155,.35,'Schädel',solid=False)
    for y in (-1500,-1340,-1180,-1020):
        r.place('SM_EG_Aktenregal',6950,y,-90,label='Versuchsakten')
    for x,y,a in ((5900,-989,19),(6000,-1501,-16),(6548,-1422,22),(6582,-1032,57)):
        r.place('SM_Vess_Kerzen',x,y,a,label='Kerzengruppe',solid=False)
        r.place('SM_Vess_Gebeine',x+54,y,a,label='Knochen',solid=False)

def upper(r):
    nurses(r)
    morgue(r)
    stores(r)
    lab(r)
    office(r)
    from rotunde_lift import hospital
    hospital(r)
    r.group='Mitte/Galerie'
    for title,x0,y0,x1,y1 in [
            ('West',-770,-390,360,1500),('Quergang',360,120,2250,550),
            ('Vorhalle',2250,-960,3900,1500),('Stationsflur',3900,-800,5900,850),
            ('Apothekenzugang',5400,850,5900,1500),
            ('Apothekengang',5900,-800,7000,240)]:
        r.floor(title,x0,y0,x1,y1)
    r.zone((2250,-880,5900,850),'corridor','Stationshalle')
    r.windows((-770,-390),(-770,1500),4)
    r.windows((7000,-800),(7000,240),2)
    for a,b,n in [(-770,0,2),(2250,3200,2),(5400,5900,1)]:
        r.windows((a,1500),(b,1500),n)
    r.wall((3800,1500),(3900,1500),rail=False)
    r.arch((3200,1500),(3800,1500))
    r.arch((0,1500),(260,1500))
    r.wall((260,1500),(360,1500),rail=False)
    r.sign('EG   /   EINGANG',3500,1483,0,335,1.55)
    for pos in [(2520,8),(3990,8),(5540,8),(2520,1000)]:
        r.place('SM_EG_Saeule',*pos,label='Säule',icon='column')
    r.place('K/SM_Bench',2790,1436,label='Wartebank')
    for x in (2710,4150,5350):
        r.place('K/SM_Bench',x,54,180,label='Sitzbank')
        r.place('K/SM_Bench',x,-54,label='Sitzbank')
    r.place('SM_Wheelchair',6620,-558,-142,label='Rollstuhl')
    r.place('SM_Wheelchair',2350,800,-22,label='Rollstuhl')
    r.place('SM_ToolCart',1400,457,-4,label='Essensausgabe')
    r.interior('Morgue_Trolley_Covered',3745,-543,-26)
    r.sign('<   KELLER',2268,1040,90,246,1.32)
    r.sign('DR. VESS   >',3510,-940,180,249,1.32)
    r.sign('<   LEICHENHALLE',2660,-940,180,249,1.52)
    r.sign('STATION   01',3500,1518,180,338,1.32)
    for x,y in [(-220,330),(810,330),(1830,330),(3100,-520),(3500,1020),
                (4560,-430),(5540,550),(6480,-297),(4450,430)]:
        grid_lamp(r,x,y)
    # Independent rooms with individual floor panels, beds, switch and door.
    for number in range(26,29):
        x=3900+(number-26)*500
        r.cell(number,(x,850,x+500,1500),'N')
        r.wall((x,859),(x,1491))
    r.wall((5400,859),(5400,1491))
    r.group='Mitte/Hofbrücke'
    r.zone((3200,1500,3800,2550),'corridor','Brücke')
    r.floor('Hofbrücke',3200,1500,3800,2550)
    for x in (3200,3800):
        r.windows((x,1509),(x,2541),2)
    grid_lamp(r,3500,2010,44,cold=False)
    west(r)


def basement(r):
    r.group='Treppe'
    flight(r,3270,0,'zum 1. OG')
    for x in (0,260):
        r.wall((x,2622),(x,3270),trim=False,rail=False)
        r.beam((x,2622),(x,3270),'SM_EG_Wand','Deckenkante',380,18/380)
    r.wall((9,2622),(251,2622),trim=False,rail=False)
    r.beam((9,2622),(251,2622),'SM_EG_Wand','Podestkante',380,18/380)
    r.sign('1. OG   /   STATION',130,2639,180,302,1.24)
    r.group='Kellergewölbe'
    r.wall((269,3270),(2200,3270),rail=False)
    r.wall((0,3270),(0,4770),rail=False)
    r.wall((0,4770),(2200,4770),rail=False)
    r.wall((2200,3270),(2200,4770),rail=False)
    for x in (0,1100):
        for y in (3270,4020):
            r.floor('Keller',x,y,x+1100,y+750,'Beton')
    for x in (600,1480):
        r.place('SM_EG_Saeule',x,3950,label='Stützpfeiler',icon='column',scale=(.8,.8,1))
    for x,y in ((231,3550),(1760,3570),(915,4340),(1930,4450)):
        grid_lamp(r,x,y,49,cold=x<1400)
    r.group='Notstrom'
    r.zone((1330,3270,2200,3810),'service','Generator')
    r.place('K/SM_Diesel',1780,3370,90,label='Notstromgenerator',tags=['RotundeGenerator'])
    r.sign('NOTSTROM',1780,3287,180,227,1.48)
    for x in (1430,1560,2040):
        r.interior('ElectricalPanel_Switchboard_Burnt',x,3305,180)
    r.place('SM_ToolCart',2071,3590,27,label='Werkzeugwagen')
    r.sign('GENERATOR   >',566,3287,180,242,1.41)
    r.sign('<   1. OG',439,3287,180,183,1)
    r.group='Altarchiv/Spinde'
    r.zone((45,3810,1410,4750),'service','Altarchiv')
    for y in (3770,3912,4054):
        r.place('SM_EG_Spinde',59,y,90,label='Alter Spind')
    for y in (4240,4390,4540):
        r.marker(79,y)
    for x in (505,1220):
        for y in (4150,4318):
            r.place('SM_EG_Aktenregal',x,y,90 if x<1000 else -90,label='Altakten')
    for x in (372,540,708,876,1044):
        r.place('SM_EG_Aktenregal',x,4715,label='Archivschrank')
    for x in (820,961,1102):
        r.place('SM_EG_Spinde',x,3331,180,label='Personalfach')
    r.interior('Desk_Office_Oak',951,3873)
    r.place('SM_Vess_Akte',940,3878,16,77,'Aussonderung')
    r.interior('Chair_Office_Swivel_Green',1007,3988,38)
    r.interior('Papers_Scattered_A',951,3700,50,.6,False)
    for x,y in ((1307,4543),(1590,4576)):
        for i in range(3):
            r.interior('Box_Cardboard_Rotten',x+i%2*83,y+87*(i//2),i*17)
    r.group='Gebeine'
    r.zone((1555,3830,2190,4490),'torture','Gebeine')
    for y in (3915,4115,4315):
        r.interior('Cabinet_Morgue_Glass',2120,y,90)
    for x,y,a in ((1850,4160,25),(1940,4070,9),(1930,4237,-31),(1826,4003,65)):
        r.place('SM_Vess_Gebeine',x,y,a,label='Gebeine',solid=False)
        r.place('SM_Vess_Schaedel',x+46,y+18,a+15,label='Schädel',solid=False)
    r.interior('Morgue_Trolley_Covered',1965,4629,84)
    r.place('SM_Vess_Kerzen',1990,4155,-22,label='Kerzengruppe',solid=False)
    r.place('SM_EG_Ablauf',1690,4120,solid=False,label='Abfluss')


def build_storeys(r):
    from rotunde_lift import exterior
    saved=r.actors,r.walls,r.zones,r.icons,r.group
    extra={}
    for key,dz,build in [('upper',400,upper),('basement',-400,basement),('city',0,exterior)]:
        r.actors,r.walls,r.zones,r.icons=[],[],[],[]
        build(r)
        for a in r.actors:
            # The EG roof is 18 cm thick. Use the remaining 2 cm as the
            # finished floor, so the two slab edges never share a visible face.
            if (key=='upper' and a['name'] in r.slabs and a['p'][2]==6
                    and a['p'][1]+r.slabs[a['name']][2]/2==1500):
                a['scale']=(1,1,2/18)
            if key=='basement' and a['name'].startswith('SM_EG_Decke_'):
                # Only the 2 cm below the EG slab remain exposed at the stair.
                a['scale']=(1,1,2/18)
            a['p'][2]+=dz
            a['floor']=key
        extra[key]=dict(actors=r.actors,walls=r.walls,zones=r.zones,icons=r.icons)
    r.actors,r.walls,r.zones,r.icons,r.group=saved
    for a in r.actors:
        if a['folder'].startswith('Flure/') and a['name'] in ('@point','K/SM_DropAmber','K/SM_DropFrost'):
            a['tags']=['RotundeGrid']
    return extra
