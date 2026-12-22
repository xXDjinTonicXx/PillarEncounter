"""UE 5.8, import only the assets of the additional ground-floor map."""
from pathlib import Path
import sys
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,project,assets,load_or_create,ed
from import_kirkbride import import_model,shader
import import_kirkbride as common

dest=root+'/Rotunde'
if not assets.does_directory_exist(dest):
    assets.make_directory(dest)
mats={name:assets.load_asset(root+'/Kirkbride/M_'+('KIron' if name=='Iron' else name))
      for name in ('Plaster','Wood','Iron','Tile','Pane','Light','Paper','Blood')}
common.folder=dest
command=u.SystemLibrary.get_command_line()
for key,tex,colour,rough in [
        ('Laub','brown_mud_leaves_01_diff_4k',(.72,.72,.72),.87),
        ('Ceramic','T_Room_TileWhite_Damaged',(.95,.99,.97),.37),
        ('Stone','T_Lib_GrayConcrete',(.8,.86,.88),.89),
        ('Enamel','T_Lib_YellowedWhite',(1.,1.,.98),.31),
        ('Cloth','T_Prop_Canvas',(.87,.86,.84),.76)]:
    path=dest+'/M_'+key
    mats[key]=assets.load_asset(path) if assets.does_asset_exist(path) else shader(key,'Texture/'+tex,colour,rough)
def luminous(key,intensity):
    path=dest+'/M_'+key
    if assets.does_asset_exist(path) and not (key in ('Glut','Morgen') and u.SystemLibrary.parse_param(command,'VessRefresh')):return assets.load_asset(path)
    material=load_or_create(dest,'M_'+key,u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(material)
    material.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property('two_sided',True)
    color=ed.create_material_expression(material,u.MaterialExpressionVertexColor,-530,-120)
    power=ed.create_material_expression(material,u.MaterialExpressionConstant,-535,152)
    power.set_editor_property('r',intensity)
    mul=ed.create_material_expression(material,u.MaterialExpressionMultiply,-244,-40)
    assert ed.connect_material_expressions(color,'',mul,'A')
    assert ed.connect_material_expressions(power,'',mul,'B')
    assert ed.connect_material_property(mul,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    ed.recompile_material(material)
    assert assets.save_loaded_asset(material,False)
    return material

# Tracked devices without mobile HDR need a real fade in front of both eyes.
if not assets.does_asset_exist(dest+'/M_LiftFade'):
    fade=load_or_create(dest,'M_LiftFade',u.Material,u.MaterialFactoryNew())
    fade.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    fade.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    fade.set_editor_property('two_sided',True)
    fade.set_editor_property('disable_depth_test',True)
    alpha=ed.create_material_expression(fade,u.MaterialExpressionScalarParameter,-380,110)
    alpha.set_editor_property('parameter_name','Dunkelheit')
    alpha.set_editor_property('default_value',1.)
    assert ed.connect_material_property(alpha,'',u.MaterialProperty.MP_OPACITY)
    ed.recompile_material(fade)
    assert assets.save_loaded_asset(fade,False)

if u.SystemLibrary.parse_param(command,'VessRefresh') or not assets.does_asset_exist(dest+'/M_Flammenlicht'):
    from vess_fire import fire
    fire()
mats['Flammenlicht']=assets.load_asset(dest+'/M_Flammenlicht')
if u.SystemLibrary.parse_param(command,'BrandRefresh') or any(
        not assets.does_asset_exist(dest+'/'+item) for item in ('M_Klinikbrand','M_Brandrauch','M_Funken')):
    from vess_fire import fire
    fire(True)
if not assets.does_asset_exist(dest+'/Audio/S_Alarmbrand') or u.SystemLibrary.parse_param(command,'BrandRefresh'):
    from import_asylum import ingest
    crackle=ingest(project/'SourceAssets'/'Rotunde'/'Brand'/'S_Alarmbrand.wav',dest+'/Audio')
    assert isinstance(crackle,u.SoundWave)
    crackle.set_editor_property('looping',True)
    assert assets.save_loaded_asset(crackle,False)

for key,gain in [('Stadtglas',1.8),('Stadtlicht',6.),('Stadtblau',1.1),('LiftBlack',0.),('Glut',.55),('Morgen',.044),('Fensterschein',.066),('Abspann',.31),('Pfuetze',.011)]:
    mats[key]=luminous(key,gain)
mats['Schlamm']=assets.load_asset(dest+'/M_Schlamm') if (assets.does_asset_exist(dest+'/M_Schlamm') and not u.SystemLibrary.parse_param(command,'EndGround')) else shader('Schlamm','Texture/brown_mud_leaves_01_diff_4k',(1.03,.86,.92),.30,spec=.38,desaturate=.81)
assert all(mats.values())
for file in sorted((project/'SourceAssets'/'Rotunde').glob('SM_*.fbx')):
    rebuild=u.SystemLibrary.parse_param(command,'VessRefresh') and file.stem=='SM_Vess_Flamme'
    if u.SystemLibrary.parse_param(command,'EndGround') and file.stem=='SM_Ende_Boden': rebuild=True
    if not rebuild and u.SystemLibrary.parse_param(command,'MissingOnly') and assets.does_asset_exist(dest+'/'+file.stem):
        continue
    use=mats.copy()
    if file.stem.startswith('SM_Brand_'):
        use['Flammenlicht']=assets.load_asset(dest+'/M_Klinikbrand')
    if file.stem in ('SM_WC','SM_Badewanne','SM_Waschbecken','SM_Dusche','SM_Wannenarmatur'):
        use['Plaster']=mats['Enamel']
    if file.stem in ('SM_Duschvorhang','SM_Handtuchhalter','SM_Sofa'):
        use['Plaster']=mats['Cloth']
    import_model(file,use,False,dest)
from import_klinik_cc0 import import_cc0
import_cc0()
u.log('Rotunde IMPORT OK')
