"""Einmal im Unreal Editor ausführen. Die gespeicherte Karte bleibt bis zur Prüfung unverändert.

Die Sicherung liegt unter Saved/Backups/Rotunde. Bereits umgestellte Instanzen
behalten alle Änderungen aus dem Details-Fenster, auch bei erneutem Aufruf.
"""
from collections import Counter
from datetime import datetime
from math import isclose, isfinite
from pathlib import Path
from shutil import copy2

import unreal as u


MAP = '/Game/Levels/L_XR_Rotunde_EG'
DIRECTORY = '/Game/Horror/Rotunde/Blueprints/'
CAMERA, FIRE, LAMP, NIGHT, GHOST = (
    'BP_Kamerapunkt', 'BP_Brandstelle', 'BP_Akku_Lampe', 'BP_Akku_Kamera', 'BP_Geist')
PLACED = {CAMERA: 14, FIRE: 101, LAMP: 11, NIGHT: 10, GHOST: 1}
RUNTIME = ('BP_CameraPawn', 'BP_Spieler', 'BP_Geschichte', 'BP_Interaktion', 'BP_Aufzug')
MESHES = {'WardInferno': FIRE, 'BatteryTorch': LAMP, 'BatteryCamera': NIGHT}
GHOST_SETTINGS = (
    'first_seconds', 'quiet_seconds', 'encounter_seconds', 'warning_seconds',
    'approach_speed', 'wraith_speed', 'mourner_speed', 'detection_scale',
    'catch_distance', 'reach_strength', 'cloth_strength', 'aura_strength',
    'approach_volume', 'aura_tint', 'variants', 'approach_sounds')


def require(condition, message):
    if not condition:
        raise RuntimeError('Rotunde: ' + message)


def backup():
    root = Path(__file__).resolve().parents[2]
    level = root / 'Content' / 'Levels' / 'L_XR_Rotunde_EG.umap'
    folder = root / 'Saved' / 'Backups' / 'Rotunde' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    copy2(level, folder)
    built = level.with_name(level.stem + '_BuiltData.uasset')
    if built.exists():
        copy2(built, folder)
    u.log('Rotunde: Sicherung ' + str(folder))


def legacy_kind(actor):
    kind = actor.get_class().get_name()
    if kind == 'AsylumGhost':
        return GHOST
    if kind == 'TargetPoint' and actor.actor_has_tag('WardMonitor'):
        return CAMERA
    if kind == 'StaticMeshActor':
        matches = [bp for tag, bp in MESHES.items() if actor.actor_has_tag(tag)]
        require(len(matches) <= 1, 'Mehrdeutige Markierung an ' + actor.get_actor_label())
        return matches[0] if matches else None
    return None


def read_settings(source, kind):
    tags = [str(t) for t in source.get_editor_property('tags')]
    values = {}

    def field(key):
        found = [t[len(key):] for t in tags if t.startswith(key)]
        require(len(found) == 1 and found[0].strip(), key + ' prüfen an ' + source.get_actor_label())
        return found[0]

    if kind == CAMERA:
        values.update(channel=int(field('Index=')), room_name=field('Room='))
        require(1 <= values['channel'] <= 99, 'Ungültige Kameranummer')
        tags = [t for t in tags if not t.startswith(('Index=', 'Room='))]
    elif kind == FIRE:
        delay = float(field('Delay='))
        require(isfinite(delay) and delay >= 0, 'Ungültige Zündzeit')
        values.update(delay_seconds=delay, exterior='BurningHouse' in tags)
        tags = [t for t in tags if t != 'BurningHouse' and not t.startswith('Delay=')]
    elif kind == GHOST:
        # Nur echte Abweichungen übertragen, damit neue BP-Standards vererbt werden.
        original = u.get_default_object(source.get_class())
        for key in GHOST_SETTINGS:
            current, default = (obj.get_editor_property(key) for obj in (source, original))
            if key in ('variants', 'approach_sounds'):
                current, default = list(current), list(default)
            if current != default:
                values[key] = current
    return tags, values


def transfer_mesh(source, target):
    old, new = source.static_mesh_component, target.static_mesh_component
    mesh = old.get_editor_property('static_mesh')
    require(mesh is not None, 'Mesh fehlt an ' + source.get_actor_label())
    new.set_static_mesh(mesh)
    new.set_editor_property('override_materials', list(old.get_editor_property('override_materials')))
    new.set_collision_profile_name(old.get_collision_profile_name())
    new.set_cast_shadow(old.get_editor_property('cast_shadow'))
    for key in ('affect_distance_field_lighting', 'component_tags', 'hidden_in_game'):
        new.set_editor_property(key, old.get_editor_property(key))
    require(new.get_editor_property('static_mesh') == mesh and
            new.get_num_materials() == old.get_num_materials() and
            all(new.get_material(i) == old.get_material(i) for i in range(old.get_num_materials())),
            'Mesh oder Material abweichend an ' + source.get_actor_label())


