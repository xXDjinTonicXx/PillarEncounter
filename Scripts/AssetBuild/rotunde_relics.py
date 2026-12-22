"""Hand-modelled props for the upper ward and cellar. Blender 5, centimetres.
Front is local -Y. The pivots sit on the desk, shelf or ground beneath each prop.
"""
import sys
from pathlib import Path
from math import cos,sin,pi,tau,sqrt,exp,copysign
import bpy
import bmesh
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from rotunde_bath import hoop
from create_rotunde import Kit,brass,iron,black,maroon,rust,enamel,slate

ivory=('Enamel',(.82,.73,.54),34)
tooth=('Enamel',(.93,.87,.73),22)
aged=('Enamel',(.54,.46,.32),35)
dark=('Iron',(.008,.006,.005),23)
paper=('Paper',(.91,.76,.49),47)
amber=('Iron',(.58,.14,.026),20)
wax=('Enamel',(.74,.67,.46),25)
gilt=('Iron',(.996,.81,.39),39)
cover=('Cloth',(.25,.035,.021),20)
brown=('Cloth',(.28,.11,.04),35)
jade=('Cloth',(.024,.146,.132),25)
ink=('Iron',(.024,.031,.036),16)
red=('Iron',(.68,.045,.02),22)


def rot(m,start,angle,x=0,y=0,z=0):
    for i in range(start,len(m.verts)):
        u,v,w=m.verts[i]
        m.verts[i]=(x+u*cos(angle)+v*sin(angle),-y-u*sin(angle)+v*cos(angle),w+z)


def ell(x,y,rx,ry,z,n=24,p=1):
    def power(u):return copysign(abs(u)**p,u)
    return [(x+rx*power(cos(tau*i/n)),y+ry*power(sin(tau*i/n)),z) for i in range(n)]


def lathe(m,mat,x,y,profile,n=20):
    m.loft([ell(x,y,r,r,z,n) for z,r in profile],mat)


def bulb(m,mat,x,y,z,w,d,h,n=12):
    m.loft([ell(x,y,w*cos(t),d*cos(t),z+h*sin(t),n) for t in (-1.46,-1.03,-.57,0,.57,1.03,1.46)],mat)


def tube(m,mat,curve,axis,n=9):
    points=[Vector(row[:3]) for row in curve]
    rings=[]
    for i,a in enumerate(points):
        tangent=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        u=tangent.cross(Vector(axis)).normalized()
        v=u.cross(tangent)
        rings.append([a+(u*cos(tau*j/n)+v*sin(tau*j/n))*curve[i][3] for j in range(n)])
    m.loft(rings,mat)


