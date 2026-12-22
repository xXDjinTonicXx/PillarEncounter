"""Unreal 5.8 commandlet. Import the original Blender models and build their UE materials."""
from pathlib import Path
import json
import re
import sys
sys.dont_write_bytecode=True
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import ed, root, assets, load_or_create, ingest, project

folder=root+'/Kirkbride'
if not assets.does_directory_exist(folder):
    assets.make_directory(folder)


def shader(name,tex,tint,rough,wind=False,spec=.28,grain_only=False,desaturate=0.):
    mat=load_or_create(root+'/Ghosts' if wind else folder,'M_'+name,u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided',wind)
    def node(kind,x,y,**attrs):
        obj=ed.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for k,v in attrs.items(): obj.set_editor_property(k,v)
        return obj
    def connect(a,b,pin,channel=''):
        assert ed.connect_material_expressions(a,channel,b,pin),(a,channel,b,pin)
    def mul(a,b,x,y):
        m=node('Multiply',x,y)
        connect(a,m,'A')
        connect(b,m,'B')
        return m
    def const(c,x,y):
        return node('Constant3Vector',x,y,constant=u.LinearColor(*c,1))
    def out(a,target):
        assert ed.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+target))
    v=node('VertexColor',-1250,-180)
    tex=assets.load_asset('/Game/'+tex)
    assert tex
    diffuse=node('TextureSample',-1250,18,texture=tex)
    if desaturate>0.:
        neutral=node('Desaturation',-1090,118)
        connect(diffuse,neutral,'')
        connect(node('Constant',-1300,245,r=desaturate),neutral,'Fraction')
        diffuse=neutral
    if grain_only:
        # Retain the fine weave while keeping the dye independent of the canvas stains.
        fabric=node('LinearInterpolate',-1070,190,const_alpha=.18)
        connect(const((.22,.22,.22),-1310,290),fabric,'A')
        connect(diffuse,fabric,'B')
        diffuse=fabric
    base=mul(mul(v,diffuse,-940,-120),const(tint,-950,120),-675,-95)
    out(base,'BASE_COLOR')
    # Painted surfaces, glass and clothing only reflect incident light.
    if name=='Light':
        out(mul(base,const((4.8,4.7,4.5),-640,230),-315,220),'EMISSIVE_COLOR')
    out(node('Constant',-260,45,r=rough),'ROUGHNESS')
    out(node('Constant',-385,-40,r=spec),'SPECULAR')
    if wind:
        # Alpha is painted onto the loose skirt and free ends of the hair only.
        time=node('Time',-1290,600)
        phase=node('Add',-870,640)
        connect(mul(time,node('Constant',-1280,720,r=.37),-1080,620),phase,'A')
        uv=node('TextureCoordinate',-1300,890)
        u_coord=node('ComponentMask',-1070,890,r=True,g=False,b=False,a=False)
        connect(uv,u_coord,'')
        connect(u_coord,phase,'B')
        wave=node('Sine',-685,640)
        connect(phase,wave,'')
        offset=node('Multiply',-510,630)
        connect(v,offset,'A','A')
        connect(wave,offset,'B')
        out(mul(offset,const((2.3,3.8,1.3),-540,795),-265,610),'WORLD_POSITION_OFFSET')
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False),name
    return mat


