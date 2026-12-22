"""Blender 5. Separate, centimetre-scale modules for the blue-hour street."""
from math import sin, cos, pi, tau
import sys
from pathlib import Path
from random import Random
import bpy
import bmesh

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit, oak, iron, cream, brass, slate, black

def pigment(slot, rgb, repeat=180):
    return slot,rgb,repeat

def glow(r,g,b):
    return pigment('Stadtlicht',(r,g,b))

paper=pigment('Enamel',(.94,.89,.73))
bronze=pigment('Iron',(.22,.15,.08))
sand=pigment('Stone',(.77,.69,.56))
leaf=pigment('Cloth',(.12,.25,.085))
shadow=pigment('Stone',(.062,.066,.079))
chalk=pigment('Plaster',(.87,.75,.53))
sage=pigment('Plaster',(.31,.54,.48))
peach=pigment('Plaster',(.81,.37,.22))
wine=pigment('Plaster',(.41,.037,.019))
jade=pigment('Iron',(.03,.23,.17))
tar=pigment('Stone',(.12,.15,.2),330)
soot=pigment('Iron',(.018,.021,.028),90)
rubber=pigment('Cloth',(.038,.041,.045))
nickel=pigment('Enamel',(.57,.61,.65))
glass=pigment('Stadtblau',(.026,.061,.118))
warm=pigment('Stadtglas',(.61,.298,.092))
amber=pigment('Stadtglas',(.32,.106,.034))
haze=pigment('Stadtblau',(.28,.44,.53))
bulb=glow(1,.58,.23)
white=glow(.83,.74,.56)
brake=glow(.8,.025,.004)

# Local public face is -Y. At yaw 90 the viewer's right points towards -X.
def title(m,word,w,h,font,mat=bulb):
    curve=bpy.data.curves.new('Type','FONT')
    curve.body=word
    path=Path('C:/Windows/Fonts')/(font+'.ttf')
    if path.exists():
        curve.font=bpy.data.fonts.load(str(path),check_existing=True)
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.space_character=1.18
    curve.resolution_u=4
    curve.extrude=.023
    obj=bpy.data.objects.new('Type',curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),word
    bm.to_mesh(mesh)
    bm.free()
    xs=[v.co.x for v in mesh.vertices]
    ys=[v.co.y for v in mesh.vertices]
    dx=(min(xs)+max(xs))*.5
    dy=(min(ys)+max(ys))*.5
    s=min(w/(max(xs)-min(xs)),h/(max(ys)-min(ys)))
    first=len(m.verts)
    m.verts.extend((-(v.co.x-dx)*s,v.co.z*s,(v.co.y-dy)*s) for v in mesh.vertices)
    m.faces.extend(tuple(first+i for i in p.vertices) for p in mesh.polygons)
    m.ids.extend([mat]*len(mesh.polygons))
    bpy.data.batch_remove(ids=[obj,mesh,curve])


def pavement():
    m=Kit()
    # Broad granite slabs on a recessed mortar bed, with flush kerbs and utility cover.
    m.box(slate,(0,279,-11),(1000,558,17))
    rng=Random(72)
    for j in range(9):
        cuts=[-500]+list(range(-450 if j%2 else -400,500,100))+[500]
        for a,b in zip(cuts,cuts[1:]):
            lum=rng.uniform(.49,.70)
            mat=pigment('Stone',(lum*.95,lum,lum*1.03),153)
            m.box(mat,((a+b)*.5,j*62+31,-1.25),(b-a-.58,61.42,2.5))
    for i in range(10):
        m.box(sand,(-450+i*100,566.5,-11),(99.5,17,22))
    m.bar(iron,(-275,137,.05),(-275,137,.49),23,18)
    m.bar(slate,(-275,137,.49),(-275,137,.83),20,18)
    for j in range(-2,3):
        m.box(black,(-275,137+6*j,1),(32-2*j*j,1.8,.34))
    return m


def road():
    m=Kit()
    m.box(tar,(0,0,-23),(1000,940,22))
    for s in (-1,1):
        m.box(shadow,(0,453*s,-12.5),(999.6,33,1.6))
        m.box(slate,(0,420*s,-11.85),(999.7,30,.7))
        m.box(iron,(355*s,450*s,-11.39),(57,29,.58))
        for i in range(8):
            m.box(black,(355*s-21+i*6,450*s,-10.9),(3,24,.4))
    return m


