"""Meshes for the upper theatre, stairwell, entrance, courtyard and interactive evidence."""
from math import sin,cos,pi,tau
from random import Random


def annex(Kit,palette):
    globals().update({k:palette[k] for k in ('chalk','cream','iron','slate','brass','pane','oak','tile','enamel','teal','lamp','warm','ceiling')})
    burgundy=('Plaster',(.37,.042,.026),107)
    blood=('Blood',(.84,.24,.14),90)
    paper=('Paper',(.98,.92,.72),50)
    def wall(m,x,y,size,rot=False,h=410,base=600,window=False,corners=(False,False),trim_shift=0.):
        n=Kit()
        # Flags are ordered from low to high world coordinates. Rotated
        # walls map local +X to -Y, so the two ends trade places.
        ends=corners[::-1] if rot else corners
        if window: n.window(0,size,h,corners=ends)
        else: n.wall(-size*.5,size*.5,0,h,corners=ends,trim_shift=trim_shift)
        m.part('Fensterwand' if window else 'Wand')
        m.loft_at(n,(x,y,base),rot)
    def landing(m,x,y,width,depth):
        m.part('Boden')
        m.box(tile,(x,y,588),(width,depth,24))
        m.part('Decke')
        m.box(ceiling,(x,y,1022),(width,depth,24))
    m=Kit()
    # Each step owns a single walkable surface. The stone tread and iron
    # nosing meet edge to edge, both supported by the recessed slate base.
    m.part('Boden')
    m.box(tile,(0,864,-8),(480,88,16))
    m.part('Treppenlauf')
    for j in range(36):
        y=908+(j+.5)*32
        top=600*(j+1)/36
        m.box(slate,(0,y,top-14),(460,32,20))
        m.box(chalk,(0,y+2,top-2),(460,28,4))
        m.box(iron,(0,y-14,top-2),(460,4,4))
    for d in (-1,1):
        m.part('Gelaender')
        for j in range(0,36,3):
            y=908+(j+.5)*32
            top=600*(j+1)/36
            m.bar(iron,(d*199,y,top),(d*199,y,top+96),3)
        m.part('Handlauf')
        m.bar(oak,(d*199,899,100),(d*199,2061,705),6,12)
        m.part('Wand')
        m.box(chalk,(d*240,1440,519),(20,1240,1038))
        for i in range(3):
            m.part('Fenster')
            y=1060+390*i
            m.box(iron,(d*227,y,262+194*i),(12,181,258))
            m.box(pane,(d*219,y,262+194*i),(7,161,240))
            # Stop the crossbars at the mullion instead of stacking their faces.
            for z in range(-2,3):
                for side in (-1,1):
                    m.box(iron,(d*212.5,y+side*41.75,262+194*i+44*z),(6,77.5,4))
            m.box(iron,(d*211.5,y,262+194*i),(8,6,240))
    m.part('Decke')
    m.box(ceiling,(0,1440,1023),(460,1240,26))
    m.part('Sturz')
    m.box(chalk,(0,826,771),(460,15,478))
    landing(m,1200,2300,2880,480)
    wall(m,-240,2300,480,True,window=True)
    wall(m,2640,2300,480,True,window=True)
    wall(m,360,2060,240,corners=(True,True))
    wall(m,1560,2060,1200,corners=(True,True))
    # Records corridor wraps around the theatre and enters through its west door.
    landing(m,720,705,480,2710)
    wall(m,480,705,2710,True)
    wall(m,960,930,2260,True)
    wall(m,840,-650,720,corners=(True,True))
    wall(m,1080,-200,240,corners=(True,True))
    wall(m,1080,-600,240,corners=(False,True))
    landing(m,1080,-400,240,400)
    for j in range(4):
        left=j%2==0
        x,width=(573.5,187) if left else (865,190)
        wall(m,x,180+j*490,width,corners=(left,not left))
        m.part('Balken')
        m.box(cream,(720,180+j*490,996),(461,44,32))
    for i in range(6):
        wall(m,i*480,2540,480,window=i%2==0,corners=(i==0,i==5))
        m.part('Balken')
        m.box(cream,(i*480,2300,997),(30,462,30))
    landing(m,2400,1505,480,1110)
    for x in (2160,2640):
        wall(m,x,1505,1110,True,corners=(True,False))
    m.save('SM_StairHall')

    # The upper theatre has a high coffered ceiling and a raised observation gallery.
    m=Kit()
    m.slab(0,0,2400,2000,740)
    beam_rows=(-751,-250,250,751)
    for d in (-1,1):
        for i in range(-2,3):
            if i==-1 and d==-1:
                # The west passage ceiling is at local z=410.
                m.part('Sturz')
                m.box(chalk,(-1200,-400,575.5),(19,400,329))
            else: wall(m,1200*d,i*400,400,True,740,0,i%2==0)
        wall(m,d*720,1000,960,False,740,0,corners=(d<0,d>0))
        wall(m,d*920,-1000,560,False,740,0,True,corners=(d<0,d>0))
        m.part('Galerie')
        m.box(slate,(d*1020,0,277),(360,1980,32))
        m.part('Gelaender')
        for j in range(-9,10): m.bar(iron,(d*835,j*100,290),(d*835,j*100,402),3)
        m.part('Handlauf')
        for z in (321,401): m.bar(oak,(d*835,-990,z),(d*835,990,z),5)
        for y in beam_rows:
            m.part('Saeule')
            for z0,z1,r,mat in [(0,33,45,slate),(33,258,32,teal),(258,298,48,cream),(298,691,27,cream),(691,740,44,slate)]:
                m.bar(mat,(d*861,y,z0),(d*861,y,z1),r,16)
    # Each beam spans both rows of columns and is only built once.
    for y in beam_rows:
        m.part('Balken')
        m.box(cream,(0,y,710),(2382,38,64))
    wall(m,0,-1000,1280,False,740,0)
    m.part('Sturz')
    m.box(chalk,(0,1000,577),(480,22,326))
    m.part('Torbogen')
    for d in (-1,1): m.box(iron,(d*231.5,1000,207),(17,44,414))
    m.arch(440,321,103,54,23,cream,1000)
    m.part('Bodenringe')
    for r in (503,526,560):
        m.loft([[(cos(a)*(r+b),sin(a)*(r+b),z) for b,z in ((0,0),(5,0),(5,.5),(0,.5))]
                for a in [tau*i/112 for i in range(113)]],slate)
    for i in range(8):
        m.part('Leuchte')
        x,y=420*cos(i*pi/4),420*sin(i*pi/4)
        m.bar(iron,(x,y,740),(x,y,538),3)
        m.bar(brass,(x,y,538),(x,y,502),13,12,30)
        m.bar(warm,(x,y,502),(x,y,493),26,14,12)
    m.save('SM_Theatre')

    def portal(name,half,h):
        m=Kit()
        m.part('Schwelle')
        m.box(iron,(0,0,1),(24,half*2-27,2))
        for d in (-1,1):
            # Give each door its own backing so editing a leaf leaves no
            # solid sheet across the opening. The frame covers the outer edges.
            m.part('Torfluegel_Links' if d>0 else 'Torfluegel_Rechts')
            c=half*.5*d
            m.box(iron,(0,(half-2.5)*.5*d,(h-2)*.5),(23,half-2.5,h-6))
            m.box(oak,(12,c,h*.48+1.5),(15,half-7,h*.96-3),2)
            for z,l in ((h*.24,h*.35),(h*.665,h*.38)):
                m.box(brass,(20,c,z),(3,half*.8,l))
                m.box(iron if z>h/2 else burgundy,(22,c,z),(4,half*.8-9,l-10))
            for k in range(-2,3):
                m.box(pane,(24,c+k*half*.14,h*.665),(2,half*.124,h*.345))
            for k in range(1,4): m.box(iron,(27,c,h*(.48+k*.092)),(4,half*.74,5))
            m.box(brass,(24,c,h*.46),(8,half*.9,8))
            m.bar(brass,(32,16*d,h*.30),(32,16*d,h*.51),3.7)
            for z in (.3,.51): m.bar(iron,(19,16*d,h*z),(32,16*d,h*z),4.6)
            m.part('Torpfosten')
            m.box(slate,(10,(half+12)*d,(h-3)*.5),(58,29,h-79))
            for z in (19,h-22): m.box(cream,(10,(half+12)*d,z),(76,51,38))
        m.part('Sturz')
        m.box(iron,(16,0,h+20),(56,half*2+88,48))
        for z in (h,h+40): m.box(brass,(45,0,z),(5,half*2+86,4))
        m.box(cream,(15,0,h+52),(76,half*2+100,16))
        m.save(name)
    portal('SM_MainGate',213,368)
    portal('SM_ExitGate',139,274)

    # Portable alternator. Front faces +X.
    m=Kit()
    m.box(iron,(0,0,21),(88,158,12),2)
    for x in (-34,34):
        m.bar(iron,(x,-76,130),(x,76,130),4)
    for side in (-1,1):
        for x in (-34,34):
            m.bar(iron,(x,side*76,16),(x,side*76,130),4)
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
            wall(m,x*d,1955,1690,True,380,0,trim_shift=.35 if x==5000 else 0.)
        for i in range(3):
            wall(m,4700*d+(-1)**i*170.5,1510+i*483,259,False,380,0,corners=(i%2==1,i%2==0))
            m.part('Balken')
            m.box(cream,(4700*d,1510+i*483,368),(581,33,28))
        wall(m,d*5000,3320,1040,True,380,0,True)
        wall(m,d*2200,2800,4400,False,380,0,corners=(d<0,d>0))
    m.slab(0,3320,10000,1040)
    bay=10000/19
    for i in range(-9,10):
        wall(m,i*bay,3840,bay,False,380,0,i%3==0,corners=(i==-9,i==9))
        m.part('Balken')
        m.box(cream,(i*bay,3320,369),(30,1022,26))
    for i in (-3,-2,-1,0,1,2,3):
        x=i*1220
        wall(m,x,3320,788,False,380,0)
        offset=398 if i%2==0 else -398
        wall(m,x+offset,2980,360,True,380,0,corners=(True,False))
        wall(m,x-offset,3660,360,True,380,0,corners=(False,True))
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
                # Keep overlapping spatter bases at distinct depths inside the wall.
                m.bar(blood,(-.01*(6*i+k),b,c),(.38,b,c),rng.uniform(.09,.55),5)
        m.save('SM_Script'+str(idx))
    m=Kit()
    for r in (354,365,393):
        m.loft([[(cos(a)*(r+b),sin(a)*(r+b),z) for b,z in ((0,0),(6,0),(6,1),(0,1))]
                for a in [tau*i/120 for i in range(121)]],blood)
    points=[(355*sin(2*tau*i/5),355*cos(2*tau*i/5)) for i in range(6)]
    for i,(p,q) in enumerate(zip(points,points[1:])):
        # Stagger the strokes by 2 mm at crossings. The tips still intersect.
        z=.6+i*.2
        m.bar(blood,(*p,z),(*q,z),5,8)
    for j in range(25):
        a=tau*j/25
        for k in range(3):
            dx,dy=rng.uniform(-11,11),rng.uniform(-11,11)
            # The seal is 1 cm above the floor. Sink each candle foot into
            # that gap so its base doesn't flicker against the painted ring.
            p=(383*cos(a)+dx,383*sin(a)+dy,-.4-.2*k)
            h=rng.uniform(13,42)
            m.bar(paper,p,(*p[:2],h),3.7,9)
            m.bar(warm,(*p[:2],h),(*p[:2],h+7),1.7,7,.2)
        for k in range(7):
            r=rng.uniform(330,430)
            b=a+rng.uniform(-.2,.2)
            x,y=cos(b)*r,sin(b)*r
            m.bar(blood,(x,y,-.15-.04*k),(x,y,.38+.04*k),rng.uniform(.4,4.6),7)
    m.save('SM_Binding')
    # A separate, enclosed dawn courtyard for the final successful crossing.
    m=Kit()
    m.part('Boden')
    m.box(slate,(0,0,-13),(3100,3000,26))
    m.part('Pflaster')
    for i in range(-6,7):
        for d in (-1,1):
            m.box(cream,(i*192,d*85,0),(190,167,2))
    for i in range(4):
        n=Kit()
        # Fence bays terminate at the post faces. Shared corners belong to
        # neither run, so rotating or moving one side cannot expose doubles.
        posts=[(-1190,35)]+[(395*j,28.5) for j in range(-2,3)]+[(1190,35)]
        for (x0,r0),(x1,r1) in zip(posts,posts[1:]):
            left,right=x0+r0,x1-r1
            center=(left+right)*.5
            n.box(slate,(center,1190,63),(right-left,48,126))
            for j in range(13):
                x=left+(right-left)*(j+.5)/13
                n.bar(iron,(x,1190,120),(x,1190,294),3.1)
                n.bar(iron,(x,1190,294),(x,1190,318),6,7,.3)
            for z in (148,254): n.box(iron,(center,1190,z),(right-left,9,10))
        for j in range(-2,3):
            n.box(chalk,(395*j,1190,152.75),(57,70,305.5))
            n.box(cream,(395*j,1190,319),(79,83,27))
        m.part('Zaun')
        if i>=2:
            n.verts=[(-x,-y,z) for x,y,z in n.verts]
        m.loft_at(n,(0,0,0),i%2==1)
    for x in (-1190,1190):
        for y in (-1190,1190):
            m.part('Eckpfeiler')
            m.box(chalk,(x,y,152.75),(70,70,305.5))
            m.box(cream,(x,y,319),(83,83,27))
    def tree(p,h,r,angle,depth):
        q=(p[0]+h*sin(angle),p[1]+rng.uniform(-.3,.3)*h,p[2]+h*cos(angle))
        m.bar(oak,p,q,r,6,r*.67)
        if depth:
            for d in (-1,1): tree(q,h*rng.uniform(.64,.84),r*.64,angle+d*rng.uniform(.27,.75),depth-1)
    for side in (-1,1):
        for i in range(6):
            m.part('Baum')
            tree((-1040+i*384,rng.uniform(382,995)*side,0),rng.uniform(158,280),22,rng.uniform(-.17,.17),5)
    m.save('SM_Court')
