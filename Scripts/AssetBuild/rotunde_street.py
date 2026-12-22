"""Street set viewed from the lift at the origin. All coordinates in local cm."""
from math import cos, sin, radians


def street(r):
    def item(name,x,y,yaw=0,z=0,label=None,solid=True,scale=(1,1,1)):
        r.place('SM_Stadt_'+name,x,y,yaw,z,label or name,scale,solid)

    def house(x,y,yaw,k,shop,title):
        a=radians(yaw)
        item('Laden'+str(shop),x,y,yaw,label='Ladenfront')
        item('Haus'+str(k),x,y,yaw,400,'Wohnhaus')
        item('Neon'+title,x+32*sin(a),y-32*cos(a),yaw,345,'Schriftzug '+title,False)
        if abs(x)<2300 and y>100:
            r.light(x+170*sin(a),y-170*cos(a),233,390,730,(1.,.51,.21))
            r.light(x+480*sin(a),y-480*cos(a),795,850,1220,(.29,.50,1.))

    r.group='Stadt/Boden'
    for x in range(-4500,5000,1000):
        item('Gehweg',x,0)
        item('Strasse',x,1045,z=0)
        item('Gehweg',x,2090,180)
        if x!=500:
            item('Streifen',x,1045,z=-11.55,solid=False)
    for i in range(-4,5):
        item('Fussgaenger',715,1045+95*i,z=-11.55,label='Zebrastreifen',solid=False)
    item('Gasse',730,3550)
    r.group='Stadt/Ladenzeile'
    for j,(k,shop,title) in enumerate([(2,1,'Kino'),(0,0,'Brot'),(2,2,'Hotel'),
                                        (1,1,'Buch'),(0,0,'Cafe')]):
        house(-4330+1040*j,2000,0,k,shop,title)
    for j,(k,shop,title) in enumerate([(2,2,'Apotheke'),(1,1,'Kino'),(0,0,'Brot'),(2,2,'Hotel')]):
        house(1630+1040*j,2000,0,k,shop,title)
    r.group='Stadt/Am Aufzug'
    for s in (-1,1):
        for j in range(4):
            house((1120+j*1040)*s,0,180,(j+s)%3,j%3,
                  ('Hotel','Buch','Apotheke','Kino')[(j+s)%4])
    r.group='Stadt/Seitengasse'
    for j in range(2):
        house(350,3360+1040*j,90,2-j,1,'Brot' if j else 'Hotel')
        house(1110,3360+1040*j,-90,1+j,2,'Kino' if j else 'Buch')
    house(730,4920,0,0,1,'Hotel')
    for s in (-1,1):
        house(s*5000,487,-90*s,2,2,'Buch')
        house(s*5000,1527,-90*s,1,0,'Cafe')

    r.group='Stadt/Laternen'
    for y,xs in [(545,(-3920,-2030,-670,1140,2940,4520)),
                 (1545,(-4320,-2800,-1040,365,1340,3160,4400)),(2810,(430,)),(4440,(1020,))]:
        for x in xs:
            item('Laterne',x,y)
            if abs(x)<3250:
                r.light(x,y,364,920,1320,(1.,.57,.26))
    r.group='Stadt/Bepflanzung'
    for x in (-2820,-1010,920,3150):
        item('Linde',x,117,(x%3)*60)
    for x in (-3190,-775,1155,2300,3620):
        item('Linde',x,1874,(x%5)*30)
    for x in (-1390,1280,2120):
        item('Bank',x,110,180)
    for x in (-1590,185,1480):
        item('Bank',x,1870)
    r.group='Stadt/Fahrzeuge'
    for x,y,yaw,k in [(-3480,719,0,0),(-1320,715,1,2),(1690,714,-1,1),(3420,721,0,2),
                      (-3050,1375,180,1),(-700,1375,181,0),(1620,1370,179,2),(2830,1370,180,0)]:
        item('Auto'+str(k),x,y,yaw,-12,'Kombi' if k==2 else 'Limousine')
