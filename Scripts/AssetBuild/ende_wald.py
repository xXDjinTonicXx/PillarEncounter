"""Bare winter grove. Blender 5 background export in centimetres.
Adjust species, seed or dimensions below and reimport the matching FBX in UE.
Lofted branches use transported cross sections to keep changing tapers continuous.
"""
from pathlib import Path
import sys
from random import Random
from math import sin, cos, pi, tau
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,out

UP=Vector((0,0,1))
def spoke(angle):
    return Vector((cos(angle),sin(angle),0))

class Grove:
    def __init__(self,seed,base):
        self.rng=Random(seed)
        self.r=self.rng.uniform
        self.mesh=Kit()
        self.base=base

    def colour(self,gain=1.,size=160):
        return ('Wood',tuple(v*gain for v in self.base),size)

    def shoot(self,pt,heading,length,segments,lift,twist):
        # A local wind that stays coherent for a few internodes.
        trail=[pt]
        d=heading.normalized()
        for i in range(segments):
            n=spoke(self.r(0,tau))+UP*self.r(-.72,.72)
            d=(d+n*twist+UP*lift).normalized()
            trail.append(trail[-1]+d*(length*self.r(.83,1.17)/segments))
        return trail

    def twig(self,trail,radii,sides,contrast=.16,colour=None,oval=1.):
        # Rotate the previous section as little as possible around each joint.
        r=self.r
        tangent=(trail[1]-trail[0]).normalized()
        x=tangent.orthogonal().normalized()
        rings=[]
        irregular=[r(.91,1.11) for _ in range(sides)]
        for i,(p,w) in enumerate(zip(trail,radii)):
            t=(trail[min(i+1,len(trail)-1)]-trail[max(i-1,0)]).normalized()
            x=tangent.rotation_difference(t) @ x
            tangent=t
            y=t.cross(x)
            rings.append([p+w*irregular[j]*(x*cos(j*tau/sides)+oval*y*sin(j*tau/sides))
                          for j in range(sides)])
        m=self.mesh
        base=len(m.ids)
        m.loft(rings,colour or self.colour())
        if colour is not None:return
        # Longitudinal bark striping, with moss staining near the ground.
        tones=[r(1.-contrast,1.+contrast) for _ in range(sides)]
        for i in range(len(rings)-1):
            for j in range(sides):
                strength=tones[j]*r(.86,1.12)
                if trail[i].z<95:strength*=.62
                m.ids[base+1+i*sides+j]=self.colour(strength)

    def tree(self,name,h,rad,first,crown,reach,arms,bend,rough):
        r=self.r
        # Sinuous leader, irregular foot and a few exposed roots.
        center=Vector((0,0,-13))
        heading=spoke(r(0,tau))
        trunk=[center]
        for i in range(1,33):
            t=i/32
            drift=(bend*t+sin(t*3*pi)*.019)*min(t*6.,1.)
            off=spoke(1.7*i)*r(.001,.006)
            trunk.append(Vector((0,0,h*t))+h*(heading*drift+off))
        radii=[max(1.,rad*(1.025-i/32)**.69*r(.94,1.05)) for i in range(33)]
        radii[0]=1.74*rad
        radii[1]=1.23*rad
        radii[-1]=.71
        self.twig(trunk,radii,12,.32)
        for k in range(8):
            axis=spoke(k*tau/8+r(-.25,.25))
            length=r(2.,5.)*rad
            roots=[trunk[1]+axis*(rad*.58),axis*(rad*1.14)+UP*13,
                   axis*length*.8+UP*r(1,11),axis*(length*1.4)-UP*8]
            self.twig(roots,[rad*.35,rad*.48,rad*.22,rad*.07],6)
        az=r(0,tau)
        for j in range(arms):
            az+=2.39996+r(-.27,.27)
            f=(j+r(.02,.98))/arms
            p=first+(.975-first)*f
            index=min(30,int(p*32))
            start=trunk[index].lerp(trunk[index+1],p*32-index)
            axis=spoke(az)
            lean=r(-.4,.15) if f<.17 else r(.1,.76)
            if name=='Eiche' and f>.10:lean+=.40
            # Natural gaps and broken-off limbs in the lower crown.
            dead=(j<2 or (f<.69 and r(0,1)<.12))
            length=h*crown*(1.-f**1.5)*r(.71,1.18)+h*.078
            width=min(rad*reach*(1.-f*.75)*r(.7,1.2),radii[index]*.73)
            if dead:
                stump=self.shoot(start,axis+UP*lean,length*r(.19,.62),4,.028,.22)
                self.twig(stump,[width*f for f in (1.,.86,.8,.52,.36)],6)
                continue
            main=self.shoot(start,axis+UP*lean,length,10,.072+f*.08,rough)
            self.twig(main,[max(.58,width*(1.-k/10)**.84) for k in range(11)],6)
            # Laterals on alternating sides of the limb.
            for k in range(4 if j%3!=0 else 5):
                i=2+int(1.67*k+r(.1,.96))
                d=(main[i]-main[i-1]).normalized()
                lateral=spoke(az+(-1 if k%2 else 1)*r(.87,2.1))
                secondary=self.shoot(main[i],d*.77+lateral*r(.55,.95)+UP*r(-.34,.73),
                                     length*r(.28,.62)*(1.-i*.061),6,r(-.056,.13),rough*1.38)
                w=max(1.3,width*(1.-i/12)*.59)
                self.twig(secondary,[w,w*.91,w*.77,w*.65,w*.54,w*.37,.42],4)
                for leaf in range(1,5):
                    a=secondary[leaf]
                    v=(a-secondary[leaf-1]).normalized()
                    bud=self.shoot(a,v+spoke(az+leaf*2.39+k)*r(.4,1.3)+UP*r(-.29,.94),
                                   r(.083,.186)*length,3,.023,rough*1.3)
                    self.twig(bud,[min(w*.53,1.66),min(w*.45,1.3),.66,.26],3)
        self.save(name)

    def thicket(self,name,n,h):
        r=self.r
        for i in range(n):
            angle=tau*i/n+r(-.38,.38)
            p=spoke(angle)*r(1,h*.14)-UP*4
            axis=spoke(angle)*r(.16,1.86)+UP
            branch=self.shoot(p,axis,r(.62,1.15)*h,7,.056,.19)
            w=r(.72,2.85)
            self.twig(branch,[max(.24,w*(1.-j/7)) for j in range(8)],4)
            for k in range(1,6):
                side=spoke(2.4*k+angle)
                a=self.shoot(branch[k],axis*.5+side*r(.73,1.5),r(.21,.54)*h,4,.09,.16)
                self.twig(a,[.8,.64,.5,.37,.22],3)
                for j in [1,2,3]:
                    last=a[j]+(side*.46+spoke(4.2*j+i)+UP*r(.6,2.1))*r(.045,.15)*h
                    self.twig([a[j],last],[.39,.17],3)
        self.save(name)

    def grass(self,name):
        r=self.r
        # Flat folded blades with arched tips; a few old seed heads above them.
        for cluster in range(7):
            p=spoke(cluster*2.4)*r(8,41)-UP*1.7
            for i in range(13):
                axis=spoke(r(0,tau))
                root=p+axis*r(.2,8)
                h=r(12,44)
                w=r(.29,.83)
                shade=self.colour(r(.37,1.18),35)
                blade=[root,root+UP*(h*.57)+axis*r(1,8),
                       root+UP*(h*.91)+axis*r(9,17),root+UP*(h*r(.54,1.19))+axis*r(18,33)]
                self.twig(blade,[w,w,w*.64,.075],3,colour=shade,oval=.25)
            for j in range(3):
                stalk=self.shoot(p,UP+spoke(r(0,tau))*r(.07,.55),r(40,70),3,-.08,.116)
                self.twig(stalk,[.25,.245,.21,.17],3,colour=self.colour(.78,32))
                self.twig([stalk[-1].lerp(stalk[-2],.54),stalk[-1]],[.78,.16],3,colour=self.colour(1.24,28))
        self.save(name)

    def save(self,name):
        mesh=self.mesh
        bounds=[(round(min(v)),round(max(v))) for v in zip(*mesh.verts)]
        print(name,bounds,sum(len(face)-2 for face in mesh.faces),'triangles')
        mesh.write_mesh('SM_Ende_Wald'+name,out)

if __name__=='__main__':
    # Height, radius, clear trunk fraction, branch length, width, count, lean, twist.
    Grove(271,(.34,.33,.31)).tree('Birke',1600,20,.32,.21,.33,24,-.042,.125)
    Grove(359,(.21,.19,.15)).tree('Erle',1300,27,.21,.32,.37,21,.14,.181)
    Grove(213,(.26,.224,.19)).tree('Eiche',1420,45,.23,.40,.48,19,-.061,.221)
    Grove(217,(.23,.181,.143)).thicket('Dorn',12,208)
    Grove(421,(.365,.29,.145)).grass('Gras')
