"""Rotunde EG. All plan coordinates in centimetres, +X east, +Y south.
Run with standard Python to update the placement list and floor plan data.
"""
import json
from pathlib import Path
from math import sin,cos,radians,degrees,atan2,hypot,pi

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'SourceAssets'/'Rotunde'
SRC.mkdir(exist_ok=True,parents=True)
PARTS=json.loads((ROOT/'SourceAssets'/'Kirkbride'/'Parts.json').read_text(encoding='utf-8'))
walls,zones,icons,actors,slabs=[],[],[],[],{}
decks={}
group='Erdgeschoss'
warm=(1.,.64,.34)
cold=(.50,.77,1.)
aqua=(.59,.94,.86)


def place(name,x,y,yaw=0,z=0,label=None,scale=(1,1,1),solid=True,tags=(),icon=None,**extra):
    if icon: icons.append([x,y,yaw,icon])
    actors.append(dict(folder=group,name=name,p=[x,y,z+6],yaw=yaw,
                       label=label or name.split('/')[-1].removeprefix('SM_').replace('_',' '),
                       scale=scale,solid=solid,tags=tags,**extra))


def marker(x,y,yaw=0):
    place('@marker',x,y,yaw,label='Versteck',tags=['WardLocker'])


def light(x,y,z=285,power=23,r=565,color=warm):
    place('@point',x,y,z=z,label='Licht aus',power=power*(.57 if group.startswith(('Innenhof','Rotunde')) else .23),radius=r,color=color)


def pendant(x,y,z=380,power=24,r=565,color=warm):
    place('K/SM_DropAmber' if color==warm else 'K/SM_DropFrost',x,y,z=z,solid=False,label='Pendelleuchte')
    light(x,y,z-105,power,r,color)


def interior(name,x,y,yaw=0,z=0,solid=True,icon=None,label=None):
    place('I/'+name,x,y,yaw+90,z,solid=solid,label=label or name.replace('_',' '),icon=icon)


def tx(x,y,angle,u,v):
    a=radians(angle)
    return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)


def part(master,key,x,y,yaw=0,z=0,**kw):
    row=next(p for p in PARTS['SM_'+master] if p['label']==key)
    u,v,dz=row['offset']
    px,py=tx(x,y,yaw,u,v)
    place('P/'+row['asset'],px,py,yaw,z+dz,key.replace('_',' '),**kw)


def text(title,x,y,z,yaw,size=22):
    place('@text',x,y,yaw,z,title,size=size)


def sign(title,x,y,yaw,z=282,w=1):
    # Local -Y is the public side.
    place('SM_EG_Schild',x,y,yaw,z,'Schild '+title,(w,1,1),False)
    text(title,*tx(x,y,yaw,0,-4.7),z,yaw-90,min(19,262*w/len(title)))


def length(a,b):
    return hypot(b[0]-a[0],b[1]-a[1])


def line(a,b,kind='wall'):
    walls.append([*a,*b,kind])


def beam(a,b,asset,label,z=0,height=1,solid=True,depth=1):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    place(asset,x+dx/2,y+dy/2,degrees(atan2(dy,dx)),z,label,(hypot(dx,dy)/400,depth,height),solid)


def wall(a,b,style='Wand',trim=True,rail=True,record=True):
    if length(a,b)<.1:return
    if record:line(a,b)
    beam(a,b,'SM_EG_'+style,'Wand')
    # Offset cross-wall mouldings at T-junctions.
    offset=(.8 if abs(a[0]-b[0])>1 else .4) if abs(a[1]-b[1])>1 else 0
    if trim:
        beam(a,b,'SM_EG_Leisten','Gesims',offset,solid=False)
    if rail and style=='Wand' and length(a,b)>137:
        beam(a,b,'SM_EG_Handlauf','Handlauf',offset,solid=False)


def window(x,y,angle=0,open_air=False):
    for key in ('Bruestung','Fenstersturz','Fensterbank','Fenstergitter','Fensterbogen','Glas'):
        if open_air and key=='Glas': continue
        row=next(p for p in PARTS['SM_Room'] if p['label']==key)
        a,b,dz=row['offset']
        px,py=tx(x,y,angle,a,b-470)
        place('P/'+row['asset'],px,py,angle,dz,key)
    line(tx(x,y,angle,-114,0),tx(x,y,angle,114,0),'window')


