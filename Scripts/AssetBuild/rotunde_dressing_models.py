"""Blender 5. Metric clinic props, front local -Y. No materials added to shared packages."""
from math import sin, cos, pi, tau
from random import Random
from pathlib import Path
import sys
import bpy
import bmesh

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit, iron, black, rust, brass, oak, enamel, maroon, chalk, green, slate

shell=('Enamel',(.87,.86,.72),104)
rubber=('Iron',(.068,.056,.055),30)
zinc=('Iron',(.74,.76,.72),123)
oxide=('Iron',(.56,.17,.064),45)
copper=('Iron',(.59,.38,.16),62)
tin=('Iron',(.14,.28,.245),94)
chlorine=('Cloth',(.25,.42,.33),72)
linen=('Cloth',(.91,.82,.62),78)
leather=('Cloth',(.29,.145,.089),62)
burgundy=('Cloth',(.37,.078,.062),68)
paper=('Paper',(.91,.83,.62),38)
coal=('Paper',(.085,.075,.062),47)
pale=('Paper',(.99,.97,.87),52)
grit=('Stone',(.78,.76,.66),76)


def save(m,key):
    assert all(v[0] in ('Paper','Stone','Cloth','Iron','Wood','Enamel','Plaster') for v in m.ids), key
    m.save('SM_Klinik_'+key)


def sculta(source,key):
    palette=dict(chrome=zinc,green=tin,rubber=rubber,ivory=shell,glass=('Enamel',(.22,.38,.28),21),rust=oxide)
    bpy.context.scene.unit_settings.scale_length=1.
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    stand=Kit()
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH':continue
        mesh=ob.data
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1.e-7)
        bm.to_mesh(mesh)
        bm.free()
        start=len(stand.verts)
        for v in mesh.vertices:
            x,y,z=(ob.matrix_world @ v.co)*100
            stand.verts.append((-x,-y,z))
        for f in mesh.polygons:
            stand.faces.append(tuple(start+i for i in f.vertices))
            stand.ids.append(palette[mesh.materials[f.material_index].name.split('.')[0]])
        bpy.data.objects.remove(ob,do_unlink=True)
    height=max(v[2] for v in stand.verts)-min(v[2] for v in stand.verts)
    print('Bounds',key,height,[(min(seq),max(seq)) for seq in zip(*stand.verts)])
    assert abs(height-{'Infusion':201.3,'Sehtest':109.}[key])<2.
    save(stand,key)


def tube(m,mat,points,r,n=7):
    for a,b in zip(points,points[1:]):m.bar(mat,a,b,r,n)


def caster(m,x,y):
    m.bar(rubber,(x-1.6,y,4.01),(x+1.6,y,4.01),4,14)
    m.bar(zinc,(x-1.9,y,4.01),(x+1.9,y,4.01),2.16,10)
    m.box(tin,(x+1.98,y,7),(1,3.8,7.3),.4)
    m.bar(zinc,(x,y,8.2),(x,y,12),2.6,10)


def blind():
    # Corrugated surgical privacy screen. Physical folds and irregular sag at hem.
    for condition,color in enumerate((chlorine,linen)):
        m=Kit()
        for x in (-81,81):
            for y in (-20,20):caster(m,x,y)
            m.bar(tin,(x,-22,12),(x,22,12),2.7,10)
            m.bar(zinc,(x,0,13),(x,0,193.5),1.7,10)
            m.bar(tin,(x,0,12),(x,0,41),2.15,10)
            m.bar(tin,(x,0,188),(x,0,194),2.33,10)
        m.bar(tin,(-80,0,192),(80,0,192),1.8,10)
        m.bar(tin,(-80,0,29),(80,0,29),1.45,10)
        for j in range(13):
            x=-72+12*j
            tube(m,brass,[(x,-2,179),(x,-3.5,194),(x,0,196),(x,3.5,194),(x,2,179)],.55)
        def ring(i):
            t=i/96
            x=-75+t*150
            a=pi*.25*i
            def pos(h,d):
                sway=h*(2.5*sin(5*t)+condition*17*t*t+4*sin(11*t))
                y=(2.7+.62*cos(t*7)) * cos(a+.23*sin(h*12+t*19))+d+2.6*h*sin(5*t)
                z=182-.72*sin(a)-h*(158+2*sin(17*t)+5*sin(t*4)+condition*8*sin(t*31))
                return (x-sway,y,z)
            levels=(0,.06,.27,.54,.79,1)
            return [pos(h,-.23) for h in levels]+[pos(h,.23) for h in reversed(levels)]
        m.loft([ring(i) for i in range(97)],color)
        save(m,'Stellwand'+('Natur' if condition else 'Gruen'))


