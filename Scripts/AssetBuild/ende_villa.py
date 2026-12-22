"""Blender 5, centimetres. Weatherboard asylum facade for the final shot.

The coordinate origin of each export is its attachment point. Split into
components in ende_villa_plan.py to allow dressing directly in Unreal.
"""
from pathlib import Path
import sys
from random import Random
from math import sin,cos,pi
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,out

rand=Random(692)
uniform=rand.uniform
trim=('Plaster',(.56,.59,.56),143)
frame=('Wood',(.27,.34,.36),118)
pale=('Plaster',(.65,.68,.66),196)
slate=('Stone',(.11,.145,.16),121)
iron=('Iron',(.125,.151,.146),107)
tin=('Iron',(.23,.27,.29),144)
mortar=('Stone',(.33,.31,.29),147)
soot=('Stone',(.04,.04,.04),65)
shutter=('Wood',(.16,.196,.181),160)
black=('Iron',(.018,.019,.016),109)
wood=('Wood',(.33,.23,.19),110)
glass=('Pane',(.067,.10,.118),110)
gold=('Iron',(.62,.42,.24),62)

def dye(t,v):
    return t[0],tuple(a*v for a in t[1]),t[2]

def start():
    global m,b
    m=Kit()
    b=m.box

def save(key):
    m.write_mesh('SM_Ende_Haus'+key,out)

def strip(t,x,y,z,w,d,h):
    b(t,(x,y,z),(w,d,h))

def triangle(x,front,back,z,w,h,t):
    m.loft([[(x-w,y,z),(x+w,y,z),(x,y,z+h)] for y in (front,back)],t)

def siding(w,h,d,shade=1):
    strip(slate,0,d*.5+4,h*.5,w,d-8,h+2)
    strip(mortar,0,d*.5,19,w+2,d+4,65)
    for i in range(3):
        for x in range(int(-w*.5)+32,int(w*.5)-1,65):
            strip(dye(mortar,uniform(.42,.93)),x,-.5,8+i*16,63,8,15.2)
    for z in range(53,h-11,14):
        # A clapboard made from three or four lengths with staggered joints.
        u=-w*.5
        while u<w*.5-1:
            v=min(u+uniform(186,389),w*.5)
            if w*.5-v<76:v=w*.5
            depth=uniform(-.9,.45)
            colour=dye(trim,shade*uniform(.56,1.10))
            if rand.random()<.056:colour=dye(frame,shade*.54)
            m.loft([[(x,7,z),(x,7,z+13.3),(x,1.2+depth,z+13.3),(x,depth-2,z+.8)] for x in (u+.2,v-.2)],colour)
            u=v
    for s in (-1,1):
        for x in (s*(w*.5-10),):
            strip(dye(pale,shade),x,-4,h*.5+20,17,9,h-42)
        for z in range(50,h-10,14):
            strip(dye(trim,.55*shade*uniform(.69,1.1)),s*(w*.5-1),d*.5,z+6.6,4,d-1,12.9)
    for z,d1,t in [(48,10,trim),(h-13,12,frame),(h-4,17,trim)]:
        strip(dye(t,shade),0,-5,z,w+6,d1,7)
    for x in range(-int(w/2)+27,int(w/2),52):
        strip(frame,x,-9,h-20,11,22,18)

def roof(w,y1,y2,bottom,top):
    slope=(top-bottom)/(y2-y1)
    def z(y):return bottom+slope*(y-y1)
    def plane(x1,x2,ya,yb,r,h,t):
        m.loft([[(x,y,z(y)+q) for y,q in ((ya,r),(ya,r+h),(yb,r+h),(yb,r))] for x in (x1,x2)],t)
    plane(-w,w,y1,y2,-14,13,slate)
    n=int(abs(y2-y1)/23)
    step=(y2-y1)/n
    for i in range(n):
        ya=y1+step*i
        for j in range(5):
            x=-w+j*w*.4
            plane(x+.12,x+w*.4-.12,ya,ya+step*.966,-.42,uniform(1.6,2.4),dye(tin,uniform(.45,.88)))
    for i in range(-int(w/34),int(w/34)+1):
        x=i*34
        plane(x-.92,x+.92,y1,y2,.41,3,iron)
    for s in (-1,1):
        plane(w*s-3,w*s+3,y1-1,y2,-17,23,frame)
    strip(pale,0,y1,bottom-10,2*w+12,9,12)
    strip(iron,0,y1-6,bottom-2,2*w+13,11,8)

