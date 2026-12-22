"""Blender fixtures for the hydrotherapy wing, in centimetres.

Place SM_Badewanne and SM_Wannenarmatur at the same floor point. Wall fixtures
face -Y, and have a floor pivot on the finished wall at Y=0.
"""
from math import cos, sin, pi, tau, copysign
from mathutils import Vector


def oval(x, y, z, rx, ry, shape=1., n=36, lip=0.):
    """A superellipse. The rolled bath rim rises at the backrest."""
    def power(t):
        return copysign(abs(t)**shape, t)
    points=[]
    for i in range(n):
        a=tau*i/n
        u,v=power(cos(a)),power(sin(a))
        points.append((x+rx*u, y+ry*v, z+lip*max(0., u)**4))
    return points


def tube(m, mat, path, radius, axis=(0,1,0), sides=10):
    """Sweep a circular section through a planar pipe with a fixed binormal."""
    points=list(map(Vector,path))
    normal=Vector(axis)
    sections=[]
    for i,p in enumerate(points):
        tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)]
        other=normal.cross(tangent).normalized()
        sections.append([p+radius*(normal*cos(tau*j/sides)+other*sin(tau*j/sides))
                         for j in range(sides)])
    m.loft(sections,mat)


def hoop(m, mat, sections):
    """Closed toroidal profile, e.g. a seat or a shower curtain ring."""
    first=len(m.verts)
    n=len(sections[0])
    for loop in sections:
        m.verts.extend((x,-y,z) for x,y,z in loop)
    for i in range(len(sections)):
        a=first+n*i
        b=first+n*((i+1)%len(sections))
        for j in range(n):
            k=(j+1)%n
            m.faces.append((a+j,a+k,b+k,b+j))
            m.ids.append(mat)


