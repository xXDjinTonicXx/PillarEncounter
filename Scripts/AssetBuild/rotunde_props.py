"""Freestanding ward furnishings. Dimensions are centimetres, fronts face -Y.

Each save creates a separately placeable asset. The camera mounts flush to a
wall at the origin, the other pivots are at floor or worktop height.
"""
from math import cos, sin, pi, tau
from mathutils import Vector


def rounded(w, h, radius, steps=3):
    """Counterclockwise traversal of a rounded rectangle in its local plane."""
    for k, (sx, sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(steps+1):
            t=(k+j/steps)*pi/2
            yield sx*(w*.5-radius)+radius*cos(t), sy*(h*.5-radius)+radius*sin(t)


def tube(m, mat, path, r, sides=6, closed=False):
    """Parallel transport along a bend. Weld the last band of a closed tire."""
    path=list(map(Vector,path))
    rings=[]
    for i,point in enumerate(path):
        before=path[i-1] if i or closed else point
        after=path[(i+1)%len(path)] if closed or i+1<len(path) else point
        tangent=((point-before).normalized()+(after-point).normalized()).normalized()
        if i==0:
            # Closed loops are planar. Use the fixed plane normal to avoid twist.
            axis=tangent.cross(path[2]-point) if closed else tangent.orthogonal()
            if axis.length<.0001:
                axis=tangent.orthogonal()
        axis=(axis-tangent*axis.dot(tangent)).normalized()
        side=tangent.cross(axis)
        rings.append([point+r*(axis*cos(j*tau/sides)+side*sin(j*tau/sides)) for j in range(sides)])
    if not closed:
        m.loft(rings,mat)
        return
    base=len(m.verts)
    for ring in rings:
        m.verts.extend((x,-y,z) for x,y,z in ring)
    for i in range(len(rings)):
        a=base+i*sides
        b=base+(i+1)%len(rings)*sides
        for j in range(sides):
            k=(j+1)%sides
            m.faces.append((a+j,a+k,b+k,b+j))
            m.ids.append(mat)


def face(m, mat, x, z, profile):
    """Successive rounded shells in the XZ plane, from front to back."""
    m.loft([[(x+dx,y,z+dz) for dx,dz in rounded(w,h,r)] for y,w,h,r in profile],mat)


def rim(m, mat, x, y, z, radius, thickness, sides=28):
    tube(m,mat,[(x,y+radius*cos(a*tau/sides),z+radius*sin(a*tau/sides))
                for a in range(sides)],thickness,8,True)


def fixtures(Kit,palette):
    iron,brass,oak,enamel=[palette[k] for k in ('iron','brass','oak','enamel')]
    ivory=('Iron',(.79,.76,.62),76)
    zinc=('Iron',(.58,.65,.63),84)
    tar=('Plaster',(.022,.028,.03),55)
    leather=('Plaster',(.115,.24,.192),78)
    edging=('Plaster',(.26,.39,.306),67)
    oxblood=('Iron',(.48,.072,.044),89)
    walnut=('Wood',(.31,.185,.115),97)
    petrol=('Iron',(.095,.28,.265),85)
    amber=('Iron',(.93,.54,.11),72)
    fabric=('Plaster',(.72,.66,.49),43)
    glass=('Iron',(.075,.166,.146),118)

    # Analogue CRT. Set-back transformer, convex glass and front controls.
    m=Kit()
    for x in (-17,17):
        for y in (-13,13):
            m.bar(tar,(x,y,0),(x,y,2.4),2.1,10,2.5)
    face(m,iron,0,22,[(-12,45.1,39.6,2.1),(8,44,38,2.6),(14,33,30,3),(20,28,26,2.5)])
    face(m,ivory,0,22,[(-18.5,44.4,38.2,2.9),(-17.2,46,40,3),(-11.4,46,40,2.7)])
    face(m,tar,-.6,24.7,[(-19.1,40.4,30.1,4.1),(-18.2,41.4,31,3.8)])
    face(m,glass,-.6,24.7,[(-20.45,16,11,3.4),(-20.08,32,23,4.7),(-19.5,37.7,27.1,4.6),
                           (-18.8,38.8,28.6,4.1)])
    m.box(iron,(0,-18.54,6.35),(40,.55,4.6))
    for j in range(13):
        m.box(tar,(-18.25+j*.86,-18.91,6.36),(.44,.27,2.55))
    for x in (4,9,14):
        m.bar(tar,(x,-18.7,6.27),(x,-20.4,6.27),1.6,12,1.37)
        m.box(ivory,(x+.18,-20.46,7.01),(.32,.23,.95),0,-.26)
    m.box(oxblood,(18.25,-19.35,6.16),(2.5,1.25,2.72))
    m.box(amber,(-4,-18.98,6.32),(1.2,.39,1.12))
    for side in (-1,1):
        for k in range(9):
            y=-6+1.35*k
            m.box(tar,(side*(22.11-.0275*y),y,28),(.44,.62,14))
    for x in (-20,20):
        for z in (4.25,39.3):
            m.bar(zinc,(x,-18.32,z),(x,-18.67,z),.38,6)
    m.save('SM_CRT')

    # Swivelling wall bracket, weather hood, focus rings and hanging signal cable.
    m=Kit()
    m.box(enamel,(0,-1.05,0),(10,2.1,16),.65)
    for x in (-3.55,3.55):
        for z in (-6.2,6.2):
            m.bar(zinc,(x,-1.9,z),(x,-2.62,z),.57,6)
    tube(m,iron,[(0,-1.7,-3.5),(0,-22,-3.5),(0,-25,-2.5),(0,-26,.6),(0,-26,5)],2.05,10)
    m.bar(zinc,(-5,-26,5),(5,-26,5),2.95,12)
    start=len(m.verts)
    m.box(ivory,(0,-27,11.8),(15,26,13),1.3)
    m.box(iron,(0,-39.2,11.8),(13.8,3.8,11.7),.85)
    m.box(enamel,(0,-30.8,18.86),(18,34.4,1.3),.4)
    for side in (-1,1):
        m.box(enamel,(side*8.46,-30.55,17.1),(1.05,34,2.63))
        for j in range(6):
            m.box(tar,(side*7.54,-19.3-j*1.72,12),(.26,.82,4.82))
    for a,b,r,mat in [(40.1,42.2,4.75,zinc),(42.2,46.6,4.45,tar),(46.6,47.5,4.55,iron),
                       (47.5,48.5,3.8,tar),(48.5,48.85,3,glass),(48.85,48.93,2,tar)]:
        m.bar(mat,(0,-a,11.8),(0,-b,11.8),r,20)
    m.bar(oxblood,(5,-40.5,8),(5,-41.55,8),.54)
    # Tilt only the camera body downwards, with the bracket kept level.
    for i in range(start,len(m.verts)):
        x,y,z=m.verts[i]
        m.verts[i]=(x,26+(y-26)*cos(.38)+(z-5)*sin(.38),5-(y-26)*sin(.38)+(z-5)*cos(.38))
    tube(m,tar,[(4,-15,14),(4.5,-11,11),(4,-10,3),(4,-10,-6),(4,-7,-9),(4,-4,-8),(4,-1.5,-3)],.55)
    m.save('SM_CCTV')

    def drawer(model,x,y,z,width,height,finish):
        model.box(finish,(x,y,z),(width,2.1,height),.6)
        model.box(tar,(x,y-1.11,z+height*.14),(width*.48,.6,3.8))
        model.box(zinc,(x,y-2.03,z+height*.14+1.6),(width*.5,2.65,.88))
        model.box(ivory,(x-width*.37,y-1.17,z),(width*.14,.42,2))

    # Garage workbench. A vise, open spanners, hammer and hand saw hang on a slat wall.
    m=Kit()
    for x in (-86,86):
        for y in (-29,29):
            m.box(iron,(x,y,1.3),(8,8,2.6))
            m.box(petrol,(x,y,44),(5.5,5.5,85))
    m.box(walnut,(0,0,19),(167,61,4))
    m.box(petrol,(0,0,85),(178,65,6))
    for k in range(4):
        m.box(oak,(0,-27.75+k*18.5,89.5),(190,18.3,5),.72)
    for x in (-86,86):
        m.box(iron,(x,32.5,138.5),(5,5,93))
    for i in range(7):
        m.box(walnut,(0,32.25,99+i*12.7),(167,3.6,12.4))
    m.box(petrol,(0,27.8,182.4),(180,13,4))
    for z in (111,151):
        m.box(iron,(0,29.3,z),(165,3.8,4.5))
        for x in range(-72,73,18):
            m.bar(zinc,(x,30,z),(x,21,z),.87,8)
    m.box(iron,(48,2,52.1),(66,57,60))
    for i in range(3):
        drawer(m,48,-27,31.8+19.5*i,63.8,18.6,petrol)
    m.bar(enamel,(-81,23.5,20),(-20,23.5,84),2.3,6)
    # Freestanding screw clamp at the near corner of the bench.
    m.bar(iron,(-62,-20,92),(-62,-20,95),11.5,16)
    m.box(oxblood,(-62,-20,99),(27,12,8),1.2)
    for x in (-72,-52):
        m.box(oxblood,(x,-20,105),(6.7,14,15),1.6)
        m.box(zinc,(x,-20,112),(7,16,2),.63)
    m.bar(iron,(-82,-20,98.8),(-44,-20,98.8),1.6,10)
    m.bar(zinc,(-81,-25,92.8),(-81,-15,105.8),.9)
    for y,z in [(-25,92.8),(-15,105.8)]:
        m.bar(iron,(-82.3,y,z),(-79.7,y,z),1.45)
    # Tool silhouettes stand clear of the board for readable shadows.
    for j in range(4):
        x=-72+18*j
        foot=123+4*j
        m.bar(zinc,(x,24.5,foot),(x,24.5,150),1.62-j*.12,8,1.9)
        m.bar(iron,(x,24.5,foot-1),(x,24.5,foot+3),2.1,8)
        m.bar(zinc,(x-4.1,24.5,152),(x+4.1,24.5,152),2.48,8)
        for side in (-1,1):
            m.bar(zinc,(x+3.45*side,24.5,152.7),(x+4.82*side,24.5,158.4),1.99,7,1.24)
    m.bar(oak,(1,24,120),(1,24,156),1.81,10)
    m.box(iron,(1,24,155),(17,6.6,6),.83)
    m.bar(zinc,(-8.1,24,155),(-11.4,24,155),3.2,8)
    m.loft([[(x,y,z) for x,z in [(28,150),(77,155),(77,141),(28,146)]]
            for y in (22.5,23.1)],zinc)
    tube(m,oxblood,[(76,22.9,153),(84,22.9,153),(87,22.9,150),(87,22.9,143),
                     (84,22.9,140),(76,22.9,141),(76,22.9,153)],1.9)
    for j in range(6):
        x=-46+j*14
        m.bar(amber if j%2 else oxblood,(x,24,106),(x,24,117),1.74,9)
        m.bar(zinc,(x,24,96),(x,24,106),.6)
    m.box(petrol,(-13,23.7,108.7),(83,5.8,3.2))
    for x,mat,height in [(46,oxblood,18),(65,enamel,12),(78,iron,14)]:
        m.bar(mat,(x,9,92),(x,9,92+height),6,14)
        m.bar(zinc,(x,9,92+height),(x,9,93+height),6.26,14)
        m.bar(ivory,(x,9,95),(x,9,100),6.12,14)
    m.save('SM_Workbench')

    def caster(model,x,y,z):
        model.bar(tar,(x-2.4,y,4.35),(x+2.4,y,4.35),4.5,12)
        model.bar(zinc,(x-3.1,y,4.5),(x+3.1,y,4.5),2,12)
        for sign in (-1,1):
            model.box(iron,(x+sign*2.85,y,7.45),(.83,4.08,7.25))
        model.bar(zinc,(x,y,10),(x,y,z),2.5,8)

    # Mobile mechanic's chest. Five recessed pulls and a rubber-lined tool well.
    m=Kit()
    for x in (-31,31):
        for y in (-16,16): caster(m,x,y,13)
    m.box(tar,(0,0,14),(78,45,3.6),.7)
    m.box(oxblood,(0,0,48),(75,43.2,66),1.32)
    m.box(iron,(0,-21.6,47),(71,1.4,61))
    for i,(z,h) in enumerate(((24.5,14),(39.2,14),(51.8,10),(62.5,9.5),(72.6,9.5))):
        drawer(m,0,-22.6,z,68,h,oxblood)
    m.box(iron,(0,0,82.8),(77,45,4.8),.9)
    m.box(tar,(0,-.8,85.3),(70,39,.63))
    for s in (-1,1):
        m.box(oxblood,(s*37.5,0,85),(1.6,44,7.4))
        tube(m,zinc,[(s*35,-16,78),(s*41,-16,78),(s*43,-14,78),
                     (s*43,14,78),(s*41,16,78),(s*35,16,78)],1.12)
    m.box(oxblood,(0,20.8,86.2),(73.1,2,6))
    for j in range(5):
        m.bar(zinc,(-24+j*6,7,85.55),(-24+j*6,7,88.9+j*.63),1.65+j*.17,8)
    m.bar(oak,(4,2,87.6),(26,-14,87.6),1.5)
    m.bar(iron,(.5,-4,88.3),(9,9,88.3),2.8)
    m.save('SM_ToolCart')

    # Enamel mop pail with a wringer, wire bail, wet string mop and timber handle.
    m=Kit()
    def oval(rx,ry,z):
        return [(rx*cos(i*tau/24),ry*sin(i*tau/24),z) for i in range(24)]
    m.loft([oval(15.8,17,0),oval(16.7,17.9,2.3),oval(20.3,22,32),
            oval(19.2,20.8,32.7),oval(15.8,17.6,3)],enamel)
    tube(m,zinc,oval(20,21.8,32),1.03,7,True)
    m.loft([oval(17.2,18.75,16),oval(17.31,18.83,16.5)],glass)
    tube(m,iron,[(21*cos(pi*i/16),-3*sin(pi*i/16),26+22*sin(pi*i/16))
                 for i in range(17)],.65,7)
    m.bar(tar,(-5,-2.97,47.51),(5,-2.97,47.51),1.3)
    for s in (-1,1):
        m.bar(zinc,(s*18,0,26),(s*21.75,0,26),2,9)
        m.box(petrol,(s*12,6,36),(2.6,15,16))
    for i in range(9):
        x=-10+i*2.5
        m.bar(zinc,(x,11,45),(x,11,27),.8)
    m.bar(iron,(-14,12,45),(14,12,45),1.78)
    m.bar(zinc,(-14,.75,40.5),(14,.75,40.5),2.4)
    for i in range(14):
        a=tau*i/14
        tube(m,fabric,[(4*cos(a),6+4*sin(a),42),(6*cos(a),6+6*sin(a),37),
                       (9*cos(a),6+8*sin(a),31),(10*cos(a),6+8*sin(a),22+2*sin(3*a))],1.27,5)
    m.bar(petrol,(-.2,5.82,39),(.55,6.6,46),5.41,12,3.38)
    m.bar(oak,(.49,6.64,45),(13,20,147),1.47,10)
    m.bar(tar,(12,19,139),(13.8,20.9,154),1.8,10)
    m.save('SM_MopBucket')

    # A sagged three-seater in green leatherette. Separate cushions, edge piping,
    # button indentations and tapered feet read even from across the lounge.
    m=Kit()
    for x in (-91,91):
        for y in (-30,30):
            m.bar(walnut,(x*1.03,y*1.04,.59),(x,y,17),3.6,8,5.3)
            m.bar(brass,(x*1.03,y*1.04,0),(x*1.03,y*1.04,3.8),3.97,8)
    m.box(walnut,(0,0,14.7),(198,74,7),2)
    m.box(leather,(0,0,23),(202,80,13),4.4)
    m.box(leather,(0,32.5,53),(200,20,66),7)
    for s in (-1,1):
        m.box(leather,(s*95,-1.7,39),(19,79,43),6.5)
        m.box(edging,(s*95,-2.6,60),(21,80,10),4)
        tube(m,edging,[(s*95+dx,-41.43,40+dz) for dx,dz in rounded(11.9,30,4)],.55,5,True)
        for z in range(26,56,5):
            m.bar(brass,(s*95,-41,z),(s*95,-41.96,z),.7,8)
    for n,x in enumerate((-56,0,56)):
        seat=leather if n!=1 else ('Plaster',(.134,.246,.199),79)
        m.loft([[(x+i,y-8,z) for i,y in rounded(w,d,r)] for z,w,d,r in
                [(28,49,60,6),(31,54.4,65,6),(38,55.25,67,7),(43,53.5,64,7),
                 (44.5,46,57,9),(43.7,30,44,10)]],seat)
        tube(m,edging,[(x+i,y-8,39) for i,y in rounded(55,66.8,7)],.46,5,True)
        # Pad follows a shallow rake towards the back.
        start=len(m.verts)
        face(m,seat,x,65,[(10.2,36,23,9),(11.3,49,39,8),(14.6,54.7,46.6,7.3),
                          (22.5,55.3,48.8,6),(29,48,44,6)])
        tube(m,edging,[(x+i,15.2,65+z) for i,z in rounded(54.7,46.65,7.3)],.49,5,True)
        for k in (-1,1):
            m.bar(edging,(x+k*10,10.6,67),(x+k*10,9.43,67),1.23,9,.97)
        for idx in range(start,len(m.verts)):
            a,b,z=m.verts[idx]
            m.verts[idx]=(a,b-(z-65)*.164,z)
    m.save('SM_Sofa')

    m=Kit()
    m.box(walnut,(0,0,43.2),(113,53,4.7),1.4)
    m.box(oak,(0,0,45.55),(119,59,2.9),.84)
    for x in (-49.5,49.5):
        for y in (-21.5,21.5):
            for z0,z1,r0,r1,mat in [(0,3,2.3,2.6,brass),(3,12,2.55,3.5,walnut),
                                      (12,15,3.8,3.8,walnut),(15,29,3.36,2.38,oak),
                                      (29,34,2.9,3.86,walnut),(34,41.5,3.8,3.8,oak)]:
                m.bar(mat,(x,y,z0),(x,y,z1),r0,10,r1)
        m.box(walnut,(x,0,13.7),(4.5,43,3.8))
    for j in range(8):
        m.box(oak,(0,-17.5+5*j,14),(99,4.36,2.2),.59)
    for side in (-1,1):
        m.box(walnut,(0,side*21.5,38.5),(99,4.95,6.1))
        m.box(brass,(0,side*23.9,37.1),(89,.53,.9))
    m.save('SM_CoffeeTable')

    # Steel folding chair. Large tire, smaller push rim and alternating spokes
    # are independent surfaces. The seat and backrest are tensioned canvas.
    m=Kit()
    canvas=('Plaster',(.106,.133,.123),65)
    for d in (-1,1):
        wx=29*d
        rim(m,tar,wx,10,31.2,29.3,1.9,36)
        rim(m,zinc,wx,10,31.2,27.46,1.05,36)
        rim(m,zinc,d*33.5,10,31.2,24.3,.96,32)
        m.bar(iron,(22*d,10,31.2),(32*d,10,31.2),3.46,14)
        m.bar(zinc,(31*d,10,31.2),(33.7*d,10,31.2),2.2,10)
        for j in range(20):
            a=tau*j/20
            m.bar(zinc,((27+3*(j%2))*d,10,31.2),
                  (wx,10+27.27*cos(a),31.2+27.27*sin(a)),.26,5)
            if j%5==0:
                m.bar(iron,(wx,10+27.12*cos(a),31.2+27.12*sin(a)),
                      (d*33.5,10+24.3*cos(a),31.2+24.3*sin(a)),.76)
        # Rear uprights, handles, side rail, arm pads and folding feet.
        x=d*22.2
        tube(m,zinc,[(x,30.5,12.4),(x,24.1,14.9),(x,17.4,31),(x,17.4,48),
                     (x,22.9,88),(x,23.5,92),(x,26,94),(x,37,94)],1.39,8)
        m.bar(tar,(x,28,94),(x,42,94),2.05,10)
        tube(m,zinc,[(x,15,46.5),(x,-23,46.5),(x,-26,45.4),(x,-28,43),
                     (x,-28,19),(x,-27,16),(x,-24,14.9),(x,24,14.9)],1.35,8)
        tube(m,iron,[(x,-21,46.5),(x,-21,62),(x,-20,65),(x,-18,66),
                     (x,18.7,66)],1.25,8)
        m.box(tar,(x,-3,68.33),(6.1,42,4.42),1.46)
        m.box(enamel,(x,-2,56),(1.2,34.4,16),.5)
        m.bar(iron,(x,-15.5,44),(x,-15.5,55),1.02)
        m.bar(tar,(x,-15.5,53.75),(x,-15.5,60),1.53)
        tube(m,zinc,[(x,-23,46.45),(x,-30,45),(x,-34,41),(x,-43.1,11),
                     (x,-44,10),(x-14*d,-44,10)],1.5,8)
        m.box(iron,(d*12.18,-46,10.95),(19,15,1.95),.58)
        for j in range(4):
            m.box(zinc,(d*12.18,-51.55+j*3.47,12.06),(16.6,.68,.32))
        m.bar(enamel,(x,-28,13),(x,-28,21),2.82,10)
        for side in (-1,1):
            m.bar(zinc,(x+side*2.7,-28,14.5),(x+side*2.7,-25,7.5),1.08)
        m.bar(tar,(x-2.1,-25,7.5),(x+2.1,-25,7.5),7.5,16)
        m.bar(zinc,(x-3.1,-25,7.5),(x+3.1,-25,7.5),3.4,14)
        m.bar(zinc,(x,-4+d,14.9),(-x,-4+d,46.5),1.18,7)
    m.bar(iron,(0,-7,30.7),(0,-1.3,30.7),1.96)
    spans=[-22.1+i*44.2/12 for i in range(13)]
    m.loft([[(x,y,46.8-3.5*(1-(x/22.1)**2)+dz)
             for y,dz in [(-23,0),(17,0),(17,1.25),(-23,1.25)]] for x in spans],canvas)
    m.loft([[(x,17.4+.137*(z-48)+3.6*(1-(x/22.1)**2)+dy,z)
             for z,dy in [(48,0),(86,0),(86,1.12),(48,1.12)]] for x in spans],canvas)
    for d in (-1,1):
        for z in (51,61,72,83):
            y=17.4+.137*(z-48)
            m.bar(zinc,(d*21.5,y-1.42,z),(d*21.5,y+.66,z),.666,8)
    m.save('SM_Wheelchair')
