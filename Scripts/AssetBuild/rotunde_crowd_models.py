"""Original city pedestrians. Generate with Blender 5 in background mode.
Dimensions in cm. Each closed mesh is relative to its own joint, facing UE +X.
"""
import sys
from pathlib import Path
from math import sin, cos, tau, pi, copysign
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from create_rotunde import Kit
from rotunde_relics import bulb, tube

# Colour comes from vertex paint. Cloth and matte paper use the existing
# Rotunde materials so the silhouettes also work under dynamic lighting.
def paint(rgb):
    return ('Paper', rgb, 64)


def fabric(rgb):
    return ('Cloth', rgb, 90)


ink = paint((.022,.019,.018))
rubber = paint((.062,.051,.041))
cream = paint((.95,.9,.76))
leather = paint((.19,.079,.031))
copper = paint((.81,.43,.128))
lip = paint((.35,.098,.074))
looks = {
    # face, hair, coat, trim, trousers, shoe
    'Parka': (paint((.92,.48,.29)),paint((.085,.033,.014)),
              fabric((.90,.075,.038)),fabric((1.,.51,.072)),
              fabric((.049,.055,.098)), leather),
    'Jacke': (paint((.43,.17,.082)),paint((.023,.018,.016)),
              fabric((.21,.45,.79)),fabric((.9,.84,.72)),
              fabric((.68,.46,.25)), rubber),
    'Rucksack': (paint((.86,.52,.33)),paint((.48,.21,.062)),
                 fabric((.112,.39,.27)),fabric((.5,.072,.036)),
                 fabric((.085,.185,.29)), cream),
}


def contours(m, mat, rows, n=16, y=0, shape=1):
    """Horizontal sections (height, forward centre, depth radius, half width)."""
    def p(v):
        return copysign(abs(v)**shape,v)
    loops = [[(x+d*p(cos(tau*j/n)),y+w*p(sin(tau*j/n)),z) for j in range(n)]
             for z,x,d,w in rows]
    m.loft(loops,mat)


def head(m, style, skin, hair, outer, trim):
    # Skull, neck, jaw, brow and bridge form a legible profile at street scale.
    contours(m,skin,[(50,2,6.1,6.1),(60,3.8,5.7,5.4),(67,4.2,6,6.3)])
    contours(m,skin,[(60.6,10,2.1,2.9),(61.4,8.7,4.3,4.8),(63.9,6.7,6.4,6.1),
                     (67.5,5.3,8.7,7.65),(69.7,5,8.85,7.72),(71.5,4.5,8.91,7.65),
                     (73,4.6,9.3,7.7),(76.7,4.5,8.8,7.46),(80,4.2,6.8,6.4),
                     (82.7,4,3.9,4.4),(83,4,2,2.7)],20,shape=.86)
    contours(m,skin,[(66.2,13.4,1,1.15),(67.35,14.4,1.95,1.6),
                     (68.3,14.4,1.74,1.27),(71.9,13.23,.71,.83)],9)
    bulb(m,lip,13.25,0,64.7,.56,2.25,.4,10)
    for s in (-1,1):
        bulb(m,skin,3,7.5*s,68.1,1.66,1.02,2.8,9)
        bulb(m,cream,12.86,3.26*s,70.43,.62,1.64,.58,9)
        bulb(m,ink,13.36,3.26*s,70.4,.33,.62,.56,8)
        m.bar(hair,(13.8,1.6*s,72.05),(12.47,5.22*s,71.82),.43,7,.28)
    # Swept hairline dips behind the ears. One continuous asymmetrical cap.
    loops=[]
    for z, d, w, fringe in [(69.2,8.85,7.9,7.4),(72.65,10.05,8.67,4.8),
                             (76.8,10.1,8.8,2.6),(80.9,8.54,7.91,1.6),
                             (83.5,5.39,5.39,.86),(84.42,2,2,.22)]:
        loops.append([(4.7+d*cos(a),w*sin(a),z+fringe*cos(a)+.72*sin(a*2))
                      for a in [tau*i/20 for i in range(20)]])
    m.loft(loops,hair)
    if style=='Parka':
        bulb(m,hair,-4.75,0,76.4,4.8,5.4,5.55)
        bulb(m,trim,-7.2,0,74.4,3.5,4.15,3.8)
        tube(m,hair,[(-8,0,75,3.7),(-12,0,71,4.34),(-14,0,65,4.53),
                     (-14.4,0,58,3.72),(-15.8,0,53,2.76),(-18,0,50,1.22)],(0,1,0))
        for s in (-1,1):
            m.bar(hair,(9,6.6*s,75.93),(7,7.6*s,66.78),1.71,7,.38)
            bulb(m,copper,4.9,8*s,65.72,.76,.76,.89,8)
    elif style=='Jacke':
        # Close-cut beard and dark tortoiseshell glasses.
        contours(m,hair,[(59.8,9.43,3.82,3.79),(60.7,8.7,5.03,5.41),
                         (63.44,6.75,6.88,6.86),(64.08,7.05,5.94,6.18)],16)
        m.bar(ink,(14.35,-4,71.14),(14.35,4,71.14),.21,6)
        for s in (-1,1):
            m.bar(hair,(5.71,6.22*s,63.14),(6.1,7.44*s,69.66),1.25,8,.9)
            bulb(m,paint((.033,.056,.073)),14.23,3.65*s,70.32,.56,3.01,2.01)
            m.bar(ink,(13.98,6.08*s,71.22),(3.8,8.38*s,70.7),.33,6)
        for i in range(12):
            a=tau*i/12
            bulb(m,hair,4.78+7.86*cos(a),6.55*sin(a),78.65+2*cos(a),2.71,2.81,3.42,8)
    else:
        # Ribbed knit hat.
        contours(m,trim,[(73.9,4.65,10.15,9.3),(78.1,4.3,10.98,9.5),
                         (83,3.2,9.44,8.4),(86.32,1.4,6.28,5.67),(87.5,.5,2.4,2.05)])
        contours(m,trim,[(73.4,4.57,10.74,9.34),(73.88,4.57,11.12,9.62),
                         (77.29,4.31,11.33,9.96),(77.68,4.31,11.04,9.62)])
        m.box(cream,(4.1,-9.83,75.47),(3.1,.35,2.04))
        m.box(cream,(4.1,9.83,75.47),(3.1,.35,2.04))