def skull():
    m=Kit()
    # Transverse cranial contours from the maxilla to the parietal vault.
    p=[(4.44,2.9,-9.6,-4.9),(5.5,3.8,-9.91,-2.5),(6.1,4.2,-9.45,3.5),
       (6.6,4.55,-9.1,6.65),(7.5,5.1,-8.6,8.7),(8.2,6.35,-8.42,9.33),
       (9.1,7.3,-8.93,9.99),(10.2,7.19,-9.16,10.5),(11.3,6.81,-9.1,10.84),
       (12.45,6.87,-9.03,10.9),(13.1,7.1,-9.17,10.88),(13.83,7.3,-9.4,10.71),
       (14.3,7.55,-9.23,10.41),(15.1,7.74,-8.7,10.08),(16.4,7.74,-8.17,9.42),
       (17.7,7.29,-7.53,8.61),(18.7,6.72,-6.78,7.58),(19.8,5.65,-5.7,6.15),
       (20.7,4.04,-4.01,4.9),(21.31,2.5,-2.45,3.24),(21.59,.78,-.31,1.4)]
    m.loft([ell(0,(lo+hi)*.5,w,(hi-lo)*.5,z,36,.69 if z<14 else .89) for z,w,lo,hi in p],ivory)
    def obj(part,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(part.verts,[],part.faces)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        o=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(o)
        return o

    cranium=obj(m,'Vault')
    cuts=Kit()
    for side in (-1,1):
        # The two tilted sockets narrow towards the optic canals.
        rings=[]
        for y,w,h in [(-11.2,2.31,2.19),(-8.9,2.59,2.36),(-7.55,2.73,2.51),(-5,2.44,2.2),(-3.2,1.56,1.36),(-2.44,.38,.48)]:
            rings.append([(side*(3.52+u),y,10.97+v+u*.098) for u,v,_ in ell(0,0,w,h,0,20,.81)])
        cuts.loft(rings,dark)
    cuts.loft([ell(0,-8.2,w,d,z,18,.72) for z,w,d in [(6.33,.75,2.6),(6.63,1.25,2.8),
             (7.4,1.14,3.),(8.63,.67,2.88),(9.82,.33,1.94),(10.12,.15,1.43)]],dark)
    cutters=obj(cuts,'Orbits')
    cranium.data.materials.append(bpy.data.materials.new('outer'))
    cranium.data.materials.append(bpy.data.materials.new('inner'))
    cutters.data.materials.append(cranium.data.materials[0])
    cutters.data.materials.append(cranium.data.materials[1])
    for f in cutters.data.polygons:f.material_index=1
    modifier=cranium.modifiers.new('Orbital cavities','BOOLEAN')
    modifier.operation='DIFFERENCE'
    modifier.solver='EXACT'
    modifier.object=cutters
    bpy.context.view_layer.objects.active=cranium
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    m.verts=[tuple(v.co) for v in cranium.data.vertices]
    m.faces=[tuple(f.vertices) for f in cranium.data.polygons]
    m.ids=[(dark if f.center.y<7.8 else aged) if f.material_index else ivory for f in cranium.data.polygons]
    bpy.data.batch_remove(ids=[cranium,cutters])
    # Bilateral arches, mandible, teeth and nasal septum.
    m.bar(aged,(0,-8.63,6.48),(0,-8.47,7.25),.19,7,.055)
    bulb(m,dark,0,-7.16,3.98,3.12,2.28,1.87)
    for side in (-1,1):
        tube(m,ivory,[(side*x,y,z,r) for x,y,z,r in [(4.42,-7.19,7.7,.74),
             (6.45,-6.22,8.72,1.21),(7.27,-4.57,8.82,.84),(7.36,-2.3,8.63,.64),
             (6.66,-.2,8.9,.78),(5.9,1.21,9.55,.97)]],(0,0,1))
    jaw=[(-5.83,-.18,7.31,.91),(-5.59,-1,4.9,.98),(-5.42,-1.51,2.65,1.04),
        (-4.65,-4.1,1.8,1.),(-3.64,-7.2,1.46,.96),(-2.19,-8.87,1.3,1.12),(0,-9.28,1.21,1.23)]
    tube(m,ivory,jaw+[(-x,y,z,r) for x,y,z,r in jaw[:-1][::-1]],(1,0,1),12)
    for i in range(-6,6):
        a=(i+.5)*.216
        if i not in (-5,3):
            bulb(m,tooth,3.76*sin(a),-5.22-4.47*cos(a),4.25+.11*cos(i),.424,.56,.67,8)
        if i not in (-4,4):
            bulb(m,ivory,3.46*sin(a),-5.11-4.19*cos(a),2.73+.065*cos(i),.414,.48,.74,8)
    m.save('SM_Vess_Schaedel')


def remains():
    m=Kit()
    # Paired femora, crossed tibia, loose rib cage and vertebral processes.
    def femur(x,y,angle,z,l,mat):
        start=len(m.verts)
        tube(m,mat,[(u*l,t,z+h,r) for u,t,h,r in [(-.48,0,.18,2.2),(-.415,-.29,.16,2.1),
            (-.31,-.42,.09,1.36),(-.12,-.54,-.34,1.19),(.17,.18,-.56,1.31),
            (.31,.43,-.25,1.42),(.42,.91,.01,2.26),(.46,.93,.1,2.33)]],(0,1,0))
        for s in (-1,1):bulb(m,mat,-.47*l,s*1.52,z,2.29,1.87,2.42)
        m.bar(mat,(.42*l,0,z),(.47*l,-3.65,z+.26),1.52,10,1.21)
        bulb(m,mat,.47*l,-3.6,z+.21,2.03,2.04,2.13)
        bulb(m,mat,.445*l,2.07,z+.13,1.7,1.54,1.9)
        rot(m,start,angle,x,y)
    femur(-10,-13,.31,2.42,44,ivory)
    femur(-17,5,-1.04,6.54,39,aged)
    femur(-5,12,.87,2.44,37,ivory)
    for i in range(6):
        start=len(m.verts)
        rx,ry=7+i*.42,9.4+i*.44
        curve=[]
        for j in range(19):
            a=-1.52+j*.239
            curve.append((rx*cos(a),ry*sin(a),1.16+.94*cos(a)+.21*i,.39+.41*(j/18)**3))
        tube(m,ivory if i%2 else aged,curve,(0,0,1))
        bulb(m,ivory,*curve[-1][:3],1.22,1.,.98,8)
        rot(m,start,-.18-.08*i,12+2.67*i,-9+3.16*i)
    for i in range(5):
        x,y=15+3.1*i,21-2.57*i
        lathe(m,aged,x,y,[(0,1.33),(.37,1.62),(1.6,1.29),(2.3,1.57)],9)
        m.bar(ivory,(x,y-.88,1.12),(x-2.6,y-3.71,1.3),.87,8,.35)
    m.save('SM_Vess_Gebeine')

def seal(m,x,y,z,r,metal):
    # Embossed five-pointed star inside two round gilt fillets.
    def key(a,rad,h):return x+rad*sin(a),y+rad*cos(a),z+h
    for radius,thickness in [(r,.021*r),(.932*r,.009*r)]:
        hoop(m,metal,[[key(tau*i/48,radius+thickness*cos(j*pi/3),thickness*(.5+sin(j*pi/3))) for j in range(6)] for i in range(48)])
    for i in range(5):
        h=.013*r+i*r*.0035
        a=i*tau/5
        m.bar(metal,key(a,r*.96,h),key(a+2*tau/5,r*.96,h),r*.033,9)
        bulb(m,metal,*key(a,r*.965,h),r*.047,r*.047,r*.043,8)


def book(m,x,y,z,a,w,d,h,colour,sigil):
    start=len(m.verts)
    for u in (.34,h-.34):m.box(colour,(0,0,u),(w,d,.68),.2)
    m.box(paper,(.41,0,h*.5),(w-2.27,d-1.11,h-1.36),.5)
    for j in range(1,6):
        m.box(aged,(.28,-d*.5+.54,.71+(h-1.41)*j/6),(w-3,.12,.08))
    # A rounded spine, raised sewing cords, corner plates and a ribbon.
    def spine(centre,width,extra,mat):
        m.loft([[(-w*.5+.35+(1.58+extra)*cos(tau*i/14),v,h*.5+(h*.49+extra)*sin(tau*i/14))
                 for i in range(14)] for v in (centre-width/2,centre+width/2)],mat)
    spine(0,d-.14,0,colour)
    for k in (-.43,-.29,.29,.43):spine(k*d,.51,.095,gilt)
    for side in (-1,1):
        m.bar(gilt,(side*(w*.5-2),-d*.5+1.6,h),(side*(w*.5-2),d*.5-1.6,h),.11)
        m.bar(gilt,(-w*.5+2,side*(d*.5-1.6),h+.04),(w*.5-2,side*(d*.5-1.6),h+.04),.12)
        for t in (-1,1):
            u,v=side*(w*.5-1.51),t*(d*.5-1.5)
            m.box(brass,(u,v,h+.045),(2.93,2.88,.17))
            bulb(m,gilt,u,v,h+.15,.39,.39,.18,8)
    m.box(red,(-w*.21,-d*.5-.76,h*.5+1),(1.72,3.8,.11))
    if sigil:
        seal(m,.23,0,h+.029,w*.368,gilt)
        for k in (-1,1):
            m.bar(gilt,(-4,k*d*.374,h+.04),(4,k*d*.374,h+.04),.15)
    rot(m,start,a,x,y,z)


def books():
    m=Kit()
    book(m,0,0,0,0,24,31,6.42,cover,True)
    m.save('SM_Vess_Grimorium')
    m=Kit()
    book(m,0,0,0,-.091,28,34.4,6.12,brown,False)
    book(m,.61,-.3,6.12,.06,25,32,5.51,jade,False)
    book(m,-.37,.1,11.63,.19,24,30.5,6.38,cover,True)
    m.save('SM_Vess_Buecher')


def records():
    m=Kit()
    m.box(brown,(0,0,.24),(24.5,33,.48))
    m.box(paper,(.19,-.17,1.67),(23.43,32,2.86),.14)
    for i in range(4):
        m.box(aged if i%2 else paper,(11.43,-12+6.78*i,1.07+i*.48),(2.86,5.22,.13))
    m.box(brown,(0,0,3.23),(24.5,33,.44))
    m.box(iron,(-11.86,0,1.84),(1.11,33.13,3.44),.33)
    m.box(paper,(.94,-.25,3.49),(18.6,23.2,.12))
    m.box(red,(-5.1,7,3.6),(1.25,5.23,.12))
    m.box(red,(-5.1,7,3.74),(5.23,1.25,.12))
    for j in range(3):m.box(ink,(3.94,8.52-j*1.12,3.55),(9.42-j*1.36,.41,.068))
    for j in range(8):
        m.box(iron,(.96,2.9-j*1.4,3.56),(16.52,.092,.057))
        m.box(ink,(-4.76,3.34-j*1.4,3.573),(3.25,.31,.05))
    m.box(maroon,(6.14,-9.76,3.57),(5.73,2.15,.079))
    for i in range(3):m.box(paper,(4.44+i*1.33,-9.76,3.618),(.61,1.23,.051))
    for y in (-10,10):m.bar(brass,(-11.82,y,3.38),(-11.82,y,3.77),.43,10)
    m.save('SM_Vess_Akte')


def ritual():
    m=Kit()
    lathe(m,brass,0,0,[(0,6.7),(.35,6.96),(.91,6.96),(1.35,5.86),(2,5.56),(2.31,4),
                    (4.72,1.92),(5.7,1.54),(6.33,1.56),(7.13,2.73),(8,2.93),(8.88,2.17),(9.44,1.63),
                    (11.83,1.43),(12.47,2.41),(13.28,3.85),(14.51,5),(16.71,6.34),(19.87,6.87),
                    (23.12,7.36),(23.58,7.51),(23.79,7.34),(23.77,6.96),(19.8,6.55),
                    (17.05,5.95),(14.73,4.75),(13.94,3.79),(13.72,.46)],28)
    for z,r,h in [(1.45,5.83,.24),(5.82,1.8,.36),(7.57,3.09,.39),(9.63,1.88,.36),(12.5,2.72,.36)]:
        m.bar(gilt,(0,0,z),(0,0,z+h),r,18)
    for i in range(12):
        a=tau*i/12
        bulb(m,red,6.87*cos(a),6.87*sin(a),20.01,.31,.31,.57,8)
        m.bar(gilt,(3.74*cos(a),3.74*sin(a),13),(6.72*cos(a),6.72*sin(a),18.9),.29,7,.13)
    m.save('SM_Vess_Kelch')
    m=Kit()
    for i,(x,y,h) in enumerate([(-7.,-4.,20.),(6.7,-4.9,14.),(.2,5.1,31.4)]):
        lathe(m,brass,x,y,[(0,5),(.47,5.31),(.78,5),(1.04,3.11),(2.34,2.26),(3,3.04)],16)
        lathe(m,wax,x,y,[(2.96,2.8),(h-1.45,2.71),(h-.77,2.86),(h,2.71),(h-.83,1.34)],16)
        m.bar(black,(x,y,h-.92),(x-.24,y+.19,h+.48),.17)
        for j in range(5):
            a=tau*(j+.41*i)/5
            px,py=x+2.67*cos(a),y+2.67*sin(a)
            low=h-3-.77*((i+3*j)%7)
            m.bar(wax,(px,py,low),(px,py,h-.77),.26,7,.47)
            bulb(m,wax,px,py,low,.34,.34,.49,8)
    m.save('SM_Vess_Kerzen')


def supplies():
    m=Kit()
    for i,(x,y,h,r,mat) in enumerate([(-9,5,21.5,4.05,amber),(1,4,19.5,3.94,jade),(10,5,17.1,3.8,amber),
                                      (-11,-4.7,11,3.37,amber),(-3,-5,13,3.15,amber),(7,-4.9,13.7,4.24,enamel)]):
        lathe(m,mat,x,y,[(0,.9*r),(.41,r),(.69*h,r),(.73*h,.93*r),(.79*h,.49*r),
                   (.83*h,.394*r),(.86*h,.394*r),(.87*h,.47*r),(.91*h,.47*r)],15)
        lathe(m,iron,x,y,[(.905*h,r*.51),(.98*h,r*.51),(h,r*.44)],16)
        m.bar(paper,(x,y,h*.22),(x,y,h*.62),r+.052,18)
        for j in range(3):m.box(ink,(x,y-r-.071,h*(.34+.084*j)),(r*.89,.11,.235))
        m.box(red,(x,y-r-.109,h*.56),(r*.68,.09,.43))
    m.save('SM_Vess_Arznei')
    m=Kit()
    for i,(x,y,z) in enumerate([(-11.1,-5.5,0),(0,-5.5,0),(11.1,-5.5,0),(-11.1,5.51,0),(0,5.51,0),(11.1,5.51,0),(-5.65,0,12.7),(5.65,0,12.7)]):
        lathe(m,iron,x,y,[(z,5.26),(z+.38,5.26),(z+.54,4.95),(z+12.15,4.95),
             (z+12.36,5.26),(z+12.7,5.26),(z+12.7,4.93),(z+12.4,4.79)],18)
        m.bar((red,paper,jade,amber)[i%4],(x,y,z+1.41),(x,y,z+11.31),5.04,18)
        m.bar(paper if i%4!=1 else red,(x,y,z+4.41),(x,y,z+7.61),5.1,18)
        for j in range(4):m.box(ink,(x-.24,y-5.12,z+5.23+.46*j),(4.57-.42*j,.13,.21))
    m.save('SM_Vess_Konserven')


if __name__=='__main__':
    skull()
    remains()
    books()
    records()
    ritual()
    supplies()
