"""Hand-placed clinic dressing in cm. Local -Y faces into the room.
Coordinates are local to the indicated floor. Leave story, batteries and door swings clear.
"""
from math import cos,sin,radians

PROPS={
    'KofferLeder':'Lederkoffer','KofferGruen':'Reisekoffer','Waeschewagen':'Schmutzwäsche',
    'StellwandNatur':'Paravent, Leinen','StellwandGruen':'Paravent, Grün',
    'Gepaeckwagen':'Gepäckwagen','Infusion':'Infusionsständer','Wolldecken':'Wolldecken',
    'Diensttafel':'Aushang','Sehtest':'Sehtafel','Kabel':'Kabelschlaufe',
    'Verlaengerung':'Verlängerungskabel','Leitung':'Rohrbündel','Absperrventil':'Absperrventil',
    'Putzbruch':'Abgeplatzter Putz','Personalakte':'Offene Akte','Notleuchte':'Lose Leuchte',
    'Tonne':'Metalltonne','Kanister':'Kanister','Banner':'Zerschlissenes Stationsbanner'
}
SOLID={'Waeschewagen','StellwandNatur','StellwandGruen','Gepaeckwagen','Tonne'}


class Ward:
    def __init__(self,data,level):
        self.level=level
        self.origin={'ground':6,'upper':406,'basement':-394}[level]
        self.block=data if level=='ground' else data[level]
        self.folder='Flur'

    def __call__(self,name,x,y,yaw=0,z=.08,solid=None,scale=1,label=None):
        rows=self.block['actors']
        model='SM_Klinik_'+name if name in PROPS else name
        rows.append(dict(floor=self.level,folder='Ausstattung/'+self.folder,name=model,
                         p=[x,y,self.origin+z],yaw=yaw,label=label or PROPS.get(name,name.split('/')[-1].removeprefix('SM_').replace('_',' ')),
                         scale=[scale]*3 if isinstance(scale,(int,float)) else scale,
                         solid=name in SOLID if solid is None else solid,tags=[]))

    def board(self,x,y,yaw,title='SCHICHTPLAN'):
        self('Diensttafel',x,y,yaw,203)
        a=radians(yaw)
        self('@text',x+5.33*sin(a),y-5.33*cos(a),yaw-90,239,label=title)
        self.block['actors'][-1]['size']=8

    def luggage(self,x,y,a,blanket=False):
        self('Gepaeckwagen',x,y,a)
        self('KofferLeder',x,y,a+4,19.69)
        self('KofferGruen',x,y,a-5,46.84)
        if blanket:self('Wolldecken',x,y,a+7,74.1,scale=.84)

    def ducts(self,x,y,yaw,count):
        a=radians(yaw)
        for i in range(count):
            self('Leitung',x+i*396*cos(a),y+i*396*sin(a),yaw,347)

    def remnants(self,marks):
        for i,(x,y,a) in enumerate(marks):
            self('Putzbruch',x,y,a,.33,scale=(.75+.11*(i%4),.84+.08*(i%3),1.))


