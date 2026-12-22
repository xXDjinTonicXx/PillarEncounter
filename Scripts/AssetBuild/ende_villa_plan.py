"""Mount the abandoned lodge in centimetres. X grows towards picture left."""
def villa(place):
    def part(key,x,y,z,label,yaw=0):
        place('SM_Ende_Haus'+key,x,y,z,yaw=yaw,label=label)
    part('Mitte',0,425,0,'Haupthaus')
    part('Dach',0,425,695,'Schieferdach')
    part('Giebel',0,348,0,'Mittelrisalit')
    part('Bogen',0,348,435,'Bogenfenster')
    part('Portal',0,348,70,'Eingangsportal')
    part('Treppe',0,0,0,'Freitreppe')
    part('Veranda',0,163,0,'Verandaboden')
    part('Vordach',0,136,343,'Blechdach')
    for s in (-1,1):
        part('Fluegel',1162*s,566,0,'Seitenbau')
        part('Kamin',541*s,862,829,'Schornstein')
        part('Regenrohr',831*s,406,0,'Fallrohr')
        for x in (454,683):
            part('Kerze' if x==454 and s==1 else 'Fenster',x*s,425,450,'Fenster OG')
            part('Unten',x*s,425,116,'Fenster EG')
        for i,x in enumerate((154,363,572,781)):
            part('Saeule',s*x,179,70,'Verandasäule')
            if i<3:
                part('Bruch' if (i,s) in ((0,-1),(2,1)) else 'Gitter',s*(x+104.5),179,70,'Brüstung')
        for x in (1030,1292):
            part('Seitlich',s*x,566,78,'Flügelfenster')
    part('Spitzdach',1162,566,358,'Giebeldach links')
    part('Walmdach',-1162,566,358,'Pfannendach rechts')
    part('Bretter',-1292,536,149,'Vernagelung')
    part('Bretter',683,396,515,'Vernagelung')
