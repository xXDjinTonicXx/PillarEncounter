"""UE 5.8. Legacy FBX importer, -ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False."""
from pathlib import Path
import sys
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,project,assets,ed,load_or_create,ingest

src=project/'SourceAssets'/'Ghosts'
dest=root+'/Ghosts/Patient'
if not assets.does_directory_exist(dest):assets.make_directory(dest)

def master():
    mat=load_or_create(dest,'M_Patient',u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided',True)
    mat.set_editor_property('used_with_skeletal_mesh',True)
    def node(name,x,y,**attrs):
        obj=ed.create_material_expression(mat,getattr(u,'MaterialExpression'+name),x,y)
        for k,v in attrs.items():obj.set_editor_property(k,v)
        return obj
    def connect(a,b,pin):
        assert ed.connect_material_expressions(a,'',b,pin)
    def out(a,target):
        assert ed.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+target))
    def tex(suffix,y,kind,mode):
        x=ingest(src/('T_Shroud_'+suffix+'.png'),dest)
        x.set_editor_property('compression_settings',kind)
        x.set_editor_property('srgb',suffix=='D')
        assert assets.save_loaded_asset(x,False)
        return node('TextureSample',-1220,y,texture=x,sampler_type=mode)
    c,s=u.TextureCompressionSettings,u.MaterialSamplerType
    diffuse=tex('D',-460,c.TC_DEFAULT,s.SAMPLERTYPE_COLOR)
    bump=tex('N',350,c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL)
    v=node('VertexColor',-1210,-120)
    mix=node('Multiply',-870,-250)
    connect(v,mix,'A')
    connect(diffuse,mix,'B')
    tint=node('VectorParameter',-840,-85,parameter_name='Farbe',default_value=u.LinearColor(.65,.62,.56,1))
    base=node('Multiply',-430,-235)
    connect(mix,base,'A')
    connect(tint,base,'B')
    out(base,'BASE_COLOR')
    def scalar(name,value,x,y):
        return node('ScalarParameter',x,y,parameter_name=name,default_value=value)
    out(scalar('Rauheit',.91,-320,35),'ROUGHNESS')
    out(scalar('Glanz',.15,-315,-95),'SPECULAR')
    normal=node('LinearInterpolate',-427,340)
    connect(node('Constant3Vector',-850,170,constant=u.LinearColor(0,0,1,1)),normal,'A')
    connect(bump,normal,'B')
    connect(scalar('Webstruktur',1.,-825,565),normal,'Alpha')
    out(normal,'NORMAL')
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat

def materials():
    base=master()
    result={}
    for name,color,rough,spec,normal in [
            ('M_Linen',(.69,.66,.59),.95,.11,1.),
            ('M_Gauze',(.37,.32,.26),.91,.1,.91),
            ('M_Soot',(.18,.13,.115),.83,.23,.41),
            ('M_Hair',(.009,.007,.006),.65,.095,.15),
            ('M_Locks',(.024,.018,.016),.48,.14,.12)]:
        mat=load_or_create(dest,'MI_Patient_'+name[2:],u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        ed.set_material_instance_parent(mat,base)
        ed.set_material_instance_vector_parameter_value(mat,'Farbe',u.LinearColor(*color,1))
        for key,val in zip(('Rauheit','Glanz','Webstruktur'),(rough,spec,normal)):
            ed.set_material_instance_scalar_parameter_value(mat,key,val)
        ed.update_material_instance(mat)
        assert assets.save_loaded_asset(mat,False)
        result[name]=mat
    return result

def patient(name,mats):
    ui=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=True,
                    mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,import_mesh=True,
                    create_physics_asset=False,import_animations=False,import_textures=False,import_materials=False).items():
        ui.set_editor_property(k,v)
    data=ui.get_editor_property('skeletal_mesh_import_data')
    data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
    data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    if not bind_only:
        ingest(src/(name+'.fbx'),dest,ui)
    obj=assets.load_asset(dest+'/'+name)
    assert isinstance(obj,u.SkeletalMesh), obj
    # Headless FBX tasks only save their main mesh. Persist the separate
    # skeleton package as well, so cold editor/game starts can bind it.
    skel=obj.get_editor_property('skeleton')
    assert skel is not None, 'Missing skeleton '+name
    assert assets.save_loaded_asset(skel,False)
    u.log('Ghost skeleton '+skel.get_path_name())
    slots=list(obj.get_editor_property('materials'))
    labels=[str(s.get_editor_property('material_slot_name')) for s in slots]
    u.log('Ghost slots '+str(labels))
    assert len(labels)==5
    for i,slot in enumerate(slots):
        slot.set_editor_property('material_interface',mats[labels[i]])
        slots[i]=slot
    obj.set_editor_property('materials',slots)
    for i,slot in enumerate(obj.get_editor_property('materials')):
        material=slot.get_editor_property('material_interface')
        u.log('Ghost assigned '+str(i)+' '+str(material))
        assert material==mats[labels[i]]
    assert assets.save_loaded_asset(obj,False)
    u.log('Ghost skeletal import OK '+name)

bind_only=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'BindGhosts')
mats=({'M_'+label:assets.load_asset(dest+'/MI_Patient_'+label) for label in ('Linen','Gauze','Soot','Locks','Hair')}
      if bind_only else materials())
for name in ['SK_Wraith','SK_Mourner']:
    patient(name,mats)
u.log('Ward ghosts IMPORT OK')
