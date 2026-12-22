"""Blender 5, centimetres. Modular hospital inspired by Kirkbride's 1880 linear plan.
Run in a fresh background Blender process. +Y points from a corridor into a room.
"""
import bpy
import bmesh
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from math import sin,cos,pi,sqrt,tau
sys.path.insert(0,str(Path(__file__).parent))
from create_ward_props import Model
from kirkbride_parts import EditableParts, UPDATED_MASTERS, write_manifest

OUT=Path(__file__).resolve().parents[2]/'SourceAssets'/'Kirkbride'
OUT.mkdir(exist_ok=True,parents=True)
ONLY=next((set(v.split('=',1)[1].split(',')) for v in sys.argv if v.startswith('--only=')),set())
if ONLY-UPDATED_MASTERS:
    raise ValueError(f'Unknown architecture models {ONLY-UPDATED_MASTERS!r}')
# Texture slot, tint and texture repeat length. Tints bake to the mesh corners.
chalk=('Plaster',(.87,.86,.79),300)
teal=('Plaster',(.15,.365,.336),230)
cream=('Plaster',(.99,.97,.86),190)
slate=('Plaster',(.15,.19,.19),150)
ceiling=('Plaster',(.66,.65,.56),295)
iron=('Iron',(.125,.16,.17),58)
brass=('Iron',(.86,.56,.27),80)
enamel=('Iron',(.27,.39,.33),130)
oak=('Wood',(.52,.41,.31),125)
tile=('Tile',(.96,.95,.94),240)
pane=('Pane',(.57,.73,.81),176)
lamp=('Light',(.88,.9,.82),60)
warm=('Light',(1.,.72,.38),60)


