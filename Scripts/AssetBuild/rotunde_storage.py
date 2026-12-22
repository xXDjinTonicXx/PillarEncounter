"""Furnishings for the hospital upper ward. Run with Blender 5 in background.
All fronts face -Y. Origin at floor, centred except for the wall-mounted lift.
"""
from pathlib import Path
from math import sin,cos,tau,pi,sqrt
import sys
from random import Random

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,oak,iron,black,slate,enamel,brass,rust,gold

paper=('Paper',(.82,.73,.51),92)
dark=('Iron',(.008,.010,.009),46)
amber=('Iron',(.32,.107,.027),51)
cream=('Enamel',(.82,.78,.62),78)
mint=('Enamel',(.29,.50,.39),115)
walnut=('Wood',(.31,.18,.095),102)
burgundy=('Cloth',(.38,.063,.042),38)
moss=('Cloth',(.17,.28,.18),48)
oat=('Cloth',(.67,.54,.31),64)
leather=('Cloth',(.27,.16,.09),41)
navy=('Cloth',(.12,.21,.23),43)
steel=('Iron',(.52,.54,.51),38)


def disc(m,mat,x,y,z,r,d=.6,n=12):
    m.bar(mat,(x,y,z),(x,y-d,z),r,n)


def trim(m,x,y,z,w,h,mat=brass):
    for k in (-1,1):
        m.box(mat,(x+k*(w-1)*.5,y,z),(1,.65,h))
        m.box(mat,(x,y,z+k*(h-1)*.5),(w-2,.65,1))


def lift():
    m=Kit()
    # Dark cab panelling beneath a closed concertina grille.
    m.box(dark,(0,-2.88,145),(203,4.24,280))
    for j in range(10):
        m.box(walnut,(-90+j*20,-5.75,139),(19,1.5,264))
    for z in (50,112,239):m.box(brass,(0,-7,z),(204,1,1.85))
    for sign in (-1,1):
        x=114*sign
        m.box(iron,(x,-13.55,149.5),(24,25.9,297.5),1.)
        m.box(enamel,(x,-27.25,146),(20,1.5,270),.55)
        trim(m,x,-28.3,146,16,260)
        for z,h in ((15,30),(273,18)):
            m.box(black,(x,-16,z),(29,31.5,h),1.2)
            m.box(brass,(x,-17,z+h*.5-5),(30,33,1.85),.5)
        for k in range(7):
            disc(m,brass,sign*104.5,-26.44,45+k*34,.92,.75,8)
        m.box(iron,(sign*3.2,-19.2,140),(6,11,266),.75)
        m.box(brass,(sign*3.2,-25,141),(1.2,1.4,262))
        for z in (112,155):
            m.bar(iron,(11*sign,-22,z),(11*sign,-31,z),1.9)
            m.box(iron,(sign*7,-23.9,z),(11,2.1,5))
        m.bar(brass,(sign*11,-31,110),(sign*11,-31,157),1.55,12)
        # Riveted scissor links are in alternating depth planes.
        for j in range(6):
            pos=(6+j*16)*sign
            m.box(iron,(pos,-11.5,139),(2,3,259))
            for k in range(5):
                z=10+k*52
                for back in (0,1):
                    y=-15.3-3.1*back
                    xa=pos+sign*16*back
                    xb=pos+sign*16*(1-back)
                    m.bar(steel if back else iron,(xa,y,z),(xb,y,z+52),1.42,6)
                disc(m,brass,pos+sign*8,-16.65,z+26,1.64,4,8)
                disc(m,rust,pos,-14.5,z,1.95,6.45,8)
    m.box(black,(0,-15.25,4.125),(205,29.8,7.75),.75)
    for y in (-10,-15,-20,-25):m.box(steel,(0,y,8.52),(200,2,1))
    m.box(iron,(0,-16,274),(205,25,7),.7)
    m.box(black,(0,-15.2,302),(251,29,44),1.3)
    m.box(enamel,(0,-30.5,301),(246,2,39),.72)
    m.box(iron,(0,-17.5,331.5),(260,35,17),1.5)
    m.box(brass,(0,-18.5,328),(258,35,2.2),.75)
    for sign in (-1,1):
        for j in range(3):
            m.box(brass,(sign*72,-31.85,295+5*j),(72-j*9,.7,1.3))
    # Mechanical floor indicator with brass bezel and bent needle.
    for r,y,d,mat in [(18,-31.5,1.7,black),(16.8,-33.2,.7,brass),(15.5,-33.9,.45,paper)]:
        disc(m,mat,0,y,301,r,d,36)
    for j in range(13):
        a=(j-6)*.265
        b=9.6 if j%3==0 else 11.6
        m.bar(black,(13.5*sin(a),-34.56,301+13.5*cos(a)),(b*sin(a),-34.56,301+b*cos(a)),.52 if j%3==0 else .31,6)
    m.bar(rust,(2,-34.96,298),(-7,-34.96,311),1.05,8,.35)
    disc(m,black,0,-34.38,301,1.74,1.62,12)
    # Patinated call buttons and the service key slot.
    m.box(black,(114,-29,133),(13,2,34),.6)
    m.box(brass,(114,-30.45,133),(11,.9,32))
    for z in (127,140):
        disc(m,iron,114,-30.9,z,4.35,1.44,20)
        disc(m,cream,114,-32.34,z,3.38,1.25,20)
        k=1 if z>130 else -1
        for sign in (-1,1):m.bar(rust,(114,-33.68,z+k*1.6),(114+sign*2,-33.68,z-k),.31,6)
    disc(m,black,114,-30.9,120,1.23,.54)
    return m


