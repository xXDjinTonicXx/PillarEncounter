"""UE 5.8. Called by import_rotunde.py. Preserve original UVs, PBR maps and scale."""
import unreal as u
from import_asylum import root, project, assets, ed, load_or_create, ingest
from import_kirkbride import import_model

src = project/'SourceAssets'/'Rotunde'/'CC0'/'Klinik'
dest = root+'/Rotunde'


def import_cc0():
    c,s,p=u.TextureCompressionSettings,u.MaterialSamplerType,u.MaterialProperty
    missing=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'MissingOnly')
    for key,source in (('Tonne','metal_trash_can_rust'),('Kanister','metal_jerrycan_green')):
        name='SM_Klinik_'+key
        if missing and assets.does_asset_exist(dest+'/'+name):
            continue
        mat=load_or_create(dest,'M_Klinik_'+key,u.Material,u.MaterialFactoryNew())
        ed.delete_all_material_expressions(mat)
        for channel,y,compression,sampler,outputs in (
            ('diff',-340,c.TC_DEFAULT,s.SAMPLERTYPE_COLOR,[('',p.MP_BASE_COLOR)]),
            ('arm',0,c.TC_MASKS,s.SAMPLERTYPE_MASKS,[('R',p.MP_AMBIENT_OCCLUSION),
                                                    ('G',p.MP_ROUGHNESS),('B',p.MP_METALLIC)]),
            ('nor_dx',340,c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL,[('',p.MP_NORMAL)])):
            img=ingest(src/'textures'/(source+'_'+channel+'_1k.jpg'),dest)
            img.set_editor_property('compression_settings',compression)
            img.set_editor_property('srgb',channel=='diff')
            assert assets.save_loaded_asset(img,False)
            tex=ed.create_material_expression(mat,u.MaterialExpressionTextureSample,-510,y)
            tex.set_editor_property('texture',img)
            tex.set_editor_property('sampler_type',sampler)
            for letter,prop in outputs:
                assert ed.connect_material_property(tex,letter,prop)
        ed.recompile_material(mat)
        assert assets.save_loaded_asset(mat,False)
        import_model(src/(name+'.fbx'),{key:mat},False,dest)
