"""The exit faces +Y. The ward and the clearing share the same forest view."""
from random import Random
from ende_villa_plan import villa

CLEARING=26400
def courtyard(part):
    center=3500
    gate=CLEARING
    house=gate-1410
    def prop(name,x,y,z,yaw=0,scale=1,label=None):
        part('eg','Vorplatz/Villa',name,'DawnView',center-x,house-y,6+z,yaw+180,scale,label=label)
    villa(prop)
    def mesh(folder,name,x,y,z=0,yaw=0,s=1,solid=False):
        part('eg','Vorplatz/'+folder,'SM_Ende_'+name,'DawnGround' if solid else 'DawnView',center-x,gate-y,6+z,
             yaw+180,s,solid)
    mesh('Weg','Boden',0,0,solid=True)
    mesh('Weg','Geroell',0,0)
    mesh('Weg','Spuren',0,0)
    rand=Random(6613)
    u=rand.uniform
    pick=rand.choice
    for side in (-1,1):
        for x,y in [(368,745),(497,1136),(851,1199),(1258,1032),(1465,839)]:
            if side==1 and y==1136:continue
            if side==-1 and y==1199:continue
            mesh('Weide','Zaun',side*x,y,6,u(43,75)*side if x<600 else -side*u(2,27),u(.85,1.07))
        for i in range(64):
            y=u(76,1445)
            x=side*u(173,627)
            mesh('Böschung','WaldGras',x,y,3 if abs(x)>310 else -2,u(0,359),u(.34,1.05))
        for i in range(16):
            mesh('Unterholz','WaldDorn',u(516,1700)*side,u(580,1510),-8,u(0,359),u(.33,.87))
        for x,y,h in [(1290,1670,1.06),(1600,1880,.9),(1785,2230,1.17),(2090,2990,1.43),(2210,1950,1.2)]:
            mesh('Baumreihe',pick(['WaldBirke','WaldErle']),x*side,y+u(-135,165),-21,u(0,359),h)
        for i in range(24):
            mesh('Wald',pick(['WaldBirke','WaldEiche','WaldErle']),side*u(1760,4680),u(2940,6540),-148,u(0,359),u(.93,1.92))
    for i in range(32):
        mesh('Wald',pick(['WaldBirke','WaldEiche','WaldErle']),u(-3100,3100),u(4400,6800),-173,u(0,359),u(1.34,2.24))
    for name,x,y,z,power,radius,clr in [
        ('Mondschein',460,house+668,1570,105,3380,(.46,.75,1.)),
        ('Streiflicht',-480,house-804,1360,76,3100,(.24,.46,.74)),
        ('Wolkenlicht',323,gate-510,694,9,1260,(.44,.68,1.)),
        ('Licht im Fenster',-454,house-392,559,2.1,165,(1.,.51,.19))]:
        part('eg','Vorplatz/Licht','@point','DawnLight',center+x,y,z,label=name,power=power,radius=radius,color=clr)

    # Build matching sightlines at the door and around the survivor. Every
    # source is still an editable actor. There is only one villa, behind them.
    for start,preview in ((4400,True),(CLEARING,False)):
        folder='Torblick' if preview else 'Waldweg'
        def tree(asset,x,y,z,yaw=0,scale=1,solid=False):
            tag=('DawnGround' if preview else 'DawnArrival') if solid else 'DawnView'
            part('eg','Vorplatz/'+folder,'SM_Ende_'+asset,tag,center+x,start+y,6+z,yaw,scale,solid)
        tree('Boden',0,0,0,solid=True)
        tree('Spuren',0,0,0)
        tree('Geroell',0,0,0)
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