def cells(w):
    # Work in the doorway's coordinate space. The bed alternates sides.
    for x0,y0,x1,y1,kind,no in w.block['zones']:
        if kind!='cell':continue
        n=int(no)
        if n in (21,27):continue
        w.folder=f'Patientenzimmer/{n:02}'
        x,y=(x0+x1)/2,(y0+y1)/2
        if n<8 or 23<=n<=25:x,y,a=x,y1,180
        elif n<14:x,y,a=x0,y,-90
        else:x,y,a=x,y0,0
        width,depth=(x1-x0,y1-y0) if a!=-90 else (y1-y0,x1-x0)
        s=1 if n%2 else -1
        def at(name,u,v,d=0,z=.1,**kw):
            b=radians(a)
            w(name,x+cos(b)*u-sin(b)*v,y+cos(b)*v+sin(b)*u,a+d,z,**kw)
        if n in (1,3,5,6,9,13,16,19,23,25,26,28):
            at('Infusion',s*(width/2-175),depth-116,(-13*n)%81-38)
        if n in (2,4,8,11,15,17,20,22,24,28):
            at('KofferLeder' if n%3 else 'KofferGruen',s*(width/2-76),depth-296,-11*n%41-17)
        if n in (1,3,4,5,26):
            at('StellwandGruen' if n%2 else 'StellwandNatur',s*(width/2-199),depth-299,90+s*7)
        if n in (2,6,7,10,12,16,18,19,24,25,28):
            at('Wolldecken',-s*(width/2-56),depth-149,13*n%50-24,scale=.79)
        if n in (3,5,9,11,13,18,20,22,26):
            at('Personalakte',-51*s,depth*.53,49*n%360)
        if n in (1,4,6,8,12,14,17,19,23,25,26):
            at('Putzbruch',s*(width/2-37),depth*.47,90,.33,scale=.59)
        if n in (3,7,11,14,18,20,24,28):
            at('Kabel',s*(width/2-70),depth*.53,90,379)
        if n in (1,3,4,11,13,15,17,22,23,26):
            at('K/SM_Radiator',-s*(width/2-51),depth-212,-90*s,scale=(.73,.78,.85))


