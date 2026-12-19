"""Rebuild the two original Asylum apparitions with Blender 5, in background.

blender --background --factory-startup --python create_asylum_ghosts.py
Pass -- --preview <directory> to render images. Relative paths start at the repo root.
"""
import sys
from math import cos, sin, tau, pi, radians
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector


OUT = Path(__file__).resolve().parents[2] / "SourceAssets" / "Ghosts"
from random import Random
PALETTE = [
    ("M_Linen", (.68,.643,.575), .9),
    ("M_Gauze", (.4,.375,.327), .83),
    ("M_Soot", (.066,.052,.044), .94),
    ("M_Hair", (.005,.004,.004), .66),
    ("M_Locks", (.013,.011,.01), .59),
]
LINEN, GAUZE, SKIN, HAIR, LOCK = range(5)


class Sculpt:
    """Closed lofts in sketch coordinates (lateral, forward, height), in cm."""
    def __init__(self):
        self.verts, self.faces, self.ids = [], [], []

    def face(self, ids, mat):
        self.faces.append(tuple(ids))
        self.ids.append(mat)

    def loft(self, rings, mat):
        n = len(rings[0])
        first = len(self.verts)
        for i, ring in enumerate(rings):
            start = len(self.verts)
            self.verts.extend((y, x, z) for x, y, z in ring)
            if i:
                for j in range(n):
                    a, b = start + j, start + (j + 1) % n
                    self.face((a - n, b - n, b, a), mat)
        # A fan avoids triangulating non-planar concave hemlines across folds.
        for base, ring in ((first, rings[0]), (start, rings[-1])):
            midpoint = sum((Vector(v) for v in ring), Vector()) / n
            idx = len(self.verts)
            self.verts.append((midpoint.y, midpoint.x, midpoint.z))
            for j in range(n):
                self.face((idx, base + j, base + (j + 1) % n), mat)

    def tube(self, points, mat, sides=7, flat=1.):
        path = [Vector(p[:3]) for p in points]
        rings = []
        width = Vector((1, 0, 0))
        for i, c in enumerate(path):
            tangent = (path[min(len(path)-1, i+1)] - path[max(0, i-1)]).normalized()
            width = width - tangent * width.dot(tangent)
            if width.length < .01:
                width = tangent.orthogonal()
            width.normalize()
            normal = tangent.cross(width)
            radius = points[i][3]
            rings.append([c + radius * (cos(tau*j/sides) * width +
                                       flat * sin(tau*j/sides) * normal)
                          for j in range(sides)])
        self.loft(rings, mat)

    def orb(self, center, radii, mat, tilt=0., n=12, steps=7):
        x, y, z = center
        w, d, h = radii
        rings = []
        for i in range(steps):
            lat = (i / (steps - 1) - .5) * 3.02
            ring = []
            for j in range(n):
                u, v = cos(tau*j/n) * cos(lat) * w, sin(lat) * h
                ring.append((x + u*cos(tilt) - v*sin(tilt),
                             y + d*sin(tau*j/n)*cos(lat),
                             z + v*cos(tilt) + u*sin(tilt)))
            rings.append(ring)
        self.loft(rings, mat)

    def finish(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        for label, color, roughness in PALETTE:
            m = bpy.data.materials.new(label)
            m.diffuse_color = (*color, 1)
            m.use_nodes = True
            node = m.node_tree.nodes.get("Principled BSDF")
            node.inputs["Base Color"].default_value = (*color, 1)
            node.inputs["Roughness"].default_value = roughness
            mesh.materials.append(m)
        for f, m in zip(mesh.polygons, self.ids):
            f.material_index = m
            f.use_smooth = True
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.uv_layers.new(name="LinenUV")
        mesh.color_attributes.new(name="Patina", type="BYTE_COLOR", domain="CORNER")
        color = mesh.color_attributes["Patina"]
        uv = mesh.uv_layers["LinenUV"]
        for f in mesh.polygons:
            for i in f.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index]
                y,x,z = p.co
                a = __import__("math").atan2(x,y)
                uv.data[i].uv = ((x+.31*y)/84.,z/97.+.06*sin(a*8))
                fabric = f.material_index < 2
                t = max(0.,min(1.,(z+10*sin(7*a)+6*sin(11*a+z/19))/53))
                # Ground-in dirt, irregular tide marks, and shaded valleys of the skirt.
                v = (.12+.88*t**.8) * (.8+.17*sin(a*15+.45*sin(5*a)+z*.018)+.03*sin(z*1.5+a*21)) if fabric else .78
                if fabric and 105 < z < 113: v *= .74
                if f.material_index == SKIN: v *= (.6+.31*sin(.47*z+x*.19)+.08*cos(4*x+z))
                weight = (.95*(max(0.,1-z/116)**2) if fabric else
                          .32*min(1.,max(0.,(160-z)/55)) if f.material_index >= HAIR else 0.)
                color.data[i].color=(v,v*(.79+.21*t),v*(.65+.35*t),weight)
        assert not mesh.validate(verbose=True)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        return obj


