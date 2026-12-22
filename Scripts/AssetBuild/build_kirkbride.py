"""Generate the editable scene on a separate map. Requires the assets from import_kirkbride.
Only rerun with -RebuildKirkbride on an unedited generated map. The original L_XR_Asylum stays untouched.

The central administration block, staggered ward wings, glazed breaks and parlours adapt
Danvers and the Pennsylvania Hospital to one 172 m long playable floor. The two pairs of
wards use wider 4.2 m structural bays to leave hand and controller clearance at the rails.
https://www.danverslibrary.org/archive/danvers-state-hospital/
https://www.kirkbridebuildings.com/about/cogahi/c-60.html
"""
import unreal as u
from functools import lru_cache

es=u.get_editor_subsystem(u.EditorActorSubsystem)
ls=u.get_editor_subsystem(u.LevelEditorSubsystem)
levels=u.EditorLevelUtils
assets=u.EditorAssetLibrary
V=u.Vector
target='/Game/Levels/L_XR_Kirkbride'
if assets.does_asset_exist(target):
    assert u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'RebuildKirkbride')
    assert ls.load_level(target)
else:
    assert ls.new_level_from_template(target,'/Game/Levels/L_XR_Asylum')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith(target+'.')
for level in levels.get_levels(world):
    if 'Asylum_Lighting.' in level.get_path_name():
        levels.remove_level_from_world(level)
assert len(levels.get_levels(world))==1
existing=es.get_all_level_actors()
keep=('PlayerStart','NavMeshBoundsVolume','RecastNavMesh','VRSpectator_C','BP_Passthrough_C',
      'BP_Flashlight_C','InstancedFoliageActor')
es.destroy_actors([a for a in existing if a.get_class().get_name() not in keep])
for a in es.get_all_level_actors():
    kind=a.get_class().get_name()
    if kind=='PlayerStart':
        vr=str(a.get_editor_property('player_start_tag'))=='VR'
        a.set_actor_location(V(-150 if vr else 0,-495,130),False,True)
        a.set_actor_rotation(u.Rotator(yaw=90),True)
    if kind=='BP_Flashlight_C':
        a.set_actor_location(V(-90,219,120),False,True)
    if kind=='NavMeshBoundsVolume':
        a.set_actor_scale3d(V(6.1,2.52,10.))
        a.set_actor_location(V(0,1425,357),False,True)
    if kind=='RecastNavMesh':
        a.set_editor_property('runtime_generation',u.RuntimeGenerationType.DYNAMIC)
u.log('Kirkbride cleared template')
section='Haupthalle'
@lru_cache(None)
def load(path):
    mesh=assets.load_asset(path)
    if not mesh: raise ValueError(path)
    return mesh


def spawn(cls,x,y,z,yaw=0):
    a=es.spawn_actor_from_class(cls,V(x,y,z),u.Rotator(yaw=yaw))
    assert a
    a.set_folder_path('Kirkbride/'+section)
    return a


def model(name,x,y,yaw=0,z=6,solid=True,scale=None):
    key='/Game/Horror/Kirkbride/SM_'+name if '_' not in name and name!='Typewriter' else '/Game/Assets/Asylum_Interior/'+name
    m=load(key)
    a=spawn(u.StaticMeshActor,x,y,z,yaw)
    a.set_actor_label(name)
    c=a.static_mesh_component
    c.set_static_mesh(m)
    c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
    if scale: a.set_actor_scale3d(V(*scale))
    return a


def tag(a,*names):
    a.set_editor_property('tags',list(names))
    return a


def locker(x,y,yaw):
    tag(spawn(u.TargetPoint,x,y,6,yaw),'WardLocker')


def caption(txt,x,y,z,yaw,size):
    a=spawn(u.TextRenderActor,x,y,z,yaw)
    a.set_actor_label(txt)
    t=a.get_component_by_class(u.TextRenderComponent)
    t.set_text(txt)
    t.set_world_size(size)
    t.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
    t.set_vertical_alignment(u.VerticalTextAligment.EVRTA_TEXT_CENTER)
    t.set_text_render_color(u.Color(222,212,182,255))
    return a


def sign(txt,x,y,yaw,z=287):
    model('Sign',x,y,yaw,z,False)
    for side in (-1,1):
        caption(txt,x+side*6,y,z,0 if side==1 else 180,23)


