"""Upgrade the existing map once, preserving the placed objects and gameplay tags.

Run with -CheckKirkbride for a read-only check, or -SplitKirkbride to apply.
The regular level builder also calls split_level() on a fresh layout.
"""
from collections import Counter
import json
from pathlib import Path
import unreal as u

LEVEL='/Game/Levels/L_XR_Kirkbride'
ROOT='/Game/Horror/Kirkbride/'
PARTS=ROOT+'Parts/'
HERE=Path(__file__).resolve().parents[2]/'SourceAssets'/'Kirkbride'
ES=u.get_editor_subsystem(u.EditorActorSubsystem)
LS=u.get_editor_subsystem(u.LevelEditorSubsystem)
TITLE={
    'SM_Room':'Zimmer', 'SM_Parlour':'Aufenthaltsraum', 'SM_Spine':'Trennwand',
    'SM_Passage':'Durchgang', 'SM_Rib':'Flurbogen', 'SM_Gallery':'Flur',
    'SM_Theatre':'Saal', 'SM_Reception':'Halle', 'SM_StairHall':'Treppenhaus',
    'SM_Service':'Versorgung', 'SM_Court':'Innenhof', 'SM_MainGate':'Eingangstor',
    'SM_EndLight':'Fenster', 'SM_WinterLight':'Fensterfront', 'SM_Link':'Verbindung',
}


def position(actor):
    p=actor.get_actor_location()
    return tuple(round(v,3) for v in (p.x,p.y,p.z))


def mesh_of(actor):
    if isinstance(actor,u.StaticMeshActor):
        return actor.static_mesh_component.get_editor_property('static_mesh')


def layout():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith(LEVEL+'.'),world.get_path_name()
    return ES.get_all_level_actors()


def markers(actors):
    # Gameplay uses the exact location, facing and tags of the 48 door frames.
    return sorted((position(a),round(a.get_actor_rotation().yaw,3),
                   tuple(sorted(str(t) for t in a.get_editor_property('tags'))))
                  for a in actors if a.actor_has_tag('WardRoom') or a.actor_has_tag('WardLocker'))


def verify(actors,manifest):
    rooms=[a for a in actors if a.actor_has_tag('WardRoom')]
    lockers=[a for a in actors if a.actor_has_tag('WardLocker')]
    assert len(rooms)==48 and len(lockers)==36,(len(rooms),len(lockers))
    assert all(mesh_of(a).get_name()=='SM_Room_Tuerrahmen' for a in rooms)
    instances=Counter()
    locations=set()
    lights=0
    for actor in actors:
        mesh=mesh_of(actor)
        if not mesh: continue
        name=mesh.get_name()
        path=mesh.get_path_name()
        assert name not in manifest or not path.startswith(ROOT),name
        if not path.startswith(PARTS): continue
        assert actor.get_folder_path() and actor.get_actor_label()
        instances[name]+=1
        key=(name,position(actor),round(actor.get_actor_rotation().yaw%360,2))
        assert key not in locations,('Duplicate part',key)
        locations.add(key)
        if name.startswith('SM_Theatre_Leuchte'):
            assert actor.actor_has_tag('WardBulb')
            assert actor.static_mesh_component.get_material_index('M_Light')>=0
            lights+=1
    assert lights==8,lights
    for group,parts in manifest.items():
        counts={instances[p['asset']] for p in parts}
        assert len(counts)==1 and 0 not in counts,(group,counts)
    assert instances['SM_Room_Boden']==48 and instances['SM_Gallery_Boden']==32
    u.log(f'Kirkbride CHECK OK: {len(actors)} actors, {sum(instances.values())} parts, '
          f'{len(instances)} meshes, {len(rooms)} doors, {len(lockers)} lockers, {lights} theatre lights')


