"""Blender background build for the playable story props, dimensions in cm."""
import sys
from pathlib import Path
from math import sin,cos,tau,pi,sqrt
from random import Random
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,out,iron,gold,brass,rust,black,oak,slate
import vess_writing

muslin=('Cloth',(.96,.69,.45),22)
thread=('Cloth',(.041,.018,.012),7)
dress=('Cloth',(.46,.036,.027),15)
lace=('Cloth',(1.,.93,.78),12)
wool=('Cloth',(.18,.072,.036),16)
def ball(m,t,center,size,n=14):
    x,y,z=center
    a,b,c=size
    m.loft([[(x+a*sin(v)*cos(u),y+b*sin(v)*sin(u),z+c*cos(v)) for u in [tau*i/n for i in range(n)]]
            for v in [.04+(pi-.08)*k/9 for k in range(10)]],t)

def doll():
    m=Kit()
    # Rag doll, seated facing -Y. Two mismatched eyes and a mended cheek.
    ball(m,muslin,(0,0,9),(7,5.9,9))
    ball(m,muslin,(0,-.8,25),(8.85,8.2,9),24)
    for i in range(9):
        x=-2.8+.7*i
        m.bar(thread,(x,-8.71+.04*x*x,21.7+.09*x*x),(x+.46,-8.6+.04*x*x,22.15+.09*x*x),.114,6)
    ball(m,muslin,(0,-9,24),(1.2,.87,.96),9)
    for s in (-1,1):
        m.bar(black if s<0 else brass,(s*3.48,-7.42,25.9),(s*3.48,-8.86,25.9),1.51,16,1.39)
        for j in (-1,1):
            m.bar(lace,(s*3.48-.61,-8.94,25.9-.59*j),(s*3.48+.61,-8.94,25.9+.59*j),.135,6)
        for i in range(9):
            x=s*(i*.67+.5)
            m.bar(wool,(x,-1,33.6-i*.2),(x+s*1.1,-7.2+i*.27,29.3+.44*sin(i)),1.12,8,.64)
        for i in range(10):
            x=s*(8.92+.83*sin(i*1.85))
            ball(m,wool,(x,-.22+.58*cos(i),26-i*1.39),(1.55,2.2,1.85),9)
        for j in (-1,1):ball(m,dress,(8.7*s+j*1.4,-2.16,15+j*.4),(1.82,.81,1.49),10)
        m.bar(dress,(s*4,0,14),(s*9,-3,10),3.49,14,2.48)
        m.bar(lace,(s*9,-3,10),(s*9.5,-4,9),2.73,14,2.64)
        m.bar(muslin,(s*9,-3,10),(s*11,-7,4),2.39,14,2.09)
        ball(m,muslin,(s*11,-7,4),(2.5,2.4,2.86))
        x=s*4.4
        m.bar(muslin,(x,-2,4),(x,-15,3),3.36,14,2.8)
        m.bar(muslin,(x,-15,4),(x,-16,-9),2.85,14,2.2)
        for j in range(4):m.bar(lace if j%2==0 else dress,(x,-15.5,-2*j),(x,-15.6,-2*j-1.94),2.91,12,2.88)
        ball(m,thread,(x,-17.4,-10),(3,4.4,3.8))
        m.bar(thread,(x,-17.75,-13.1),(x,-17.75,-12.1),3.37,16)
    ball(m,wool,(0,2.1,27.7),(9.5,8,7.53),23)
    for z,b,t in [(1.2,3.6,lace),(3.62,10.94,dress),(11,12.7,lace),(12.8,16,dress),(16,17.7,lace)]:
        m.loft([[((r+.65*cos(a*14))*cos(a),-2+(r+.58*cos(a*14))*sin(a),h+.49*sin(9*a)) for a in [tau*i/70 for i in range(70)]]
                for h,r in [(z,11.98-z*.355),(b,12-b*.355)]],t)
    m.write_mesh('SM_Vess_Lotte',out)

def screen():
    m=Kit()
    for x in (-219,-109,0,109,219):
        m.box(iron,(x,0,160),(6,11,320),1.1)
        for z in (12,123,296):m.box(brass,(x,0,z),(8,13,9),.93)
    for z in (7,106,117,256,303,316):m.box(iron,(0,0,z),(438,7,5),.82)
    for i in range(-19,20):
        if i%10:
            x=i*10.91
            m.bar(iron,(x,0,8),(x,0,314),1.61,8)
            m.bar(rust,(x,0,248),(x,0,265),2.8,8,1.5)
            if i%2: m.bar(gold,(x,0,277),(x,0,296),4.4,8,.27)
    for s in (-1,1):
        m.bar(rust,(s*65,6,137),(-s*65,7,94),1.75,9)
        m.box(gold,(s*6,7,113),(5,6,18),.7)
    m.box(iron,(0,10,109),(14,7,11),1.)
    m.bar(black,(0,13,110),(0,14,110),1.76,9)
    m.write_mesh('SM_Vess_Sperre',out)
    m=Kit()
    for i in range(8):
        a=tau*i/8
        m.loft([[(u+cos(t)*r,v+sin(t)*r,z) for t in (tau*j/7 for j in range(7))]
                 for u,v,r,z in [(0,0,3,.3),(4*cos(a),4*sin(a),3.7,7),(8*cos(a+.3),8*sin(a),2.4,14),(7*cos(a),5*sin(a),1.8,20+i*.52),(6*cos(a+.6),7*sin(a+.6),.12,22+i*1.6)]],
                 ('Flammenlicht',(1.,.048+i*.029,.002),12))
    m.write_mesh('SM_Vess_Flamme',out)
    m=Kit()
    for i in range(25):
        a=i*2.39
        m.box(black,(sqrt(i)*2.8*cos(a),sqrt(i)*2.1*sin(a),.58+i*.04),(7,4,1.7),.61,.12*sin(a))
    m.write_mesh('SM_Vess_Asche',out)

if __name__=='__main__':
    vess_writing.build(Kit,out)
    if '--writing' not in sys.argv:
        doll()
        screen()
