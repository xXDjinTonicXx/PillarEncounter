"""Run with UnrealEditor-Cmd -run=pythonscript -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities."""
from pathlib import Path
import unreal as u

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
tools = u.AssetToolsHelpers.get_asset_tools()
assets = u.EditorAssetLibrary
ed = u.MaterialEditingLibrary
root = '/Game/Horror'
for directory in [root, root+'/Ghosts', root+'/Audio']:
    if not assets.does_directory_exist(directory):
        assets.make_directory(directory)


def load_or_create(folder, name, cls, factory):
    path = folder + '/' + name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    return tools.create_asset(name,folder,cls,factory)


def surface():
    mat = load_or_create(root, 'M_Ward', u.Material, u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided', True)
    def vector(name, color, x, y):
        v = ed.create_material_expression(mat, u.MaterialExpressionVectorParameter, x, y)
        v.set_editor_property('parameter_name', name)
        v.set_editor_property('default_value', u.LinearColor(*color,1))
        return v
    base = vector('Paint', (.18,.22,.21), -650,-240)
    emissive = vector('Glow', (0.,0.,0.), -650,250)
    rough = ed.create_material_expression(mat,u.MaterialExpressionScalarParameter,-600,10)
    rough.set_editor_property('parameter_name','Roughness')
    rough.set_editor_property('default_value',.66)
    ed.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
    ed.connect_material_property(emissive,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    ed.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    ed.recompile_material(mat)
    assets.save_loaded_asset(mat,False)
    return mat


def instance(name, paint, rough, glow):
    mat = load_or_create(root+'/Ghosts',name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    ed.set_material_instance_parent(mat, master)
    ed.set_material_instance_vector_parameter_value(mat,'Paint',u.LinearColor(*paint,1))
    ed.set_material_instance_vector_parameter_value(mat,'Glow',u.LinearColor(*glow,1))
    ed.set_material_instance_scalar_parameter_value(mat,'Roughness',rough)
    ed.update_material_instance(mat)
    assets.save_loaded_asset(mat,False)
    return mat


def ingest(file, folder, options=None):
    task = u.AssetImportTask()
    for key, value in dict(filename=str(file), destination_path=folder,destination_name=file.stem,
                           automated=True,replace_existing=True,save=True).items():
        task.set_editor_property(key,value)
    if options:
        task.set_editor_property('options',options)
    tools.import_asset_tasks([task])
    paths = task.get_editor_property('imported_object_paths')
    if not paths:
        raise RuntimeError('No imported object for ' + str(file))
    return assets.load_asset(paths[0])


def import_props():
    global master
    master = surface()
    palette = {
        'M_Hollow': ((.003,.003,.006), .99, (0.,0.,0.)),
        'M_GhostEyes': ((.15,.84,1.), .24, (.38,4.,5.)),
        'M_Paint': ((.036,.132,.124), .56, (0.,0.,0.)),
        'M_Olive': ((.125,.17,.085), .47, (0.,0.,0.)),
        'M_Iron': ((.085,.104,.11), .45, (0.,0.,0.)),
        'M_Brass': ((.54,.288,.076), .29, (0.,0.,0.)),
        'M_Glass': ((.28,.45,.43), .24, (0.,0.,0.)),
        'M_Enamel': ((.67,.633,.5), .42, (0.,0.,0.)),
        'M_Indicator': ((.69,.92,.79), .35, (.16,.2,.17)),
        'M_Rust': ((.29,.075,.026), .94, (0.,0.,0.)),
    }
    mats = {name:instance(name,*values) for name,values in palette.items()}
    for name in ['SM_Locker','SM_WardDoor','SM_Switch','SM_Fixture']:
        opts = u.FbxImportUI()
        opts.set_editor_property('automated_import_should_detect_type',False)
        opts.set_editor_property('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)
        for k in ['import_animations','import_textures','import_materials','import_as_skeletal']:
            opts.set_editor_property(k,False)
        data = opts.get_editor_property('static_mesh_import_data')
        data.set_editor_property('combine_meshes',True)
        data.set_editor_property('auto_generate_collision',False)
        data.set_editor_property('generate_lightmap_u_vs',False)
        mesh = ingest(project/'SourceAssets'/'Ward'/(name+'.fbx'),
                      root,opts)
        slots = mesh.get_editor_property('static_materials')
        labels = [str(slot.get_editor_property('imported_material_slot_name')) for slot in slots]
        u.log('ImportOK %s %s %s'%(mesh.get_path_name(),labels,mesh.get_bounds()))
        bounds = mesh.get_bounds()
        if name == 'SM_WardDoor':
            assert abs(bounds.origin.y - 50.) < 1 and abs(bounds.box_extent.z - 105.) < 1
        for i, label in enumerate(labels):
            if name=='SM_Locker' and label=='M_Paint':
                label='M_Olive'
            mesh.set_material(i,mats[label])
        assets.save_loaded_asset(mesh,False)
    for source in sorted((project/'SourceAssets'/'AsylumAudio').glob('*.wav')):
        sound = ingest(source,root+'/Audio')
        u.log('ImportOK '+sound.get_path_name())
    u.log('ImportOK FINISHED')

if __name__ == '__main__':
    import_props()