def lockers():
    m=Kit()
    rng=Random(1709)
    for x in (-61.,61.):
        for y in (-19.,25.):
            m.box(black,(x,y,4.5),(6,8,9),.8)
    m.box(iron,(0,3.3,99.5),(132,53.4,181),.82)
    m.box(black,(0,-23.82,99.5),(130,.84,177))
    m.box(enamel,(0,1.2,191),(132,57.6,2),.55)
    for j,x in enumerate((-43.25,0,43.25)):
        tint=[enamel,('Iron',(.25,.33,.28),162),('Iron',(.23,.38,.32),131)][j]
        m.box(tint,(x,-25,100),(42,3,174),.85)
        # Pressed louvres and recessed latch sockets.
        for z0 in (24.,157.):
            for i in range(5):
                z=z0+3.45*i
                m.box(dark,(x,-26.71,z),(26,.62,1.5))
                m.box(tint,(x,-27.05,z+1.05),(27,1.33,.84))
        for z in (45,108,151):
            m.bar(iron,(x-20.4,-26.2,z-3.6),(x-20.4,-26.2,z+3.6),1.08,8)
            m.bar(rust,(x-20.4,-26.2,z+3.6),(x-20.4,-26.2,z+4.3),1.21,8)
        m.box(iron,(x,-26.8,146),(15,.6,6))
        m.box(paper,(x,-27.2,146),(12,.25,4))
        for i in range(4):
            m.box(black,(x-3.4+2*i,-27.42,146),(rng.uniform(.3,1),.18,rng.uniform(1,2.3)))
        u=x+13.5
        m.box(dark,(u,-26.95,98),(6,.9,22))
        for z in (92,104):
            m.bar(steel,(u,-27.4,z),(u,-29,z),1.)
        m.bar(brass,(u,-29,92),(u,-29,104),1.)
        disc(m,steel,u,-27.41,89.7,1.6,.41)
        m.box(dark,(u,-27.91,89.7),(.56,.18,2.1))
        # Rust flaking in ragged streaks, especially on the lowest rail.
        for i in range(26):
            px=x+rng.uniform(-18,18)
            z=15+rng.uniform(0,4) if i<14 else rng.uniform(46,111)
            r=rng.uniform(.25,1.47)
            h=rng.uniform(.55,2.3)
            m.loft([[(px-r,y,z),(px,y,z-h),(px+r,y,z+h*.1),(px+.5*r,y,z+h*.43)]
                    for y in (-26.45+.007*i,-26.66-.007*i)],rust if i%4 else iron)
    return m

def frame(w,d,h,shelves,wood=False):
    m=Kit()
    frame=walnut if wood else enamel
    for side in (-1,1):
        for end in (-1,1):
            x=side*(w*.5-2.6)
            y=end*(d*.5-2.6)
            m.box(black,(x,y,1.25),(5.2,5.2,2.5),.5)
            m.box(frame,(x,y,h*.5),(4,4,h-4),.6)
            if end<0:
                for z in shelves:disc(m,brass if wood else rust,x,y-2,z-1.6,.65,.38,8)
    for z in shelves:
        m.box(frame,(0,0,z-1.6),(w-9.2,d-.5,3.2),.55)
        if wood:m.box(brass,(0,-d*.5+.2,z-2),(w-9.5,.4,.65))
    m.box(frame,(0,0,h-1.3),(w,d,2.6),.61)
    if wood:
        m.box(walnut,(0,d*.5-1.4,h*.5),(w-9.5,1.85,h-5.3))
    else:
        for i,k in enumerate((-1,1)):
            y=d*.5-1.55-i*1.7
            m.bar(iron,(-k*(w*.5-3),y,8),(k*(w*.5-3),y,h-7),1.22,6)
    return m


def folders():
    rng=Random(1398)
    shelves=(8,49,90,131,172)
    m=frame(158,48,215,shelves)
    for j,z in enumerate(shelves):
        x=-73.
        i=0
        batch=rng.choice([moss,leather,navy])
        while x<65:
            if j in (1,4) and i==5: x+=15
            if j==2 and i==10:break
            w=rng.choice((6.3,7.8,8.2,8.4))
            if x+w>74:break
            h=rng.uniform(30,34.8)
            y=rng.uniform(-20,-14)
            a=x+w/2
            c=rng.choice([leather,burgundy,navy,oat,moss]) if i%4==0 else batch
            # Single wrapped spine and a recessed block of dusty leaves.
            m.box(c,(a,y+.48,z+h*.5),(w,.96,h))
            m.box(paper,(a,y+14.2,z+h*.5),(w-.76,26.48,h-.66))
            for k in (-1,1):
                m.box(c,(a+k*(w*.5-.16),y+14.25,z+h*.5),(.32,26.58,h))
            m.box(paper,(a,y-.11,z+h-9),(w*.76,.24,13.4))
            for t in (0,1,2):
                m.box(rust if t==2 else black,(a,y-.3,z+h-5-3*t),(w*(.35 if t==0 else .54),.15,.42 if t else 1.66))
            disc(m,steel,a,y,z+6,1.62,.32,10)
            disc(m,dark,a,y-.32,z+6,1.14,.15,10)
            x+=w+.52
            i+=1
    for k in range(6):
        x=36+2.6*sin(k*2.7)
        y=-3+2.8*cos(k)
        m.box(paper,(x,y,92.4+k*5),(37,29,4.5))
        m.box(oat if k%2 else burgundy,(x,y,94.74+k*5),(38,30,.18))
    return m


