"""Blender 5, centimetres. The reusable kit for the hand-drawn ground floor."""
from pathlib import Path
from math import cos, sin, tau, pi, hypot
import sys
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import create_kirkbride as k
from create_kirkbride import chalk,cream,iron,slate,brass,pane,oak,tile,enamel,teal,lamp,warm,ceiling
from mesh_overlap import coplanar_overlaps
import rotunde_bath
import rotunde_props

out=Path(__file__).resolve().parents[2]/'SourceAssets'/'Rotunde'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
porcelain=('Ceramic',(.83,.88,.84),172)
stone=('Stone',(.47,.5,.5),210)
green=('Plaster',(.19,.35,.29),94)
gold=('Iron',(.82,.51,.19),58)
rust=('Iron',(.31,.17,.078),72)
maroon=('Plaster',(.34,.056,.028),67)
black=('Iron',(.055,.058,.052),34)


class Kit(k.Kit):
    def save(self,name):
        mesh=bpy.data.meshes.new('Check')
        mesh.from_pydata(self.verts,[],self.faces)
        mesh.update()
        assert len(self.faces)==len(self.ids) and len(mesh.polygons)>0
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert all(e.is_manifold for e in bm.edges),name
        bm.to_mesh(mesh)
        bm.free()
        hits=list(coplanar_overlaps(mesh))
        if hits:
            print('CHECK',name,len(hits),round(sum(t.area_cm2 for t in hits),2),
                  max(hits,key=lambda t:t.area_cm2).center)
        bpy.data.meshes.remove(mesh)
        self.write_mesh(name,out)


def ring(m,r,z,width,height,mat,n=80):
    m.loft([[(cos(a)*(r+b),sin(a)*(r+b),z+h) for b,h in
              ((0,0),(width,0),(width,height),(0,height))]
             for a in [tau*i/n for i in range(n+1)]],mat)


