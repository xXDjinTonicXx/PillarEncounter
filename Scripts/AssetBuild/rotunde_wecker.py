"""Convert Sculta's clock to a cm-scale Rotunde mesh. See SourceAssets/Rotunde/Sculta."""
from pathlib import Path
import sys
import bpy
import bmesh

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from create_rotunde import Kit

PALETTE = {
    'coal': ('Iron', (.016, .025, .022), 22),
    'brass': ('Iron', (.83, .43, .14), 28),
    'gild': ('Iron', (.99, .73, .36), 36),
    'milk': ('Paper', (.98, .87, .62), 53),
    'red': ('Iron', (.99, .031, .012), 24),
}


def build(source):
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    clock = Kit()
    for ob in list(bpy.context.scene.objects):
        if ob.type != 'MESH':
            continue
        mesh = ob.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        # GLB splits vertices at normal seams. Weld one solid at a time.
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1.e-7)
        assert all(e.is_manifold for e in bm.edges), ob.name
        bm.to_mesh(mesh)
        bm.free()
        start = len(clock.verts)
        for v in mesh.vertices:
            # Convert metres to cm, facing UE -Y (Blender +Y).
            x, y, z = (ob.matrix_world @ v.co) * 100
            clock.verts.append((-x, -y, z))
        for f in mesh.polygons:
            clock.faces.append(tuple(start + i for i in f.vertices))
            clock.ids.append(PALETTE[mesh.materials[f.material_index].name])
        bpy.data.objects.remove(ob, do_unlink=True)
    bounds = [(round(min(axis), 2), round(max(axis), 2)) for axis in zip(*clock.verts)]
    print('Bounds (cm)', bounds)
    assert bounds[2][0] == 0 and 30 < bounds[2][1] < 34, bounds
    clock.save('SM_Vess_Wecker')


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--') + 1]))