def ground(w):
    w.folder='Empfang'
    # Hung from the two rear balcony arches. Keep both sides of the return path clear.
    for x,angle in [(3053,159),(3947,201)]:
        w('Banner',x,2813,angle,354)
    w('Infusion',3864,3700,164)
    w.luggage(3060,3674,27,True)
    w('KofferLeder',3147,3778,47)
    w('Personalakte',3090,3821,-52,.45)
    w('I/Papers_Scattered_A',3980,3665,-19,.72)
    w.board(2825,4188,0,'BESUCHSZEITEN')
    w('Tonne',4325,4122,-14)
    w('SM_ToolCart',2708,2945,47,solid=True)
    w('StellwandGruen',4186,2995,-19)
    w('Waeschewagen',4025,2887,21)
    w('Infusion',4268,2840,46)
    w('KofferGruen',2984,4079,4)
    w.remnants([(2893,3585,136),(3794,3261,82),(3990,4150,-3),(2630,3200,90)])
    w.folder='Westflügel'
    w('Tonne',93,4048,-38)
    w('K/SM_Bench',421,4137,solid=True)
    w('Wolldecken',600,4143,-20)
    w('Kanister',1258,4129,7)
    w('Verlaengerung',1316,4111,-99)
    w('KofferGruen',1581,3860,80)
    w('Infusion',1302,3139,104)
    w('Waeschewagen',722,3158,10)
    w('StellwandGruen',282,3670,93)
    w('K/SM_Radiator',312,1710,90)
    w('I/Cylinder_Oxygen_Cart',571,2659,207,solid=True)
    w('Infusion',365,2538,-42)
    w('Tonne',564,1641,-9)
    w('Sehtest',271,2040,90,209)
    w('Absperrventil',289,2918,90,158)
    w.ducts(326,1705,90,3)
    w('Kabel',405,2106,90,379)
    w('Notleuchte',398,2700,91,380)
    w('Personalakte',1241,3458,5)
    w.remnants([(433,3321,18),(302,2241,87),(1630,4022,91),(1383,3688,8),(960,4100,-21)])
    w.folder='Hausmeister'
    w('Tonne',1433,5324,-52)
    w('Kanister',1234,5210,-38)
    w('Kanister',1248,5152,36)
    w('I/ElectricalPanel_Switchboard_Burnt',1125,4870,178,solid=True)
    w('Verlaengerung',1090,4860,112)
    w('I/Box_Cardboard_Rotten',1058,5149,77,solid=True)
    w('I/Box_Cardboard_Rotten',986,5186,111,solid=True)
    w('KofferGruen',1022,5253,56)
    w('Absperrventil',1141,5118,-90,153)
    w('SM_EG_Spinde',174,4973,180,solid=True)
    w('SM_EG_Spinde',318,4973,180,solid=True)
    w('Waeschewagen',512,5019,42)
    w('Kanister',594,5034,-47)
    w('StellwandNatur',342,4848,8)
    w('K/SM_Radiator',51,5397,90)
    w('SM_ToolCart',440,5314,-9,solid=True)
    w('I/Papers_Scattered_A',583,5438,54,.74)
    w('KofferLeder',707,5500,-18)
    w.board(1220,4212,180,'REPARATUREN')
    w.ducts(1112,4423,90,3)
    w('Notleuchte',769,5289,-12,380)
    w('Kabel',978,5161,83,379)
    w.remnants([(1081,4577,83),(1108,5066,90),(401,4949,7),(1310,5670,-21)])
    w.folder='Behandlung'
    w('StellwandNatur',1547,2172,95)
    w('StellwandGruen',884,2532,-34)
    w('Infusion',1062,2458,-13)
    w('Infusion',1270,1844,178)
    w('Waeschewagen',813,1765,63)
    w('Tonne',761,2921,28)
    w('Sehtest',671,2733,90,205)
    w('Kabel',1497,2371,90,379)
    w('Verlaengerung',1414,2043,107)
    w('I/Papers_Scattered_A',1150,2656,113,.69)
    w.remnants([(719,1901,81),(1351,3016,169)])
    w.folder='Leitstelle'
    w.board(807,1088,0,'NACHTDIENST')
    w('Tonne',899,1001,99)
    w('K/SM_Radiator',946,259,-90)
    w('Waeschewagen',839,430,132)
    w('SM_EG_Aktenregal',231,1034,0,solid=True)
    w('KofferLeder',227,530,201)
    w('I/Box_Cardboard_Rotten',171,598,114,solid=True)
    w('Personalakte',432,457,173)
    w('I/Papers_Scattered_A',565,523,-10,.6)
    w('Verlaengerung',299,300,67)
    w('Kabel',807,216,90,379)
    w.remnants([(87,753,-80),(870,726,-102)])
    w.folder='Laubengang'
    w.ducts(1789,379,0,7)
    for x in (1865,3265,5643,6757,7439):w('K/SM_Radiator',x,48,180)
    for x in (2023,5125,7050):w('Kabel',x,282,3,379)
    w('Notleuchte',3372,329,0,380)
    w('Waeschewagen',2111,349,23)
    w('Infusion',2219,375,161)
    w('KofferGruen',2730,365,19)
    w('KofferLeder',2783,310,-22)
    w('Tonne',4320,347,34)
    w('StellwandNatur',3623,357,9)
    w('Absperrventil',3946,401,0,186)
    w('SM_Wheelchair',6305,121,-49,solid=True)
    w('Wolldecken',6192,102,12)
    w.luggage(7596,414,-19)
    w('Tonne',7825,381,12)
    w.board(2283,418,0,'BESUCHSZEITEN')
    w.remnants([(1434,75,3),(2473,347,-16),(3471,66,2),(4081,380,3),(4872,56,0),
                (5503,50,5),(6277,422,-12),(7216,113,8)])
    w.folder='Stationsflur'
    # Door 01 is at 1900. Its leaves, switch, approach and the grid gate stay free.
    w('Waeschewagen',2207,1192,-8)
    w('Infusion',2118,1205,127)
    w('Personalakte',2101,1326,65)
    w('KofferLeder',2714,1201,162)
    w('KofferGruen',2862,1202,161)
    w('SM_Wheelchair',3432,1406,107,solid=True)
    w('Infusion',3560,1423,83)
    w('StellwandNatur',3768,1204,-9)
    w('Tonne',4505,1208,7)
    w('I/Cylinder_Oxygen_Cart',1504,1427,93,solid=True)
    w('K/SM_Radiator',643,1456,0)
    w('I/Cart_Medicine',285,1412,103,solid=True)
    w.board(3029,1142,180,'STATION NORD')
    w.ducts(1244,1192,0,9)
    w('Kabel',2278,1266,0,379)
    w('Notleuchte',3223,1398,-6,380)
    w('Kabel',4411,1405,0,379)
    w.remnants([(442,1177,8),(1510,1192,11),(2043,1210,25),(2605,1447,-2),
                (3012,1198,-3),(3396,1454,12),(4091,1175,0),(4601,1409,9)])
    w.folder='Aufenthaltsraum'
    w('KofferLeder',5740,936,-58)
    w('Personalakte',5634,1064,-37,.61)
    w('Wolldecken',5440,630,14)
    w('SM_Wheelchair',5282,1023,99,solid=True)
    w('KofferGruen',5994,659,92)
    w('I/Papers_Scattered_A',5373,942,-24,.72)
    w.folder='Ostflügel'
    w.ducts(7930,588,90,4)
    w('Kabel',7854,1853,90,379)
    w('Tonne',7670,782,-61)
    w('Waeschewagen',7898,1324,104)
    w('Infusion',7928,1441,46)
    w('K/SM_Radiator',7655,1688,90)
    w('KofferLeder',7669,1829,22)
    w('StellwandGruen',7809,2377,8)
    w('Tonne',7058,2411,26)
    w('K/SM_Radiator',5612,2323,90)
    w('Waeschewagen',5904,1743,-102)
    w('Infusion',5902,1851,-18)
    w('I/Cylinder_Oxygen_Cart',5902,2324,18,solid=True)
    w('Sehtest',5969,2220,-90,212)
    w('Kabel',5853,2217,90,379)
    w('Tonne',6587,1418,39)
    w('Waeschewagen',6793,1827,82)
    w('KofferGruen',6151,1405,7)
    w.remnants([(7681,971,86),(7861,2142,84),(7090,1600,-91),(6441,1452,10),
                (5899,1600,91),(5653,2486,-84),(6813,2738,12)])
    w.folder='Badehaus'
    w('Waeschewagen',6483,1627,24)
    w('Wolldecken',6422,1736,-31,scale=.85)
    w('Tonne',6622,2565,84)
    w('Absperrventil',6671,1601,-90,191)
    w.ducts(6643,1730,90,2)
    w('Kabel',6581,2080,90,379)
    w.remnants([(6270,1682,18),(6501,2531,13)])
    w.folder='Südflügel'
    w('Infusion',4720,3136,-66)
    w('KofferGruen',4851,3667,-65)
    w('Waeschewagen',5493,3168,34)
    w('I/Cart_Medicine',6961,2865,136,solid=True)
    w('StellwandGruen',7121,3304,92)
    w('Tonne',7100,3621,64)
    w('KofferLeder',6883,3663,-34)
    w.luggage(5762,3003,2,True)
    w('I/Cylinder_Oxygen_Cart',5698,3650,184,solid=True)
    w('Notleuchte',5411,3578,0,380)
    w('Kabel',6467,3297,17,379)
    w('Personalakte',6418,3343,-86)
    w('I/Papers_Scattered_A',6564,3387,24,.75)
    w.remnants([(4970,3114,0),(5230,3684,0),(5838,3665,5),(6730,3520,-12),(6012,2920,-3)])
    cells(w)


