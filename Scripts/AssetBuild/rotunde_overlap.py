"""Audit coincident triangles *between* placed FBX actors of the Rotunde.

Run Blender 5 in background with -P Scripts/AssetBuild/rotunde_overlap.py.
Pass -- --details for locations of all matching actor pairs. --sight restricts
the report to triangle intersections with sampled lines of sight. Default
plane tolerance is 0.001 cm. Use --gap=0.1 to check up to 1 mm away. Checks
generated FBX geometry, excluding uasset-only objects and runtime props.
Coordinates use UE centimetres. Back-to-back joints and touching edges are
intentional. Reported areas are pairwise sums, not union areas.
"""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from math import sin, cos, radians
import sys
import json
import numpy as np
from io_scene_fbx.parse_fbx import parse
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mesh_overlap import _intersection

SRC=Path(__file__).resolve().parents[2]/'SourceAssets'
EPS=next((float(arg.split('=',1)[1]) for arg in sys.argv if arg.startswith('--gap=')),.001)
assert EPS>0


def element(obj, key):
    return next(e for e in obj.elems if e.id==key)


@lru_cache(None)
def geometry(name):
    prefix, _, suffix=name.partition('/')
    path=SRC/({'P':'Kirkbride/Parts','K':'Kirkbride'}[prefix] if suffix else 'Rotunde')
    if name=='SM_EG_Mikroskop':path=path/'CC0'
    if name in ('SM_Klinik_Tonne','SM_Klinik_Kanister'):path=path/'CC0'/'Klinik'
    data,_=parse(str(path/((suffix or name)+'.fbx')))
    # Kit.write_mesh triangulates its one local-space mesh. UE imports
    # these FBX units in cm and reverses Y compared with Blender.
    mesh=element(element(data,b'Objects'),b'Geometry')
    vertices=np.array(element(mesh,b'Vertices').props[0]).reshape(-1,3)
    vertices[:,1]*=-1
    faces=np.array(element(mesh,b'PolygonVertexIndex').props[0]).reshape(-1,3)
    assert (faces[:,:2]>=0).all() and (faces[:,2]<0).all(),name
    faces[:,2]=~faces[:,2]
    return vertices,faces[:,::-1]


class Actor:
    def __init__(self,index,record):
        self.index=index
        self.name=record['name']
        self.desc=f"{index} {self.name} [{record['folder']}/{record['label']}]"
        vertices,faces=geometry(self.name)
        yaw,pitch=radians(record['yaw']),radians(record.get('pitch',0))
        c,s,u,v=cos(yaw),sin(yaw),cos(pitch),sin(pitch)
        rot=np.array([[c*u,s*u,v],[-s,c,0],[-c*v,-s*v,u]])
        vertices=(vertices*record['scale'])@rot+record['p']
        self.low=vertices.min(axis=0)
        self.high=vertices.max(axis=0)
        self.t=vertices[faces]
        self.lo=self.t.min(axis=1)
        self.hi=self.t.max(axis=1)
        n=np.cross(self.t[:,1]-self.t[:,0],self.t[:,2]-self.t[:,0])
        self.n=n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)

    def within(self,other):
        return np.flatnonzero(((self.lo<other.high+EPS)&(self.hi>other.low-EPS)).all(axis=1))


def overlaps(a,b):
    # Cull by actor bounds before testing triangle pairs in small batches.
    ia=a.within(b)
    ib=b.within(a)
    for start in range(0,len(ia),128):
        ii=ia[start:start+128,None]
        # Broad phase in XYZ. Delay the more expensive plane tests until
        # only a few candidate pairs remain, especially the tree geometry.
        c=a.lo[ii,0]<b.hi[ib,0]+EPS
        for axis in (0,1,2):
            c&=a.hi[ii,axis]>b.lo[ib,axis]-EPS
            if axis:c&=a.lo[ii,axis]<b.hi[ib,axis]+EPS
        x,y=np.nonzero(c)
        ai,bj=ii[x,0],ib[y]
        aligned=np.abs(a.n[ai]-b.n[bj]).max(axis=1)<.00001
        for i,j in zip(ai[aligned],bj[aligned]):
            t,w,n=a.t[i],b.t[j],a.n[i]
            if np.abs((w-t[0])@n).max()>EPS:continue
            k=int(np.abs(n).argmax())
            u,v=(k+1)%3,(k+2)%3
            p=_intersection(t[:,[u,v]].tolist(),w[:,[u,v]].tolist())
            if not p:continue
            area=abs(sum(x*d-y*c for (x,y),(c,d) in zip(p,p[1:]+p[:1])))/(2*abs(n[k]))
            if area<.05:continue
            pt=np.zeros(3)
            pt[[u,v]]=np.mean(p,axis=0)
            pt[k]=(n@(t[0]-pt))/n[k]
            yield area,pt,n


