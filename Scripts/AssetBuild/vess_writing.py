"""One editable mesh per inscription. Local +Y faces the reader, or +Z on the floor."""
from random import Random
from math import hypot, sin, cos, tau, ceil
from pathlib import Path
import json

messages=json.loads((Path(__file__).resolve().parents[2]/'SourceAssets/Rotunde/Botschaften.json').read_text(encoding='utf-8'))
# Pen strokes on a 6 x 9 grid. Each stroke is independent.
letters={
 'A':'0903603969 1656','B':'0900 005061634425 255567585909',
 'C':'601001081969','D':'09006163684809','E':'60000969 0454','F':'600009 0454',
 'G':'6110010819596535','H':'0009 6069 0464','I':'1050 3039 1959','J':'2060681907',
 'K':'0009 600569','L':'000969','M':'0900356069','N':'09006960','O':'10205061685819080110',
 'P':'09005061634505','Q':'10205061685819080110 4669','R':'09005061634505 2569',
 'S':'6010021366684909','T':'0060 3039','U':'000829596860','V':'003960','W':'0019355960',
 'X':'0069 0960','Y':'003460 3439','Z':'00600969','!':'3036 3839','?':'01105062633536 3839',
 '.':'2939',',':'3829','-':'1555','1':'033039','2':'01105062630969','7':'006019'}
letters['A']='093069 1555'
def build(Kit,out):
    rand=Random(941)
    R=rand.uniform
    for name,info in messages.items():
        m=Kit()
        h=info['height']
        ground=info.get('floor',False)
        def stain(path,r,drip=False):
            ink=('Blood',(R(.44,.94),.16,.11),72)
            rings=[]
            d=R(.02,.11)
            for i,(x,y) in enumerate(path):
                a,b=path[max(0,i-1)]
                c,e=path[min(len(path)-1,i+1)]
                length=max(.001,hypot(c-a,e-b))
                w=r*R(.74,1.27)*(.62 if i==0 or i==len(path)-1 else 1.)
                if drip: w*=1.32 if i==len(path)-2 else .81
                def project(t,z):
                    u=x+w*t*(e-b)/length
                    v=y-w*t*(c-a)/length
                    if ground:return (u,v,d+z)
                    return u,d+z,-v
                rings.append([project(-1,0),project(.05,.095),project(1,0),project(0,-.044)])
            m.loft(rings,ink)
        def fleck(x,y,r):
            stain([(x,y-r),(x+.05*r,y),(x,y+r)],r)
        def hand(x,y,k):
            for j in range(8):
                t=tau*j/8
                fleck(x+cos(t)*k*2.7,y+sin(t)*k*2.9,k*R(1.25,2.1))
            for i in range(-2,3):
                u=x+k*i*1.94
                top=y-k*(11-1.42*abs(i))
                if i==-2:top=y-k*2
                stain([(u,y-k*1.8),(u+i*k*.52,top+k),(u+i*k*.69,top)],k*.78)
            for i in range(3):
                x0=x+R(-2.2,2.2)*k
                stain([(x0,y+3*k),(x0-.42*k,y+R(6,14)*k)],.25*k)
        for j,line in enumerate(info['lines']):
            line=line.upper()
            def width(ch):return 4.7 if ch in ' .,!I' else 8.85
            pen=-sum(width(ch) for ch in line)*h/18
            for ch in line:
                px=pen+R(-.024,.024)*h
                pen+=width(ch)*h/9
                if ch==' ':continue
                py=(j-(len(info['lines'])-1)/2)*h*1.42+R(-.078,.078)*h
                scale=h*R(.91,1.07)/9
                lean=R(-.14,.095)
                for stroke in letters[ch].split():
                    pts=[(px+(int(x)+lean*int(y))*scale,py+(int(y)-4.5)*scale) for x,y in zip(stroke[0::2],stroke[1::2])]
                    p=[pts[0]]
                    for (a,b),(c,d) in zip(pts,pts[1:]):
                        n=ceil(hypot(a-c,b-d)/(scale*2.6))
                        for i in range(1,n+1):
                            p.append((a+(c-a)*i/n+R(-.17,.17)*scale,b+(d-b)*i/n+R(-.17,.17)*scale))
                    stain(p,scale*R(.59,.87))
                    if R(0,1)<.23:
                        x,y=max(p,key=lambda q:q[1])
                        stain([(x,y),(x+R(-.3,.3)*scale,y+scale*1.4),(x,y+R(2,7)*scale)],scale*.165,True)
                    if R(0,1)<.29:
                        x,y=rand.choice(p)
                        for i in range(3):fleck(x+R(-3,3)*scale,y+R(-3,3)*scale,scale*R(.09,.32))
        for args in info.get('hands',[]):hand(*args)
        m.write_mesh('SM_Spur_'+name,out)
