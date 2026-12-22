"""UE 5.8 Python commandlet. Import the Poly Haven microscope and its original textures."""
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from import_asylum import root, project, assets, ed, load_or_create, ingest
from import_kirkbride import import_model

src = project/'SourceAssets'/'Rotunde'/'CC0'
dest = root+'/Rotunde'
if not assets.does_directory_exist(dest):
    assets.make_directory(dest)


def material(name):
    mat = load_or_create(dest, name, u.Material, u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    return mat


def texture(mat, channel, y, compression, sampler):
    img = ingest(src/'textures'/('vintage_microscope_'+channel+'_1k.jpg'), dest)
    img.set_editor_property('compression_settings', compression)
    img.set_editor_property('srgb', channel == 'diff')
    assert assets.save_loaded_asset(img, False)
    sample = ed.create_material_expression(mat, u.MaterialExpressionTextureSample, -500, y)
    sample.set_editor_property('texture', img)
    sample.set_editor_property('sampler_type', sampler)
    return sample


def output(expr, prop, channel=''):
    assert ed.connect_material_property(expr, channel, prop), (expr, prop, channel)


def main():
    c, s, p = u.TextureCompressionSettings, u.MaterialSamplerType, u.MaterialProperty
    body = material('M_Mikroskop')
    output(texture(body, 'diff', -300, c.TC_DEFAULT, s.SAMPLERTYPE_COLOR), p.MP_BASE_COLOR)
    arm = texture(body, 'arm', 0, c.TC_MASKS, s.SAMPLERTYPE_MASKS)
    output(arm, p.MP_AMBIENT_OCCLUSION, 'R')
    output(arm, p.MP_ROUGHNESS, 'G')
    output(arm, p.MP_METALLIC, 'B')
    output(texture(body, 'nor_dx', 300, c.TC_NORMALMAP, s.SAMPLERTYPE_NORMAL), p.MP_NORMAL)
    # Opaque dark optical coating avoids sorting artefacts in stereo.
    lens = material('M_Okular')
    tint = ed.create_material_expression(lens, u.MaterialExpressionConstant3Vector, -320, -100)
    tint.set_editor_property('constant', u.LinearColor(.018, .055, .048, 1))
    output(tint, p.MP_BASE_COLOR)
    gloss = ed.create_material_expression(lens, u.MaterialExpressionConstant, -320, 100)
    gloss.set_editor_property('r', .09)
    output(gloss, p.MP_ROUGHNESS)
    for mat in (body, lens):
        ed.recompile_material(mat)
        assert assets.save_loaded_asset(mat, False)
    import_model(src/'SM_EG_Mikroskop.fbx', {'Mikroskop': body, 'Okular': lens}, False, dest)
    u.log('Rotunde microscope IMPORT OK')


if __name__ == '__main__':
    main()