def transfer(source, target, kind, tags, values):
    label = source.get_actor_label()
    target.set_actor_label(label)
    target.set_folder_path(source.get_folder_path())
    target.set_actor_transform(source.get_actor_transform(), False, True)
    # Klassen-Tags bleiben erhalten. Zündzeit und Kameranummer stehen nur in Details.
    combined = [str(t) for t in target.get_editor_property('tags')] + tags
    target.set_editor_property('tags', list(dict.fromkeys(combined)))
    if kind in (LAMP, NIGHT, FIRE):
        transfer_mesh(source, target)
    for key, value in values.items():
        target.set_editor_property(key, value)
        stored = target.get_editor_property(key)
        if isinstance(value, list):
            stored = list(stored)
        ok = isclose(value, stored, abs_tol=1.e-5) if isinstance(value, float) else stored == value
        require(ok, label + ' / ' + key)
    require(target.get_actor_label() == label and target.get_folder_path() == source.get_folder_path(),
            'Name oder Ordner abweichend an ' + label)
    for getter in ('get_actor_location', 'get_actor_scale3d', 'get_actor_forward_vector', 'get_actor_up_vector'):
        a, b = (getattr(obj, getter)() for obj in (source, target))
        require(all(abs(getattr(a, axis) - getattr(b, axis)) < .001 for axis in 'xyz'),
                label + ' / ' + getter)


def migrate_loaded():
    """Ersetzt ausschließlich die alten Instanzen in der geladenen Rotunde. Der Aufrufer speichert."""
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    require(world.get_path_name().startswith(MAP + '.'), 'Falsche Karte')
    require(len(u.EditorLevelUtils.get_levels(world)) == 1, 'Unerwartete Unterlevel')
    es = u.get_editor_subsystem(u.EditorActorSubsystem)
    classes = {}
    for name in (*PLACED, *RUNTIME):
        classes[name] = u.EditorAssetLibrary.load_blueprint_class(DIRECTORY + name)
        require(classes[name], 'Blueprint fehlt oder kompiliert nicht: ' + name)

    existing = {classes[bp].get_path_name(): bp for bp in PLACED}
    old, counts, channels = [], Counter(), set()
    actors = es.get_all_level_actors()
    for actor in actors:
        kind = existing.get(actor.get_class().get_path_name())
        if kind:
            if kind == CAMERA:
                channels.add(actor.get_editor_property('channel'))
        else:
            kind = legacy_kind(actor)
            if not kind:
                continue
            tags, values = read_settings(actor, kind)
            if kind == CAMERA:
                channels.add(values['channel'])
            old.append((actor, kind, tags, values))
        counts[kind] += 1
    if not old:
        u.log('Rotunde: Keine alten Instanzen. ' + str(dict(counts)))
        return False
    require(counts == PLACED, 'Unerwartete Anzahl vor der Umstellung: ' + str(dict(counts)))
    require(len(channels) == counts[CAMERA], 'Doppelte Kameranummer')

    # Alle Ersatzobjekte fertig prüfen, bevor das erste Original entfernt wird.
    created = []
    try:
        for source, kind, tags, values in old:
            actor = es.spawn_actor_from_class(classes[kind], source.get_actor_location(), source.get_actor_rotation())
            require(actor and actor.get_class() == classes[kind], 'Erstellen fehlgeschlagen: ' + kind)
            created.append(actor)
            transfer(source, actor, kind, tags, values)
    except Exception:
        if created:
            es.destroy_actors(created)
        raise
    require(es.destroy_actors([record[0] for record in old]), 'Originale nicht vollständig entfernt')
    result = es.get_all_level_actors()
    final = Counter(existing.get(actor.get_class().get_path_name()) for actor in result)
    final.pop(None, None)
    require(len(result) == len(actors) and final == PLACED and not any(map(legacy_kind, result)),
            'Prüfung nach der Umstellung fehlgeschlagen: ' + str(dict(final)))
    u.log('Rotunde: ' + str(len(created)) + ' Instanzen umgestellt. ' + str(dict(final)))
    return True


if __name__ == '__main__':
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    backup()
    require(levels.load_level(MAP), 'Karte konnte nicht geladen werden')
    if migrate_loaded():
        require(levels.save_current_level(), 'Karte konnte nicht gespeichert werden')
        u.log('Rotunde: Blueprint-Instanzen gespeichert.')