def kit():
    for style,low,high in [('Wand',teal,chalk),('Badezimmer',porcelain,porcelain),
                           ('Salon',oak,green),('Aussen',stone,stone)]:
        m=Kit()
        m.box(low,(0,0,68),(400,18,136))
        m.box(high,(0,0,258),(400,18,244))
        m.save('SM_EG_'+style)
    m=Kit()
    for z,d,h,mat in [(8,24,15,slate),(17,20,3,enamel),(136,22,6,enamel),
                       (141,20,2,cream),(362,23,9,cream),(373,28,12,cream)]:
        m.box(mat,(0,0,z),(399,d,h))
    m.save('SM_EG_Leisten')
    m=Kit()
    for sign in (-1,1):
        m.bar(oak,(-198,sign*16,94),(198,sign*16,94),3.7,10)
        for x in (-176,0,176): m.box(iron,(x,sign*12.5,89),(4,9,10))
    m.save('SM_EG_Handlauf')
    m=Kit()
    m.box(stone,(0,0,38),(398,21,76))
    for z in (81,301): m.box(iron,(0,0,z),(400,14,10))
    for x in range(-189,190,14): m.bar(iron,(x,0,86),(x,0,296),1.85,8)
    m.box(cream,(0,0,343),(399,20,74))
    m.box(gold,(0,0,291),(397,8,4))
    m.save('SM_EG_Gitter')
    m=Kit()
    m.box(cream,(0,0,339),(400,22,82))
    m.box(iron,(0,0,297),(398,26,6))
    for d in (-1,1):
        for x in range(-3,4):
            m.box(black,(x*39,11.8*d,336),(33,2,31))
            for z in range(326,350,5):m.box(enamel,(x*39,13.3*d,z),(32,1,1.8))
    m.save('SM_EG_Portal')
    m=Kit()
    m.box(iron,(0,0,0),(180,6,36),1.6)
    m.box(enamel,(0,0,0),(175,7,31),1.1)
    for x in (-85,85):m.bar(brass,(x,-4,0),(x,4,0),1.25,8)
    m.save('SM_EG_Schild')
    # One component per tread, separate paving, railings and landing.
    m=Kit()
    rise=400/24
    m.box(stone,(0,0,-rise/2-2),(430,31,rise-4))
    m.box(cream,(0,-1.5,-2),(430,28,4))
    m.box(iron,(0,14,-2),(430,3,4))
    m.box(maroon,(0,-.04,.2),(232,30.9,.4))
    for d in (-1,1):
        m.box(gold,(111*d,0,.49),(2,30.8,.18))
    m.save('SM_EG_Stufe')
    m=Kit()
    for i in range(25):
        x=i*31
        z=i*rise
        m.bar(iron,(0,-x,z),(0,-x,z+98),3.2 if i%4==0 else 1.65,10)
        m.bar(gold,(0,-x,z+53),(0,-x,z+57),5,10)
        if i%4==0: m.bar(gold,(0,-x,z+6),(0,-x,z+19),5,10,3.8)
    m.bar(oak,(0,0,99),(0,-744,499),5.5,14)
    m.bar(gold,(0,0,91),(0,-744,491),1.5,10)
    m.bar(iron,(0,0,23),(0,-744,423),2.5,10)
    m.save('SM_EG_Gelaender')
    m=Kit()
    m.loft([[(x,y,z) for y,z in ((0,0),(-744,0),(-744,395),(0,1))] for x in (-211,211)],teal)
    m.save('SM_EG_Treppenwange')
    m=Kit()
    for h,t,r,s,mat in [(0,18,44,44,slate),(18,28,45,41,cream),(28,54,41,30,stone),
                         (54,124,30,28,teal),(124,135,32,32,brass),(135,317,27,24,cream),
                         (317,326,29,30,gold),(326,347,31,43,cream),(347,360,45,45,slate)]:
        m.bar(mat,(0,0,h),(0,0,t),r,20,s)
    m.box(cream,(0,0,370),(88,88,20))
    m.save('SM_EG_Saeule')
    m=Kit()
    m.arch(394,297,59,38,19,cream)
    m.arch(386,297,55,43,4,brass)
    m.box(slate,(0,0,373),(398,46,14))
    m.box(cream,(0,0,354),(21,54,32),2)
    m.save('SM_EG_Arkade')
    m=Kit()
    m.box(iron,(0,0,8),(400,15,16))
    m.box(oak,(0,0,110),(399,16,10))
    for i in range(-9,10):
        x=i*20
        m.bar(iron,(x,0,16),(x,0,105),2.3,8)
        m.bar(brass,(x,0,55),(x,0,66),4.5,8,2.4)
    m.save('SM_EG_Bruestung')
    # Pair of individually placed floor lines in the circular rooms.
    m=Kit()
    for r,w,h,mat in [(371,28,.32,slate),(368,3,.29,brass),(399,3,.29,brass),(347,4,.21,slate)]:
        ring(m,r,.02,w,h,mat)
    m.save('SM_EG_Intarsie')
    m=Kit()
    for r,z,w,h,mat in [(107,-190,9,13,iron),(105,-177,13,4,brass),(109,-196,5,6,gold),
                         (62,-142,7,12,iron),(60,-130,11,3,gold)]: ring(m,r,z,w,h,mat)
    for i in range(16):
        a=tau*i/16
        x,y=111*cos(a),111*sin(a)
        if i%2==0:
            m.bar(iron,(0,0,-23),(x,y,-188),1.55)
            m.bar(iron,(x,y,-171),(x*.59,y*.59,-136),2.3)
        m.bar(brass,(x,y,-173),(x,y,-165),5,12,7)
        m.bar(warm,(x,y,-165),(x,y,-143),6,14,9)
        m.bar(brass,(x,y,-143),(x,y,-141),9.5,14)
    m.bar(iron,(0,0,0),(0,0,-163),4,14)
    m.bar(brass,(0,0,-163),(0,0,-186),16,16,24)
    m.bar(warm,(0,0,-186),(0,0,-214),23,18,7)
    m.save('SM_EG_Kronleuchter')
    m=Kit()
    for z1,z2,r,s,mat in [(0,19,150,145,stone),(19,38,138,128,stone),(38,55,27,24,slate),
                           (55,137,19,14,stone),(137,150,20,46,cream),(150,157,49,49,slate),
                           (157,168,12,8,iron),(168,184,8,1,brass)]:
        m.bar(mat,(0,0,z1),(0,0,z2),r,48,s)
    ring(m,126,38,12,26,cream)
    ring(m,124,64,16,6,slate)
    ring(m,124,70,17,3,cream)
    m.save('SM_EG_Brunnen')
    m=Kit()
    for h,t,r,s,mat in [(0,18,25,24,slate),(18,57,15,9,iron),(57,255,7,5,iron),
                          (255,268,9,22,gold),(268,318,19,23,warm),(318,325,27,27,iron),
                          (325,347,27,4,iron),(347,353,5,2,brass)]:
        m.bar(mat,(0,0,h),(0,0,t),r,8,s)
    for i in range(8):
        a=i*pi/4
        m.bar(iron,(20*cos(a),20*sin(a),268),(24*cos(a),24*sin(a),318),1.8)
    m.save('SM_EG_Laterne')
    m=Kit()
    for r,h in [(40,0),(36,4),(31,8)]:
        m.bar(iron,(0,0,h),(0,0,h+4),r,32)
    for j in range(12):
        a=j*pi/6
        m.box(cream,(26*sin(a),26*cos(a),12.8),(2.6,2.6,1.6))
    for t,b,h in ((.6,19,13.6),(2.9,22,15.1)):
        m.bar(brass,(0,0,h),(b*cos(t),b*sin(t),h),1.2)
    m.save('SM_EG_Uhr')
    m=Kit()
    m.box(iron,(0,0,.3),(36,36,.6))
    for i in range(-4,5):m.box(black,(i*3.5,0,.76),(2,29,.32))
    m.save('SM_EG_Ablauf')
    m=Kit()
    m.box(porcelain,(0,0,90),(155,7,180))
    m.box(enamel,(0,0,181),(154,9,2))
    m.save('SM_EG_Duschwand')


if __name__=='__main__':
    kit()
    rotunde_bath.fixtures(Kit,vars(k))
    rotunde_props.fixtures(Kit,vars(k))
    print('Rotunde furniture and architecture ready')