def shroud(s,profile,mat,pleats=19,n=112,hem=False):
    rings=[]
    for j,(z,x,y,w,d,k) in enumerate(profile):
        ring=[]
        for i in range(n):
            a=tau*i/n
            phase=a*pleats+.55*sin(6*a+z*.032)+.7*cos(2*a-z*.018)+.34*sin(9*a+z*.08)
            fold=k*(sin(phase)+.35*sin(2*phase-.6)+.46*cos(7*a+z*.073)+.3*sin(13*a-z*.05))
            rag=(.5+.24*sin(a*9)+.17*cos(a*17+.6)+.08*sin(a*27))*17 if hem else 0
            lift=max(0.,1-j/5)**2*rag + k*.43*cos(phase)
            train=max(0.,-cos(a))**2*max(0.,1-z/94)**2
            ring.append((x+(w+fold)*sin(a),y+(d+fold*.83)*cos(a)-train*29,z+lift))
        rings.append(ring)
    s.loft(rings,mat)


def apparition(s,reach):
    rng=Random(76 if reach else 811)
    lean = 1 if reach else -1
    # Bell silhouette with a trailing hem, asymmetrical gathers and a high waistband.
    shroud(s,[(z,lean*(3.8*t*t+1.6*sin(t*4)), -10*t*t,
              15.1+19*t**.84+7*t**5,11.4+16*t+5*t**5,1.35+2.35*t)
              for i in range(31) for t in (i/30,) for z in (111-111*t, )][::-1],LINEN,19,152,True)
    for i in range(23):
        a=tau*(i+rng.random()*.32)/23
        length=rng.uniform(-1.6,15)
        rings=[]
        for j in range(9):
            t=j/8
            z=length+(38-length)*t
            b=a+.14*(1-t)*sin(i)+.04*sin(8*t+i)
            w=(.003+.09*min(1,t*3))*(1+.25*sin(i))
            r=41.5-12*t+1.5*sin(9*t+i)
            rings.append([(lean*3+(r+k)*sin(b+u*w),-8+(r+k)*.82*cos(b+u*w)
                          -26*max(0,-cos(b))**2*(1-t)**2,z+sin(u*3+i)*1.25)
                         for u,k in [(-1,0),(0,1.4),(1,0),(0,.3)]])
        s.loft(rings,GAUZE if i%4==0 else LINEN)
    shroud(s,[(106,0,0,14.7,11,.5),(112,0,.2,15,11.8,.5),(119,0,.5,16.3,12,.8),
              (126,0,1.6,17.4,13.2,.53),(133,0,1.8,18.3,13.3,.46),(140,0,1.4,18.5,11,.46),
              (145,0,2.1,19.7,9.3,.46),(148,0,2,16,8.2,.34),(151,0,2,8,7.1,.35)],LINEN,15)
    for z in (109,111,113):
        shroud(s,[(z-1,0,.2,15.2,12,.21),(z,0,.2,15.8,12.4,.15),(z+1,0,.2,15.2,12,.21)],GAUZE,8,60)
    s.tube([(0,2,142,7),(0,3,150,6.2),(lean*2,6,159,6.3),(lean*3,8,165,7.3)],SKIN,20)
    # Obscured face. No eye lights or hard mask under the hair.
    s.orb((lean*4,9,162),(9.5,10.6,12.3),HAIR,lean*.21,36,22)
    s.orb((lean*3,6,166),(11.8,12.4,13.2),HAIR,lean*.22,40,22)
    for side in (-1,1):
        for j in range(3):
            off=side*(20+1.8*j)
            z=143-j*3
            shroud(s,[(z-7,off,2,9.6,10.6,1.7),(z-3,off,2,10.4,11.3,1.4),
                      (z+2,off*.95,2,9.8,10.5,1.),(z+6,off*.92,2,7.2,8.1,.65),
                      (z+8,off*.9,2,4.7,5.6,.6)],LINEN if j!=1 else GAUZE,10,56)
        # One apparition reaches past the viewer, the second has heavy, slack arms.
        if reach:
            high=side<0
            elbow=Vector((side*39,20 if high else 6,133 if high else 115))
            wrist=Vector((side*34 if high else 55,49 if high else 29,151 if high else 105))
            out=Vector((side*.39,.79,.43) if high else (side*.72,.57,-.39)).normalized()
            fan=Vector((.85,.1,-.38) if high else (.19,.25,.95)).normalized()
        else:
            elbow=Vector((side*27,-.8,105 if side==1 else 107))
            wrist=Vector((side*27,11 if side==1 else 7,77 if side==1 else 79))
            out=Vector((side*.08,.14,-1.)).normalized()
            fan=Vector((.47,side*.88,.04))
        shoulder=Vector((side*22,2,138))
        s.tube([(*v,r) for v,r in [(shoulder,5.3),(shoulder.lerp(elbow,.34),4.6),
          (shoulder.lerp(elbow,.7),3.7),(elbow,3.35),(elbow.lerp(wrist,.25),3.91),
          (elbow.lerp(wrist,.55),3.13),(elbow.lerp(wrist,.88),2.29),(wrist,2.12)]],SKIN,16,.91)
        s.tube([(*wrist,2.3),(*(wrist+out*4),3.8),(*(wrist+out*8.6),4.1),(*(wrist+out*10),3.2)],SKIN,12,.58)
        for j in range(5):
            n=j-2
            start=wrist+out*(4.4 if j==0 else 8)+fan*(n*1.65)
            direction=(out+fan*(n*(.36 if reach else .13)-(.68 if j==0 else 0))).normalized()
            a=start+direction*(5.6-abs(n)*.7)
            b=a+direction*(3.7-.5*abs(n))+Vector((0,-.8,-1.7 if reach else -.3))
            c=b+direction*2.7+Vector((0,-1.4,-1.6 if reach else 0))
            s.tube([(*start,1.18),(*a,.95),(*b,.74),(*c,.32)],SKIN,8)
    # Layered curtain of tapered locks, including fine flyaways and split ends.
    for i in range(151):
        a=tau*i/151+rng.uniform(-.05,.05)
        fine=i%3!=0
        reach_z=rng.uniform(86,137) if cos(a)>.1 else rng.uniform(92,132)
        z0=178+rng.uniform(-1,1.3)
        strand=[]
        for j in range(16):
            t=j/15
            p=min(1.,t*3)
            z=z0-(z0-reach_z)*t**1.36
            k=sin(p*pi*.5)**.77
            angle=a+.09*sin(t*8+3*a)+.08*sin(4*t+6*a)
            r=(12.7+(1.45 if fine else 0)+4*t+sin(11*t+4*a)*1.3)*k
            strand.append((lean*(.9+3.3*k-4*t)+r*sin(angle)+t*t*(3.9*sin(a*8)+1.5*sin(14*t+a)),
                 6+1.2*k+(r+.5)*cos(angle)-6*t*t+2.3*sin(7*t+2*a)*t,
                 z, (.38 if fine else 2.12)*(1-.98*t**3)*(.83+.16*sin(a*23))))
        s.tube(strand,LOCK if i%7==1 or i%11==0 else HAIR,5 if fine else 8,.58)

