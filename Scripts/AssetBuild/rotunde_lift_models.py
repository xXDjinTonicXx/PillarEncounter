"""Modular through-car, in cm. Run with Blender in background."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from create_rotunde import Kit,brass,iron,black,oak,gold
from rotunde_storage import cream,walnut,dark,mint,steel
burnished=('Iron',(.41,.235,.102),80)
jade=('Iron',(.13,.25,.221),160)
panel=('Wood',(.54,.235,.107),123)
floor=('Stone',(.23,.275,.25),117)
lit=('Stadtglas',(.61,.45,.226),60)
button=('Stadtlicht',(.83,.37,.075),60)
cool=('Stadtblau',(.39,.64,.78),60)

def trim(m,x,y,z,w,h,mat=brass,d=.96):
    for k in (-1,1):
        m.box(mat,(x+k*(w-d)/2,y,z),(d,.75,h))
        m.box(mat,(x,y,z+k*(h-d)/2),(w-2*d,.75,d))


def portal():
    # The side pockets receive the two independently sliding door leaves.
    m=Kit()
    m.box(jade,(0,0,320),(488,37,120))
    for k in (-1,1):
        x=k*176
        for sign in (-1,1):
            m.box(iron,(x,sign*13.4,130),(136,9.2,260))
            m.box(jade,(x,sign*19,130),(132,2,258))
            m.box(black,(k*118,sign*20.8,130),(19,2,258))
            m.box(burnished,(k*117,sign*22.2,130),(13,1.3,255))
            for col in (111,123):
                m.box(gold,(k*col,sign*23.2,132),(1.2,.56,251))
            for n in range(5):
                m.bar(brass,(k*117,sign*22,18+n*56),(k*117,sign*24,18+n*56),1,10)
            trim(m,k*183,20.54*sign,130,103,241,burnished,1.5)
            m.box(black,(x,sign*21,8),(135,2.1,13))
            m.box(steel,(x,sign*22.2,14),(134,1.1,2))
    for sign in (-1,1):
        m.box(black,(0,19.5*sign,284),(274,2,47))
        trim(m,0,21*sign,284,266,42,brass,1.75)
        for k in (-1,1):
            for i in range(4):
                m.box(brass,(k*75,21.6*sign,279.5+3*i),(76-7*i,1.,1.5))
        m.box(iron,(0,22.2*sign,284),(59,2.4,37))
        trim(m,0,24*sign,284,55,33,burnished)
        m.box(dark,(0,23.9*sign,284),(52,.7,30))
        m.box(black,(0,19.6*sign,315),(310,2.,9))
        m.box(brass,(0,21*sign,315),(301,.72,3))
    return m


def leaf():
    m=Kit()
    m.box(black,(0,0,130),(108,5,259.2))
    for sign in (-1,1):
        m.box(walnut,(0,3.05*sign,130),(106.8,1,258))
        for z,h in ((55,78),(178,148)):
            m.box(panel,(0,3.9*sign,z),(90,.6,h))
            trim(m,0,4.76*sign,z,94,h+2,burnished,1.58)
            trim(m,0,4.42*sign,z,85,h-6,brass,.58)
        m.box(steel,(0,4.12*sign,6),(107,1.05,10))
        for i in range(8):
            m.box(black,(0,4.6*sign,158+i*3.4),(37,1.,2))
        trim(m,0,5.73*sign,170,41,31,brass,1.3)
        for k in (-1,1):
            m.box(brass,(k*51,4.03*sign,130),(1.6,.7,255))
            for z in (139,201):
                m.box(burnished,(k*22,4.6*sign,z),(43,1,1))
    return m


def call():
    m=Kit()
    m.box(dark,(0,1.2,0),(20,2.4,47),.55)
    m.box(burnished,(0,3,0),(18,1.08,44),.5)
    trim(m,0,3.96,0,16,42,brass)
    for k in (-1,1):
        for j in (-1,1):
            m.bar(iron,(k*6,3,j*18),(k*6,4.3,j*18),.71,10)
        m.bar(black,(0,3.8,9*k),(0,5,9*k),6.6,32)
        m.bar(brass,(0,5.1,9*k),(0,5.9,9*k),5.65,32)
        m.bar(button,(0,6.,9*k),(0,6.42,9*k),4.6,32)
        for j in (-1,1):
            m.bar(black,(j*2.7,6.56,k*8),(0,6.56,k*11),.65,8)
    return m


def inner():
    m=Kit()
    # Openings in the panelling reveal the moving shaft markers.
    for sign in (-1,1):
        x=sign*162
        for z,h in ((59,118),(259,82)):
            m.box(walnut,(x,0,z),(6,320,h))
        for k in (-1,1):
            m.box(jade,(x,k*116,168),(6,88,100))
            m.box(panel,(sign*158,k*117,165),(1.72,74,85))
            for q in (-1,1):
                m.box(brass,(sign*156.56,k*117+q*34,165),(.9,.91,80))
        m.box(black,(sign*182,0,168),(4,160,119))
        for k in range(-5,6):
            m.bar(iron,(sign*161,k*13,119),(sign*161,k*13,217),1.27,8)
        for z in (118,218,287,8):
            m.box(brass,(sign*157.3,0,z),(2.6,318,3.6))
        for k in (-1,1):
            m.box(black,(sign*167,k*74,168),(24,3,99))
            m.box(burnished,(sign*158,k*72,168),(3,3,99))
            m.bar(iron,(sign*159,k*120,93),(sign*146,k*120,93),2.3,12)
        m.bar(brass,(sign*146,-147,93),(sign*146,147,93),3.12,18)
        m.box(iron,(sign*159,0,18),(1,319,11))
    return m


def deck():
    m=Kit()
    m.box(floor,(0,0,-8),(330,360,16))
    for k in (-1,1):
        m.box(brass,(k*145,0,.24),(2,309,.48))
        m.box(brass,(0,k*153,.26),(286,2,.52))
        m.box(iron,(0,k*170,.3),(327,19,.6))
        for j in (-1,1):
            m.box(steel,(0,k*170+5*j,.75),(325,1.85,.3))
    for x in (-97,-49,0,49,97):
        m.box(black,(x,0,.08),(.67,298,.16))
    return m


def top():
    m=Kit()
    m.box(iron,(0,0,306),(330,319,12))
    m.box(mint,(0,0,298),(296,292,4))
    m.box(black,(0,0,293),(158,202,6))
    for k in (-1,1):
        m.box(brass,(k*78,0,288),(2.7,199,3))
        m.box(brass,(0,k*100,288),(153,2.7,3))
        for j in (-1,0,1):
            m.box(lit,(k*37.5,j*63,289),(71,60,2))
    return m


def streak():
    m=Kit()
    for k in (-1,1):
        for i in range(-1,3):
            z=i*360+61
            m.box(iron,(k*174,0,z),(5,151,64))
            m.box(cool,(k*170,0,z),(2,148,19))
    return m


for name,fn in [('Rahmen',portal),('Fluegel',leaf),('Rufknopf',call),
                ('Kabine',inner),('Boden',deck),('Decke',top),('Schacht',streak)]:
    fn().save('SM_Lift_'+name)
