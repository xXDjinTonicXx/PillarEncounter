"""One editable static mesh per spare battery, in local floor coordinates (cm)."""

# Position is at the base of each kit. Front is -Y. Separate folders by floor.
PACKS={
    'ground':[
        ('Lampe','Westbank',2811,4132,46.1,-13),
        ('Kamera','Werkzeugwagen',1107.5,4065.4,85.7,30),
        ('Lampe','Hausmeister',1109,5664,92.1,14),
        ('Kamera','Überwachung',156,206,77,164),
        ('Lampe','Nordbank',3945,66,46.1,174),
        ('Kamera','Aufenthalt',5608,820,47.2,156),
        ('Lampe','Badehaus',6157,2630,.15,-24),
        ('Kamera','Zelle 09',7430,1599,.15,-89),
        ('Lampe','Zelle 17',5740,4027,.15,18),
        ('Lampe','Behandlung',1199,2813,.15,-19),
        ('Kamera','Zelle 01',2028,609,.15,-169),
    ],
    'upper':[
        ('Kamera','Westbank',2816,1428,46.1,-11),
        ('Lampe','Ostbank',5379,61,46.1,191),
        ('Kamera','Werkzeugwagen',1381,451,85.7,-8),
        ('Lampe','Schwesternzimmer',-607,-577,.15,-68),
        ('Lampe','Vorratslager',815,1415,92.1,20),
        ('Kamera','Apotheke',6512,765,77,-71),
        ('Lampe','Zelle 26',4241,1364,.15,16),
    ],
    'basement':[
        ('Lampe','Archiv',899,3854,77,22),
        ('Kamera','Generator',2058,3575,85.7,158),
        ('Kamera','Spinde',1148,4586,.15,-37),
    ]
}


def place(r,extra):
    saved=r.group,r.actors
    try:
        r.group='Batterien'
        r.place('@marker',2900,4150,z=100,label='Batteriezeiten',solid=False,
                tags=['BatterySettings','TorchSeconds=150','CameraSeconds=90'])
        for key,dz in [('ground',0),('upper',400),('basement',-400)]:
            r.actors=saved[1] if key=='ground' else extra[key]['actors']
            for device,location,x,y,z,yaw in PACKS[key]:
                tag={'Lampe':'BatteryTorch','Kamera':'BatteryCamera'}[device]
                r.place('SM_Batterie_'+device,x,y,yaw,z+dz,label=device+' · '+location,
                        solid=False,tags=[tag],floor=key)
    finally:
        r.group,r.actors=saved
