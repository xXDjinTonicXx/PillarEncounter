"""One-off editor import only. Normal play and editing use the saved level directly.
-RebuildRotunde is explicit regeneration. Keep the previous on-disk map and built data paired.
"""
from pathlib import Path
from datetime import datetime
from shutil import copy2
import json
import unreal as u
from functools import lru_cache

es=u.get_editor_subsystem(u.EditorActorSubsystem)
ls=u.get_editor_subsystem(u.LevelEditorSubsystem)
levels=u.EditorLevelUtils
assets=u.EditorAssetLibrary
V=u.Vector
target='/Game/Levels/L_XR_Rotunde_EG'

root=Path(__file__).resolve().parents[2]
data=json.loads((root/'SourceAssets'/'Rotunde'/'Layout.json').read_text(encoding='utf-8'))
rows=data['actors']+data['upper']['actors']+data['basement']['actors']+data['city']['actors']
only_final=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'OnlyFinale')
only_fire=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'OnlyFire')
only_cameras=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'OnlyCameras')
partial_tags=(['AfterVess'] if only_final else [])+(['WardInferno'] if only_fire else [])+(['WardMonitor'] if only_cameras else [])
assert not partial_tags or assets.does_asset_exist(target)
assert sum('RotundeGenerator' in a['tags'] for a in rows)==1
assert [sum('RotundeCell' in a['tags'] for a in floor['actors'])
        for floor in (data,data['upper'],data['basement'])]==[25,3,0]
assert sum('WestStairWall' in a['tags'] for a in rows)==4
assert sum('WardRoom' in a['tags'] for a in rows)==37
assert sum(a['name']=='SM_Badewanne' for a in rows)==3
prefix={'M':'/Game/Horror/Rotunde/Materialien/','P':'/Game/Horror/Kirkbride/Parts/','K':'/Game/Horror/Kirkbride/','I':'/Game/Assets/Asylum_Interior/'}

@lru_cache(None)
def mesh(name):
    key,_,rest=name.partition('/')
    path=prefix[key]+rest if rest else '/Game/Horror/Rotunde/'+name
    m=assets.load_asset(path)
    if not m:raise ValueError(path)
    return m


seen=set()
for a in rows:
    if a['name'].startswith('@'):continue
    mesh(a['name'])
    key=a['name'],tuple(a['p']),a['yaw']
    assert key not in seen,key
    seen.add(key)

if assets.does_asset_exist(target):
    assert u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'RebuildRotunde')
    previous=root/'Saved'/'Backups'/'Rotunde'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    previous.mkdir(parents=True)
    level=root/'Content'/'Levels'/'L_XR_Rotunde_EG.umap'
    copy2(level,previous)
    built=level.with_name(level.stem+'_BuiltData.uasset')
    if built.exists():copy2(built,previous)
    u.log('Rotunde EG: backup '+str(previous))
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
if partial_tags:
    es.destroy_actors([a for a in existing if any(a.actor_has_tag(tag) for tag in partial_tags)])
else:
    es.destroy_actors([a for a in existing if a.get_class().get_name() not in keep or a.actor_has_tag('LiftCityNav')])
for a in ([] if partial_tags else es.get_all_level_actors()):
    kind=a.get_class().get_name()
    if kind=='PlayerStart':
        vr=str(a.get_editor_property('player_start_tag'))=='VR'
        a.set_actor_location(V(3360 if vr else 3500,4120,110),False,True)
        a.set_actor_rotation(u.Rotator(yaw=-90),True)
    if kind=='BP_Flashlight_C':
        a.set_actor_location(V(3310,4120,130),False,True)
    if kind=='NavMeshBoundsVolume':
        # Include the city sidewalk in the XR navigation bounds. The two
        # disconnected islands have no shared walkable surfaces.
        a.set_actor_scale3d(V(4.5,8.,20.))
        a.set_actor_location(V(3030,2450,120),False,True)
        pivot,extent=a.get_actor_bounds(False)
        sc=a.get_actor_scale3d()
        if extent.x>1:
            a.set_actor_scale3d(V(sc.x*13000./extent.x,sc.y,sc.z))
            pivot,extent=a.get_actor_bounds(False)
            a.set_actor_location(a.get_actor_location()+V(11200-pivot.x,0,0),False,True)
        u.log('Rotunde nav bounds '+str(a.get_actor_bounds(False)))
    if kind=='RecastNavMesh':
        # Recast's 19 cm grid can close an otherwise passable 104 cm frame.
        # Keep the agent radius unchanged and tune only this map's Recast actor.
        a.set_editor_property('runtime_generation',u.RuntimeGenerationType.DYNAMIC)
        params=list(a.get_editor_property('nav_mesh_resolution_params'))
        for entry,step in zip(params,[14.,7.,7.]):
            entry.set_editor_property('cell_size',step)
            entry.set_editor_property('cell_height',5.)
        a.set_editor_property('nav_mesh_resolution_params',params)
        a.set_editor_property('tile_size_uu',994.)
        assert a.get_editor_property('nav_mesh_resolution_params')[1].get_editor_property('cell_size')==7.