def sack(m,x,y,z,w,h,lean):
    # Sewn gussets, shoulder folds and a gathered flour-bag neck.
    loops=[]
    for j,(f,t) in enumerate(((.70,0),(.96,.075),(1,.42),(.91,.67),(.52,.81),(.17,.9),(.34,1))):
        loop=[]
        for i in range(14):
            a=i*tau/14
            scale=w*.5*f*(1+.049*sin(3*a+1.4*j)+.033*cos(7*a+j))
            loop.append((x+lean*t+scale*cos(a),y+scale*1.13*sin(a),z+h*t+(.54*sin(a*4) if j==6 else 0)))
        loops.append(loop)
    m.loft(loops,oat)
    m.bar(walnut,(x+.86*lean,y,z+.874*h),(x+.9*lean,y,z+.916*h),w*.129,10)
    m.box(leather,(x+lean*.41,y-w*.533,z+.49*h),(w*.39,.85,4.7))


def tin(m,x,y,z,r,h,tint):
    m.bar(rust,(x,y,z),(x,y,z+h),r,12)
    m.bar(tint,(x,y,z+1.3),(x,y,z+h-1.22),r+.17,12)
    for dz in (.03,h-.56):
        m.bar(steel,(x,y,z+dz),(x,y,z+dz+.51),r+.35,12)
    m.bar(paper,(x,y,z+h*.5-1.25),(x,y,z+h*.5+1.25),r+.24,12)


def stores():
    rng=Random(22)
    m=frame(158,56,204,(7,54,102,150))
    for j,z in enumerate((7,54,102,150)):
        edge=(-1)**j
        for i in range(3 if j==0 else 2):
            sack(m,edge*(55-i*33),rng.uniform(-5,5),z-.17,29,rng.uniform(34,41),rng.uniform(-2,2))
        if j==0:continue
        for i in range(4):
            for l in range(2 if i!=2 else 1):
                r=7.6 if i%2 else 8.5
                tin(m,edge*(-62+i*18.6),-10+rng.uniform(-3,4),z+l*20.8,r,20.8,(moss,burgundy,paper,navy)[(i+j)%4])
        if j==2:
            for i in range(3): tin(m,-55+i*20,11,z,8,21,leather)
    return m


def apothecary():
    rng=Random(223)
    m=frame(142,44,189,(7,41,70,99,128,157),True)
    # Index drawers with blackened brass label pulls.
    for i in range(5):
        for j in range(2):
            x,z=(i-2)*26.25,14.4+j*15.3
            m.box(oak,(x,-3,z),(25.7,36,14.3),.75)
            m.box(brass,(x,-21.45,z+1),(14,1,6))
            m.box(paper,(x,-21.99,z+1.5),(11,.16,3.5))
            m.bar(black,(x-4,-21.95,z-1),(x+4,-21.95,z-1),.72)
    for j,z in enumerate((41,70,99,128,157)):
        for i in range(10):
            if (i,j) in ((2,1),(3,1),(4,3),(8,4),(1,4),(3,4)):continue
            x=-57+i*12.63
            y=rng.uniform(-15,-8)
            mat=rng.choice([amber,amber,moss,cream,navy])
            r,h=rng.uniform(3.55,5.23),rng.uniform(14,24)
            # Moulded glass, cork, and cream inventory labels.
            m.loft([[(x+r*k*cos(tau*t/10),y+r*k*sin(tau*t/10),z+b*h) for t in range(10)]
                    for b,k in ((0,.91),(.06,1),(.67,1),(.78,.46),(.88,.46))],mat)
            m.bar(black if i%3 else rust,(x,y,z+.88*h),(x,y,z+h),r*.59,10)
            m.bar(paper,(x,y,z+.22*h),(x,y,z+.58*h),r+.11,10)
            m.box(burgundy if i%2 else black,(x,y-r-.024,z+h*.435),(r*.94,.22,.85))
    return m


assets=[('Aufzug',lift),('Spinde',lockers),('Aktenregal',folders),('Vorratsregal',stores),('Apotheke',apothecary)]


if __name__=='__main__':
    for name,builder in assets:
        m=builder()
        print(name,'bounds',[(min(p[j] for p in m.verts),max(p[j] for p in m.verts)) for j in range(3)])
        m.save('SM_EG_'+name)