def import_model(file,mats,ghost,destination=None):
    opts=u.FbxImportUI()
    opts.set_editor_property('automated_import_should_detect_type',False)
    opts.set_editor_property('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)
    for k in ['import_animations','import_textures','import_materials','import_as_skeletal']:
        opts.set_editor_property(k,False)
    data=opts.get_editor_property('static_mesh_import_data')
    data.set_editor_property('combine_meshes',True)
    data.set_editor_property('auto_generate_collision',False)
    data.set_editor_property('generate_lightmap_u_vs',False)
    data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
    data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh=ingest(file,destination or (root+'/Ghosts' if ghost else folder),opts)
    slots=mesh.get_editor_property('static_materials')
    labels=[str(s.get_editor_property('imported_material_slot_name')) for s in slots]
    for i,label in enumerate(labels):
        mesh.set_material(i,mats[label.removeprefix('M_')])
    if ghost:
        assert len(labels)==5 and 86 < mesh.get_bounds().box_extent.z < 96
    else:
        body=mesh.get_editor_property('body_setup')
        body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert assets.save_loaded_asset(mesh,False),file.stem
    u.log('ImportOK '+str(file.stem)+' '+str(labels))


def ghosts():
    cloth='Texture/T_Lib_YellowedWhite'
    grain='Texture/T_Lib_GrayConcrete'
    mats={
        'Linen':shader('Linen',cloth,(1.12,1.17,1.21),.88,True,.16),
        'Gauze':shader('Gauze',cloth,(.8,.81,.85),.9,True,.14),
        'Soot':shader('Soot',grain,(.225,.195,.19),.87,True),
        'Hair':shader('Hair',grain,(.013,.011,.01),.68,True,.085),
        'Locks':shader('Locks',grain,(.023,.022,.021),.56,True,.13)}
    if materials_only: return
    for model in ['SM_Wraith','SM_Mourner']:
        import_model(project/'SourceAssets'/'Ghosts'/(model+'.fbx'),mats,True)


def import_parts(mats,only=None):
    source=project/'SourceAssets'/'Kirkbride'
    manifest=json.loads((source/'Parts.json').read_text(encoding='utf-8'))
    destination=folder+'/Parts'
    if not assets.does_directory_exist(destination):
        assets.make_directory(destination)
    if only:
        manifest={key:value for key,value in manifest.items() if key in only}
    subset=re.search(r'(?:^|\s)-KirkbridePieces=([\w,]+)(?:\s|$)',u.SystemLibrary.get_command_line())
    if subset:
        names=set(subset.group(1).split(','))
        assert names<={p['asset'] for pieces in manifest.values() for p in pieces}
        manifest={key:[p for p in pieces if p['asset'] in names] for key,pieces in manifest.items()}
    for pieces in manifest.values():
        for piece in pieces:
            file=source/'Parts'/(piece['asset']+'.fbx')
            import_model(file,mats,False,destination)
    u.log('Kirkbride parts imported '+str(sum(map(len,manifest.values()))))


def architecture():
    # Keep existing materials, ghosts, sounds and unrelated props intact.
    from kirkbride_parts import UPDATED_MASTERS
    source=project/'SourceAssets'/'Kirkbride'
    mats={name:assets.load_asset(folder+'/M_'+('KIron' if name=='Iron' else name))
          for name in ('Plaster','Wood','Iron','Tile','Pane','Light','Paper','Blood')}
    assert all(mats.values())
    selection=re.search(r'(?:^|\s)-KirkbrideModel=([\w,]+)(?:\s|$)',u.SystemLibrary.get_command_line())
    only=set(selection.group(1).split(',')) if selection else UPDATED_MASTERS
    assert only and only<=UPDATED_MASTERS,only-UPDATED_MASTERS
    for name in sorted(only):
        import_model(source/(name+'.fbx'),mats,False)
    import_parts(mats,only)


def hospital():
    wall='Assets/Asylum_Wall/'
    mats={
        'Plaster':shader('Plaster',wall+'T_Lib_StainedPlaster',(1.18,1.17,1.12),.86),
        'Blood':shader('Blood',wall+'T_Lib_StainedPlaster',(1.18,.06,.044),.32),
        'Paper':shader('Paper','Texture/T_Lib_YellowedWhite',(1.25,1.23,1.1),.8),
        'Tile':shader('Tile','Texture/T_FloorChecker_Stained',(.89,.94,.97),.37),
        'Wood':shader('Wood','Texture/T_Prop_WoodOak',(.77,.74,.71),.58),
        'Iron':shader('KIron','Texture/T_Lib_Galvanized',(.72,.74,.76),.44),
        'Pane':shader('Pane',wall+'T_GlassDirty',(.057,.086,.129),.49,spec=.13),
        'Light':shader('Light','Texture/T_Lib_YellowedWhite',(1.,1.,1.),.43)}
    if materials_only: return
    for file in sorted((project/'SourceAssets'/'Kirkbride').glob('*.fbx')):
        if u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'AnnexOnly') and file.stem in (
            'SM_Bench','SM_DropAmber','SM_DropFrost','SM_EndLight','SM_Gallery','SM_Link','SM_Parlour',
            'SM_Passage','SM_Radiator','SM_ReceptionDesk','SM_Rib','SM_Room','SM_Sign','SM_Spine','SM_WinterLight'):
            continue
        import_model(file,mats,False)
    import_parts(mats)


materials_only=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'MaterialsOnly')
if __name__ == '__main__':
    if u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'ArchitectureOnly'):
        architecture()
    else:
        if not u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'HospitalOnly'):
            ghosts()
        if not u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'GhostsOnly'):
            hospital()
    u.log('ImportOK FINISHED')