def laundry():
    m=Kit()
    for x in (-36,36):
        for y in (-22,22):
            caster(m,x,y)
            m.bar(tin,(x,y,10),(x,y,93),1.5,10)
        m.bar(tin,(x,-22,13),(x,22,13),1.32,10)
        tube(m,tin,[(x,-22,89),(x,-21,95),(x,-18,98),(x,18,98),(x,21,95),(x,22,89)],1.9)
    for y in (-22,22):
        for z in (13,89):
            m.bar(tin,(-36,y,z),(36,y,z),1.45,10)
    loops=[]
    for z,x,y in [(14,25,17),(17,31,20),(35,34,22),(72,32,20),(88,35,22)]:
        def signed(c):return abs(c)**.33*(1 if c>0 else -1)
        loops.append([(x*signed(cos(a))+.86*sin(13*a),y*signed(sin(a))+.67*sin(19*a),z+sin(7*a)) for a in [tau*i/48 for i in range(48)]])
    m.loft(loops,linen)
    for i in range(4):
        z=89+5*i
        m.box(chlorine if i%2==0 else linen,(6*sin(i*8),cos(i*4),z),(56-3*i,35,7),2.77,.061*sin(i+1))
    # A sheet spilling over the front lip.
    def fold(x):
        d=1.6*sin(.56*x)
        z=2*sin(x*.32)
        path=[(12,111+d),(-18,112+d),(-24,108+d),(-27+d,98),(-26+d,82),(-29+d,59+z)]
        return [(x,y,h) for y,h in path]+[(x,y+.56,h-.58) for y,h in reversed(path)]
    m.loft([fold(i) for i in range(-23,12)],linen)
    save(m,'Waeschewagen')


def suitcase():
    for k,cloth in enumerate((leather,chlorine)):
        m=Kit()
        for z,h in ((9,18),(22.55,9)):
            m.box(cloth,(0,0,z),(65,40,h),3.1)
        m.box(rubber,(0,0,18.1),(64.8,39.6,1),.43)
        for x in (-21,21):
            m.box(rubber,(x,0,13.65),(4.5,40.5,27.15),1)
            m.box(brass,(x,-20.4,18),(5.4,1.1,6),.5)
            m.box(iron,(x,-21.2,17.4),(3.3,1,2.1))
            for z in (13,23):m.bar(zinc,(x,-20.4,z),(x,-20.7,z),.44,6)
        for x in (-8,8):
            m.box(brass,(x,-20.4,13),(3,2,4.6))
        tube(m,rubber,[(-8,-20,13),(-7,-25,13),(-5,-27,13),(5,-27,13),(7,-25,13),(8,-20,13)],1.17)
        m.box(paper,(8,-20.17,8.2),(6,.5,7.8),.1,-.28)
        m.box(maroon,(8,-20.5,8.2),(5,.33,1.9),.1,-.28)
        save(m,'Koffer'+('Gruen' if k else 'Leder'))


def baggage():
    m=Kit()
    for x in (-42,42):
        for y in (-28,28):caster(m,x,y)
        tube(m,iron,[(x,-28,11),(x,-28,97),(x,-22,104),(x,22,104),(x,28,97),(x,28,11)],1.8,9)
        for z in (24,48,76):
            m.bar(iron,(x,-28,z),(x,28,z),1.35)
    for y in (-28,28):
        for z in (16,47): m.bar(iron,(-42,y,z),(42,y,z),1.46,10)
    for x in range(-36,37,12):
        m.box(oak,(x,0,17.8),(11.3,57,3.5),.71)
    save(m,'Gepaeckwagen')