def place(row):
    name=row['name']
    cls={'@marker':u.TargetPoint,'@point':u.PointLight,'@text':u.TextRenderActor}.get(name,u.StaticMeshActor)
    a=es.spawn_actor_from_class(cls,V(*row['p']),u.Rotator(yaw=row['yaw'],pitch=row.get('pitch',0)))
    assert a,row
    a.set_actor_label(row['label'])
    storey={'upper':'OG','basement':'KG','city':'Stadt'}.get(row.get('floor'),'EG')
    a.set_folder_path(f"Rotunde {storey}/"+row['folder'])
    if row['tags']:a.set_editor_property('tags',row['tags'])
    if cls==u.StaticMeshActor:
        c=a.static_mesh_component
        c.set_static_mesh(mesh(name))
        if any(tag in row['tags'] for tag in ('WardCrowd','LiftBand','LiftDoor','BatteryTorch','BatteryCamera','RagDoll','WardBarrier','BookFire','WardInferno')):
            c.set_mobility(u.ComponentMobility.MOVABLE)
        if 'WardInferno' in row['tags']:
            a.set_actor_hidden_in_game(True)
            c.set_cast_shadow(False)
            c.set_editor_property('affect_distance_field_lighting',False)
        # Overrides belong to the placed fixtures. The shared Kirkbride materials stay intact.
        for slot in range(c.get_num_materials()):
            old=c.get_material(slot)
            key=old.get_name() if old else ''
            if key=='M_Light':
                c.set_material(slot,mesh('M_Enamel'))
            elif name.startswith('SM_EG_Decke_'):
                c.set_material(slot,mesh('M/MI_Deckenputz'))
            elif name.startswith(('SM_EG_Fliese_','SM_EG_Holz_')):
                c.set_material(slot,mesh('M/MI_Steinboden'))
            elif name.startswith(('SM_EG_Keramik_','SM_EG_Beton_','SM_EG_Galerie_')):
                c.set_material(slot,mesh('M/MI_Steinplatten'))
            elif name in ('SM_EG_Wand','SM_EG_Aussen','SM_EG_Badezimmer','SM_EG_Salon') or (
                    name.startswith(('P/SM_Room_','SM_EG_Portal','SM_EG_Gitter')) and key=='M_Plaster'):
                c.set_material(slot,mesh('M/MI_Kellerputz' if storey=='KG' else 'M/MI_Klinikputz'))
        c.set_collision_profile_name('BlockAll' if row['solid'] else 'NoCollision')
        a.set_actor_scale3d(V(*row['scale']))
    elif name=='@point':
        c=a.get_component_by_class(u.PointLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units',u.LightUnits.CANDELAS)
        c.set_visibility(False)
        c.set_intensity(row['power'])
        c.set_attenuation_radius(row['radius'])
        c.set_light_color(u.LinearColor(*row['color'],1))
        c.set_cast_shadows(False)
        c.set_editor_property('source_radius',10.)
        c.set_editor_property('max_draw_distance',8200. if 'AfterVess' in row['tags'] else 3600.)
        if 'AfterVess' in row['tags'] and row['label']=='Mondschein':
            c.set_cast_shadows(True)
        c.set_editor_property('max_distance_fade_range',600.)
    elif name=='@text':
        t=a.get_component_by_class(u.TextRenderComponent)
        if 'LiftDisplay' in row['tags']:t.set_mobility(u.ComponentMobility.MOVABLE)
        t.set_text(row['label'])
        t.set_world_size(row['size'])
        t.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
        t.set_vertical_alignment(u.VerticalTextAligment.EVRTA_TEXT_CENTER)
        t.set_text_render_color(u.Color(222,212,182,255))


assert sum('LiftDoor' in row['tags'] for row in rows)==4
assert sum('LiftDeparture' in row['tags'] for row in rows)==1
assert sum('LiftDestination' in row['tags'] for row in rows)==1
assert sum('RotundeGatePivot' in row['tags'] for row in rows)==1
assert sum(row['name']=='SM_EG_Gitter' and row['solid'] for row in rows)==5
assert sum('RotundeGateLeft' in row['tags'] for row in rows)==1
assert sum('RotundeGateRight' in row['tags'] for row in rows)==1
assert not any('WardLit' in row['tags'] for row in rows)
for n,row in enumerate(rows):
    if partial_tags and not any(tag in row['tags'] for tag in partial_tags):continue
    if n%250==0:u.log('Rotunde EG: placing '+str(n))
    place(row)

for x,y,width,depth in [] if partial_tags and not only_final else [(3500,14700,247,2),
                                      (-6800,4400,2,204),(13800,4400,2,204)]:
    curtain=es.spawn_actor_from_class(u.StaticMeshActor,V(x,y,2240))
    curtain.set_actor_label('Nebelhorizont')
    curtain.set_folder_path('Rotunde EG/Geschichte/Vorplatz/Wald')
    curtain.set_editor_property('tags',['AfterVess','DawnView'])
    c=curtain.static_mesh_component
    c.set_static_mesh(assets.load_asset('/Engine/BasicShapes/Cube'))
    c.set_material(0,mesh('M_LiftBlack'))
    c.set_collision_profile_name('NoCollision')
    c.set_cast_shadow(False)
    c.set_editor_property('affect_distance_field_lighting',False)
    curtain.set_actor_scale3d(V(width,depth,95.))

if not partial_tags:
    # Placed settings actor so designers can tune encounter timing in Details.
    ghost_class=u.load_class(None,'/Script/PillarEncounter.AsylumGhost')
    assert ghost_class
    spirit=es.spawn_actor_from_class(ghost_class,V(3500,3790,6))
    spirit.set_actor_label('Geist · Verhalten')
    spirit.set_folder_path('Rotunde EG/Geschichte/Begegnungen')

    # A single shadowed moon. No skylight or ambient contribution in closed rooms.
    sky=es.spawn_actor_from_class(u.StaticMeshActor,V(4000,3100,0))
    sky.set_actor_label('Nachthimmel')
    sky.set_folder_path('Rotunde EG/Nacht')
    sky_mesh=sky.static_mesh_component
    sky_mesh.set_static_mesh(assets.load_asset('/Engine/BasicShapes/Sphere'))
    sky_mesh.set_material(0,mesh('M_Mondnacht'))
    sky_mesh.set_collision_profile_name('NoCollision')
    sky_mesh.set_cast_shadow(False)
    sky_mesh.set_editor_property('affect_distance_field_lighting',False)
    sky.set_actor_scale3d(V(1500,1500,1500))

    street_sky=es.spawn_actor_from_class(u.StaticMeshActor,V(23000,0,6))
    street_sky.set_actor_label('Abendhimmel')
    street_sky.set_folder_path('Rotunde Stadt/Himmel')
    dome=street_sky.static_mesh_component
    dome.set_static_mesh(assets.load_asset('/Engine/BasicShapes/Sphere'))
    dome.set_material(0,mesh('M_Stadthimmel'))
    dome.set_collision_profile_name('NoCollision')
    dome.set_cast_shadow(False)
    dome.set_editor_property('affect_distance_field_lighting',False)
    street_sky.set_actor_scale3d(V(158,158,158))

    moon=es.spawn_actor_from_class(u.DirectionalLight,V(3630,2050,1180),u.Rotator(yaw=174,pitch=-22))
    moon.set_actor_label('Mondlicht')
    moon.set_folder_path('Rotunde EG/Nacht')
    sun=moon.get_component_by_class(u.DirectionalLightComponent)
    sun.set_mobility(u.ComponentMobility.MOVABLE)
    sun.set_intensity(.064)
    sun.set_light_color(u.LinearColor(.41,.59,.9,1))
    sun.set_cast_shadows(True)
    sun.set_editor_property('dynamic_shadow_distance_movable_light',9200.)
    sun.set_editor_property('light_source_angle',1.45)
    fog=es.spawn_actor_from_class(u.ExponentialHeightFog,V(3500,3500,45)).get_component_by_class(u.ExponentialHeightFogComponent)
    fog.get_owner().set_folder_path('Rotunde EG/Nacht')
    fog.set_fog_density(.052)
    fog.set_editor_property('fog_cutoff_distance',18000.)
    fog.set_fog_inscattering_color(u.LinearColor(.0025,.004,.008,1))
    fog.set_editor_property('start_distance',450.)
    post=es.spawn_actor_from_class(u.PostProcessVolume,V(3500,3500,120))
    post.set_folder_path('Rotunde EG/Nacht')
    post.set_editor_property('unbound',True)
    grade=post.get_editor_property('settings')
    for k,v in [('vignette_intensity',.43),('color_saturation',u.Vector4(1.,1.,1.,.73)),
            ('color_gain',u.Vector4(.91,.97,1.,1.)),('bloom_intensity',.26)]:
        grade.set_editor_property('override_'+k,True)
        grade.set_editor_property(k,v)
    post.set_editor_property('settings',grade)

from runpy import run_path
run_path(str(Path(__file__).with_name('migrate_rotunde_blueprints.py')))['migrate_loaded']()
assert ls.save_current_level()
u.log('Rotunde EG: saved '+str(len(rows))+' actors at '+target)
