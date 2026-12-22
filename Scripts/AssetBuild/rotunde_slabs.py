"""One walkable static mesh per floor or ceiling panel, at true UV scale."""
from pathlib import Path
import json
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,out,ceiling,tile,stone,oak,porcelain,ring,slate
from math import cos,sin,pi
from random import Random
soil=('Laub',(.65,.62,.56),340)
data=json.loads((out/'Layout.json').read_text(encoding='utf-8'))

palette={'Fliese':tile,'Holz':oak,'Beton':stone,'Keramik':porcelain,'Decke':ceiling,'Laub':soil}
for name,(style,w,d) in data['slabs'].items():
    if '--missing' in sys.argv and (out/(name+'.fbx')).exists():continue
    m=Kit()
    m.box(palette[style],(0,0,9 if style=='Decke' else -9),(w,d,18))
    m.save(name)

# Mitred segments with editable pivots, meeting flush at every turn.
for name,rim in data['decks'].items():
    m=Kit()
    m.loft([[(x,y,h) for x,y in rim] for h in (0,20)],stone)
    m.save(name)

m=Kit()
m.bar(soil,(0,0,.2),(0,0,4),88,36)
ring(m,88,0,11,8,stone,36)
ring(m,87,8,13,3,slate,36)
m.save('SM_EG_Beet')
m=Kit()
rng=Random(139)
for i in range(90):
    theta=rng.random()*2*pi
    r=rng.random()**.59
    x,y=120*cos(theta)*r,72*sin(theta)*r
    a=rng.random()*2*pi
    w=rng.uniform(2,4.2)
    d=rng.uniform(4.5,9)
    material=('Wood',rng.choice([(.55,.28,.05),(.31,.14,.08),(.54,.42,.18),(.4,.25,.09)]),42)
    corners=[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),h+.12+.009*i)
        for u,v,h in ((-d,0,.65),(-.42*d,-w,.18),(.4*d,-w*.75,0),(d,0,.46),(.4*d,w*.73,.20),(-.35*d,w,.32))]
    m.loft([[(u,v,h+z) for u,v,h in corners] for z in (0,.075)],material)
m.save('SM_EG_Laubfall')

# Individually selectable coping stones and chimney stacks on the existing roof.
from create_rotunde import iron,black
m=Kit()
for z,w,h,finish in ((0,31,9,slate),(9,40,7,stone),(16,28,25,stone),(41,43,9,slate),(50,48,5,stone)):
    m.box(finish,(0,0,z+h*.5),(400,w,h))
m.save('SM_EG_Dachrand')
m=Kit()
for z,w,d,h,finish in ((0,155,88,23,slate),(23,136,68,170,stone),
                        (193,145,77,12,slate),(205,151,82,9,stone)):
    m.box(finish,(0,0,z+h*.5),(w,d,h),1.25)
for x in (-38,0,38):
    m.bar(iron,(x,0,214),(x,0,256),13,12,11)
    m.bar(black,(x,0,256),(x,0,261),14,12)
m.save('SM_EG_Schornstein')
