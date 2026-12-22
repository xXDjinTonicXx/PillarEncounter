"""Layered alpine dawn outside the actual entrance. No persistent daylight in the ward."""
from math import sin,cos,tau,pi,sqrt
from random import Random

def build(Kit,out):
    rand=Random(87)
    R=rand.uniform
    def sun(*rgb):return ('Morgen',rgb,55)
    m=Kit()
    # Long atmospheric bands, a low sun and distant ribbons of cloud.
    for i in range(72):
        z=-600+170*i
        f=min(1.,max(0.,z/3600))
        m.box(sun(.94-.83*f,.53-.32*f,.31+.06*f),(0,8100,z),(20200,36,172))
    m.bar(('Glut',(1.,.53,.22),42),(530,7310,1207),(530,7320,1207),301,64)
    for i in range(48):
        x,z=R(-7300,7300),R(500,2640)
        m.bar(sun(.67,.4,.32),(x,7420+i*4,z),(x+R(600,2800),7420+i*4,z-42),R(2,27),8,2)
    for j,c in enumerate([(.49,.29,.26),(.315,.207,.22),(.12,.096,.135),(.036,.054,.084)]):
        y=7020-j*840
        def ridge(x):
            return 320+196*(3-j)+270*cos(x/1745+2*j)+176*sin(.003*x+j)+62*cos(.007*x)-340*cos(x/720)+R(-33,33)
        m.loft([[(x,y+v,z) for v,z in ((0,-310),(0,h),(85,h+47),(140,-310))]
                for x in range(-8200,8201,70) for h in [max(35,ridge(x))]],sun(*c))
    for j in range(265):
        x=R(-6200,6200)
        h=R(140,442)+abs(x)*.022
        y=R(3520,4240)
        m.bar(sun(.021,.027,.039),(x,y,-10),(x,y,h),h*.146,7,.6)
    m.box(sun(.24,.205,.211),(0,2720,-43),(11400,1740,34))
    for j in range(213):
        x,y=R(-3100,3100),R(1910,3475)
        m.box(sun(.94,.53,.27) if abs(x-y*.137)<R(60,251) else sun(.34,.26,.23),(x,y,-25+R(0,1.2)),(R(18,170),R(3,14),.2))
    m.write_mesh('SM_Vess_See',out)
    m=Kit()
    m.box(('Stone',(.39,.34,.31),170),(0,935,-14),(3580,1870,28))
    m.write_mesh('SM_Vess_Ufer',out)
    m=Kit()
    # One walkable path is left between two banks of grass.
    for s in (-1,1):
        m.box(('Laub',(.28,.29,.16),192),(s*985,928,.65),(1620,1856,1.21))
        for i in range(1540):
            x=s*R(130,1720)
            y=R(0,1850)
            h=R(14,72)
            a=R(-7,7)
            m.bar(('Laub',(R(.27,.53),R(.28,.65),.23),68),(x,y,.6),(x+a,y+3,h),R(1,3.8),4,.21)
            if i%7==0:
                m.bar(('Wood',(.54,.42,.23),66),(x+a,y+3,h),(x+a+1,y+5,h+11),2.4,5,.31)
    m.write_mesh('SM_Vess_Wiese',out)
    m=Kit()
    m.bar(('Wood',(.25,.2,.16),104),(0,0,0),(0,0,1030),26,14,2)
    for j in range(24):
        z=300+j*30
        for k in range(7):
            a=tau*(k/7+.19*j)
            l=R(126,224)*(1.-j/26.)
            for f in (1.,.6):
                color=('Laub',(.115+.095*f,.23+.24*f,.185+.19*f),185)
                m.bar(color,(0,0,z+58*f),(l*f*sin(a),l*f*cos(a),z-61+R(-38,49)),l*.245,7,.75)
    m.write_mesh('SM_Vess_Fichte',out)
    m=Kit()
    for x in range(-160,161,80):
        m.box(('Wood',(.26,.205,.148),72),(x,0,55),(12,12,110),1.)
    for h in (47,96):m.box(('Wood',(.45,.32,.195),59),(0,-9,h),(399,7,13),1.)
    m.write_mesh('SM_Vess_Koppel',out)
