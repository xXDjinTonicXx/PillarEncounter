"""Paired cabins and the city set. All positions are in cm, local to the threshold."""
from rotunde_street import street
from rotunde_crowd import crowd

CITY_X=23000
DEPTH=360


def car(r,x,y,city=False):
    # Both cars have identical object-space transforms. The boarding and
    # discharge doors are opposite each other. Only one pair opens per car.
    yaw=180 if city else 0
    def at(u,v):return r.tx(x,y,yaw,u,v)
    def mesh(name,u,v,z=0,tags=(),solid=True,label=None):
        r.place('SM_Lift_'+name,*at(u,v),yaw,z,label or name,solid=solid,tags=list(tags))

    r.group='Aufzug/Kabine'
    mesh('Boden',0,-180)
    mesh('Kabine',0,-180)
    mesh('Decke',0,-180)
    mesh('Schacht',0,-180,tags=['LiftBand'],solid=False)
    r.place('@point',*at(0,-180),z=266,label='Deckenleuchte',power=29,radius=403,
            color=(1.,.76,.49),tags=['LiftCabLight'])
    for side in (0,-DEPTH):
        moving=(side==-DEPTH)==city
        tags=['LiftDestination' if city else 'LiftDeparture'] if side==0 else []
        r.group='Aufzug/'+('Ausstieg' if side else 'Einstieg')
        mesh('Rahmen',0,side,tags=tags,label='Portal')
        for s in (-1,1):
            flags=['LiftDoor'] if moving else []
            if moving and s<0:flags.append('LiftLeft')
            if moving and city:flags.append('LiftStreet')
            mesh('Fluegel',54*s,side,tags=flags,label='Tür links' if s<0 else 'Tür rechts')
        for face in (-1,1):
            if (not side and face>0) or (side and face<0):continue
            r.place('@text',*at(0,side+face*25.55),yaw+face*90,284,'01',
                    size=23,tags=['LiftDisplay'])
    # Rear door panels carry a small repeating floor display at eye level.
    for sign in (-1,1):
        flags=['LiftDisplay','LiftDial']
        if city:flags.append('LiftStreet')
        if sign<0:flags.append('LiftLeft')
        r.place('@text',*at(sign*54,-DEPTH+6.6),yaw+90,170,'01',size=18,tags=flags)
    if not city:
        mesh('Rufknopf',136,0,127,label='Ruftaster',solid=False)
        # The button base sits on the layered metal jamb.
        r.actors[-1]['p'][1]+=20.6
        r.sign('AUFZUG',x,y+21,180,352,1.3)
        r.place('@text',x,y+25.7,90,284,'01',size=23)
        r.place('@point',x,y+65,z=228,label='Schwelle',power=12,radius=370,
                color=(1.,.72,.44),tags=['LiftCabLight'])


def hospital(r):
    r.group='Mitte/Aufzug'
    r.zone((2250,-1620,3900,-960),'service','Aufzug')
    r.wall((2250,-1620),(3900,-1620))
    r.wall((2250,-960),(2856,-960),trim=False,rail=False)
    r.wall((3344,-960),(3900,-960),trim=False,rail=False)
    r.line((2992,-960),(3208,-960),'arch')
    r.interior('ElectricalPanel_Switchboard_Burnt',2744,-925,180)
    car(r,3100,-960)


def exterior(r):
    # Build far away from the hospital, so the street is never visible through
    # ward windows and the street lights cannot brighten the interior.
    start=len(r.actors)
    street(r)
    for a in r.actors[start:]:
        if a['name']=='@point':
            a['tags']=['LiftCityLight']
            a['power']/=.23
    r.group='Stadt/Licht'
    for x,y,z,power,radius in [(-540,350,687,1280,1980),(865,615,729,1320,2230),
                              (0,1400,1300,3600,2700),(650,2820,800,2300,2100),
                              (-1550,1260,1140,2400,2140)]:
        r.place('@point',x,y,z=z,label='Blaue Stunde',power=power,radius=radius,
                color=(.37,.59,1.),tags=['LiftCityLight'])
    for a in r.actors[start:]:
        if a['name']=='@point':
            a['power']*=.047
    crowd(r)
    car(r,0,-DEPTH,True)
    r.group='Stadt/Ausgang'
    for a,b in [(-600,-244),(244,600)]:
        r.wall((a,-10),(b,-10),trim=False,rail=False)
    r.beam((-600,-10),(600,-10),'SM_EG_Wand','Fassade',380,3.8)
    for row in r.actors[start:]:row['p'][0]+=CITY_X