def gable(w,y1,y2,h):
    triangle(0,y1+12,y2,0,w,h,slate)
    for z in range(3,h-10,12):
        strip(dye(trim,uniform(.63,.98)),0,y1+11,z,2*w*(1.-(z+5)/h),7,11)
    for s in (-1,1):
        def edge(a,b):
            return [(s*(w*(1.-t)+a),y1-b,h*t) for t in (0.,1.)]
        m.loft([[(x,y,z+q) for (x,_,z),q in ((edge(0,0)[0],-2),(edge(0,0)[0],10),(edge(0,0)[1],10),(edge(0,0)[1],-2))] for y in (y1-28,y2+1)],tin)
        for a,b1,c,t in [(0,18,8,pale),(-10,14,6,frame),(9,17,5,iron)]:
            p,q=edge(a,b1)
            m.bar(t,p,q,c,8)
        m.bar(iron,(s*10,y1-26,h+7),(s*w,y1-26,6),4,8)
    strip(trim,0,y1,-6,2*w+6,30,11)
    strip(frame,0,y1-.3,4,2*w+4,33,7)
    # Attic louvres and drip cap
    ht=h*.34
    strip(black,0,y1-2,ht,76,15,68)
    for k in range(6):strip(frame,0,y1-11,ht-27+k*10,74,7,4)
    for s in (-1,1):
        strip(trim,s*42,y1-9,ht,7,14,77)
        strip(pale,0,y1-10,ht+s*37,91,16,6)