def pool(x,y,z,power,radius,rgb):
    a=spawn(u.PointLight,x,y,z)
    a.set_actor_label('Licht '+section)
    if section!='Hof': tag(a,'WardGrid')
    c=a.get_component_by_class(u.PointLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units',u.LightUnits.CANDELAS)
    c.set_intensity(power*.109)
    c.set_attenuation_radius(radius)
    c.set_light_color(u.LinearColor(*rgb,1))
    if section!='Hof': c.set_visibility(False)
    c.set_cast_shadows(False)
    c.set_editor_property('source_radius',10.)
    c.set_editor_property('max_draw_distance',4200.)
    c.set_editor_property('max_distance_fade_range',600.)


def drop(x,y,z=386,warm=False):
    tag(model('DropAmber' if warm else 'DropFrost',x,y,0,z,False),'WardBulb')
    pool(x,y,z-105,29 if z<500 else 44,490 if z<500 else 728,(1.,.695,.435) if warm else (.55,.715,.89))


def equip(name,x,y,angle=0,z=6,solid=True):
    return model(name,x,y,90+angle,z,solid)


def debris(x,y,i):
    equip('Papers_Scattered_A',x,y,47*i,6.7,False)
    if i%2==0: equip('Decal_Stain_Pool_Floor',x+61,y,16*i,6.55,False)


model('Reception',0,0)
model('ReceptionDesk',0,222)
equip('Lamp_Desk_Green',-143,216,0,113,False)
equip('Typewriter',14,222,180,113,False)
equip('Telephone_Rotary',127,226,0,113,False)
equip('Chair_Office_Swivel_Green',0,339)
equip('Cabinet_Morgue_Glass',-300,766)
equip('Cabinet_Medical_Glass',-451,766)
locker(340,755,-90)
locker(-339,-755,90)
for x in (-507,0,507):
    if x: model('Bench',x,-761,180)
    drop(x,0,535,x==0)
for y in (-555,550):
    drop(0,y,535)
for side in (-1,1):
    for y in (-507,535):
        if side<0 or y>0: model('Bench',side*736,y,-90 if side<0 else 90)
    model('Rib',side*791,0,90)
    sign('STATION  '+('A   /   B' if side>0 else 'C   /   D'),side*740,0,90)
caption('A U F N A H M E',0,181,86,-90,19)
debris(290,-307,2)
debris(-414,129,1)
pool(-132,188,171,4,251,(1.,.59,.23))
fog=spawn(u.ExponentialHeightFog,0,0,45).get_component_by_class(u.ExponentialHeightFogComponent)
fog.set_fog_density(.093)
fog.set_fog_inscattering_color(u.LinearColor(0,0,0,1))
fog.set_editor_property('start_distance',340.)
post=spawn(u.PostProcessVolume,0,0,120)
post.set_editor_property('unbound',True)
grade=post.get_editor_property('settings')
for k,v in [('vignette_intensity',.55),('color_saturation',u.Vector4(1.,1.,1.,.55)),
            ('color_gain',u.Vector4(.91,.97,1.,1.)),('bloom_intensity',.26)]:
    grade.set_editor_property('override_'+k,True)
    grade.set_editor_property(k,v)
post.set_editor_property('settings',grade)
u.log('Kirkbride lobby placed')

# Four 36 m wards. Open day rooms break the run of two-sided patient rooms.
# Each paired passage gives a return route when a pursuer enters the ward.
for east in (1,-1):
    for outer in (0,1):
        wing=(0 if east>0 else 2)+outer
        letter='ABCD'[wing]
        section='Station '+letter
        first,cy=(5000,900) if outer else (800,0)
        for i in range(8):
            x=east*(first+225+450*i)
            model('Gallery',x,cy)
            if i%2==0 and (outer or i>0): model('Rib',x-east*225,cy,90)
            if i%2==0: drop(x,cy,386,(i+2*wing)%6==4)
            if (i+wing)%3==0: debris(x-115,cy+112*(1 if i%2==0 else -1),i+wing)
            for s in (-1,1):
                y=cy+210*s
                j=i if s>0 else 7-i
                passage=j in (2,3) or j in (5,6)
                open_bay=j in (3,6)
                angle=0 if s>0 else 180
                a=model('Parlour' if open_bay else 'Room',x,y,angle)
                # The reception's side walls already enclose the two inner wards.
                if i==0 and outer and s<0: model('Spine',x-east*225,y+235*s,90)
                connect=(i in (2,5) if s>0 else i in (1,4))
                model('Passage' if connect else 'Spine',x+east*225,y+235*s,90)
                if open_bay:
                    model('Bench',x-133,y+s*325,(-90 if s>0 else 90))
                    model('Radiator',x,y+s*437,angle)
                    if j==3:
                        equip('Morgue_Trolley_Covered',x+73,y+s*130,(-14 if s==1 else 12))
                    else:
                        equip('Cart_Medicine',x+134,y+s*106,15)
                    continue
                number=letter+' '+str(i*2+(1 if s<0 else 2)).zfill(2)
                a.set_actor_label('Zimmer '+number)
                flags=['WardRoom']
                if j in (2,5): flags.append('WardOpen')
                if j==(0 if not outer else 4): flags.append('WardLit')
                tag(a,*flags)
                caption(number,x,y-s*14.5,295,-90*s,18)
                if j in (0,4,7):
                    locker(x+142*s,y+405*s,-90*s)
                variety=(wing*3+i+(s+1)*2)%7
                if variety in (0,1,2,3):
                    equip('Bed_Hospital_White',x-125*s,y+335*s,angle)
                    equip('Cabinet_Bedside_Metal_Green',x-44*s,y+416*s,angle)
                    if variety==2: equip('Cylinder_Oxygen_Cart',x+111*s,y+308*s,angle)
                elif variety==4:
                    equip('Table_Surgical',x,y+s*308,angle)
                    equip('Light_Examination',x-131*s,y+408*s,angle)
                    equip('Morgue_Cart_ExamTrays',x+137*s,y+328*s,angle)
                elif variety==5:
                    equip('Desk_Office_Oak',x-71*s,y+365*s,angle)
                    equip('Chair_Office_Swivel_Green',x-77*s,y+266*s,angle+33)
                    equip('Typewriter',x-60*s,y+s*363,angle,83,False)
                else:
                    equip('Autopsy_Table_Porcelain',x-85*s,y+291*s,angle)
                    equip('SurgicalLight_Ring',x-85*s,y+291*s,angle,6,False)
                if not passage and i%2==0: equip('Cabinet_Medical_Glass',x-153*s,y+96*s,angle)
                if j%2==0: debris(x+22*s,y+155*s,i+2)
                if j in (1,7):
                    equip('Cart_Medicine' if j==1 else 'Chair_Office_Swivel_Green',x+149*s,cy+141*s,angle+13)
        if outer:
            model('EndLight',east*8600,cy,90)
            if east<0: model('Radiator',east*8555,cy,-90*east)
        u.log('Kirkbride built '+section)
    section='Verbindung '+('Ost' if east>0 else 'West')
    model('Link',4700*east,450)
    for y in (-210,):
        model('WinterLight',4700*east,y)
        model('Radiator',4700*east,y+(39 if y<0 else -39))
    model('EndLight',4400*east,900,90)
    model('EndLight',5000*east,0,90)
    model('Rib',4400*east,0,90)
    sign('STATION  '+('B' if east>0 else 'D'),east*5050,900,90)
    drop(4700*east,450,386,True)
    locker(east*4460,430,0 if east>0 else 180)
    model('Bench',east*4933,450,-90*east)
    debris(east*4675,719,5)
section='Haupteingang'
model('MainGate',0,-777,90)
caption('H A U P T E I N G A N G',0,-728,394,90,30)
caption('VERSUCHSSAAL     /     1. OG',0,780,366,-90,19)
caption('B   /   AUSGANG   >',741,0,252,180,18)
section='Versorgung'
model('Service',0,0)
for d in (-1,1):
    for y in (1350,2150): drop(d*4700,y,386,True)
    caption('ARCHIV',d*4700,1493,298,-90,20)
    model('Bench',d*4875,3170,-90*d)
    for i in range(4):
        x=d*(606+1220*i)
        drop(x,3350,386,i%2==0)
        equip('Cabinet_Medical_Glass',x-115,3788)
        equip('Box_Cardboard_Rotten',x+100,3710)
        equip('Morgue_Cart_ExamTrays',x+35,2852)
        debris(x,3261,i)
        locker(x+173,3775,-90)
    caption('AUSGANG   >' if d==1 else '<   STATION D',d*4700,3780,185,-90,24)
section='Treppenhaus'
model('StairHall',0,0)
for x,y in [(0,1260),(0,1950),(995,2300),(1910,2300),(2400,1520),(720,1340),(720,351)]:
    drop(x,y,1016,True)
for x in (549,1430,1860): model('Bench',x,2488,0,606)
for i in range(4):
    equip('Cabinet_Medical_Glass',580 if i%2==0 else 856,235+490*i,0,606)
caption('VERSUCHSSAAL   >',0,2521,782,-90,23)
caption('ARCHIV     /     OP',720,164,791,90,16)
caption('DR. VOSS     /     SAAL  1',2400,996,1057,90,28)
section='Versuchssaal'
model('Theatre',2400,-50,0,606)
model('Binding',2400,-50,0,607,False)
for i,x in enumerate((1540,1860,2940,3250)):
    equip('Bed_Hospital_White',x,-735,0,606)
    equip('Cabinet_Bedside_Metal_Green',x+82,-822,0,606)
    equip('Light_Examination',x-64,-594,0,606)
    equip('Cylinder_Oxygen_Cart',x,-899,0,606)
    equip('Morgue_Trolley_Covered',x,591,0,606)
equip('Autopsy_Table_Porcelain',2400,-50,90,606)
equip('Morgue_Cart_ExamTrays',2588,-74,0,606)
equip('SurgicalLight_Ring',2400,-50,0,606,False)
equip('Cabinet_Morgue_Glass',2030,-995,0,606)
equip('Cabinet_Morgue_Glass',2770,-995,0,606)
caption('S A A L    I     /     D R .   V O S S',2400,-1023,926,90,33)
for i,x in enumerate((1850,2400,2950)):
    for y in (-509,471): pool(x,y,1040,54,820,(.79,.73,.6))
section='Hof'
model('Court',11700,900)
for x in (11100,12000,12700):
    pool(x,900,520,280,1740,(1.,.809,.61))
# Use the same non-destructive part placement as the existing-level migration.
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from edit_kirkbride import split_level
split_level()
actors=es.get_all_level_actors()
assert sum(a.actor_has_tag('WardRoom') for a in actors)==48
assert sum(a.actor_has_tag('WardLocker') for a in actors)==36
assert ls.save_current_level()
u.log('Kirkbride SAVED '+str(len(actors))+' actors')