def export(name, build):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    s = Sculpt()
    build(s)
    obj = s.finish(name)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / (name+".blend")),check_existing=False)
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+".fbx")), use_selection=True,
        object_types={"MESH"}, bake_anim=False, use_triangles=False, add_leaf_bones=False,
        axis_forward="-Y", axis_up="Z", global_scale=1., apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE")
    if "--preview" in sys.argv:
        directory = Path(sys.argv[sys.argv.index("--preview")+1])
        preview(scene, name, (OUT.parents[1] / directory).resolve())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(OUT/(name+".fbx")))
    models = list(bpy.context.scene.objects)
    assert len(models) == 1
    model = models[0]
    assert model.type == "MESH" and model.location.length < .0001
    assert [slot.name for slot in model.material_slots] == [p[0] for p in PALETTE]
    assert 1.74 < model.dimensions.z < 1.94
    print("FBX verified", model.name, tuple(model.dimensions), len(model.data.polygons))

def preview(scene,name,directory):
    directory.mkdir(exist_ok=True,parents=True)
    def look(obj):
        obj.rotation_euler = (Vector((0.,0.,91.))-obj.location).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.camera_add(location=(439,-80,124))
    scene.camera = bpy.context.object
    scene.camera.data.lens = 60
    look(scene.camera)
    for pos,power,size,rgb in [((150,-220,330),1.65e6,175,(.87,.91,1.)),
                              ((-115,100,225),2.3e6,135,(.82,.88,1.)),
                              ((220,170,165),.65e6,150,(1.,.72,.5))]:
        bpy.ops.object.light_add(type="AREA",location=pos)
        lamp = bpy.context.object
        lamp.data.energy = power
        lamp.data.shape = "DISK"
        lamp.data.color = rgb
        lamp.data.size = size
        look(lamp)
    scene.world = bpy.data.worlds.new("Stage")
    scene.world.color = (.047,.055,.07)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 5
    scene.render.resolution_x = 540
    scene.render.resolution_y = 760
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(directory/(name+".png"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run as a new, background Blender process.")
    OUT.mkdir(parents=True,exist_ok=True)
    export("SM_Wraith", lambda s: apparition(s,True))
    export("SM_Mourner", lambda s: apparition(s,False))