def trunk(m, style, skin, hair, outer, trim, pants, shoes):
    contours(m,pants,[(-8,0,8.53,13.6),(-3,-.6,10.92,16.86),(7,0,10.15,15.88)])
    hem = -10.6 if style=='Parka' else -.83
    contours(m,outer,[(hem,.2,12.67,18.48),(hem+1.23,.13,13.04,18.78),
                      (4,.5,12.22,17.4),(14,.53,10.72,15.32),
                      (19,.9,11.1,15.47),(34,2,12.78,17.54),(42,2,13.19,18.34),
                      (48,1.8,11.96,19.5),(52.5,1.12,10.15,21.5),
                      (56,.71,8.62,19.75),(58.6,1.24,7.1,9.53),(59.2,1.61,6.52,6.24)],20)
    # Tailoring follows the chest slope.
    tube(m,ink,[(13.1,0,hem+.55,.38),(12.92,0,4,.38),(11.5,0,14,.38),
                (15.39,0,41,.38),(13.8,0,48,.38),(10.32,0,55,.38)],(0,1,0),6)
    for s in (-1,1):
        m.bar(outer,(9,12.64*s,4.11),(11.26,6.03*s,15.95),1.18,7)
    if style=='Rucksack':
        # Canvas backpack, flap, pouch, two straps and rolled hood.
        contours(m,trim,[(11.5,-14,5,11),(14.1,-15,7.1,14.66),
                          (42,-15.71,7.9,15.4),(48,-14,6.1,14.36),
                          (51,-13.7,4.26,10)],12,shape=.58)
        m.box(trim,(-23,0,24.5),(6,24,17),2.45)
        m.box(leather,(-25.73,0,30.23),(1.2,22.64,3.22),.55)
        m.box(copper,(-26.29,0,28.28),(1,3.26,4.35),.52)
        for s in (-1,1):
            tube(m,leather,[(-15,12*s,43,2.49),(-6,13*s,54,2.46),(2,12*s,58,2.56),
                            (10,11*s,51,2.52),(13.1,10*s,39,2.37),(10.5,12*s,30,2.12),
                            (0,15*s,22,2.05),(-12,13*s,20,2.01)],(0,1,0))
        bulb(m,outer,-5,0,56.5,9.83,13.36,6.8)
    if style=='Parka':
        contours(m,trim,[(51,2.45,8.59,10.46),(55,3.1,10.41,12.93),
                         (58,2.67,10.13,12.19),(61.49,2.74,9.51,9.14),(62.33,2.78,8.82,8.59)])
        tube(m,trim,[(10,-5,58,3.72),(13,-5,51,3.35),(15,-5,42,3.76),
                     (15.38,-5,30,3.42),(15,-4,25,3.05)],(0,1,0))
        for z in (4,13,22,31,40,49):
            x = 12.93 if z<18 else 14.3 if z<31 else 15.07 if z<49 else 13.45
            m.bar(copper,(x-1,2,z),(x+.65,2,z),.73,8)
    if style=='Jacke':
        contours(m,trim,[(33,11,4,1.21),(43,10.47,5.17,5.21),
                          (50,9.47,4.39,6.05),(56,7.15,3.61,6.82)])
        for s in (-1,1):
            m.bar(outer,(8.97,7.83*s,58.4),(15,1.18*s,35),2.1,7,1.2)
            m.box(outer,(13.85,9*s,38),(1.26,8.8,3.1),.6)
            m.bar(copper,(13.9,9*s,37.58),(14.91,9*s,37.58),.57,8)
    head(m,style,skin,hair,outer,trim)