def board():
    m=Kit()
    m.box(oak,(0,0,0),(154,5.3,99),1.2)
    m.box(leather,(0,-2.61,0),(146,.95,91))
    m.box(tin,(0,-3.31,36),(143,.96,14))
    m.box(shell,(-61,-3.86,36),(2,.34,9))
    m.box(shell,(-61,-3.91,36),(9,.36,2))
    rng=Random(316)
    for i,(x,z) in enumerate([(-54,5),(-22,8),(10,6),(44,7),(-45,-25),(-10,-23),(25,-23),(51,-27)]):
        a=rng.uniform(-.18,.18)
        def mark(dx,dz,d,w,h,mat):
            m.box(mat,(x+dx*cos(a)-dz*sin(a),-3.54-i*.082-d,z+dz*cos(a)+dx*sin(a)),(w,.28,h),0,a)
        mark(0,0,.0,22.5,27.7,paper if i%2 else pale)
        mark(0,9,.21,17,2,maroon if i%2 else tin)
        for r in range(7):
            w=rng.uniform(8,18)
            mark(w*.5-9,5.8-r*2.7,.26,w,.43,coal)
        if i%3==0:mark(5.5,-8.4,.51,5,4,oxide)
        m.bar(oxide if i%3 else tin,(x,-3.3,z+12),(x,-5,z+12),.86,8)
    save(m,'Diensttafel')


def utility():
    # Painted mains under the ceiling and hanging loops of old wiring.
    m=Kit()
    for y,r,mat in [(-14,6,tin),(6,8,rust),(21,3.8,zinc)]:
        m.bar(mat,(-198,y,0),(198,y,0),r,12)
        for x in (-155,155):
            m.bar(iron,(x-4,y,0),(x+4,y,0),r+1.7,12)
    for x in (-155,155):
        m.box(iron,(x,2,-11),(6,55,4))
        for y in (-24,28):m.bar(iron,(x,y,-15),(x,y,33.5),1.1,8)
    save(m,'Leitung')
    m=Kit()
    for i in range(4):
        pts=[]
        for j in range(29):
            t=j/28
            pts.append(((t-.5)*208,5*i-7.5+sin(9*t+i)*2,-(46+i*10)*sin(t*pi)+3*cos(5*t+i)-3))
        tube(m,rubber if i!=1 else oxide,pts,.67 if i!=2 else 1.07,6)
    for x in (-104,104):
        m.box(iron,(x,0,-1.7),(10,23,11),.73)
    save(m,'Kabel')
    m=Kit()
    m.bar(tin,(0,0,-110),(0,0,110),5.7,16)
    for z in (-85,4,80):
        m.bar(iron,(0,0,z-4),(0,0,z+4),7.6,14)
        m.bar(rust,(0,5,z),(0,21,z),4.63,10)
    m.bar(copper,(0,-19,4),(0,-2,4),2.31,10)
    m.bar(oxide,(0,-23,4),(0,-16,4),4.55,12)
    tube(m,oxide,[(21*cos(i*tau/24),-21,4+21*sin(i*tau/24)) for i in range(25)],2.14,8)
    for i in range(5):m.bar(oxide,(0,-21,4),(21*cos(i*tau/5),-21,4+21*sin(i*tau/5)),1.44,8)
    save(m,'Absperrventil')


def plaster():
    m=Kit()
    rng=Random(39)
    for i in range(65):
        x=rng.uniform(-102,102)
        y=rng.triangular(-38,38,10)
        r=1+9*rng.random()**3
        z=rng.uniform(.1,.6)
        ang=rng.random()*tau
        corners=[(x+r*rng.uniform(.7,1.25)*cos(ang+j*1.257),y+r*rng.uniform(.45,.83)*sin(ang+j*1.257)) for j in range(5)]
        m.loft([[(a,b,z+.03*(a-x)) for a,b in corners],[(x+(a-x)*.88,y+(b-y)*.88,z+.21+r*.14+.06*(b-y)) for a,b in corners]],rng.choice([grit,grit,chalk,green,slate]))
    save(m,'Putzbruch')


def sleepers():
    # Rolled and folded hospital blankets, burgundy binding on the wool.
    m=Kit()
    for i in range(3):
        m.box(chlorine if i==0 else linen,(sin(i)*3,i*1.29,4.62+i*7.26),(69,51,8),2.1,.018*cos(i))
    m.bar(chlorine,(-29,4,32.2),(29,4,32.2),11.1,23)
    for x in (-20,20):m.bar(burgundy,(x-1.9,4,32.2),(x+1.9,4,32.2),11.35,23)
    for x in (-29,29):
        m.bar(linen,(x-.3,4,32.2),(x+.3,4,32.2),9,22)
        m.bar(chlorine,(x-.47,4,32.2),(x+.47,4,32.2),7.6,22)
        m.bar(linen,(x-.66,4,32.2),(x+.66,4,32.2),3.3,22)
    save(m,'Wolldecken')