def upper(w):
    w.folder='Hofbrücke'
    w('K/SM_Radiator',3251,1774,90)
    w('K/SM_Radiator',3748,2283,-90)
    w('Waeschewagen',3290,2314,66)
    w('Infusion',3316,2181,158)
    w('Wolldecken',3275,2423,-25)
    w('KofferLeder',3700,1802,52)
    w.remnants([(3273,1975,83),(3743,2083,94)])
    w.folder='Station'
    w('StellwandNatur',2620,817,37)
    w('Waeschewagen',2432,647,121)
    w('Infusion',2454,927,87)
    w('KofferLeder',2977,1418,4)
    w('KofferGruen',2919,1335,37)
    w.luggage(2351,-432,69,True)
    w('Tonne',2372,-809,16)
    w('I/Cylinder_Oxygen_Cart',2934,-12,134,solid=True)
    w('Wolldecken',4012,157,26)
    w('SM_Wheelchair',4380,12,148,solid=True)
    w('Infusion',4440,-111,48)
    w('KofferLeder',5063,92,16)
    w('Waeschewagen',5699,71,16)
    w('StellwandGruen',6219,134,-12)
    w('I/Cart_Medicine',5924,-676,206,solid=True)
    w('Infusion',6065,-701,18)
    w('Tonne',6829,109,-20)
    w('K/SM_Radiator',6378,-745,180)
    w('StellwandNatur',5588,-696,27)
    w('I/Papers_Scattered_A',5480,-522,-43,.72)
    w('Personalakte',5352,-607,140)
    w('Notleuchte',5090,-222,22,380)
    w('Kabel',4734,-93,-12,379)
    w('Kabel',4215,511,-32,379)
    w('Infusion',3967,645,5)
    w('Wolldecken',4322,760,11)
    w('Waeschewagen',5246,751,12)
    w('K/SM_Radiator',5447,1166,90)
    w('Tonne',5803,1401,11)
    w('Sehtest',5889,579,-90,213)
    w.board(5138,-788,180,'ÄRZTLICHER DIENST')
    w.board(2262,-165,90,'STATION WEST')
    w.remnants([(2269,453,90),(2675,1376,11),(2375,-616,65),(3404,-850,6),(4044,630,14),
                (4420,157,-15),(5270,784,4),(5562,1043,91),(6605,180,4),(5150,-749,-9)])
    w.folder='Weststation'
    w('Waeschewagen',735,460,-12)
    w('Infusion',870,473,133)
    w('Personalakte',790,350,-72)
    w('K/SM_Radiator',1737,177,180)
    w('StellwandGruen',2013,205,169)
    w('Wolldecken',2113,253,-25)
    w.ducts(576,178,0,4)
    w('Kabel',1393,251,0,379)
    w('Tonne',-662,1393,-71)
    w('K/SM_Radiator',-714,886,90)
    w('K/SM_Radiator',-718,325,90)
    w('K/SM_Bench',-621,792,90,solid=True)
    w('SM_Wheelchair',-471,615,-108,solid=True)
    w('KofferGruen',-591,978,-43)
    w('KofferLeder',-409,924,-11)
    w('I/Cart_Medicine',259,785,167,solid=True)
    w('Infusion',276,936,-12)
    w('StellwandGruen',150,-266,158)
    w('Waeschewagen',-568,-271,191)
    w.board(348,1116,-90,'SCHWESTERN')
    w('Kabel',-461,793,80,379)
    w.remnants([(602,192,-5),(1648,489,6),(-497,-344,-1),(-696,1013,95),(309,1012,90)])
    w.folder='Schwesternzimmer'
    w('Waeschewagen',-460,-1216,39)
    w('Tonne',261,-1460,11)
    w('Infusion',163,-788,71)
    w('Wolldecken',-520,-1343,-8)
    w('Personalakte',-399,-1020,28)
    w('Notleuchte',-302,-1378,16,380)
    w.remnants([(-479,-1503,0),(93,-1003,86)])
    w.folder='Leichenhalle'
    w('StellwandGruen',1273,-1034,92)
    w('StellwandNatur',1463,-552,74)
    w('Infusion',832,-622,16)
    w('Infusion',1470,-1271,76)
    w('Waeschewagen',1919,-843,11)
    w('Tonne',1893,-1495,26)
    w('Tonne',1634,-16,-13)
    w('Verlaengerung',1578,-279,105)
    w('I/Papers_Scattered_A',1272,-686,83,.75)
    for x in (696,1937):w.ducts(x,-1378,90,3)
    w('Kabel',734,-774,90,379)
    w('Notleuchte',1836,-731,92,380)
    w('Absperrventil',2221,-1212,-90,157)
    w('Absperrventil',2221,-451,-90,168)
    w.board(1828,108,0,'SEKTION')
    w.remnants([(810,-787,88),(2196,-471,90),(1349,-1482,0),(1488,-77,-4)])
    w.folder='Vorratslager'
    w('Tonne',1976,654,-48)
    w('Tonne',1870,645,26)
    w('I/Box_Cardboard_Rotten',1478,1025,76,solid=True)
    w('I/Box_Cardboard_Rotten',1520,948,26,solid=True)
    w('KofferGruen',1453,914,76)
    w('Kabel',561,986,93,379)
    w.remnants([(578,668,6),(1804,1416,6)])
    w.folder='Apotheke'
    w('Waeschewagen',6766,1333,-17)
    w('Tonne',6028,375,-4)
    w('Infusion',6462,1274,-42)
    w('Wolldecken',6528,1329,-13)
    w('Personalakte',6314,861,65)
    w('I/Papers_Scattered_A',6324,693,22,.71)
    w('Sehtest',5911,1183,90,211)
    w.remnants([(6648,412,0),(5997,1168,88)])
    w.folder='Büro Dr. Vess'
    w('I/Box_Cardboard_Rotten',4087,-1035,66,solid=True)
    w('KofferLeder',4164,-1112,8)
    w('KofferGruen',4163,-1111,17,27.23)
    w('Personalakte',4270,-1157,-82)
    w('Infusion',5300,-1432,149)
    w('Personalakte',5600,-1185,67)
    w('I/Papers_Scattered_A',5468,-1061,34,.72)
    w('K/SM_Radiator',4297,-1572,180)
    w('Kabel',6760,-1178,92,379)
    w.remnants([(4114,-1493,88),(5325,-942,-14)])
    cells(w)