def windows(a,b,count=1,open_air=False,style='Wand'):
    dx,dy=b[0]-a[0],b[1]-a[1]
    angle=degrees(atan2(dy,dx))
    step=hypot(dx,dy)/count
    assert step>=250,(a,b,step)
    cursor=a
    for i in range(count):
        x,y=tx(*a,angle,(i+.5)*step,0)
        wall(cursor,tx(x,y,angle,-114,0),style)
        window(x,y,angle,open_air)
        cursor=tx(x,y,angle,114,0)
    wall(cursor,b,style)


def door(x,y,yaw,width,title,opened=False,lit=False,cell=False,style='Wand'):
    # Aligned with WardLayout: local +Y inside, marker at the exact threshold.
    def at(u,v=0): return tx(x,y,yaw,u,v)
    wall(at(-width/2),at(-60),style)
    wall(at(60),at(width/2),style)
    flags=['WardRoom']
    if cell: flags.append('RotundeCell')
    if opened: flags.append('WardOpen')
    if lit: flags.append('WardLit')
    part('Room','Tuerrahmen',x,y,yaw,tags=flags)
    for k in ('Sturz','Lueftung_und_Schild'):part('Room',k,x,y,yaw)
    line(at(-52),at(52),'door')
    if cell:
        text(title,*at(0,-14.5),291,yaw-90,19)
    else:
        sign(title,*at(0,-17.5),yaw,302,1.33)


def arch(a,b,barred=False):
    line(a,b,'rail' if barred else 'arch')
    beam(a,b,'SM_EG_Gitter' if barred else 'SM_EG_Portal','Gitter' if barred else 'Torbogen')


def floor(name,x0,y0,x1,y1,style='Fliese',roof=380,base=0):
    assert x0<x1 and y0<y1,(name,x0,y0,x1,y1)
    w,d=x1-x0,y1-y0
    x,y=(x0+x1)/2,(y0+y1)/2
    for surface,z in ((style,base),('Decke',roof)):
        if z is None:continue
        model='SM_EG_'+surface+'_'+str(w)+'x'+str(d)
        slabs[model]=[surface,w,d]
        place(model,x,y,z=z,label=('Decke' if surface=='Decke' else 'Boden')+' '+name)


def zone(rect,kind,title):
    zones.append([*rect,kind,title])


def cell(number,rect,side,back=True):
    global group
    x0,y0,x1,y1=rect
    x,y=(x0+x1)/2,(y0+y1)/2
    title=f'{number:02}'
    wing='Nordfluegel' if number<=5 else 'Ostfluegel' if number<=13 else 'Suedfluegel' if number<=22 else 'Hoftrakt'
    group=('Station' if number>25 else wing)+'/Zelle '+title
    zone(rect,'cell',title)
    floor('Zelle '+title,*rect)
    # Facing into the cell
    dx,dy,yaw={'N':(x,y0,0),'S':(x,y1,180),'W':(x0,y,-90),'E':(x1,y,90)}[side]
    w,d=(x1-x0,y1-y0) if side in 'NS' else (y1-y0,x1-x0)
    def at(u,v):return tx(dx,dy,yaw,u,v)
    door(dx,dy,yaw,w,title,number in (1,4,8,11,14,18,21,24,27),False,True)
    if back:windows(at(-w/2,d),at(w/2,d))
    hand=1 if number%2 else -1
    # Keep the swing and centre of every cell free.
    bx,by=at(hand*(w/2-89),d-147)
    interior('Bed_Hospital_White',bx,by,yaw,label='Patientenbett')
    icons.append([bx,by,yaw,'bed'])
    if number%4!=3:
        interior('Cabinet_Bedside_Metal_Green',*at(-hand*(w/2-62),d-62),yaw,label='Nachttisch')
    if number%3==0:
        place('SM_Waschbecken',*at(-hand*86,d-19),yaw,label='Waschbecken',icon='sink')
    if number in (2,4,7,10,14,17,19,21,24,28):
        interior('Papers_Scattered_A',*at(0,d*.63),yaw+37,.58,False)
    if w>=500:
        interior('Chair_Office_Swivel_Green',*at(-hand*(w/2-79),180),yaw-29)
    if number in (2,4,16,19,24):
        marker(*at(-hand*(w/2-68),d*.58),yaw if hand==1 else yaw+180)