def window(m,x,z,pane,bay=False):
    m.box(black,(x,-3,z),(144,6,211))
    m.box(pane,(x,-6.8,z),(128,1.6,196))
    # Sheers and transom.
    for sign in (-1,1):
        m.box(cream,(x+sign*65,-11,z),(7,8,207))
        m.box(sand,(x+sign*76,-8,z),(12,15,212))
        m.box(cream,(x,-11.2,z+sign*99),(121,7,6))
    m.box(oak,(x,-11,z),(6,6,192))
    m.box(oak,(x,-13,z+43),(122,6,6))
    if pane in (warm,amber,haze):
        silk=pigment(pane[0],tuple(v*.56 for v in pane[1]))
        for side in (-1,1):
            m.box(silk,(x+side*48,-7.95,z-27),(21,.7,133))
        m.box(silk,(x,-7.94,z+84),(116,.68,19))
    m.box(sand,(x,-14,z-111),(185,30,10))
    m.box(cream,(x,-12,z+115),(187,26,13))
    m.box(sand,(x,-15,z+125),(198,31,7))
    if bay:
        for i in range(-4,5):
            m.bar(iron,(x+i*20,-43,z-112),(x+i*20,-43,z-27),1.85)
        for k in (-95,-27):
            m.bar(black,(x-88,-43,z+k),(x+88,-43,z+k),3.7)
            for s in (-86,86):
                m.bar(black,(x+s,-43,z+k),(x+s,-5,z+k),2.65)
        m.box(sand,(x,-25,z-121),(205,52,10))


def facade(kind):
    m=Kit()
    floors=(3,2,3)[kind]
    h=floors*326
    tone=(chalk,sage,peach)[kind]
    m.box(tone,(0,420,h*.5),(1040,840,h))
    rng=Random(302+kind)
    for i in range(floors):
        z=i*326
        for j in range(4):
            pane=rng.choice([warm,amber,glass,glass,haze,glass])
            window(m,(j-1.5)*245,z+148,pane,(kind+j)%3==0 and i==0)
        for x in (-502,502):
            m.box(sand,(x,-5,z+158),(34,10,315))
            for side in range(7):
                m.box(cream,(x,-11,z+19+side*44),(29,3,35))
        m.box(sand,(0,-11,z+321),(1039,21.8,10))
    for x in (-464,):
        m.bar(iron,(x,-17,0),(x,-17,h-9),5.2)
        for z in range(20,h,197):
            m.bar(brass,(x,-17,z),(x,-17,z+6),6.2)
    for i in range(-12,13):
        m.box(cream,(40*i,-16,h-15),(19,33,19))
    m.box(cream,(0,-16,h+9),(1039.5,46,18))
    m.box(iron,(0,-21,h+22),(1039.7,55,8))
    # Hipped mansard roofs with ridge and paired chimney pots.
    m.loft([[(x,y,h+z) for y,z in ((-42,26),(869,26),(525,313),(308,313))]
            for x in (-519.8,519.8)],(slate,iron,wine)[kind])
    m.box(black,(0,417,h+317),(1039,220,8))
    for x in (-353,315):
        m.box(tone,(x,403,h+387),(95,104,144))
        m.box(sand,(x,403,h+464),(108,116,10))
        for side in (-23,23):
            m.bar(iron,(x+side,403,h+469),(x+side,403,h+511),16)
    for x in (-278,0,278):
        m.box(iron,(x,172,h+111),(158,243,156))
        m.box(rng.choice([amber,glass,glass]),(x,49,h+120),(112,3,111))
        m.box(paper,(x,46,h+120),(6,4,114))
        m.box(black,(x,124,h+196),(181,189,14))
    return m


