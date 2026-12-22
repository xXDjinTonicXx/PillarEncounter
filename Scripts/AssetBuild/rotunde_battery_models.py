"""Blender 5. Two field kits with an underside pivot. Local -Y is the front."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,iron,black,brass

rubber=('Enamel',(.016,.022,.021),40)
zinc=('Iron',(.82,.89,.87),42)
amber=('Iron',(.97,.32,.034),35)
copper=('Iron',(.83,.22,.07),56)
blue=('Iron',(.042,.269,.35),55)
light=('Stadtblau',(.79,.36,.069),45)
cold=('Stadtblau',(.047,.55,.72),50)


def badge(m,camera,y,z):
    # Reflective device pictograms on a recessed steel faceplate.
    m.box(iron,(0,y+.24,z),(14.6,.68,4.7),.61)
    m.box(rubber,(0,y-.16,z),(13.7,.34,4.14),.57)
    for x in (-6.14,6.14):
        m.bar(zinc,(x,y-.22,z),(x,y-.47,z),.32,8)
    yy=y-.46
    if camera:
        m.box(cold,(-1.1,yy,z),(4.5,.37,2.25),.29)
        m.loft([[(1.55,j,z-.61),(3.42,j,z-1.42),(3.42,j,z+1.42),(1.55,j,z+.61)]
                 for j in (yy-.15,yy+.17)],cold)
    else:
        m.box(light,(-1.34,yy,z),(4.5,.38,1.34),.22)
        m.bar(light,(.85,yy,z),(2.3,yy,z),.66,10,1.44)
        m.box(light,(2.53,yy,z),(.46,.51,3.11))
        for dz in (-.88,0,.88):
            m.bar(light,(3.2,yy,z+dz),(4.62,yy,z+dz*1.54),.15,6)


def lamp():
    m=Kit()
    m.box(rubber,(0,0,.95),(19,8.5,1.9),.61)
    m.box(iron,(0,2.8,5.75),(18.75,2.8,10.36),.79)
    m.box(copper,(0,-2.89,3.35),(18.95,2.7,5.75),.7)
    for k in (-1,1):
        m.box(rubber,(k*8.95,-.1,4.8),(1.32,7.44,8.32),.58)
        m.box(light,(k*9.52,-.1,4.43),(.36,6.05,.81))
    for j in range(4):
        x=-6.08+4.06*j
        for z0,z1,r,c in [(1.42,8.33,1.94,black),(8.33,8.74,1.943,light),
                          (8.74,10.92,1.94,amber),(10.92,11.31,1.88,zinc),
                          (11.31,11.43,1.65,rubber),(11.43,11.94,.75,zinc)]:
            m.bar(c,(x,-.31,z0),(x,-.31,z1),r,16)
        m.box(black,(x,-2.25,9.79),(1.42,.19,.3))
        m.box(black,(x,-2.24,9.79),(.3,.15,1.44))
        m.bar(light,(x,-.31,6.75),(x,-.31,7.04),1.96,16)
    badge(m,False,-4.42,3.43)
    m.box(light,(0,4.23,7.75),(15.73,.26,.41))
    m.box(black,(0,4.16,4.05),(14,.42,4.63))
    for i,x in enumerate((-5.7,-4.9,-4.1,-3.3,-2.5,-1.7,-.9,.1,1.3,2.2,3.5,4.5,5.3)):
        m.box(zinc,(x,4.37,4.26),(.43 if i%4==0 else .19,.15,2.63))
    m.save('SM_Batterie_Lampe')


def camera():
    m=Kit()
    m.box(blue,(0,.38,5.95),(18.65,8.45,11.46),1.)
    m.box(rubber,(0,0,1.05),(19.27,9.31,2.1),.7)
    m.box(rubber,(0,0,10.82),(19.33,9.63,2.67),.85)
    m.box(iron,(0,-3.9,6.17),(18.11,1.28,7.75))
    m.box(cold,(0,0,9.16),(19.21,9.36,.42))
    badge(m,True,-4.62,6.07)
    m.box(blue,(0,.23,12.12),(15.51,7.89,1.12),.76)
    m.box(rubber,(0,-.96,12.62),(13.51,3.97,.59))
    for i in range(5):
        m.box(brass,(-5.41+2.7*i,-.98,12.91),(1.58,2.71,.51))
    for x in (-8.72,8.72):
        m.box(cold,(x,0,12.26),(.92,6.36,.44))
    for k in (-1,1):
        for i in range(4):
            m.box(iron,(k*9.31,-2.27+i*1.68,5.24),(.64,.62,5.48))
        m.box(cold,(k*9.5,-.05,3.8),(.61,6.65,.42))
    for i in range(5):
        m.box(black,(-4.83,4.61,3.21+i*.89),(5.84,.39,.45))
    m.box(iron,(3.31,4.63,5.12),(8.52,.47,4.28))
    for i in range(3):
        m.box(cold,(1.18+2.1*i,4.95,5.11),(1.51,.25,1.56))
    m.save('SM_Batterie_Kamera')


lamp()
camera()