def limbs(m, part, style, skin, hair, outer, trim, pants, shoes):
    if part == 'Oberschenkel':
        contours(m,pants,[(-49,.65,2.1,2.31),(-47.5,.57,5.22,5.11),
                          (-44,.51,6.51,6.45),(-40.3,.24,6.84,6.78),
                          (-25,.2,8.48,7.52),(-11,.65,9.77,7.85),
                          (-4,-.14,10.36,8.46),(3,-.13,9.16,7.73),(6,0,6.4,6)],12)
    elif part == 'Unterschenkel':
        contours(m,pants,[(-45,0,5.38,5.41),(-43.26,0,5.87,5.64),
                          (-41.48,.5,6.51,6.1),(-39.8,-.52,5.62,5.6),
                          (-36,.52,6.11,5.75),(-33,-.57,5.72,5.42),
                          (-23,-1,6.25,5.8),(-14,-1.03,7.61,6.54),
                          (-7,-.85,7.15,6.11),(-3,.36,6.79,6.48),
                          (.1,.09,6.29,6.21),(4,0,3.8,4.7)],12)
    elif part == 'Schuh':
        # The rocker sole lifts at both ends for heel strike and toe-off.
        outline=[(-7,-3.3),(-4.75,-4.75),(5,-4.97),(13,-5.51),(16.98,-4.83),
                 (19.16,-2.61),(19.6,0),(19.16,2.61),(16.98,4.83),(13,5.51),
                 (5,4.97),(-4.75,4.75),(-7,3.3),(-7.65,0)]
        m.loft([[(x,y*k,z+max(0,x-14)*.24+max(0,-5-x)*.18) for x,y in outline]
                for z,k in [(-8,.93),(-7.49,1),(-5.71,1),(-5.31,.94)]],
               rubber if style=='Parka' else cream)
        contours(m,shoes,[(-5.77,5.8,13.07,5.15),(-4.02,6.01,13.71,5.07),
                          (-2.32,5.5,12.41,4.96),(-1.28,3.71,10,4.9),
                          (1.66,1.08,7.26,4.64),(4.97,-.11,5.84,4.53)],16,shape=.7)
        for i in range(3):
            x=8.41+i*1.72
            z=1.97-i*.77
            m.bar(cream if style!='Rucksack' else rubber,(x,-3.26,z),(x,3.26,z),.32,6)
    elif part == 'Oberarm':
        contours(m,outer,[(-35.5,0,2.64,2.64),(-33.9,-.21,4.97,4.99),
                          (-31,.01,5.99,5.97),(-28,-.38,6.07,6.15),
                          (-24,.14,5.61,5.68),(-10,1.02,6.91,6.76),
                          (-2,.54,7.64,7.32),(2,.62,6.68,6.7),(4.89,.34,4.86,5.24),
                          (6.14,0,2,2.3)],12)
    elif part == 'Unterarm':
        contours(m,outer,[(-26.43,0,4.31,4.54),(-24.4,-.2,5.2,4.92),
                          (-22,.24,4.8,4.61),(-19,.5,5.53,5.07),
                          (-14,.14,5.34,5.09),(-7,.37,6.34,5.89),
                          (-2,.19,6,6),(.07,0,5.7,5.73),(4.41,0,2.6,2.72)],12)
        contours(m,trim if style=='Jacke' else outer,
                 [(-28.14,0,4.28,4.13),(-24.8,0,4.79,4.7)],12)
        contours(m,skin,[(-39,.22,3.3,1.7),(-37,.32,4.04,2.41),
                         (-33,.42,4.36,2.58),(-29,0,3.37,2.83),(-26,0,3.3,2.9)],11)
        m.bar(skin,(3.12,.06,-32),(5.38,.22,-37.94),1.52,8,1.07)
        for i in range(4):
            x=-2.77+1.88*i
            m.bar(skin,(x,0,-37.73),(x-.31,.06,-41.41+abs(i-2)*.84),1.1,7,.86)
    else:
        raise ValueError(part)


if __name__ == '__main__':
    from rotunde_crowd import JOINTS
    for outfit, palette in looks.items():
        for part, *_ in JOINTS:
            mesh=Kit()
            if part=='Rumpf':
                trunk(mesh,outfit,*palette)
            else:
                limbs(mesh,part,outfit,*palette)
            mesh.save(f'SM_Passant_{outfit}_{part}')
