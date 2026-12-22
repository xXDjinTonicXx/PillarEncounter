"""Story anchors, all depths in absolute Unreal centimetres. Editable by tag in the Outliner."""
from ende_hof import courtyard

def story(data):
    def part(level,folder,model,tag,x,y,z,yaw=0,scale=1,solid=False,label=None,**extra):
        block=data if level=='eg' else data[level]
        tags=[tag] if tag else []
        if tag.startswith('Dawn'):tags+=['AfterVess']
        row=dict(floor=level,folder='Geschichte/'+folder,name=model,p=[x,y,z],yaw=yaw,
                 scale=[scale]*3 if not isinstance(scale,tuple) else scale,
                 solid=solid,label=label or model.split('_')[-1],tags=tags,**extra)
        block['actors'].append(row)
        return row
    def mark(where,name,tag,*p,**kw):
        return part(where,'Blutschrift','SM_Spur_'+name,tag,*p,**kw)
    mark('eg','Eingang','HelpUs',3500,3835,6.7)
    mark('eg','Puppe','DollWords',2080.25,3964,209,90)
    mark('upper','Nacht','NurseWords',-205,-1610.2,622)
    mark('upper','Brief','LastWords',4889.8,1170,621,90)
    mark('upper','Zelle','LetterSign',4795,840.25,594,180)
    mark('eg','Asche','BookWords',3500,3810,6.61)
    for x,y,z,yaw in [(2490,3862,167,90),(1967,3730.25,191,180),
                      (1988,3730.25,181,180),(870,4190.25,192,180)]:
        mark('eg','Finger','',x,y,z,yaw,1.52)
    # Versions of the cell and desk can move without changing play code.
    part('eg','Zelle 21','@marker','DollRoom',1885,3968,6,label='Rückgabe Mitte')
    part('eg','Zelle 21','SM_Vess_Lotte','RagDoll',885,5652,98.5,-4,1.24,label='Lotte')
    part('eg','Treppe','SM_Vess_Sperre','WardBarrier',3500,3622,6,solid=True,label='Stationsgitter')
    for row in data['upper']['actors']:
        if row['name']=='SM_Vess_Grimorium' and row['label']=='Ritualbuch':
            row.update(tags=['VessBook'],scale=[1.55]*3)
        if row['name']=='SM_Vess_Grimorium' and row['label']=='Grimorium':
            row.update(name='SM_Vess_Akte',label='Briefwechsel')
        if 'WardRoom' in row['tags'] and row['folder']=='Ost/Büro Dr. Vess':
            row['tags']=['WardRoom','OfficeLock']
    part('upper','Bannkreis','SM_Vess_Asche','BookAsh',6260,-1225,408.5)
    for i,(dx,dy) in enumerate([(0,2),(-10,1),(8,-3),(-4,-7),(12,4)]):
        part('upper','Bannkreis','SM_Vess_Flamme','BookFire',6260+dx,-1225+dy,410,i*72,1-i*.085)
    part('upper','Bannkreis','@point','FireGlow',6260,-1225,493,power=32,radius=540,color=(1.,.26,.051))
    from rotunde_brand import brand
    brand(part)
    from rotunde_cctv import cameras
    cameras(part)
    courtyard(part)
