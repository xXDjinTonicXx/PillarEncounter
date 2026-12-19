"""Meshes for the upper theatre, stairwell, entrance, courtyard and interactive evidence."""
from math import sin,cos,pi,tau
from random import Random


def annex(Kit,palette):
    globals().update({k:palette[k] for k in ('chalk','cream','iron','slate','brass','pane','oak','tile','enamel','teal','lamp','warm','ceiling')})
    burgundy=('Plaster',(.37,.042,.026),107)
    blood=('Blood',(.84,.24,.14),90)
    paper=('Paper',(.98,.92,.72),50)
    def wall(m,x,y,size,rot=False,h=410,base=600,window=False):
        n=Kit()
        if window: n.window(0,size,h)
        else: n.wall(-size*.5,size*.5,0,h)
        m.loft_at(n,(x,y,base),rot)
    m=Kit()
    # First flight rises 6m in thirty-six 17cm steps. Treads and rails follow the rise.
    m.box(tile,(0,864,-8),(480,88,16))
    for j in range(36):
        y=908+(j+.5)*32
        top=600*(j+1)/36
        m.box(slate,(0,y,top-12),(480,32,24))
        m.box(chalk,(0,y,top-2),(480,32,4))
        m.box(iron,(0,y-14,top-.4),(480,4,1))
        if j%3==0:
            for d in (-1,1): m.bar(iron,(d*199,y,top),(d*199,y,top+96),3)
    for d in (-1,1):
        m.bar(oak,(d*199,899,100),(d*199,2061,705),6,12)
        m.box(chalk,(d*240,1440,519),(20,1240,1038))
        for i in range(3):
            y=1060+390*i
            m.box(iron,(d*227,y,262+194*i),(12,181,258))
            m.box(pane,(d*219,y,262+194*i),(7,161,240))
            for z in range(-2,3):
                m.box(iron,(d*213,y,262+194*i+44*z),(7,161,4))
            m.box(iron,(d*213,y,262+194*i),(7,6,240))
    m.box(ceiling,(0,1440,1023),(480,1240,26))
    m.box(chalk,(0,826,772),(480,15,480))
    m.box(tile,(1200,2300,588),(2880,480,24))
    m.box(ceiling,(1200,2300,1022),(2880,480,24))
    wall(m,-240,2300,480,True,window=True)
    wall(m,2640,2300,480,True,window=True)
    wall(m,360,2060,240)
    wall(m,1560,2060,1200)
    # Records corridor wraps around the theatre and enters through its west door.
    m.box(tile,(720,705,588),(480,2710,24))
    m.box(ceiling,(720,705,1022),(480,2710,24))
    wall(m,480,705,2710,True)
    wall(m,960,930,2260,True)
    wall(m,840,-650,720)
    wall(m,1080,-200,240)
    wall(m,1080,-600,240)
    m.box(tile,(1080,-400,588),(240,400,24))
    m.box(ceiling,(1080,-400,1022),(240,400,24))
    for j in range(4):
        x=571 if j%2==0 else 866
        wall(m,x,180+j*490,192)
        m.box(cream,(720,180+j*490,995),(480,44,30))
    for i in range(6):
        wall(m,i*480,2540,480,window=i%2==0)
        m.box(cream,(i*480,2300,996),(30,480,28))
    m.box(tile,(2400,1505,588),(480,1110,24))
    m.box(ceiling,(2400,1505,1022),(480,1110,24))
    for x in (2160,2640):
        wall(m,x,1505,1110,True)
    m.save('SM_StairHall')

    # The upper theatre has a high coffered ceiling and a raised observation gallery.
    m=Kit()
    m.slab(0,0,2400,2000,740)
    for d in (-1,1):
        for i in range(-2,3):
            if i==-1 and d==-1:
                m.box(chalk,(-1200,-400,575),(19,400,330))
            else: wall(m,1200*d,i*400,400,True,740,0,i%2==0)
        wall(m,d*720,1000,960,False,740,0)
        wall(m,d*920,-1000,560,False,740,0,True)
        m.box(slate,(d*1020,0,277),(360,1980,32))
        for j in range(-9,10): m.bar(iron,(d*835,j*100,290),(d*835,j*100,402),3)
        for z in (321,401): m.bar(oak,(d*835,-990,z),(d*835,990,z),5)
        for y in (-751,-250,250,751):
            for z0,z1,r,mat in [(0,33,45,slate),(33,258,32,teal),(258,298,48,cream),(298,691,27,cream),(691,740,44,slate)]:
                m.bar(mat,(d*861,y,z0),(d*861,y,z1),r,16)
            m.box(cream,(0,y,709),(2400,38,62))
    wall(m,0,-1000,1280,False,740,0)
    m.box(chalk,(0,1000,577),(480,22,326))
    for d in (-1,1): m.box(iron,(d*232,1000,207),(18,44,414))
    m.arch(440,321,103,54,23,cream,1000)
    for r in (503,526,560):
        m.loft([[(cos(a)*(r+b),sin(a)*(r+b),z) for b,z in ((0,0),(5,0),(5,.5),(0,.5))]
                for a in [tau*i/112 for i in range(113)]],slate)
    for i in range(8):
        x,y=420*cos(i*pi/4),420*sin(i*pi/4)
        m.bar(iron,(x,y,740),(x,y,538),3)
        m.bar(brass,(x,y,538),(x,y,502),13,12,30)
        m.bar(warm,(x,y,502),(x,y,493),26,14,12)
    m.save('SM_Theatre')

    def portal(name,half,h):
        m=Kit()
        m.box(iron,(0,0,h*.5),(23,half*2+40,h))
        for d in (-1,1):
            c=half*.5*d
            m.box(oak,(12,c,h*.48),(15,half-5,h*.96),2)
            for z,l in ((h*.24,h*.35),(h*.665,h*.38)):
                m.box(brass,(20,c,z),(3,half*.8,l))
                m.box(iron if z>h/2 else burgundy,(22,c,z),(4,half*.8-9,l-10))
            for k in range(-2,3):
                m.box(pane,(24,c+k*half*.14,h*.665),(2,half*.124,h*.345))
            for k in range(1,4): m.box(iron,(27,c,h*(.48+k*.092)),(4,half*.74,5))
            m.box(brass,(24,c,h*.46),(8,half*.9,8))
            m.bar(brass,(32,16*d,h*.30),(32,16*d,h*.51),3.7)
            for z in (.3,.51): m.bar(iron,(20,16*d,h*z),(32,16*d,h*z),4.6)
            m.box(slate,(10,(half+12)*d,h*.5),(58,29,h))
            for z in (19,h-22): m.box(cream,(10,(half+12)*d,z),(76,51,38))
        m.box(iron,(16,0,h+20),(56,half*2+88,48))
        for z in (h,h+40): m.box(brass,(45,0,z),(5,half*2+86,4))
        m.box(cream,(15,0,h+52),(76,half*2+100,16))
        m.save(name)
    portal('SM_MainGate',213,368)
    portal('SM_ExitGate',139,274)

    # Portable alternator. Front faces +X.
    m=Kit()
    m.box(iron,(0,0,21),(88,158,12),2)
    for side in (-1,1):
        for x in (-34,34):
            m.bar(iron,(x,side*76,15),(x,side*76,130),4)
            m.bar(iron,(x,-76,130),(x,76,130),4)
            m.bar(iron,(x,side*66,15),(x,side*81,15),15,18)
            m.bar(brass,(x,side*81,15),(x,side*82,15),7,12)
        m.bar(iron,(-34,76*side,130),(34,76*side,130),4)
    m.box(brass,(1,0,112),(75,138,29),4)
    m.bar(iron,(0,-42,124),(0,-42,134),11,14)
    m.bar(enamel,(0,-69,59),(0,21,59),32,24)
    for i in range(-6,2): m.bar(iron,(0,i*10,59),(0,i*10+4,59),34,20)
    m.box(burgundy,(0,43,61),(58,46,68),3)
    m.box(iron,(39,28,84),(10,96,59),1)
    for y in (0,25):
        m.bar(brass,(44,y,93),(46,y,93),11,20)
        m.bar(paper,(46,y,93),(47,y,93),9,20)
        m.bar(iron,(48,y,89),(48,y+4,99),.7)
    for y in (0,13,26,39): m.bar(brass,(44,y,67),(48,y,67),3)
    m.bar(iron,(45,58,77),(61,58,105),3.5)
    m.bar(burgundy,(61,48,105),(61,68,105),4.9)
    m.save('SM_Diesel')
    m=Kit()
    m.box(oak,(0,0,0),(1.2,38,51),.6)
    m.box(paper,(.8,0,0),(.61,35,48))
    m.box(iron,(1.8,0,23),(1.5,13,5))
    m.box(brass,(2.6,0,23),(.3,11,1))
    for z in (13,-16): m.box(burgundy,(1.15,0,z),(.14,31,.32))
    for i in range(6): m.box(slate,(1.15,0,8-3.9*i),(.11,30,.08))
    m.save('SM_CaseFile')

    # A full service route behind both glass links. Offset partitions leave multiple choices.
    m=Kit()
    for d in (-1,1):
        m.slab(4700*d,1955,600,1690)
        for x in (4400,5000):
            wall(m,x*d,1955,1690,True,380,0)
        for i in range(3):
            wall(m,4700*d+(-1)**i*169,1510+i*483,256,False,380,0)
            m.box(cream,(4700*d,1510+i*483,367),(600,33,26))
        wall(m,d*5000,3320,1040,True,380,0,True)
        wall(m,d*2199,2800,4400,False,380,0)
    m.slab(0,3320,10000,1040)
    for i in range(-9,10):
        wall(m,i*526.32,3840,526.32,False,380,0,i%3==0)
        m.box(cream,(i*526.32,3320,368),(30,1040,24))
    for i in (-3,-2,-1,0,1,2,3):
        x=i*1220
        wall(m,x,3320,788,False,380,0)
        if i%2==0:
            wall(m,x+398,2980,360,True,380,0)
            wall(m,x-398,3660,360,True,380,0)
        else:
            wall(m,x+398,3660,360,True,380,0)
            wall(m,x-398,2980,360,True,380,0)
    m.save('SM_Service')

    # The lettering is modelled from irregular pen strokes, not a UI decal.
    rng=Random(76)
    letters={'A':['09 40 89','26 66'],'B':['09 00 60 81 83 64 04','64 85 88 69 09'],
        'E':['80 00 09 89','04 64'],'F':['09 00 80','04 64'],'G':['81 60 20 02 07 29 69 87 85 45'],
        'I':['10 70','40 49','19 79'],'L':['00 09 89'],'N':['09 00 89 80'],
        'O':['20 60 82 87 69 29 07 02 20'],'R':['09 00 60 82 83 65 05','45 89'],
        'S':['81 60 20 02 24 65 87 69 29 08'],'T':['00 80','40 49'],'U':['00 07 29 69 87 80'],
        'W':['00 19 44 79 80'],'H':['00 09','80 89','04 84'],'C':['81 60 20 02 07 29 79 88'],
        'D':['09 00 50 82 87 59 09'],'V':['00 49 80'],'Z':['00 80 09 89']}
    for idx,words in enumerate(('ER LOG','ES BRENNT','SAG UNSERE NAMEN')):
        m=Kit()
        h=min(24,125/len(words)*.91)
        for i,ch in enumerate(words):
            y=(i-len(words)/2)*h*1.14
            z=rng.uniform(-2.8,2.8)+y*.055
            for line in letters.get(ch,[]):
                path=[(.45,y+(int(t[0])+.14*(9-int(t[1])))*h*.107+rng.uniform(-.6,.6),z+(4-int(t[1]))*h*.14) for t in line.split()]
                for a,b in zip(path,path[1:]):
                    m.bar(blood,a,b,h*.074,6,h*.051)
                if rng.random()<.54:
                    a=min(path,key=lambda p:p[2])
                    m.bar(blood,a,(a[0],a[1]+.45,a[2]-rng.uniform(4,23)),.52,5,.11)
            for k in range(6):
                b=y+rng.uniform(-3,9)
                c=z+rng.uniform(-24,17)
                m.bar(blood,(0,b,c),(.38,b,c),rng.uniform(.09,.55),5)
        m.save('SM_Script'+str(idx))
    m=Kit()
    for r in (354,365,393):
        m.loft([[(cos(a)*(r+b),sin(a)*(r+b),z) for b,z in ((0,0),(6,0),(6,1),(0,1))]
                for a in [tau*i/120 for i in range(121)]],blood)
    points=[(355*sin(2*tau*i/5),355*cos(2*tau*i/5),1) for i in range(6)]
    for p,q in zip(points,points[1:]):
        m.bar(blood,p,q,5,8)
    for j in range(25):
        a=tau*j/25
        for k in range(3):
            dx,dy=rng.uniform(-11,11),rng.uniform(-11,11)
            p=(383*cos(a)+dx,383*sin(a)+dy,0)
            h=rng.uniform(13,42)
            m.bar(paper,p,(*p[:2],h),3.7,9)
            m.bar(warm,(*p[:2],h),(*p[:2],h+7),1.7,7,.2)
        for k in range(7):
            r=rng.uniform(330,430)
            b=a+rng.uniform(-.2,.2)
            m.bar(blood,(cos(b)*r,sin(b)*r,0),(cos(b)*r,sin(b)*r,.47),rng.uniform(.4,4.6),7)
    m.save('SM_Binding')
    # A separate, enclosed dawn courtyard for the final successful crossing.
    m=Kit()
    m.box(slate,(0,0,-13),(3100,3000,26))
    for i in range(-6,7):
        for d in (-1,1):
            m.box(cream,(i*192,d*85,0),(190,167,2))
    for i in range(4):
        n=Kit()
        n.box(slate,(0,1190,63),(2400,48,126))
        for j in range(-48,49):
            n.bar(iron,(25*j,1190,120),(25*j,1190,294),3.1)
            n.bar(iron,(25*j,1190,294),(25*j,1190,318),6,7,.3)
        for z in (148,254): n.box(iron,(0,1190,z),(2400,9,10))
        for j in range(-3,4):
            n.box(chalk,(395*j,1190,162),(57,70,324))
            n.box(cream,(395*j,1190,319),(79,83,27))
        m.loft_at(n,(0,0,0),i%2==1) if i<2 else None
        if i>=2:
            n.verts=[(-x,-y,z) for x,y,z in n.verts]
            m.loft_at(n,(0,0,0),i%2==1)
    def tree(p,h,r,angle,depth):
        q=(p[0]+h*sin(angle),p[1]+rng.uniform(-.3,.3)*h,p[2]+h*cos(angle))
        m.bar(oak,p,q,r,6,r*.67)
        if depth:
            for d in (-1,1): tree(q,h*rng.uniform(.64,.84),r*.64,angle+d*rng.uniform(.27,.75),depth-1)
    for side in (-1,1):
        for i in range(6):
            tree((-1040+i*384,rng.uniform(382,995)*side,0),rng.uniform(158,280),22,rng.uniform(-.17,.17),5)
    m.save('SM_Court')
