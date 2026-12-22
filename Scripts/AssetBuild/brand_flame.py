"""Blender 5, centimetres. Build two upright, single-material fire lines for M_Flammenlicht."""
import sys
from pathlib import Path
from math import cos, sin, tau, pi
from random import Random

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,out

# Heights and lateral drift of the seven main plumes, read from left to right.
patterns={
    'Lohfeuer': [(12,1.8),(20,2.1),(14,-1.7),(26,4.2),(17,1.3),(22,3.8),(10,-1.7)],
    'Zungen': [(17,2.4),(12,-1.4),(24,-3.3),(11,-1.7),(18,1.1),(27,-4.1),(14,-2.8)],
}
# Each row sets fraction of the flame's height, then local radius.
plume=[(0,.84),(.09,1),(.2,.82),(.31,.73),(.43,.48),(.56,.54),(.68,.35),(.79,.21),(.91,.17),(1,.024)]
fork=[(0,.56),(.16,1),(.36,.72),(.61,.47),(.82,.22),(1,.038)]
spill=[(0,.93),(.23,1),(.47,.59),(.76,.38),(1,.045)]
spark=[(0,.12),(.25,.97),(.54,.65),(1,.08)]

def build(name,seed):
    mesh=Kit()
    rand=Random(seed)
    u=rand.uniform
    def strand(x,y,z,height,r,lean,back,profile,sides,tone):
        # Flattened, rotating sections keep the changing silhouette visible from the side.
        phase=u(0,tau)
        period=u(.95,1.5)
        bend=rand.choice([-1,1])*u(.42,.82)*r
        twist=rand.choice([-1,1])*u(1.3,2.6)
        loops=[]
        for t,rad in profile:
            wave=tau*period*t
            cx=x+lean*t+sin(wave)*bend+.24*r*(sin(phase+2*wave)-sin(phase))
            cy=y+back*t+.37*r*(sin(wave+phase)-sin(phase))
            spin=twist*t+.27*sin(phase+wave)
            ring=[]
            for j in range(sides):
                a=tau*j/sides
                w=rad*r*(1+.11*sin(3*a+phase+wave))
                dx=w*cos(a)
                dy=w*.64*sin(a)
                ring.append((cx+dx*cos(spin)-dy*sin(spin),
                             cy+dx*sin(spin)+dy*cos(spin),z+height*t))
            loops.append(ring)
        mesh.loft(loops,('Flammenlicht',(1,tone,.009),12))

    for i,(h,lean) in enumerate(patterns[name]):
        x=(i-3)*5.55
        y=u(-.78,.78)
        strand(x,y,i*.037,h,u(3.65,4.24),lean,u(-1.1,1.1),plume,6,.22)
        direction=1 if i%2 else -1
        if i in (0,6):
            direction=1 if i==0 else -1
        strand(x+direction*1.1,y,u(1,4),h*u(.41,.72),u(1.3,2.2),
               direction*u(2.2,4.8),u(-2,2),fork,5,.12)

    # Overlapping low tongues on both edges break up the contact line.
    for i in range(8):
        side=1 if i%2 else -1
        strand((i-3.5)*4.85,side*2.08,.04+i*.034,u(5,12),u(2.05,3.1),
               u(-2,2),side*u(.5,1.4),spill,5,.42)

    # Fine, detached wisps at different heights, including the gaps between plumes.
    for i in range(11):
        x=u(-17.4,17.4)
        z=u(6.7,21.5)
        strand(x,u(-2.8,2.8),z,u(1.75,4.45),u(.32,.68),u(-1.6,1.6),
               u(-.9,.9),spark,4,.09)
    # Keep both alternates interchangeable at the same floor or ledge pivot.
    xs,ys,_=zip(*mesh.verts)
    def fit(value,coords,span):
        return span*((value-min(coords))/(max(coords)-min(coords))-.5)
    mesh.verts=[(fit(x,xs,40),fit(y,ys,9.5),z) for x,y,z in mesh.verts]
    mesh.write_mesh('SM_Brand_'+name,out)

if __name__=='__main__':
    build('Lohfeuer',278)
    build('Zungen',825)