def boardwalk():
    global group
    group='Nordfluegel/Laubengang'
    floor('Nordgang',1000,0,8000,430)
    floor('Wache',1000,430,1560,1130)
    floor('Westgang',0,1100,1000,1500)
    floor('Querflur',1000,1130,4960,1500)
    # The internal landing belongs to the sealed OG-to-KG stairwell.
    # There is no doorway between this landing and the ground floor.
    group='Westtreppe/Flur'
    floor('Westpodest',0,1500,660,2622,roof=None)
    floor('Westgang',260,2622,660,3070,roof=None)
    floor('Westgang',260,3070,2500,3270,roof=None)
    floor('West',0,3270,2500,3740)
    for x0,y0,x1,y1 in [(260,1500,660,2148),(0,2148,660,3070),(0,3070,2500,3270)]:
        w,d=x1-x0,y1-y0
        model=f'SM_EG_Decke_{w}x{d}'
        slabs[model]=['Decke',w,d]
        place(model,(x0+x1)/2,(y0+y1)/2,z=380,label='Decke Westgang')
    group='Nordfluegel/Laubengang'
    floor('Werkstattflur',0,3740,1680,4200)
    floor('Verteiler',2250,2550,2500,3070)
    # The outdoor rectangle is open all the way up. No hidden ceiling above it.
    floor('Nordost',6240,430,8000,500)
    floor('Anschluss',4960,430,6240,1500,'Holz')
    floor('Aussenflur',7600,500,8000,2040)
    floor('Badgang',6240,900,7140,1500)
    floor('Badgang',5550,1500,5980,2760)
    floor('Ost',6700,1500,7140,2040)
    floor('Ost',6700,2040,8000,2480)
    floor('Ost',6700,2480,7200,2760)
    floor('Ost',5550,2760,7200,3070)
    floor('Sued',4500,3070,7200,3740)
    floor('Sued',7160,3740,7730,4200)
    # Tiny strip between the east courtyard wall and the cell pair.
    floor('Anschluss',5540,2550,5550,3070)
    zone((1000,1130,4910,1500),'corridor','West–Ost-Flur')
    group='Aussenhuelle/Nord und West'
    windows((1000,0),(8000,0),13)
    windows((0,1100),(0,1500))
    windows((0,3270),(0,4200),2)
    group='Westtreppe/Schacht'
    zone((0,1500,260,3270),'shaft','')
    # Both ends and the long eastern side are solid, full-height walls.
    for a,b in [((0,1500),(0,3270)),((9,1500),(251,1500)),
                ((260,1500),(260,3270)),((9,3270),(251,3270))]:
        start=len(actors)
        wall(a,b,rail=False)
        actors[start]['tags']=['WestStairWall']
    group='Aussenhuelle/Ost'
    windows((8000,0),(8000,2480),5)
    wall((7730,2480),(8000,2480))
    wall((7730,3740),(7730,4200))
    wall((7160,4200),(7730,4200))
    group='Nordfluegel/Trennwaende'
    for i in range(6):wall((1560+680*i,430),(1560+680*i,1130))
    for i in range(5):cell(i+1,(1560+680*i,430,2240+680*i,1130),'S')
    group='Ostfluegel/Nordecke'
    for x in (6240,6690):wall((x,500),(x,900))
    cell(6,(6240,500,6690,900),'S')
    cell(7,(6690,500,7140,900),'S')
    # North-east corner, the angled dividing wall in the sketch.
    group='Ostfluegel/Nordecke'
    wall((7140,500),(7600,500))
    wall((7600,500),(7600,900))
    wall((7140,900),(7600,500))
    floor('Eckzwickel',7140,500,7600,900)
    for i in range(3):
        cell(8+i,(7140,900+380*i,7600,1280+380*i),'W')
        wall((7140,1280+380*i),(7600,1280+380*i))
    for i in range(3):
        cell(11+i,(7200,2480+420*i,7730,2900+420*i),'W')
        wall((7200,2480+420*i),(7730,2480+420*i))
    wall((7200,3740),(7730,3740))
    for i in range(7):
        cell(14+i,(4500+i*380,3740,4880+i*380,4200),'N')
        wall((4500+i*380,3740),(4500+i*380,4200))
    wall((7160,3740),(7160,4200))
    for i in range(2):
        cell(21+i,(1680+i*410,3740,2090+i*410,4200),'N')
        wall((1680+i*410,3740),(1680+i*410,4200))
    wall((2500,3740),(2500,4200))
    cell(23,(1700,2550,2250,3070),'S',False)
    wall((2250,2550),(2250,3070))
    for i in range(2):
        cell(24+i,(4500+520*i,2550,5020+520*i,3070),'S',False)
        wall((4500+520*i,2550),(4500+520*i,3070))
    wall((5540,2550),(5540,3070))