def clean_legacy_junctions(records):
    # Only the four known duplicate placements on the original generated layout.
    remove=[]
    for east in (-1,1):
        ribs=[a for a,key in records if key=='SM_Rib' and position(a)==(5000*east,900,6)]
        if len(ribs)==2:
            remove.append(next(a for a in ribs if 'Verbindung' in str(a.get_folder_path())))
        for actor,key in records:
            x,y,z=position(actor)
            if key=='SM_Spine' and (x,y,z)==(5000*east,1345,6):
                remove.append(actor)
            if key=='SM_EndLight' and (x,y,z) in [(4400*east,900,6),(5000*east,0,6)]:
                if abs(actor.get_actor_scale3d().x-1.03)<.0001:
                    actor.set_actor_scale3d(u.Vector(1,1,1))
    filtered=[pair for pair in records if pair[0] not in remove]
    if remove:
        assert len(remove)==4
        assert ES.destroy_actors(remove)
    return filtered


def split_level():
    manifest=json.loads((HERE/'Parts.json').read_text(encoding='utf-8'))
    actors=layout()
    before=markers(actors)
    records=[]
    for actor in actors:
        mesh=mesh_of(actor)
        if not mesh: continue
        if mesh.get_path_name().startswith(PARTS):
            verify(actors,manifest)
            u.log('Kirkbride already split. No placements changed.')
            return False
        if mesh.get_path_name().startswith(ROOT) and mesh.get_name() in manifest:
            records.append((actor,mesh.get_name()))
    assert sum(key=='SM_Room' for _,key in records)==48
    library={p['asset']:u.EditorAssetLibrary.load_asset(PARTS+p['asset'])
             for pieces in manifest.values() for p in pieces}
    assert all(library.values()),[k for k,v in library.items() if not v]
    records=clean_legacy_junctions(records)
    counters=Counter()
    # Stable numbering across imports, even if the actor iteration order changes.
    records.sort(key=lambda pair:(str(pair[0].get_folder_path()),pair[1],position(pair[0])))
    for actor,key in records:
        parent=str(actor.get_folder_path())
        original=actor.get_actor_transform()
        rotation=actor.get_actor_rotation()
        scale=actor.get_actor_scale3d()
        profile=actor.static_mesh_component.get_collision_profile_name()
        counters[parent,key]+=1
        title=TITLE[key]
        if key=='SM_Room':
            title=actor.get_actor_label()
        elif key in ('SM_Parlour','SM_Spine','SM_Passage','SM_Gallery','SM_Rib','SM_EndLight'):
            title+=f' {counters[parent,key]:02}'
        folder=parent+'/'+title
        pieces=manifest[key]
        anchor='Tuerrahmen' if key=='SM_Room' else pieces[0]['label']
        for info in pieces:
            location=u.MathLibrary.transform_location(original,u.Vector(*info['offset']))
            if info['label']==anchor:
                a=actor
                if any(info['offset']): a.set_actor_location(location,False,True)
            else:
                a=ES.spawn_actor_from_class(u.StaticMeshActor,location,rotation)
                assert a,info['asset']
                a.set_actor_scale3d(scale)
            component=a.static_mesh_component
            component.set_editor_property('override_materials',[])
            component.set_static_mesh(library[info['asset']])
            component.set_collision_profile_name(profile)
            a.set_folder_path(folder)
            a.set_actor_label(title+' - '+info['label'].replace('_',' '))
            if info['light']:
                a.set_editor_property('tags',list(a.get_editor_property('tags'))+['WardBulb'])
    after=layout()
    assert before==markers(after),'A door or locker moved'
    verify(after,manifest)
    return True


if __name__=='__main__':
    command=u.SystemLibrary.get_command_line()
    check=u.SystemLibrary.parse_param(command,'CheckKirkbride')
    preview=u.SystemLibrary.parse_param(command,'PreviewSplit')
    assert check or preview or u.SystemLibrary.parse_param(command,'SplitKirkbride')
    assert LS.load_level(LEVEL)
    if check:
        verify(layout(),json.loads((HERE/'Parts.json').read_text(encoding='utf-8')))
    elif split_level() and not preview:
        assert LS.save_current_level()
        u.log('Kirkbride SPLIT SAVED')
