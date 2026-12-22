"""Import the baked flashlight glove with collision disabled."""
import sys
from pathlib import Path
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,project,assets,ingest
from import_kirkbride import shader
opts=u.FbxImportUI()
for key,value in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
                      import_animations=False,import_textures=False,import_materials=False,import_as_skeletal=False).items():
    opts.set_editor_property(key,value)
data=opts.get_editor_property('static_mesh_import_data')
data.set_editor_property('auto_generate_collision',False)
data.set_editor_property('generate_lightmap_u_vs',False)
data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
mesh=ingest(project/'SourceAssets'/'Ward'/'SM_TorchGrip.fbx',root,opts)
mat=shader('TorchGlove','Texture/T_Prop_Canvas',(.92,.91,.94),.65,spec=.35,grain_only=True)
assert mat and mesh
mesh.set_material(0,mat)
assert assets.save_loaded_asset(mesh,False)
u.log('Glove saved '+str(mesh.get_bounds()))