def shop(kind):
    m=Kit()
    wood=(jade,wine,iron)[kind]
    light=(warm,amber,haze)[kind]
    m.box(sand,(0,449,200),(1040,782,400))
    m.box(wood,(0,16,347),(1036,84,104))
    for z in (301,389):
        m.box(brass,(0,-28,z),(1016,4,4))
    m.box(cream,(0,-5,395),(1039,110,10))
    m.box(black,(0,32,144),(999,50,286))
    for x in (-487,-94,94,487):
        m.box(wood,(x,17,147),(60,86,293.4))
        for z in (28,274):
            m.box(sand,(x,11,z),(64,83,14))
        m.box(brass,(x,-28,150),(4,4,195))
    # Recessed display cases with silhouetted books, cakes or apothecary bottles.
    for x in (-290,290):
        m.box(light,(x,4,164),(327,6,240))
        m.box(wood,(x,-9,32),(331,34,63.15))
        m.box(brass,(x,-15,66),(333,29,4))
        for i in (-1,0,1):
            m.box(wood,(x+i*87,-6,177),(6,12,216))
        m.box(wood,(x,-13,242),(334,16,8))
        rng=Random(x+kind)
        for z in (72,134):
            m.box(oak,(x,-9,z),(327,19,5))
            for i in range(12):
                at=x-145+i*26
                mat=rng.choice([jade,oak,paper,brass,bronze,wine])
                top=z+rng.uniform(22,42)
                if kind==0:
                    m.bar(mat,(at,-10,z+3),(at,-10,z+15),10,8,6)
                    m.bar(paper,(at,-10,z+15),(at,-10,z+18),6,8,2)
                elif kind==1:
                    m.box(mat,(at,-11,(z+3+top)/2),(17.6,15,top-z-3))
                    m.box(paper,(at,-19,top-6),(13,1,3))
                else:
                    m.bar(mat,(at,-11,z+3),(at,-11,top-5),8)
                    m.bar(black,(at,-11,top-5),(at,-11,top),3.7)
        if kind!=2:
            for i in range(11):
                a=x-169.4+i*30.8
                c=paper if i%2 else wood
                m.loft([[(u,v,j) for v,j in ((-122,233),(-122,242),(-13,284),(-13,275))]
                        for u in (a,a+30.8)],c)
                m.box(c,(a+15.4,-121,223),(30.8,4,20))
            for side in (-158,158):
                m.bar(black,(x+side,-116,230),(x+side,-14,202),2.2)
    m.box(light,(0,2,163),(134,9,231))
    m.box(wood,(0,-6,36),(132,15,70.5))
    for x in (-53,0,53):
        m.box(wood,(x,-8,172),(9,12,212))
    m.box(wood,(0,-11,222),(132,12,8))
    m.bar(brass,(18,-15,91),(18,-15,135),3)
    return m


def lantern():
    m=Kit()
    for z,b,t,cap in ((0,19,17,12),(12,14,11,52),(52,8,6,89),(89,5,4,347),
                      (347,9,13,353),(353,13,20,365),(422,32,14,446),(446,14,2,470)):
        m.bar(iron,(0,0,z),(0,0,cap),b,12,t)
    for z,r in ((11,18),(55,12),(83,8),(334,7),(363,23),(419,34)):
        m.bar(brass,(0,0,z),(0,0,z+4),r,12)
    m.bar(bulb,(0,0,367),(0,0,419),18,8,26)
    for j in range(8):
        a=tau*j/8
        m.bar(black,(19*cos(a),19*sin(a),365),(27*cos(a),27*sin(a),420),1.85)
    return m