def fixtures(Kit,palette):
    iron,brass,cream=(palette[k] for k in ('iron','brass','cream'))
    porcelain=('Plaster',(.91,.93,.84),86)
    ivory=('Plaster',(.76,.78,.69),82)
    cast=('Iron',(.19,.27,.25),43)
    nickel=('Iron',(.79,.81,.76),37)
    bronze=('Iron',(.48,.33,.18),39)
    drain=('Iron',(.026,.034,.033),29)
    cotton=('Plaster',(.63,.67,.59),104)
    stripe=('Plaster',(.12,.29,.26),118)
    hot=('Plaster',(.45,.085,.045),13)
    cold=('Plaster',(.075,.21,.33),13)

    def grate(x,y,z,r):
        m.bar(iron,(x,y,z-.45),(x,y,z+.23),r,20)
        m.bar(nickel,(x,y,z+.23),(x,y,z+.38),r*.78,20)
        for i in range(7):
            a=tau*i/7
            p,q=x+r*.52*cos(a),y+r*.52*sin(a)
            m.bar(drain,(p,q,z+.31),(p,q,z+.45),r*.105,6)
        m.bar(iron,(x,y,z+.35),(x,y,z+.53),r*.15,8)

    def wheel(origin,face,u,colour,scale=1.):
        """Four-spoke ceramic cross handle with a coloured hot/cold index."""
        p,w,u=Vector(origin),Vector(face),Vector(u)
        v=w.cross(u)
        m.bar(nickel,p-w*scale*4,p+w*scale*1.35,1.35*scale,12)
        for spoke in (u,v):
            m.bar(nickel,p-spoke*scale*4,p+spoke*scale*4,.62*scale,8)
            for d in (-1,1):
                s=spoke*scale*d
                m.bar(porcelain,p+s*2.35,p+s*4.45,.82*scale,10,1.04*scale)
                m.bar(porcelain,p+s*4.45,p+s*4.85,1.04*scale,10,.42*scale)
        m.bar(colour,p+w*scale*1.35,p+w*scale*1.6,scale,12)

    # A single closed shell. Starting at the underside, the profile travels
    # over the lip and down into the basin, leaving the inside genuinely open.
    m=Kit()
    profiles=[
        (0,14.4,59,23,0),(0,15.2,62,25,0),(0,18,65,27,0),
        (0,24,69,29,0),(1,37,75,32,1),(1,52,81,35,3),
        (0,60.5,86,37,5.5),(0,61.5,90,39,6.2),(0,62.2,92.6,40.5,6.4),
        (0,63.8,93,41,6.7),(0,65,91,40.5,6.8),(0,65.5,88,39.6,6.8),
        (0,65,85,36,6.8),(0,63.3,83,34.2,6.7),(0,59,82,33.6,6),
        (0,48,77,31.6,3),(-1,34,71,28.6,1),(-2,26,65,25.7,0),
        (-3,22,61,23,0),(-3,20,57,20,0),(-3,19.5,53,18,0)]
    m.loft([oval(x,0,z,rx,ry,.67,48,rise) for x,z,rx,ry,rise in profiles],porcelain)
    for i in range(7):
        colour=cast if i==6 else ivory
        m.ids[1+i*48:1+(i+1)*48]=[colour]*48
    grate(-43,0,19.5,4.2)
    # Overflow cover and two screws on the head end.
    m.bar(nickel,(-81,0,49),(-75,0,49),4.6,20)
    m.bar(iron,(-75,0,49),(-74.5,0,49),3.7,20)
    for y in (-2.4,2.4):
        m.bar(brass,(-74.5,y,49),(-74.15,y,49),.5,8)
    for sx in (-1,1):
        for sy in (-1,1):
            # Cast-iron ball and claw feet with splayed toes.
            m.loft([oval(sx*x,sy*y,z,r,r*.87,n=12)
                    for x,y,z,r in [(60,24,0,4),(60,24,1,5),(60,24,3,5.4),
                                    (60,24,6,3.8),(59,23,9,3.5),(56,21,14,5.8),
                                    (55,20,17,7.2),(55,20,20.2,7.9),(54,20,22,6)]],cast)
            for k in (-1,0,1):
                m.bar(bronze,(sx*(59+2*k),25*sy,7),(sx*(61+3*k),28*sy,1.2),1.25,8,.95)
            m.bar(bronze,(sx*56,sy*20,13.3),(sx*56,sy*20,15),6.7,14,7.2)
    m.save('SM_Badewanne')

    # Freestanding bridge mixer, twin pipes, shower diverter and swan-neck spout.
    m=Kit()
    for y in (-11,11):
        for low,high,r,r2,mat in [(0,.9,6.3,6.3,cast),(.9,3.6,5.4,2.6,bronze),
                                   (3.6,67,1.7,1.7,nickel),(67,69,2.4,2.4,iron),
                                   (69,77,2,2,nickel),(77,83,3,3,bronze),(83,85,2.5,2,nickel)]:
            m.bar(mat,(-97,y,low),(-97,y,high),r,12,r2)
        wheel((-97,y,88),(0,0,1),(1,0,0),hot if y<0 else cold)
        m.bar(bronze,(-97,y,39),(-72,y,39),1.03)
    m.bar(nickel,(-97,-11,80),(-97,11,80),1.87,12)
    m.bar(bronze,(-97,0,76.4),(-97,0,85),3.1,14)
    neck=[(-97,0,84),(-97,0,91)]
    neck.extend([(-85-12*cos(i*pi/16),0,92+12*sin(i*pi/16)) for i in range(17)])
    neck.append((-73,0,86))
    tube(m,nickel,neck,1.7)
    m.bar(bronze,(-73,0,87.6),(-73,0,85.2),2.1,14)
    m.bar(drain,(-73,0,85.2),(-73,0,84.8),1.6,12)
    m.save('SM_Wannenarmatur')

    m=Kit()
    profiles=[(-30,60,8,7),(-31,61,16,12),(-31,65,23,17),
              (-31,73,30,21),(-31,81,33,23),(-31,84,34.5,24.5),
              (-31,86,34,24),(-31,86.6,30,20),(-31,85,28,18),
              (-31,79,26,17),(-31,68,18,13),(-31,65,11,8),(-31,64,8,7)]
    m.loft([oval(0,y,z,rx,ry,.8) for y,z,rx,ry in profiles],porcelain)
    grate(0,-29,64,3.15)
    m.box(ivory,(0,-5,81),(64,10,10),1.1)
    m.box(porcelain,(0,-1.7,90),(64,3.4,10),1.1)
    for side in (-1,1):
        m.bar(cast,(side*19,-2,49),(side*19,-32,69),1.5)
        m.bar(iron,(side*19,0,49),(side*19,-2.5,49),4,12)
        m.bar(nickel,(side*16,-7,84),(side*16,-7,91),2.15,12)
        wheel((side*16,-7,93.9),(0,0,1),(1,0,0),cold if side>0 else hot,.85)
    tube(m,nickel,[(0,-7,85),(0,-7,96),(0,-8,99),(0,-11,101),
                   (0,-19,101),(0,-22,99),(0,-22,96)],1.65,(1,0,0))
    m.bar(iron,(0,-22,96.8),(0,-22,95),2.1,12)
    # The exposed P-trap turns up from beneath the bowl and back into the wall.
    tube(m,nickel,[(0,-29,61),(0,-29,44),(0,-27,40),(0,-23,38),(0,-19,38),
                   (0,-15,41),(0,-15,47),(0,-13,49),(0,-11,50),(0,-1,50)],2.1,(1,0,0))
    m.bar(iron,(0,-29,56),(0,-29,60.6),3.5,10)
    m.bar(cast,(0,-2.6,50),(0,0,50),5.6,14)
    m.save('SM_Waschbecken')

    # Bowl and pedestal are one hollow profile. The seat has an open centre.
    m=Kit()
    profiles=[(-38,0,13,22),(-38,1.9,14,23),(-38,4,12,22),(-38,12,10,19),
              (-40,23,11,18),(-44,28,17,23),(-46,36,19,26),(-46,39,19.5,26.5),
              (-46,40,18.3,25.5),(-46,40,15,20),(-46,37,14,19),
              (-45,27,10,14),(-41,22,6,9),(-40,20,5,7)]
    m.loft([oval(0,y,z,rx,ry,.91) for y,z,rx,ry in profiles],porcelain)
    m.bar(drain,(0,-40,19.8),(0,-40,20.3),4.4,16)
    hoop(m,cast,[oval(0,-46,z,rx,ry,.91)
                 for z,rx,ry in [(40.7,18.3,25.2),(41.1,19.2,26.5),(42.8,19.3,26.6),
                                  (43.8,18.3,25.6),(43.8,14.4,20.5),(43,13.8,19.9),
                                  (41.1,13.9,20),(40.7,14.3,20.4)]])
    for x in (-9,9):
        m.bar(iron,(x,-26,38.3),(x,-26,42.5),1.35)
        m.bar(brass,(x-3,-25,42),(x+3,-25,42),1.55)
    m.bar(ivory,(0,-35,16),(0,-6,16),7.8,16)
    m.bar(iron,(0,-8,16),(0,0,16),9.2,16)
    m.box(ivory,(0,-10,78),(42,19.5,41),3.2)
    m.box(porcelain,(0,-10.6,100.1),(45,21.2,3.8),1.5)
    m.bar(nickel,(0,-12,58.4),(0,-12,22),3.55,14)
    m.bar(bronze,(0,-12,52),(0,-12,56),4.5,10)
    m.bar(nickel,(10,-19,89),(10,-23,89),2.7,12)
    m.bar(brass,(10,-23,89),(19,-23.7,87),1.2,10,1.7)
    for x in (-9,9):
        m.bar(nickel,(x,-49,2.1),(x,-49,3.7),1.05,6)
    m.save('SM_WC')

    m=Kit()
    for x in (-12,12):
        m.bar(iron,(x,0,113),(x,-1.7,113),4.9,14,4.1)
        m.bar(nickel,(x,-1.7,113),(x,-10,113),2,12)
        wheel((x,-13,113),(0,-1,0),(1,0,0),hot if x<0 else cold)
    m.bar(nickel,(-15,-7,113),(15,-7,113),2.7,12)
    m.bar(bronze,(0,-7,109),(0,-7,117.3),3.9,12)
    tube(m,nickel,[(0,-7,116.5),(0,-7,208),(0,-8,213),(0,-10,216),
                   (0,-14,218),(0,-18,218.6),(0,-35,218.6),(0,-39,218),
                   (0,-42,215),(0,-42,212)],1.37,(1,0,0))
    for z in (136,200):
        m.bar(iron,(0,0,z),(0,-1.8,z),3.6,12)
        m.bar(nickel,(0,-1.8,z),(0,-7,z),.98)
        m.bar(bronze,(0,-7,z-1.6),(0,-7,z+1.6),2.12,12)
    m.bar(bronze,(0,-42,212),(0,-42,209),2.7,12)
    m.bar(nickel,(0,-42,209),(0,-42,204),3.3,20,10.6)
    m.bar(bronze,(0,-42,204),(0,-42,202.5),11.2,22)
    m.bar(iron,(0,-42,202.5),(0,-42,202),10.4,22)
    for radius,count in ((4.7,8),(8.2,14)):
        for i in range(count):
            x,y=radius*cos(tau*i/count),-42+radius*sin(tau*i/count)
            m.bar(nickel,(x,y,202.1),(x,y,201.45),.51,6)
    m.save('SM_Dusche')

    def drape(width,center,profile,pleats,n,bands):
        # Sweep a cloth cross-section across horizontal folds. Each tuple
        # holds (depth, height, thickness direction, ripple amplitude).
        sections=[]
        k=len(profile)
        for i in range(n+1):
            t=i/n
            x=center+width*(t-.5)
            wave=sin(tau*pleats*t)+.21*sin(2*tau*pleats*t+.45)+.29*sin(7*t)
            ragged=.61*sin(t*16.1)+.46*cos(23*t+1.8)+.94*sin(10.2*t+.45)
            loop=[]
            for j,(y,z,d,a) in enumerate(profile):
                offset=ragged*(.85 if j in (0,k-1) else .25) if z<120 else 0
                loop.append((x,y+a*wave,z+offset))
            loop.extend((x,y+.24*d,z+(.25 if d==0 else 0))
                        for (_,y,z),(_,_,d,_) in zip(loop[::-1],profile[::-1]))
            sections.append(loop)
        start=len(m.ids)+1
        m.loft(sections,cotton)
        for i in range(n):
            for j in bands:
                m.ids[start+2*k*i+j]=stripe
                m.ids[start+2*k*i+2*k-j-2]=stripe

    m=Kit()
    for x in (-33,33):
        m.bar(cast,(x,0,132),(x,-1.2,132),3.6,12)
        m.bar(nickel,(x,-1.2,132),(x,-9,132),1.16)
        m.bar(bronze,(x-1.15,-9,132),(x+1.15,-9,132),1.77,12)
    m.bar(nickel,(-36,-9,132),(36,-9,132),1.12,12)
    drape(42,-3,[(-7,85,1,1.05),(-7,112,1,.96),(-7.3,132,1,0),
                 (-7.8,133.5,1,0),(-9,134,0,0),(-10.2,133.5,-1,0),(-10.7,132,-1,0),
                 (-10.9,116,-1,.87),(-11.1,80,-1,1.75),(-11.1,77.9,-1,1.8),
                 (-11.2,76.8,-1,1.83),(-11.2,75.6,-1,1.86),(-11.2,69,-1,1.9)],4.3,44,[8,10])
    m.save('SM_Handtuchhalter')

    m=Kit()
    m.bar(nickel,(-86,-4,214),(86,-4,214),1.15,12)
    for x in (-84,84):
        m.bar(iron,(x,-4,211.5),(x,-4,216.5),1.67,10)
    for i in range(9):
        x=-81+9*i
        hoop(m,bronze,[[(x+.37*cos(p),-4+(3+.37*sin(p))*cos(a),212.3+(3.7+.37*sin(p))*sin(a))
                         for p in (tau*j/6 for j in range(6))]
                        for a in (tau*j/16 for j in range(16))])
    drape(75,-45,[(-4,210,-1,.32),(-4.2,205,-1,.79),(-4.3,203.5,-1,.97),
                  (-4.2,195,-1,1.86),(-4.1,169,-1,2.42),(-4.6,110,-1,2.79),
                  (-5.3,78,-1,3.37),(-4.8,47,-1,3.52),(-4.6,44,-1,3.5),
                  (-4.4,42,-1,3.53),(-4.4,40.5,-1,3.54),(-4.4,29,-1,3.6)],8.2,72,[1,7,9])
    m.save('SM_Duschvorhang')