def window(key,n=6,warm=False,paint=1.):
    start()
    h=n*31
    strip(black,0,-6,h*.5,118,9,h+10)
    for j in range(3):
        for i in range(n):
            t=dye(glass,uniform(.28,1.75))
            if warm:
                gain=(.09,.48,.97,.56,.14,.035)[i]*[.63,1.,.79][j]*uniform(.73,1.13)
                t=('Fensterschein',(gain,.31*gain,.072*gain),52)
            strip(t,(j-1)*32,-11.6,15.5+i*31,31.7,2,30.6)
    for s in (-1,1):
        strip(frame,16*s,-13,h*.5,2.8,4,h)
        strip(dye(trim,.70*paint),s*51,-12,h*.5,7,12,h+9)
        strip(dye(pale,.82*paint),s*59,-9,h*.5,6.7,14,h+14)
        # Recessed weathered louvered shutters.
        strip(soot,s*84,-6,h*.5,41,9,h-1)
        for q in (-1,1):strip(shutter,s*84+q*18,-12,h*.5,4,7,h)
        for z in range(6,h-2,8):
            if rand.random()>.066:strip(dye(shutter,uniform(.68,1.25)),s*84,-11,z,31,6,6)
        for z in (4,h-4,h*.5):strip(frame,s*84,-16,z,41,7,7)
    for i in range(n+1):
        strip(frame if i!=n//2 else trim,0,-14.5,31*i,106,5,5 if i!=n//2 else 8)
    for z,w,d,t in [(-8,137,28,trim),(-16,113,19,frame),(h+7,138,20,pale),(h+15,151,23,frame)]:
        strip(dye(t,paint),0,-12,z,w,d,7)
    save(key)

def buildings():
    start()
    siding(1680,695,880)
    for z in range(74,330,16):
        strip(dye(wood,.48),0,-4,z,1650,2,15)
    save('Mitte')
    start()
    siding(642,358,624)
    save('Fluegel')
    start()
    m.loft([[(x,y,z) for y,z in ((-12,0),(440,229),(892,0))] for x in (-840,840)],slate)
    strip(slate,0,430,10,1664,852,16)
    roof(876,-27,440,3,235)
    roof(876,907,441,3,235)
    strip(iron,0,440,237,1760,28,12)
    save('Dach')
    start()
    # Projecting pediment. The roof returns into the main roof.
    siding(524,699,83,.93)
    old=len(m.verts)
    gable(292,-2,460,292)
    for i in range(old,len(m.verts)):
        x,y,z=m.verts[i]
        m.verts[i]=(x,y,z+699)
    save('Giebel')
    start()
    gable(344,-6,649,169)
    save('Spitzdach')
    start()
    roof(342,-26,304,0,148)
    roof(342,650,305,0,148)
    m.loft([[(x,y,z) for y,z in ((-12,0),(304,142),(637,0))] for x in (-321,321)],slate)
    strip(iron,0,305,150,690,22,10)
    save('Walmdach')
    start()
    strip(dye(mortar,.68),0,0,112,81,91,224)
    for i in range(23):
        strip(dye(mortar,uniform(.35,.76)),0,-46,i*9+5,80,2.4,8)
    for z,w in [(157,88),(184,94),(209,94),(220,105)]:
        strip(slate,0,0,z,w,w+12,8)
    for s in (-1,1):m.bar(soot,(s*19,0,223),(s*19,0,238),14,12)
    save('Kamin')
    start()
    m.bar(iron,(0,0,3),(0,0,682),5,9)
    for k in range(5):m.bar(iron,(0,0,k*125+30),(0,0,k*125+43),6.6,9)
    m.bar(iron,(0,0,681),(0,-14,693),5,10)
    save('Regenrohr')

def details():
    window('Fenster')
    window('Kerze',warm=True)
    window('Unten',paint=.45)
    window('Seitlich',n=7,paint=.69)
    start()
    for x,z,a in [(6,36,.26),(-5,91,-.26),(3,3,-.08)]:
        m.box(wood,(x,-z*.11,z),(151,5,16),0,a)
    save('Bretter')
    start()
    # High arched window with a double surround, keystone and fan tracery.
    strip(black,0,-8,78,112,11,156)
    for x in (-34,0,34):
        strip(glass,x,-14,78,32,1,153)
        for z in range(0,157,39):strip(frame,x,-17,z,34,6,3)
    for s in (-1,1):
        for x,t,d in [(55,trim,10),(64,pale,6),(72,frame,5)]:
            strip(t,s*x,-12,77,d,16,158)
    triangle(0,-12,-6,154,54,52,soot)
    for i in range(20):
        def val(deg,r):
            angle=deg*pi/20
            return r*cos(angle),155+r*sin(angle)
        m.loft([[(x,y,z) for x,z in [(0,155),val(i,52),val(i+1,52)]] for y in (-15,-12.1)],glass)
        for ri,ro,y1,t in [(53,59,-19,trim),(59,68,-16,pale),(68,74,-12,frame)]:
            m.loft([[(x,y,z) for x,z in (val(i,ri),val(i,ro),val(i+1,ro),val(i+1,ri))]
                    for y in (y1,-5)],dye(t,uniform(.81,1)))
        if i%4==0:
            x,z=val(i,53)
            m.bar(frame,(0,-17.8,155),(x,-17.8,z),1.4,6)
    strip(pale,0,-18,224,17,14,21)
    for z in (-11,0,155):strip(trim,0,-16,z,150,23,8)
    # Thin curved Juliet balcony, with decorative rails and bowed pickets.
    strip(slate,0,-25,-14,236,63,12)
    strip(frame,0,-40,-4,242,48,9)
    for x in range(-112,113,14):
        m.bar(iron,(x,-57,0),(x,-57,74),2.1,8)
        m.bar(gold,(x,-57,61),(x,-57,64),3.1,7)
    for z in (9,65,75):
        m.bar(iron,(-116,-57,z),(116,-57,z),3,9)
        for s in (-1,1):m.bar(iron,(116*s,-57,z),(116*s,-4,z),3,9)
    save('Bogen')
    start()
    strip(black,0,-8,109,245,13,215)
    for x in (-112,-65,65,112):
        strip(dye(trim,.52),x,-17,116,12,17,232)
        for z in (8,210,226):strip(frame,x,-18,z,21,24,10)
    for s in (-1,1):
        strip(dye(wood,.63),s*28,-16,106,54,5,207)
        for z in (42,133):
            strip(soot,s*28,-20,z,44,4,70)
            strip(shutter,s*28,-23,z,35,3,61)
        m.bar(gold,(s*10,-24,87),(s*10,-34,87),3.4,9)
        for i in range(6):strip(glass,s*88,-16,30+i*32,33,1,29)
    for z,w in [(211,223),(232,246),(242,268)]:
        strip(frame,0,-17,z,w,22,10)
    save('Portal')
    start()
    for i in range(5):
        h=14*(1+i)
        w=356-13.5*i
        strip(dye(mortar,.77),0,i*32+16,h*.5-5,w,32,h+8)
        strip(dye(slate,1.35),0,i*32+14,h-2,w+2,35,4)
        for s in (-1,1):
            strip(slate,179*s,i*32+16,h*.5,20,31.9,h+35)
            strip(dye(trim,.62),179*s,i*32+16,h+18,22,32,4)
    save('Treppe')
    start()
    strip(soot,0,91,26,1638,178,65)
    strip(dye(wood,.43),0,219,28,1650,78,68)
    for i in range(82):
        x=-810+i*20
        strip(dye(wood,uniform(.42,.71)),x,91,65,19.5,184,9.7)
        if abs(x)>272:strip(dye(wood,uniform(.45,.65)),x,220,65,19.5,78,9.7)
    strip(frame,0,-2,59,1650,11,12)
    for x in range(-815,816,31):strip(dye(trim,.43),x,-3,25,9,10,49)
    strip(slate,0,-1,8,1646,19,10)
    save('Veranda')
    start()
    # Broad, shallow, green copper porch roof with standing seams.
    roof(849,0,302,0,75)
    for z,h,d,w,t in [(-12,18,28,1687,frame),(-22,8,39,1691,trim),(-39,25,24,1661,slate),
                      (-51,5,32,1664,frame)]:
        strip(dye(t,.76),0,24,z,w,d,h)
    for x in range(-815,816,23):
        strip(dye(trim,.58),x,6,-31,10,14,14)
    for x in range(-808,809,54):
        strip(shutter,x,147,-21,8,241,16)
    save('Vordach')
    start()
    # Turned veranda columns with collars, trim and curving side braces.
    for z,h,w,t in [(0,8,41,slate),(8,58,33,frame),(66,10,40,trim),(76,4,33,shutter),
                    (206,8,36,trim),(214,7,43,frame),(221,6,52,slate)]:
        strip(dye(t,.76),0,0,z+h*.5,w,w,h)
    for z,z2,r,r2,t in [(80,92,16,13,frame),(92,96,16,16,trim),(96,182,12,10,trim),
                        (182,186,12,12,pale),(186,195,11,13,frame),(195,206,13,17,trim)]:
        m.bar(dye(t,.7),(0,0,z),(0,0,z2),r,12,r2)
    for s in (-1,1):
        for j in range(6):
            def arc(k):return (s*(68-55*cos(k*pi/12)),1,163+55*sin(k*pi/12))
            m.bar(frame,arc(j),arc(j+1),3.1,7)
        m.bar(iron,(s*13,1,171),(s*60,1,219),2,7)
    save('Saeule')
    for broken in (False,True):
        start()
        for x in range(-78,83,13):
            h=uniform(14,32) if broken and abs(x)<36 else 74
            m.bar(dye(trim,uniform(.4,.6)),(x,0,10),(x,0,h),2.45,7)
            if h==74:m.bar(frame,(x,0,48),(x,0,59),4.6,7,3)
        strip(frame,0,0,10,176,10,6)
        if broken:
            m.box(wood,(0,-9,59),(161,9,7),0,-.17)
        else:
            strip(dye(trim,.75),0,0,76,176,14,6)
        save('Bruch' if broken else 'Gitter')

if __name__=='__main__':
    buildings()
    details()
