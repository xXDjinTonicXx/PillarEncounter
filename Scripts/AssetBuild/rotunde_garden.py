"""Trees for the hospital garden. Blender 5, centimetres, +Z up.

Run with Blender -b --factory-startup --python rotunde_garden.py
The crown is built from tapered solids. No flat billboard or alpha cutout.
"""
import sys
from pathlib import Path
from random import Random
from math import sin, cos, tau, hypot
from mathutils import Vector as V

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit

UP=V((0,0,1))


def radial(a):
    return V((cos(a),sin(a),0))


class Tree:
    def __init__(self,seed,birch=False):
        self.m=Kit()
        self.r=Random(seed)
        self.birch=birch

    def bark(self,path,radii,n=6,trunk=False):
        # Parallel transport prevents twists at elbows and vertical sections.
        r=self.r
        rings=[]
        side=(path[1]-path[0]).orthogonal().normalized()
        ripple=[r.uniform(.82,1.14) if trunk else r.uniform(.92,1.06) for _ in range(n)]
        for i,(p,radius) in enumerate(zip(path,radii)):
            direction=(path[min(len(path)-1,i+1)]-path[max(0,i-1)]).normalized()
            cross=direction.cross(side).normalized()
            side=cross.cross(direction)
            ring=[]
            for j in range(n):
                a=tau*j/n+i*.048
                ring.append(p+radius*ripple[j]*r.uniform(.961,1.039)*(side*cos(a)+cross*sin(a)))
            rings.append(ring)
        material='Plaster' if self.birch else 'Wood'
        tint=(.77,.74,.66) if self.birch else (.32,.27,.25)
        start=len(self.m.ids)
        self.m.loft(rings,(material,tint,104))
        values=[r.uniform(.6,1.1) for _ in range(n)]
        for i in range(len(path)-1):
            t=path[i].z
            for j in range(n):
                shade=values[j]*r.uniform(.84,1.09)
                if self.birch:
                    shade*=min(1,max(.17,radii[i]/8))*(.42 if t<100 else 1.)
                    if trunk and r.random()<.056:shade*=.3
                self.m.ids[start+1+i*n+j]=(material,tuple(x*shade for x in tint),90)
            if self.birch and trunk and t>95 and r.random()<.85:
                # Small dark lenticels follow the curvature of an individual face.
                j=r.randrange(n)
                k=(j+1)%n
                a,b,c,d=rings[i][j],rings[i][k],rings[i+1][j],rings[i+1][k]
                along=r.uniform(.18,.84)
                left=a.lerp(c,along)
                right=b.lerp(d,along)
                middle=path[i].lerp(path[i+1],along)
                u=(left+right)*.5-middle
                h=(c-a).normalized()*r.uniform(.55,1.45)
                surf=[left,left.lerp(right,.69)+h*.65,right,left.lerp(right,.34)-h]
                self.m.loft([[p+u*offset for p in surf] for offset in (-.08,.085)],
                            ('Plaster',(.075,.064,.053),89))

    def roots(self,count,size):
        r=self.r
        for i in range(count):
            angle=tau*i/count+r.uniform(-.27,.27)
            points=[radial(angle+turn)*(dist*size)+UP*height*size for dist,height,turn in
                    ((9,48,0),(26,16,0),(45,7,.08),(76,1,r.uniform(-.22,.25)),
                     (r.uniform(91,124),-2,r.uniform(-.26,.24)))]
            self.bark(points,[size*s for s in (15,14,9,4,1)],6)

    def fork(self,p,heading,length,base,depth,hang=False):
        r=self.r
        count=(2,3,5,6)[depth]
        path=[p]
        axis=heading.normalized()
        radii=[base]
        bias=radial(r.random()*tau)
        for i in range(1,count+1):
            t=i/count
            bend=(-.31 if hang else .13) if depth else (-.22 if hang else .04)
            noise=.12 if self.birch else .29
            axis=(axis+radial(r.random()*tau)*noise+UP*(bend+r.uniform(-noise,noise))+.035*bias).normalized()
            path.append(path[-1]+axis*(length/count*r.uniform(.88,1.10)))
            radii.append(max(.19,base*(1-.88*t)**.86))
        self.bark(path,radii,(3,4,5,6)[depth])
        if not depth:return
        phase=r.random()*tau
        joints=(1,2) if depth==1 else (2,3,4) if depth==2 else (2,3,4,5)
        for j,i in enumerate(joints):
            axis=(path[i+1]-path[i-1]).normalized()
            side=axis.orthogonal().normalized()
            a=phase+j*2.39
            direction=(axis*r.uniform(.42,1.22)+side*cos(a)+axis.cross(side)*sin(a))
            if hang:direction.z-=.46
            branch=length*r.uniform(.42,.75)*(1-.32*i/count)
            self.fork(path[i],direction,branch,radii[i]*.55,depth-1,hang)

    def oak(self):
        r=self.r
        self.roots(9,.93)
        trunk=list(map(V,[(0,0,-6),(-1,0,17),(-12,3,66),(-13,8,121),(6,3,193),
                          (13,-4,236),(8,1,285),(-26,12,326),(-57,4,392),
                          (-51,-6,462),(-19,-24,511),(-30,-31,574),(-65,-22,627)]))
        self.bark(trunk,[49,40,33,32,31,30,27,23,20,16,13,9,4],15,True)
        # Individually drawn main scaffolds. The lower boughs bow under their own weight.
        for idx,a,L,slope,diam in [(5,.6,144,-.20,13),(6,3.83,155,.17,14),
                                  (7,2.1,172,.21,15),(8,4.87,164,.36,13),
                                  (9,3.0,137,.58,11),(9,.02,199,.79,13),
                                  (10,1.18,169,.76,9),(11,5.08,150,1.34,8),
                                  (12,2.34,128,1.67,4)]:
            self.fork(trunk[idx],radial(a)+UP*slope,L,diam,3)
        for i in (3,4,7,8,10):
            self.fork(trunk[i],radial(i*2.31)+UP*.3,r.uniform(38,87),6,1)
        self.finish('Eiche',810,306)

    def silver_birch(self):
        r=self.r
        self.roots(7,.5)
        trunk=[V((.042*z+13*sin(z*.009),16*sin(z*.012),z)) for z in range(-4,1040,24)]
        self.bark(trunk,[19*(1-i/len(trunk))**.81+7*max(0,1-i*.52)
                         for i in range(len(trunk))],11,True)
        for i in range(10,43):
            a=2.399*i+r.uniform(-.37,.37)
            if i<15:
                self.fork(trunk[i],radial(a)+UP*.38,r.uniform(18,68),3.7,1)
                continue
            t=(i-14)/29
            length=(172-108*t)*r.uniform(.79,1.13)
            start=trunk[i]
            offset=radial(a)
            branch=[start]
            for j in range(1,6):
                f=j/5
                dist=length*f
                branch.append(start+offset*dist*(1-.38*t)+
                              radial(a+1.57)*r.uniform(-8,8)+UP*dist*(.92+.84*t-.78*f))
            self.bark(branch,[.042*length*v for v in (1,.82,.59,.45,.28,.11)],5)
            for j in (2,3,4,5):
                direction=radial(a+(-1)**j*r.uniform(.48,1.21))+UP*r.uniform(-.5,.4)
                self.fork(branch[j],direction,length*r.uniform(.52,.9),length*.012,2 if j==3 else 1,True)
        self.fork(trunk[-2],UP,115,2.1,2)
        self.finish('Birke',1100,260)

    def shrub(self):
        r=self.r
        for i in range(13):
            a=2.4*i
            self.fork(radial(a)*r.uniform(2,12)-UP*2,radial(a)+UP*r.uniform(.45,3.3),
                      r.uniform(40,102),r.uniform(1.6,3.1),2)
        self.finish('Strauch',117,106)

    def finish(self,name,height,radius):
        verts=self.m.verts
        scale=height/max(z for x,y,z in verts)
        width=radius/max(hypot(x,y) for x,y,z in verts)
        self.m.verts=[(x*width,y*width,z*scale) for x,y,z in verts]
        for j in range(3):
            values=[v[j] for v in self.m.verts]
            print(name,'xyz'[j],round(min(values),2),round(max(values),2))
        self.m.save('SM_EG_'+name)


if __name__=='__main__':
    Tree(402).oak()
    Tree(811,True).silver_birch()
    Tree(476).shrub()
