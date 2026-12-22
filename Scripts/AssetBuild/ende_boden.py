"""Final path. Local +Y towards the house. Rebuild only this small kit in Blender 5."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,out,iron,black,oak
from math import sin,cos,tau,hypot
from random import Random
import bpy
import bmesh

rng=Random(311)
R=rng.uniform
def noise(x,y):
    return .41*sin(.068*x+.033*y)+.33*cos(.021*x-.043*y)+.26*sin(.121*x+.093*y)

def height(x,y):
    bank=min(1.,max(0.,(abs(x)-132.)/246.))
    return min(1.,max(0.,y/270.))*(bank*(13+5*sin(x*.016)+7*cos(y*.011)+8*noise(x*.36,y*.45))+noise(x,y)*1.34)

def soil():
    m=Kit()
    # Quads follow the ruts, keeping walkable grades at the sill.
    xs=[-3100+100*i for i in range(27)]+list(range(-400,401,10))+[500+100*i for i in range(27)]
    ys=list(range(0,2311,14))+list(range(2400,4601,100))
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            a=x+R(-2.2,2.2)
            b=y+R(-4,4) if j else y
            m.verts.append((a,-b,height(a,b)))
            if i==0 or j==0: continue
            end=len(m.verts)-1
            base=end-len(xs)
            m.faces.append((base-1,end-1,end,base))
            n=noise(x,y)
            rut=abs(abs(x+10*sin(y*.006)+n*11)-68)
            if abs(x)+n*29>155:
                mat=('Laub',(.3,.34,.31),238)
            else:
                k=R(.68,1.) if rut<34 else R(.41,.59)
                mat=('Schlamm',(.63*k,.74*k,.84*k),244)
            m.ids.append(mat)
    # Close the underside. A single-sided open patch may get downward normals
    # when Blender reorients faces and characters can fall through it in UE.
    w=len(xs)
    count=w*len(ys)
    edge=list(range(w))+list(range(2*w-1,count,w))+list(range(count-2,count-w-1,-1))+list(range(count-2*w,0,-w))
    for k in edge:
        x,y,_=m.verts[k]
        m.verts.append((x,y,-58.))
    center=len(m.verts)
    m.verts.append((0,-2250,-58.))
    for i,a in enumerate(edge):
        j=(i+1)%len(edge)
        m.faces.extend([(a,edge[j],count+j,count+i),(center,count+i,count+j)])
        m.ids.extend([('Laub',(.14,.14,.15),238)]*2)
    m.write_mesh('SM_Ende_Boden',out)

def stones():
    m=Kit()
    for i in range(1650):
        x,y=R(-323,323),R(2,2020)
        if abs(x)<114 and rng.random()<.54: continue
        z=height(x,y)-.52
        r=R(.83,4.2) if i%7 else R(4.2,8.2)
        angles=[(tau*j/6+R(-.19,.19),R(.74,1.3)) for j in range(6)]
        t=R(.18,.61)
        m.loft([[(x+r*v*l*cos(a),y+r*.83*v*l*sin(a),z+h*r) for a,l in angles]
                for h,v in [(-.29,.78),(.11,1.),(.47,.46)]],('Stone',(t,t*.93,t*.88),70))
    m.write_mesh('SM_Ende_Geroell',out)
    m=Kit()
    for k in range(125):
        y=R(48,1980)
        x=rng.choice((-1,1))*R(47,94)-10*sin(y*.006)
        width,depth=R(3,19),R(9,53)
        angle=R(-.16,.16)
        # Partial submergence exposes only low points of the ruts.
        outline=[(x+width*R(.62,1.1)*cos(a)+angle*depth*sin(a),y+depth*sin(a)) for a in [tau*i/18 for i in range(18)]]
        m.loft([[(u,v,h) for u,v in outline] for h in [-2.4,.046+k*.0052]],('Pfuetze',(.3,.52,.65),148))
    m.write_mesh('SM_Ende_Spuren',out)
    m=Kit()
    wood=('Wood',(.27,.26,.23),66)
    for x in (-183,0,182):
        h=R(87,106)
        m.box(wood,(x,0,h*.5-6),(13.1,14,h+18),.86,R(-.05,.05))
        for z in (36,74):
            m.bar(iron,(x,-12,z),(x,-8,z),1.2,7)
    for z in (36,74):
        m.box(wood,(0,-8,z),(365,4,12.4),.6,.01)
    m.write_mesh('SM_Ende_Zaun',out)

def typeface():
    # A thin extruded title in camera space. No external font file is needed in game.
    c=bpy.data.curves.new('Abspann','FONT')
    f=Path('C:/Windows/Fonts/georgia.ttf')
    if f.exists():c.font=bpy.data.fonts.load(str(f))
    c.body='THE END'
    c.space_character=1.48
    c.align_x='CENTER'
    c.align_y='CENTER'
    c.size=20
    c.extrude=.038
    c.resolution_u=10
    ob=bpy.data.objects.new('Schrift',c)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.convert(target='MESH')
    ob=bpy.context.object
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001)
    bm.to_mesh(ob.data)
    bm.free()
    m=Kit()
    pts=[v.co for v in ob.data.vertices]
    cx,cy=[(max(v[i] for v in pts)+min(v[i] for v in pts))*.5 for i in (0,1)]
    s=105/(max(v.x for v in pts)-min(v.x for v in pts))
    m.verts=[(-z,-s*(x-cx),s*(y-cy)) for x,y,z in pts]
    m.faces=[tuple(p.vertices) for p in ob.data.polygons]
    m.ids=[('Abspann',(.83,.82,.76),50)]*len(m.faces)
    bpy.data.objects.remove(ob,do_unlink=True)
    m.write_mesh('SM_Ende_Titel',out)

if __name__=='__main__':
    soil()
    if '--ground' not in sys.argv:
        stones()
        typeface()