def specialist_rooms():
    global group
    group='Wache/Ueberwachung'
    zone((0,0,1000,1100),'surveillance','Überwachung')
    floor('Leitstelle',0,0,1000,1100,'Holz')
    windows((0,0),(1000,0),2)
    windows((0,0),(0,1100),2)
    windows((1000,0),(1000,1100),2,True)
    door(500,1100,180,1000,'ÜBERWACHUNG',True,False)
    for x in (347,503,659):
        interior('Desk_Office_Oak',x,218,180,label='Monitorpult')
        for d in (-34,34):
            place('SM_CRT',x+d,211,180,77,label='Kontrollmonitor')
    for x in (375,631):
        interior('Chair_Office_Swivel_Green',x,331,12 if x>400 else -24)
    interior('Telephone_Rotary',226,231,180,77,False)
    interior('Desk_Office_Oak',192,218,180)
    for y in (190,385,540):interior('Cabinet_Medical_Glass',65,y,-90)
    interior('ElectricalPanel_Switchboard_Burnt',965,807,90)
    marker(75,861,0)
    pendant(500,474,power=25,color=cold)
    light(513,303,165,3,242,(.38,1.,.72))
    place('SM_CCTV',90,10,166,275,'Kamera Leitstelle',icon='camera')
    group='Westfluegel/Hausmeister'
    zone((0,4200,1680,5740),'service','Hausmeister')
    floor('Hausmeister',0,4200,1680,5740,'Beton')
    windows((0,4200),(0,5740),3)
    windows((0,5740),(1680,5740),3)
    windows((1680,4200),(1680,5740),3)
    door(790,4200,0,1580,'HAUSMEISTER',True,False)
    wall((1580,4200),(1680,4200))
    for x in (685,885,1085):
        place('SM_Workbench',x,5679,label='Werkbank')
    for x in (180,377,1350):
        place('SM_ToolCart',x,5510,18 if x<1000 else -21,label='Werkzeugwagen')
    place('SM_MopBucket',411,4470,-13,label='Eimer und Mopp')
    place('SM_Waschbecken',15,4600,90,label='Ausguss',icon='sink')
    for x in (240,369,498):marker(x,4270,90)
    for y in (4710,4830,4950,5070):interior('Cabinet_Medical_Glass',1615,y,90)
    wall((0,4910),(484,4910))
    wall((1170,4760),(1170,5260))
    for i in range(6):interior('Box_Cardboard_Rotten',1400+69*(i%3),4430+88*(i//3),15*i)
    for x in (336,829,1375):pendant(x,5170,power=32,r=600)
    pendant(1230,4460,color=cold)
    light(856,5470,225,12,389)
    group='Westfluegel/Behandlungsraum'
    zone((660,1500,1700,3070),'torture','Folterraum')
    floor('Behandlung',660,1500,1700,3070,'Keramik')
    door(660,2235,-90,1470,'BEHANDLUNG  03',True,False)
    wall((660,2970),(660,3070))
    windows((660,1500),(1700,1500),2)
    windows((660,1500+1570),(1700,3070),2)
    wall((1700,2550),(1700,3070))
    windows((1700,1500),(1700,2550),2)
    interior('Autopsy_Table_Porcelain',1200,2200,7,label='Behandlungstisch')
    interior('SurgicalLight_Ring',1200,2200,7,78,False)
    interior('Light_Examination',1370,2000,14)
    interior('Morgue_Cart_ExamTrays',1057,2080,-16)
    interior('Cart_Medicine',998,2339,19)
    for x in (866,1010,1154,1298):interior('Cabinet_Medical_Glass',x,1570,180)
    interior('Morgue_Trolley_Covered',1470,2750,13)
    for i in range(2):interior('Cylinder_Oxygen_Cart',1444+83*i,1680,28)
    place('SM_Wheelchair',1120,2875,19,label='Rollstuhl')
    place('SM_Waschbecken',1681,2420,-90,icon='sink')
    place('SM_EG_Ablauf',1110,2370,solid=False,label='Bodenablauf')
    interior('Decal_Stain_Pool_Floor',1250,2242,34,.5,False)
    place('SM_CCTV',728,3060,18,290,'Kamera Behandlung',icon='camera')
    light(1180,2200,244,20,530,(.63,.93,.97))
    pendant(1250,1740,power=12,color=cold)
    pendant(1220,2770,power=10,color=warm)


def bathroom():
    global group
    group='Ostfluegel/Bad/Baukoerper'
    zone((5980,1500,6700,2760),'bath','Badehaus')
    floor('Badehaus',5980,1500,6700,2760,'Keramik')
    door(6340,2760,180,720,'BADEHAUS',True,False,False,'Badezimmer')
    for a,b in [((5980,1500),(6700,1500)),((5980,1500),(5980,2760)),((6700,1500),(6700,2760))]:
        wall(a,b,'Badezimmer',True,False)
    for i,y in enumerate((1750,2050,2350)):
        group=f'Ostfluegel/Bad/Wannenplatz {i+1}'
        place('SM_Badewanne',6585,y,-90,label='Emaillewanne',icon='tub')
        place('SM_Wannenarmatur',6585,y,-90,label='Standarmatur')
        place('SM_Handtuchhalter',6686,y,-90,label='Handtuch und Halter')
        place('SM_EG_Ablauf',6440,y+65,solid=False,label='Ablauf')
        if i<2:
            place('SM_EG_Duschwand',6608,y+143,label='Sichtschutz',scale=(1,1,.77))
    group='Ostfluegel/Bad/Waschplaetze'
    for x in (6100,6290):
        place('SM_WC',x,1514,180,label='WC',icon='wc')
        place('SM_EG_Duschwand',x+91,1590,90,label='WC-Trennwand')
    place('SM_Dusche',5994,1915,90,label='Brause')
    place('SM_EG_Duschwand',6068,1818,label='Duschwand')
    place('SM_EG_Duschwand',6068,2012,label='Duschwand')
    place('SM_Duschvorhang',6149,1915,-90,label='Duschvorhang')
    place('SM_EG_Ablauf',6070,1915,solid=False,label='Ablauf')
    for y in (2180,2332,2484):
        place('SM_Waschbecken',5994,y,90,label='Waschbecken',icon='sink')
    place('SM_MopBucket',6090,2656,32,label='Putzeimer')
    place('K/SM_Radiator',6590,2710,180,label='Heizung')
    pendant(6290,1780,power=22,color=cold)
    pendant(6385,2220,power=20,color=aqua)
    light(6565,2335,191,4.2,300,warm)


def lounge():
    global group
    group='Nordfluegel/Aufenthaltsraum'
    zone((4980,275,6130,1425),'living','Aufenthalt')
    # Keep both approaches open. The wall between the north windows carries the sign.
    place('SM_Sofa',5550,525,180,label='Sofa Nord',icon='sofa')
    place('SM_Sofa',5840,789,-90,label='Sofa Ost',icon='sofa')
    place('SM_CoffeeTable',5570,807,5,label='Couchtisch')
    interior('Papers_Scattered_A',5560,795,30,47.5,False)
    interior('Chair_Office_Swivel_Green',5330,806,59)
    for y in (619,741):interior('Cabinet_Medical_Glass',5020,y,90)
    place('SM_EG_Kronleuchter',5555,850,0,380,'Kronleuchter',(.67,.67,.54),False)
    place('SM_EG_Intarsie',5555,850,0,0,'Messingintarsie',(1.12,1.12,1),False)
    light(5555,850,246,35,735,warm)
    light(5760,562,175,8,375,cold)
    sign('AUFENTHALT',5846,12.5,180,251)


def courtyard():
    global group
    group='Innenhof/Arkaden'
    zone((1700,1500,5550,2550),'yard','Innenhof')
    floor('Hof',1700,1500,5550,2550,'Beton',None)
    windows((1700,1500),(2300,1500),1,True)
    arch((2300,1500),(2700,1500),barred=True)
    windows((2700,1500),(4660,1500),4,True)
    arch((4660,1500),(5060,1500),barred=True)
    windows((5060,1500),(5550,1500),1,True)
    windows((5550,1500),(5550,1800),1,True)
    arch((5550,1800),(5550,2220),barred=True)
    windows((5550,2220),(5550,2550),1,True)
    windows((1700,2550),(2250,2550),1,True)
    wall((2250,2550),(2700,2550))
    arch((2700,2550),(3080,2550),barred=True)
    wall((3080,2550),(3920,2550),'Aussen')
    arch((3920,2550),(4310,2550),barred=True)
    wall((4310,2550),(4500,2550))
    windows((4500,2550),(5548,2550),2,True)
    group='Innenhof/Brunnen und Garten'
    place('SM_EG_Brunnen',3610,2005,label='Steinbrunnen',icon='fountain')
    for i,(x,y) in enumerate([(1970,1800),(2020,2240),(2910,1790),(4340,1770),(4730,2300),(5250,1810)]):
        planted(x,y,'Eiche' if i in (0,4) else 'Birke',47*i,.86 if i%2 else .96)
    for x,y,angle in [(2090,2060,19),(2915,1920,71),(3820,2240,27),(4060,1680,45),(5180,1920,61)]:
        place('SM_EG_Laubfall',x,y,angle,label='Herbstlaub',solid=False)
    for x,y,a in [(2180,2480,0),(3470,1570,180),(4570,2470,0),(5480,2350,-90)]:
        place('K/SM_Bench',x,y,a,label='Parkbank')
    for x,y in [(2220,1650),(3200,2250),(4060,2250),(5050,1650)]:
        place('SM_EG_Laterne',x,y,label='Hoflaterne')
        light(x,y,293,18,570)




def roofline():
    global group
    group='Aussenhuelle/Dachrand'
    # Stop at the higher rotunda. Keep corner caps off the perpendicular trim.
    for a,b,n in [((1700,1524),(1700,2526),3),
                  ((5550,1524),(5550,2526),3),((1700,2550),(2490,2550),2),
                  ((4510,2550),(5550,2550),3),((1850,4200),(2490,4200),2),
                  ((4510,4200),(5360,4200),2),((2500,4200),(4500,4200),5)]:
        def at(i):return tuple(u+(v-u)*i/n for u,v in zip(a,b))
        for i in range(n):
            beam(at(i),at(i+1),'SM_EG_Dachrand','Attika',848 if a==(2500,4200) else 398)
    for x,y,a,s in [(5770,2300,90,.98),
                    (4850,2890,0,.85),(1470,2240,90,1.15),(4800,4010,0,1.1)]:
        place('SM_EG_Schornstein',x,y,a,397,'Schornstein',(1,1,s))


def planted(x,y,kind,angle,scale=1):
    place('SM_EG_Beet',x,y,angle,label='Baumscheibe',scale=(scale,scale,1),solid=False)
    place('SM_EG_'+kind,x,y,angle,z=3,label=kind,scale=(scale,)*3,icon='tree')
    for yaw in (angle+70,angle+216):
        s=.47*scale
        place('SM_EG_Strauch',*tx(x,y,yaw,48*scale,0),yaw,4,'Gestrüpp',(s,s,.46),False)


def deck(arc,i):
    # Offset both segments at a corner to the same mitre, including the landing.
    def edge(j):
        a,b=arc[j],arc[(j+1)%len(arc)]
        return ((a[1]-b[1])/length(a,b),(b[0]-a[0])/length(a,b))
    def join(j):
        u,v=edge(j-1),edge(j)
        if j==9: return 0,72/u[1]
        if j==10:return 0,72/v[1]
        k=72/(1+u[0]*v[0]+u[1]*v[1])
        return (u[0]+v[0])*k,(u[1]+v[1])*k
    a,b=arc[i],arc[(i+1)%len(arc)]
    x,y=(a[0]+b[0])*.5,(a[1]+b[1])*.5
    rim=[]
    for j,d in ((i,1),(i,-1),((i+1)%len(arc),-1),((i+1)%len(arc),1)):
        ux,uy=join(j)
        rim.append((arc[j][0]+d*ux-x,arc[j][1]+d*uy-y))
    name=f'SM_EG_Galerie_{i:02}'
    decks[name]=rim
    place(name,x,y,z=380,label=f'Galerie {i+1:02}')


def rotunda():
    global group
    group='Rotunde/Halle'
    zone((2500,2550,4500,4200),'lobby','Rotunde')
    floor('Rotunde',2500,2550,4500,4200,roof=830)
    wall((2500,2550),(2500,3070))
    wall((2500,4200),(3150,4200))
    wall((3850,4200),(4500,4200))
    ring=[(2500,2550),(4500,2550),(4500,4200),(2500,4200)]
    for i,a in enumerate(ring):
        b=ring[(i+1)%4]
        if i==0:
            # Through-passage from the original landing onto the enclosed bridge.
            for x1,x2 in [(2500,3275),(3725,4500)]:
                beam((x1,2550),(x2,2550),'SM_EG_Wand','Hochwand',379.45,450.55/380,depth=1.06)
                beam((x1,2550),(x2,2550),'SM_EG_Leisten','Kranzgesims',448,1,False)
            beam((3275,2550),(3725,2550),'SM_EG_Wand','Sturz',704,126/380,depth=1.06)
            continue
        if a[0]==b[0]:
            dy=9 if b[1]>a[1] else -9
            a,b=(a[0],a[1]+dy),(b[0],b[1]-dy)
        beam(a,b,'SM_EG_Wand','Hochwand',379.45,450.55/380,depth=1.06)
        beam(a,b,'SM_EG_Leisten','Kranzgesims',448+.45*(i%2),1,False)
    place('SM_EG_Intarsie',3500,3460,label='Bodenrosette',scale=(1.54,1.54,1),solid=False)
    group='Rotunde/Eingangsportal'
    floor('Eingang',3150,4200,3850,4400,roof=440)
    for x in (3150,3850):
        beam((x,4200),(x,4400),'SM_EG_Wand','Laibung',height=440/380)
        line((x,4200),(x,4400))
    for x,x2 in [(3150,3287),(3713,3850)]:
        beam((x,4400),(x2,4400),'SM_EG_Aussen','Torwand',height=440/380)
        line((x,4400),(x2,4400))
    line((3287,4400),(3713,4400),'gate')
    for p in PARTS['SM_MainGate']:
        tag={'Schwelle':['RotundeGatePivot'],'Torfluegel_Links':['RotundeGateLeft'],'Torfluegel_Rechts':['RotundeGateRight']}
        part('MainGate',p['label'],3500,4400,-90,tags=tag.get(p['label'],[]))
    sign('AUSGANG',3500,4351,0,393,1.3)
    light(3500,4160,305,24,490,cold)
    group='Rotunde/Saeulen und Galerie'
    arc=[(4350,3100),(4350,3640),(4100,3900),(3800,4040),(3200,4040),(2900,3900),
         (2650,3640),(2650,3100),(2880,2830),(3190,2710),(3810,2710),(4120,2830)]
    for i,a in enumerate(arc):
        b=arc[(i+1)%len(arc)]
        place('SM_EG_Saeule',*a,label='Rundpfeiler',icon='column')
        place('SM_EG_Saeule',*a,z=399.68,label='Hochpfeiler',scale=(.74,.74,430/380))
        if i==9:continue
        beam(a,b,'SM_EG_Arkade','Bogen',-.32-.36*(i%2))
        t=23/length(a,b)
        start=tuple(u+(v-u)*t for u,v in zip(a,b))
        end=tuple(v+(u-v)*t for u,v in zip(a,b))
        beam(start,end,'SM_EG_Bruestung','Balustrade',400)
        deck(arc,i)
    group='Rotunde/Treppenaufgang'
    zone((3285,2856,3715,3600),'stairs','Treppe')
    for i in range(24):
        y=3600-31*i
        place('SM_EG_Stufe',3500,y-15.5,0,(i+1)*400/24,f'Stufe {i+1:02}')
        line((3285,y),(3715,y),'step')
    place('SM_EG_Treppenwange',3500,3599.5,label='Unterbau')
    for x in (3295,3705):
        place('SM_EG_Gelaender',x,3600,z=-.45,label='Treppengelaender')
        line((x,3600),(x,2856),'rail')
    floor('Podest',3190,2550,3810,2856,'Fliese',None,400)
    for x,dx in ((3190,3285),(3810,3715)):
        beam((x,2550),(x,2848),'SM_EG_Bruestung','Seitengitter',399.6)
        beam((x,2856),(dx,2856),'SM_EG_Bruestung','Abschluss',400)
    sign('1. OG   /   MEDIZIN',3500,2566,180,735,1.72)
    place('SM_EG_Uhr',3500,2563,-90,790,'Wanduhr',scale=(.68,.68,1),solid=False,pitch=90)
    light(3500,2775,615,23,525)
    group='Rotunde/Ausstattung'
    place('SM_EG_Kronleuchter',3500,3490,0,830,'Kronleuchter',(1.35,1.35,1.35),False)
    light(3500,3485,523,112,1100)
    for x in (2970,4030):
        light(x,3510,294,32,635)
        light(x,3070,522,25,520,cold)
        light(x,3910,225,12,510,cold)
    for x in (2840,4160):
        place('K/SM_Bench',x,4140,label='Wartebank')
    place('SM_Wheelchair',3890,3795,26,label='Rollstuhl')
    place('SM_CCTV',3130,4190,20,291,'Kamera Eingang',icon='camera')
    sign('WESTFLÜGEL',2684,3370,90,346)
    sign('OSTFLÜGEL',4316,3370,-90,346)


def passages():
    global group
    group='Flure/Nord'
    for x in range(1300,7900,675):
        pendant(x,210,power=18,color=cold if x%2 else warm)
    for x in (1640,2880,4120,6570):
        for p in PARTS['SM_Rib']:part('Rib',p['label'],x,215,90)
    for x in (412,1190,1980,2730,3550,4320,4830):
        pendant(x,1310,power=19,color=cold if x==3550 else warm)
    pendant(1230,755,power=17)
    place('SM_CCTV',1128,10,165,280,'Kamera Nord',icon='camera')
    place('SM_Wheelchair',2960,349,-105,label='Rollstuhl')
    place('K/SM_Bench',3910,60,180,label='Wartebank')
    place('K/SM_Radiator',4540,48,180,label='Heizung')
    group='Flure/West'
    for y in (1780,2385,2970,3680):pendant(455,y,color=cold)
    for x in (915,1530,2160):pendant(x,3400,power=24)
    pendant(1190,3950,power=15)
    place('SM_ToolCart',1120,4080,25,label='Werkzeugwagen')
    place('SM_Wheelchair',1010,3172,-173,label='Rollstuhl')
    interior('Papers_Scattered_A',1108,3232,37,.6,False)
    group='Flure/Ost'
    for x in (4830,5500,6180,6910):
        pendant(x,3380,color=warm if x<5800 else cold)
    for y in (1660,2360,2900):pendant(5765,y,power=18)
    for x,y in [(6440,1207),(6890,1790),(6900,2430),(7810,650),(7810,1360),(7720,2230),(7470,3960)]:
        pendant(x,y,power=19,color=cold)
    place('SM_CCTV',7990,925,-23,278,'Kamera Ost',icon='camera')
    place('SM_Wheelchair',6710,3030,30,label='Rollstuhl')
    interior('Morgue_Trolley_Covered',7055,2130,87)
    interior('Cart_Medicine',5320,3650,19)
    interior('Papers_Scattered_A',5350,3500,37,.56,False)
    marker(7545,4120,-90)
    marker(7380,4120,-90)


def validate():
    # Tight butt joints. No stacked floors or holes inside the outline from the sketch.
    footprint=[(0,0,8000,2480),(0,2480,7730,4200),(0,4200,1680,5740),(3150,4200,3850,4400)]
    def overlap(a,b):
        return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    placed=[]
    for a in actors:
        x,y,z=a['p']
        if a['name'] not in slabs or z!=6:continue
        material,w,d=slabs[a['name']]
        panel=x-w/2,y-d/2,x+w/2,y+d/2
        assert sum(overlap(panel,r) for r in footprint)==w*d,(a['label'],'outside footprint')
        assert not any(overlap(panel,r) for r in placed),(a['label'],'overlapping floor')
        placed.append(panel)
    opening=(0,2622,260,3270)
    assert all(overlap(opening,r)==0 for r in placed),'basement staircase blocked by a floor'
    assert sum(overlap(r,r) for r in footprint)==sum(overlap(r,r) for r in placed)+overlap(opening,opening),'missing floor'
    assert sum('WardRoom' in a['tags'] for a in actors)==29
    assert sum('RotundeCell' in a['tags'] for a in actors)==25
    assert sum(a['name']=='SM_Badewanne' for a in actors)==3


def generate():
    boardwalk()
    specialist_rooms()
    bathroom()
    lounge()
    courtyard()
    rotunda()
    passages()
    roofline()
    validate()
    import sys
    from rotunde_storeys import build_storeys
    extra=build_storeys(sys.modules[__name__])
    import rotunde_battery
    rotunde_battery.place(sys.modules[__name__],extra)
    data=dict(actors=actors,walls=walls,zones=zones,icons=icons,slabs=slabs,decks=decks,**extra)
    from rotunde_vess import story
    from rotunde_dressing import decorate
    story(data)
    decorate(data)
    (SRC/'Layout.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    print(len(actors),'actors',len(walls),'segments',len(slabs),'slab sizes')


if __name__=='__main__':generate()