def rounded(values):
    return ','.join(f'{v:.2f}' for v in values)


def sight_test(actors):
    """Sample lines of sight to overlap centroids, a triage aid, not proof.

    A ground-floor eye grid is augmented with the full stair and landing.
    A downward trace rejects points that are in a wall or over furniture.
    """
    t=np.concatenate([a.t for a in actors])
    bvh=BVHTree.FromPolygons(t.reshape(-1,3).tolist(),
                            np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
    eyes=[]
    def add_eye(x,y,z):
        eye=Vector((x,y,z))
        _,n,_,d=bvh.ray_cast(eye,Vector((0.,0.,-1.)),180.)
        if n and n.z>.95 and abs(d-155)<3:
            eyes.append(eye)
    # Include the spaces beyond the entrance gate. Walkable panels and their
    # courtyard counterpart are placed at Z=6, underneath slab top pivots.
    for x in range(37,8000,75):
        for y in range(37,6300,75):
            add_eye(x,y,161.)
    for x in range(-735,7020,75):
        for y in range(-1570,2550,75):add_eye(x,y,561.)
        if 0<x<2200:
            for y in range(3310,4770,65):add_eye(x,y,-239.)
    for x in range(40,244,45):
        for i in range(24):
            for y,z in [(2148,161),(3270,-239)]:
                add_eye(x,y-27*(i+.5),z+(i+1)*400/24)
    # Include floor space inside each lift, and the pavement visible from it.
    for x in range(-120,121,50):
        for y in range(-300,0,50):
            add_eye(3100+x,-960+y,561.)
            add_eye(23000+x,y,161.)
        for y in (22,66):add_eye(23000+x,y,161.)
    for x in range(3250,3780,50):
        for y in range(2590,2856,50):
            add_eye(x,y,561.)
        if 3320<x<3680:
            for i in range(24):
                add_eye(x,3600-31*(i+.5),161+(i+1)*400/24)
    def index(points):
        tree=KDTree(len(points))
        for i,eye in enumerate(points):tree.insert(eye,i)
        tree.balance()
        return tree
    ground=index([eye for eye in eyes if eye.z<162])
    raised=index([eye for eye in eyes if eye.z>=162])
    print('Sampled eye points',len(eyes),flush=True)

    def witness(pt,n):
        point=Vector(pt)
        normal=Vector(n)
        if normal.z<-.999 and point.z< -239:return None
        if normal.z>.999 and point.z>561:return None
        for tree in (ground,raised):
            for eye,_,distance in tree.find_n(point,80):
                direction=point-eye
                if direction.dot(normal)>-.025*distance:continue
                if bvh.ray_cast(eye,direction,distance-.01)[0] is None:
                    return rounded(eye)
        return None
    return witness


def run():
    data=json.loads((SRC/'Rotunde'/'Layout.json').read_text(encoding='utf-8'))
    rows=data['actors']+data['upper']['actors']+data['basement']['actors']
    rows.extend(a for a in data.get('city',{}).get('actors',[]) if
                a['name'].startswith('SM_Lift_') or a['name'] in ('SM_Stadt_Gehweg','SM_EG_Wand'))
    actors=[Actor(i,a) for i,a in enumerate(rows) if not a['name'].startswith(('@','I/'))]
    print('Audit',len(actors),'actors',sum(len(a.t) for a in actors),'triangles',EPS,'cm tolerance',flush=True)
    lo=np.stack([a.low for a in actors])
    hi=np.stack([a.high for a in actors])
    witness=sight_test(actors) if '--sight' in sys.argv else None
    results=defaultdict(list)
    for i,a in enumerate(actors):
        for j in np.flatnonzero(((a.low<hi[:i]+EPS)&(a.high>lo[:i]-EPS)).all(axis=1)):
            b=actors[j]
            hits=[]
            for area,pt,n in overlaps(a,b):
                eye=witness(pt,n) if witness else None
                if not witness or eye:
                    hits.append((area,pt,n,eye))
            if hits:
                area=sum(h[0] for h in hits)
                _,pt,n,eye=max(hits,key=lambda h:h[0])
                text=f'{a.desc} / {b.desc}, p={rounded(pt)}, n={rounded(n)}, {area:.2f} cm2'
                if eye:text+=' sample eye '+eye
                results[tuple(sorted([a.name,b.name]))].append((area,text))
    for k,items in sorted(results.items(),key=lambda z:-sum(p[0] for p in z[1])):
        print('PAIR',*k,len(items),round(sum(p[0] for p in items),1),'cm2')
        for area,text in sorted(items,reverse=True)[:None if '--details' in sys.argv else 1]:
            print('  ',text)
    print('Total',sum(map(len,results.values())),'actor pairs')


if __name__=='__main__':run()