def pennant():
    # Suspended institutional banner, stitched edging and a brass medallion.
    m=Kit()
    m.bar(copper,(-97,0,0),(97,0,0),3.12,18)
    for s in (-1,1):
        m.bar(brass,(s*95,0,0),(s*103,0,0),5.4,14,1.14)
        m.bar(iron,(s*77,0,0),(s*77,0,37),1.1,10)
        m.bar(iron,(s*77,0,34),(s*77,20,34),1.8,9)
    rng=Random(601)
    points=[]
    for j in range(65):
        x=-77+154*j/64
        a=j*tau/8
        torn=rng.uniform(-6,4)
        if j in (1,5,51,55,56):torn+=rng.uniform(14,32)
        h=242-(abs(x)*.64)+torn
        points.append([(x+.0004*z*sin(j*.1),3*cos(a+.002*z)+sin(.045*z+a*.7),-z)
                       for z in [2,17,45,75,105,141,171,h]])
    for start,end,color in [(0,2,copper),(2,62,burgundy),(62,64,copper)]:
        m.loft([row+[(x,y+1,z) for x,y,z in reversed(row)] for row in points[start:end+1]],color)
    tube(m,brass,[(52*cos(i*tau/44),-5.7,-95+52*sin(i*tau/44)) for i in range(45)],1.26,7)
    for z in (-22,-168):m.bar(brass,(0,-5.7,z-6),(0,-5.7,z+6),3.1)
    # Interlocking lozenges framing the clinic crest.
    for sign in (-1,1):
        tube(m,copper,[(0,-5.5,-25),(62*sign,-5.5,-95),(0,-5.5,-165)],1.45)
    m.box(shell,(0,-3.19,-95),(19,7,72),1.5)
    m.box(shell,(0,-3.36,-95),(71.8,7.2,19),1.6)
    save(m,'Banner')


def floorwire():
    m=Kit()
    path=[(t*272,28*sin(7*t)+11*sin(t*12),1.18+.17*sin(17*t)) for t in (j/40 for j in range(41))]
    tube(m,rubber,path,1,7)
    for x,y,z in (path[0],path[-1]):
        m.bar(iron,(x-4,y,2.1),(x+3,y,2.1),2,8)
        m.bar(oxide,(x-5,y,2.1),(x-3,y,2.1),1.52,10)
    save(m,'Verlaengerung')


def book():
    # Flung-open patient file. Individual dog-eared sheets have separated edges.
    m=Kit()
    for x,c in [(-13,maroon),(13,leather)]:m.box(c,(x,0,.4),(25.9,33,.6))
    m.box(rubber,(0,0,1.35),(1.2,32,1.85))
    for sign in (-1,1):
        m.box(paper,(12.5*sign,-.6,1.48),(23.16,30.7,1.43))
        for i in range(10):
            w=15 if i!=0 else 8
            m.box(coal if i>0 else maroon,(12*sign,-12+i*2.7,2.26),(w,.38 if i else 1.8,.14))
        m.box(maroon,(17*sign,10,2.42),(6,3,.32))
        if sign==1:
            for y in (-10,0,10):m.bar(zinc,(-2,y,2.84),(2,y,2.84),.41,6)
    save(m,'Personalakte')


def benchlight():
    m=Kit()
    for x in (-55,55):
        for y in (-6,6):
            m.bar(iron,(x,y,1.),(x,y,-24 if x<0 else -44),.76,6)
    a=-.174
    m.box(tin,(0,0,-34),(143,24,8),1.6,a)
    m.box(slate,(0,0,-37.4),(139,20,5),.71,a)
    for x in (-65,65):m.box(zinc,(x,0,-43+x*sin(a)),(6,19,10),1,a)
    for y in (-5.35,5.35):
        m.bar(shell,(-64,y,-43-64*sin(a)),(64,y,-43+64*sin(a)),2.54,10)
    save(m,'Notleuchte')


if __name__=='__main__':
    for key in ('Infusion','Sehtest'):
        sculta(Path(sys.argv[sys.argv.index('--')+1])/(key+'.glb'),key)
    blind()
    laundry()
    suitcase()
    baggage()
    board()
    utility()
    plaster()
    sleepers()
    pennant()
    floorwire()
    book()
    benchlight()