def car(kind):
    m=Kit()
    paint=(pigment('Enamel',(.1,.26,.27)),wine,paper)[kind]
    # Swept profiles keep the wings, shoulders and glazing separate.
    def shell(mat,profile):
        m.loft([[(x,s*w,z) for s,w,z in ((-1,b,lo),(-1,t,hi),(1,t,hi),(1,b,lo))]
                for x,b,t,lo,hi in profile],mat)
    shell(paint,[(-220,71,77,31,76),(-202,81,86,20,84),(-117,84,86,19,89),
                 (113,84,86,19,89),(198,81,84,22,78),(217,69,76,34,73)])
    rear=-192 if kind==2 else -145
    shell(glass,[(rear,81,80,81,90),(rear+46,83,68,85,139),
                 (50,83,68,85,139),(117,82,80,85,90)])
    shell(paint,[(rear+40,68,65,136,140),(rear+53,70,64,136,146),
                 (38,70,64,136,146),(58,67,62,136,140)])
    for s in (-1,1):
        for x,dx in ((rear,45),(-30,0),(114,-61)):
            m.bar(paint,(x,s*81,87),(x+dx,s*68,140),5.2)
        m.box(nickel,(0,s*86,67),(384,2,3))
        m.box(black,(-28,s*86.31,47),(1.5,2,49))
        for x in (-97,-9):
            m.box(nickel,(x,s*86,76),(15,4,3),.75)
        m.bar(nickel,(82,s*80,88),(76,s*95,95),2)
        m.box(paint,(76,s*96,97),(9,17,10),2)
        for x in (-140,140):
            def hub(mat,a,b,r,n=20):
                m.bar(mat,(x,s*a,34),(x,s*b,34),r,n)
            hub(rubber,62,91,34)
            hub(nickel,91,92,23)
            hub(iron,92,93,17)
            hub(brass,93,95,8)
            for i in range(6):
                a=tau*i/6
                m.bar(nickel,(x,s*94,34),(x+16*cos(a),s*94,34+16*sin(a)),2)
        m.box(nickel,(s*219,0,36),(9,162,9),1)
        m.box(paper,(s*221,0,49),(3,39,10))
        m.box(brake,(-221,s*51,61),(3,33,12))
        for y in (40,62):
            m.bar(nickel,(214,s*y,60),(221,s*y,60),10.5,14)
            m.bar(white if kind==0 else paper,(221,s*y,60),(223,s*y,60),8,14)
    m.box(soot,(218,0,64),(4,54,19))
    for j in range(-4,5):
        m.box(nickel,(221,j*6,64),(2,2,16))
    return m


def bench():
    m=Kit()
    for i in range(6):
        m.box(oak,(0,i*9-22,46),(176,8,4),.6)
    for z in range(55,98,11):
        m.box(oak,(0,26,z),(176,4,9),.7)
    for x in (-65,65):
        m.bar(iron,(x,-22,1),(x,-22,42),3.7)
        m.bar(iron,(x,30,1),(x,30,98),3.2)
        m.box(iron,(x,0,41),(8,55,6))
    return m


def tree():
    m=Kit()
    m.bar(sand,(0,0,0),(0,0,53),36,10,49)
    m.bar(iron,(0,0,49),(0,0,58),51,10)
    m.bar(shadow,(0,0,58),(0,0,59),45,10)
    m.bar(oak,(0,0,59),(0,0,304),8,9,3)
    rng=Random(72)
    for j in range(17):
        a=tau*j*.382
        z=192+j*10
        r=rng.uniform(24,87)*(1-.0017*(z-192))
        x,y=r*cos(a),r*sin(a)
        m.bar(oak,(0,0,z-67),(x,y,z),3.2,6,1)
        c=rng.uniform(.57,1.51)
        mat=pigment('Cloth',tuple(k*c for k in leaf[1]),93)
        m.loft([[(x+rad*cos(tau*i/7)*rng.uniform(.83,1.17),
                  y+rad*sin(tau*i/7)*rng.uniform(.83,1.17),z+h) for i in range(7)]
                for h,rad in [(-45,18),(-11,50),(24,45),(55,14)]],mat)
    return m


def models():
    for kind in range(3):
        yield 'Haus'+str(kind),facade(kind)
        yield 'Laden'+str(kind),shop(kind)
        yield 'Auto'+str(kind),car(kind)
    for key,text,font in [('Cafe','CAFÉ  LINDEN','georgiab'),('Buch','BUCHHANDLUNG','timesbd'),
                          ('Apotheke','APOTHEKE','arialbd'),('Kino','K I N O','arialbd'),
                          ('Hotel','HOTEL  ADLER','georgia'),('Brot','BÄCKEREI','georgiab')]:
        m=Kit()
        title(m,text,835,58,font,white if key in ('Apotheke','Kino') else bulb)
        yield 'Neon'+key,m
    for name,builder in [('Gehweg',pavement),('Strasse',road),('Laterne',lantern),('Bank',bench),('Linde',tree)]:
        yield name,builder()
    for key,mat,dims in [('Streifen',paper,(241,13,.4)),('Fussgaenger',paper,(440,46,.4)),
                         ('Gasse',slate,(760,2920,22))]:
        m=Kit()
        m.box(mat,(0,0,-dims[2]/2),dims)
        yield key,m


if __name__=='__main__':
    for name,model in models():
        model.save('SM_Stadt_'+name)