def basement(w):
    w.folder='Versorgungsleitungen'
    for y in (3350,3841,4707):w.ducts(401,y,0,4)
    w.ducts(2134,3596,90,3)
    w('Absperrventil',1530,4741,0,157)
    w('Absperrventil',2171,3782,-90,153)
    w('Absperrventil',2171,4456,-90,157)
    w('Kabel',517,3437,0,379)
    w('Kabel',1174,3781,10,379)
    w('Notleuchte',1312,4201,-31,380)
    w('Kabel',1714,4404,78,379)
    w.folder='Dieselvorrat'
    w('Kanister',1258,3349,26)
    w('Kanister',1242,3391,-18)
    w('Kanister',1305,3353,45)
    w('Kanister',2016,3427,0)
    w('Tonne',2134,3420,96)
    w('Verlaengerung',1978,3464,116)
    w('Verlaengerung',1305,3433,86)
    w.folder='Ablage'
    w('Tonne',719,3854,-33)
    w('Wolldecken',334,4295,82)
    w('KofferLeder',325,4406,-45)
    w('KofferGruen',323,4401,-38,27.23)
    w('I/Papers_Scattered_A',776,4521,16,.73)
    w('Personalakte',922,4462,22)
    w('Personalakte',748,4148,-30)
    w('I/Box_Cardboard_Rotten',1049,4297,-17,solid=True)
    w('I/Box_Cardboard_Rotten',1066,4380,41,solid=True)
    w.board(1195,4758,0,'LAGERBUCH')
    w.remnants([(1073,3519,6),(2153,3839,93),(1594,4702,0),(1118,4069,86),(320,4486,12),(720,4307,7)])


def decorate(data):
    for floor,fn in [('ground',ground),('upper',upper),('basement',basement)]:
        w=Ward(data,floor)
        size=len(w.block['actors'])
        fn(w)
        print('Ausstattung',floor,len(w.block['actors'])-size)