class Kit(EditableParts,Model):
    def save(self,name):
        if ONLY and name not in ONLY:
            return
        if '--architecture' in sys.argv and name not in UPDATED_MASTERS:
            return
        self.write_mesh(name,OUT)
        self.export_parts(name,OUT/'Parts')

    def write_mesh(self,name,folder,pivot=(0.,0.,0.)):
        scene=bpy.context.scene
        scene.unit_settings.system='METRIC'
        scene.unit_settings.scale_length=.01
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.verts,[],self.faces)
        ob=bpy.data.objects.new(name,me)
        scene.collection.objects.link(ob)
        keys=list(dict.fromkeys(k[0] for k in self.ids))
        for key in keys:
            me.materials.append(bpy.data.materials.new('M_'+key))
        for f,mat in zip(me.polygons,self.ids): f.material_index=keys.index(mat[0])
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.faces.ensure_lookup_table()
        uv=bm.loops.layers.uv.new('Grain')
        color=bm.loops.layers.color.new('Wear')
        bm.normal_update()
        for f in bm.faces:
            kind,rgb,repeat=self.ids[f.index]
            axis=max(range(3),key=lambda j:abs(f.normal[j]))
            for corner in f.loops:
                x,y,z=corner.vert.co
                a,b=(x,y) if axis==2 else (x if axis==1 else y,z)
                corner[uv].uv=(a/repeat,b/repeat)
                strength=1.
                if kind in ('Plaster','Wood','Iron'):
                    if z<18: strength=.57
                    if 24<z<145: strength*=.87
                    if z>355: strength*=.76
                    if f.normal.z<-.4: strength*=.69
                if kind=='Pane':
                    strength=.24+.69*min(1,z/300)+.06*sin(x*.321+y*.12)
                if kind=='Tile':
                    strength=.62 if abs(y)>158 else 1.
                corner[color]=tuple(min(.999,c*strength)**(1/2.2) for c in rgb)+(1.,)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        # Recenter only after texturing so separate pieces still line up.
        if any(pivot):
            from mathutils import Vector
            origin=Vector(pivot)
            for vertex in me.vertices:
                vertex.co-=origin
        me.update()
        assert not me.validate(verbose=True),name
        if folder==OUT and '--check' in sys.argv:
            from mesh_overlap import coplanar_overlaps
            hits=list(coplanar_overlaps(me))
            print('Overlap',name,len(hits),'pairs',round(sum(p.area_cm2 for p in hits),2),'cm2',
                  'largest at',max(hits,key=lambda p:p.area_cm2).center if hits else '-')
        ob.select_set(True)
        bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.fbx(filepath=str(folder/(name+'.fbx')),use_selection=True,
            object_types={'MESH'},bake_anim=False,use_triangles=False,add_leaf_bones=False,
            axis_forward='-Y',axis_up='Z',global_scale=1.,apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')
        print('Finished',name,len(me.polygons))
        bpy.data.batch_remove(ids=[ob,me,*me.materials])

    def wall(self,l,r,y=0,h=380,corners=(False,False),split=False,trim_shift=0.):
        # A T-junction ends against the near face of its 18 cm cross wall.
        left=l+9*corners[0]
        right=r-9*corners[1]
        x=(left+right)/2
        w=right-left
        self.box(teal,(x,y,69),(w,18,138))
        self.box(chalk,(x,y,(h+138)/2),(w,18,h-138))
        if split: self.part('Wandleisten')
        # A perpendicular wall already supplies the trim in the last half-depth.
        def span(depth,inset):
            left=l+(depth/2 if corners[0] else inset)
            right=r-(depth/2 if corners[1] else inset)
            return (left+right)/2,right-left
        # Stop trims short of exposed wall caps. Keep structural solids full height.
        for z,depth,height,mat,inset in [(7.25,24,13.5,slate,.5),(15.5,22,3,enamel,1.),
                                  (136,22,7,enamel,.5),(141,21,2.4,cream,.5),
                                  (h-16,23,8,cream,1.),(h-6.25,32,11.5,cream,.5)]:
            center,length=span(depth,inset)
            # Through walls sit proud of the intersecting bay mouldings.
            self.box(mat,(center,y,z+trim_shift),(length,depth,height))
        if w>95:
            for d in (-1,1):
                if split: self.part('Handlauf')
                a,b=l+corners[0]*15,r-corners[1]*15
                self.bar(oak,(a,y+d*15,94),(b,y+d*15,94),3.7,10)
                for post in (a+14,b-14):
                    self.box(iron,(post,y+d*12,89),(4,9,10))

    def arch(self,width,z,rise,depth,thick,mat,y=0,x=0):
        self.loft([[(x+(width*.5+k)*cos(a),y+d,z+(rise+k)*sin(a))
                    for k,d in ((0,-depth/2),(thick,-depth/2),(thick,depth/2),(0,depth/2))]
                   for a in (pi*j/30 for j in range(31))],mat)

    def window(self,y,w=450,h=380,corners=(False,False)):
        a,b=114,226
        self.part('Fensterwand_Links')
        self.wall(-w/2,-a,y,h,(corners[0],False))
        self.part('Fensterwand_Rechts')
        self.wall(a,w/2,y,h,(False,corners[1]))
        self.part('Bruestung')
        self.box(teal,(0,y,35),(a*2,18,70))
        self.part('Fenstersturz')
        self.box(chalk,(0,y,(h+337)/2),(a*2,18,h-337))
        self.part('Fensterbank')
        self.box(cream,(0,y,70),(a*2+16,39,9))
        # Pairs of tall sash windows with a radial fanlight and iron mullions.
        self.part('Glas')
        self.box(pane,(0,y,203.5),(a*2-1,4,265))
        self.part('Fenstergitter')
        for i in range(-4,5):
            self.box(iron,(i*28.5,y,148),(7 if i%4==0 else 2.8,12,150))
        for z in (74,112,149,187,226):
            self.box(iron,(0,y,z),(a*2-1.6,13.2,7 if z in (74,149,226) else 2.6))
        for i in range(1,8):
            angle=i*pi/8
            self.bar(iron,(0,y,b),(112*cos(angle),y,b+109*sin(angle)),2.,7)
        self.arch(214,b,104,14,7,iron,y)
        self.arch(92,b,45,13,3,iron,y)
        self.part('Fensterbogen')
        for side in (-1,1):
            self.box(cream,(side*120,y,149),(13,27,157))
            for j in range(15):
                a0,a1=pi*j/30,pi*(j+1)/30
                self.loft([[(side*114*cos(q),y+d,z) for d,z in ((-9,b+110*sin(q)),(9,b+110*sin(q)),(9,337),(-9,337))]
                           for q in (a0,a1)],chalk)
        self.arch(228,b,109,26,12,cream,y)
        self.arch(252,b,121,23,3.5,slate,y)
        self.box(cream,(0,y,341),(23,33,26),2)

    def opening(self,w,door):
        half=52 if door else 162
        # Butt the plaster against the frame, leaving the full doorway clear.
        self.part('Flurwand_Links')
        self.wall(-w/2,-half-8)
        self.part('Flurwand_Rechts')
        self.wall(half+8,w/2)
        self.part('Sturz')
        top=216 if door else 315
        self.box(chalk,(0,0,(390+top)/2),(2*half+16,18,370-top))
        self.box(cream,(0,0,370.75),(2*half+15,29,17.5))
        self.part('Tuerrahmen')
        for side in (-1,1):
            self.box(oak,(side*(half+5),0,top*.5),(6,25,top))
            self.box(iron,(side*(half+1),0,top*.5),(2,29,top))
        self.box(oak,(0,0,top+5),(2*half+16,27,10))
        if door:
            self.part('Lueftung_und_Schild')
            for side in (-1,1):
                self.box(iron,(0,side*11,246.5),(113,6,39))
                self.box(enamel,(0,side*14,246),(104,1,29))
                for i in range(-2,3): self.box(iron,(i*19,side*15.5,246),(2,2,28))
                self.box(iron,(0,side*10,289),(85,4,31))
                self.box(brass,(0,side*12,289),(81,2,27))
                self.box(iron,(0,side*13,289),(78,1,24))
        else:
            self.part('Durchgangsbogen')
            for side in (-1,1):
                self.box(cream,(side*156,0,143),(12,32,286))
                self.box(cream,(side*156,0,269),(27,44,13))
            self.arch(306,259,62,33,11,cream)
            self.arch(300,259,59,35,3,slate)

    def slab(self,x,y,w,d,h=380):
        self.part('Boden')
        self.box(tile,(x,y,-9),(w,d,18))
        self.part('Decke')
        self.box(ceiling,(x,y,h+10),(w,d,20))

def corridor():
    m=Kit()
    m.slab(0,0,450,420)
    for side in (-1,1):
        m.part('Bodenfries')
        m.box(slate,(0,side*165,.18),(450,24,.36))
        m.box(cream,(0,side*151.5,.21),(450,3,.42))
        m.box(slate,(0,side*145,.18),(450,4,.36))
        m.part('Rohrleitung')
        for i in (0,1):
            y=(156+i*19)*side
            m.bar(iron,(-225,y,338),(225,y,338),4+i*2,10)
            for x in (-185,188): m.bar(brass,(x-4,y,338),(x+3,y,338),6+i*2,10)
        m.part('Deckenleiste')
        m.box(cream,(0,side*121,373.75),(450,10,12.5))
    m.save('SM_Gallery')
    m=Kit()
    for side in (-1,1):
        m.part('Pfeiler')
        for z,w,d,h,mat in [(7,45,56,14,slate),(17,38,47,7,cream),(78,29,39,118,teal),
                             (140,37,49,10,enamel),(210,29,39,130,cream),(277,43,59,13,cream),
                             (286,49,64,7,slate),(294,54,66,10,cream)]:
            m.box(mat,(side*193,0,z),(w,d,h))
    m.part('Gewoelbe')
    m.arch(346,292,68,45,19,cream)
    m.arch(338,292,64,51,4,slate)
    m.arch(384,292,87,54,4,cream)
    m.box(cream,(0,0,365),(28,61,30),2)
    m.save('SM_Rib')
    m=Kit()
    m.window(0,420,corners=(True,True))
    m.save('SM_EndLight')
    m=Kit()
    m.window(0,600)
    m.save('SM_WinterLight')
    m=Kit()
    m.slab(0,0,600,1320)
    for j in range(-2,3):
        m.part('Querbalken')
        m.box(cream,(0,260*j,369),(598,27,22))
        m.box(slate,(0,260*j,362),(596,19,14))
    for side in (-1,1):
        m.part('Bodenfries')
        m.box(slate,(side*243,0,.2),(24,1320,.4))
    m.save('SM_Link')


def rooms():
    for door in (True,False):
        m=Kit()
        m.slab(0,235,450,470)
        m.opening(450,door)
        m.window(470)
        m.save('SM_Room' if door else 'SM_Parlour')
    m=Kit()
    m.part('Trennwand')
    m.wall(-235,235,corners=(True,True),split=True)
    m.save('SM_Spine')
    m=Kit()
    m.part('Wand_Links')
    m.wall(-235,-79.5,corners=(True,False),split=True)
    m.part('Wand_Rechts')
    m.wall(79.5,235,corners=(False,True),split=True)
    m.part('Sturz')
    m.box(chalk,(0,0,315.25),(159,18,129.5))
    m.part('Rahmen')
    for side in (-1,1): m.box(oak,(side*75,0,118.75),(9,25,237.5))
    m.box(oak,(0,0,244),(159,25,13))
    m.save('SM_Passage')


def lobby():
    m=Kit()
    m.slab(0,0,1600,1640,535)
    for side in (-1,1):
        for y in (-820,820):
            for i in range(-1,2):
                if side==1 and y==820 and i==0:
                    m.part('Treppenportal')
                    for side2 in (-1,1):
                        m.wall(201 if side2>0 else -800/3,800/3 if side2>0 else -201,820,535)
                        m.box(cream,(side2*198,820,176.5),(17,48,351))
                    m.box(chalk,(0,820,441),(402,18,188))
                    m.box(iron,(0,801,359),(408,26,28))
                    m.box(cream,(0,804,381),(455,32,14))
                elif side==1:
                    m.part('Fensterwand')
                    n=Kit()
                    n.window(0,1600/3,535)
                    m.loft_at(n,(i*1600/3,y,0))
        for y in (-515,515):
            n=Kit()
            m.part('Seitenwand')
            n.wall(-305,305,0,535,(True,True),trim_shift=.35)
            m.loft_at(n,(800*side,y,0),True)
        m.part('Sturz')
        m.box(chalk,(800*side,0,458),(22,420,154))
        m.part('Bodenfries')
        m.box(slate,(side*748,0,.2),(21,1620,.4))
        m.box(slate,(0,side*765,.2),(1475,20,.4))
        for y in (-315,315):
            m.part('Saeule')
            x=side*486
            for z0,z1,r,r2,mat in [(0,18,52,52,slate),(18,28,47,41,cream),(28,46,41,35,cream),
                  (46,142,35,33,teal),(142,151,36,36,iron),(151,414,33,29,cream),
                  (414,430,33,39,cream),(430,445,39,48,cream),(445,467,48,48,slate)]:
                m.bar(mat,(x,y,z0),(x,y,z1),r,16,r2)
            m.box(cream,(x,y,475),(103,103,56))
        m.part('Quertraeger')
        m.box(cream,(0,315*side,498.5),(1582,94,71))
        m.box(slate,(0,315*side,477),(1580,96,11))
        m.part('Laengstraeger')
        # End the stringers at the cross beams instead of stacking their undersides.
        for lo,hi in ((-811,-362),(-268,268),(362,811)):
            m.box(cream,(486*side,(lo+hi)/2,498.5),(94,hi-lo,71))
    for x in (-716,-244,244,716):
        m.part('Deckenleiste')
        m.box(cream,(x,0,523.75),(21,1620,19))
    for y in (-599,0,599):
        m.part('Deckenleiste')
        m.box(cream,(0,y,523.5),(1580,21,20))
    m.save('SM_Reception')
    m=Kit()
    m.box(oak,(0,0,56.5),(398,72,83),3)
    m.box(slate,(0,0,8),(404,77,16))
    m.box(oak,(0,0,102),(416,85,9),3)
    for i in range(-3,4):
        m.box(iron,(i*55,0,53),(49,74,65))
        m.box(oak,(i*55,0,53),(45,76,61))
    for x in (-198,198):
        m.box(oak,(x,72,49.5),(18,70,97))
        m.box(oak,(x,78.25,102),(29,71.5,9))
    m.save('SM_ReceptionDesk')


def furniture():
    m=Kit()
    for x in (-76,76):
        for y in (-19,19): m.box(iron,(x,y,18),(5,5,36))
        m.box(iron,(x,0,39),(7,53,6))
        m.box(iron,(x,20,69.5),(7,5,47))
        m.box(oak,(x,0,65),(8,52,5))
        m.box(iron,(x,-19,54.25),(5,5,16.5))
    for i in range(5): m.box(oak,(0,i*10-20,44),(184,9.3,4))
    for z in (60,73,86): m.box(oak,(0,16,z),(184,4,12))
    m.save('SM_Bench')
    m=Kit()
    for x in range(-75,76,6):
        m.box(enamel,(x,0,35),(4.5,17,50),1.6)
    for z in (15,55):
        m.bar(iron,(-92,0,z),(92,0,z),3)
    for x in (-63,63): m.box(iron,(x,0,6),(5,13,12))
    m.save('SM_Radiator')
    for amber in (True,False):
        m=Kit()
        m.bar(iron,(0,0,0),(0,0,-6),14,16,9)
        m.bar(iron,(0,0,-6),(0,0,-45),1.7)
        m.bar(brass,(0,0,-43),(0,0,-52),6)
        m.bar(enamel,(0,0,-51),(0,0,-65),9,24,32)
        m.bar(iron,(0,0,-65),(0,0,-68),33,24)
        m.bar(warm if amber else lamp,(0,0,-68),(0,0,-72),29,24,17)
        m.bar(warm if amber else lamp,(0,0,-72),(0,0,-79),12,16,6)
        m.save('SM_DropAmber' if amber else 'SM_DropFrost')
    m=Kit()
    m.box(iron,(0,0,0),(258,9,47))
    for side in (-1,1):
        m.box(brass,(0,0,side*20),(251,11,1.3))
        m.bar(iron,(side*91,0,22),(side*91,0,97),1.6)
    m.save('SM_Sign')


def loft_at(self,other,offset,swap=False):
    first=len(self.verts)
    self.verts.extend(((y if swap else x)+offset[0],(x if swap else y)-offset[1],z+offset[2])
                      for x,y,z in other.verts)
    self.faces.extend(tuple(first+i for i in face) for face in other.faces)
    self.ids.extend(other.ids)


if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Kit.loft_at=loft_at
    if '--annex' not in sys.argv:
        corridor()
        rooms()
        furniture()
    lobby()
    from clinic_annex import annex
    annex(Kit,globals())
    write_manifest(OUT,'--annex' in sys.argv or bool(ONLY))
