"""UE 5.8. Material for the real, CC0 moonlit panorama. No ambient skylight."""
import math
from pathlib import Path
import sys
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,project,assets,load_or_create,ingest,ed

folder=root+'/Rotunde'
source=project/'SourceAssets'/'Rotunde'/'clarens_night_02_4k.hdr'
key=folder+'/'+source.stem
cube=assets.load_asset(key) if assets.does_asset_exist(key) else ingest(source,folder)
u.log('Rotunde sky texture: '+str(cube))
assert isinstance(cube,u.TextureCube)
cube.set_editor_property('max_texture_size',1024)
assert assets.save_loaded_asset(cube,False)

mat=load_or_create(folder,'M_Mondnacht',u.Material,u.MaterialFactoryNew())
ed.delete_all_material_expressions(mat)
mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property('two_sided',True)
mat.set_editor_property('is_sky',True)


def node(kind,x,y,**attrs):
    obj=ed.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj


def wire(obj,to,pin):
    assert ed.connect_material_expressions(obj,'',to,pin),pin


def pair(kind,a,b,x,y):
    output=node(kind,x,y)
    wire(a,output,'A')
    wire(b,output,'B')
    return output


def vec(c,x,y):
    return node('Constant3Vector',x,y,constant=u.LinearColor(*c,1))


# The view ray keeps the background at infinity, including in stereo.
# The moon in this HDRI sits at 36 degrees longitude, 22 degrees above the horizon.
ray=node('CameraVectorWS',-1610,-360)
a=math.radians(-48)
c,s=math.cos(a),math.sin(a)
basis=[(-c,s,0),(-s,-c,0),(0,0,-1)]
axis=[pair('DotProduct',ray,vec(row,-1520,230*i-135),-1220,214*i-160) for i,row in enumerate(basis)]
uv=pair('AppendVector',pair('AppendVector',axis[0],axis[1],-1010,-160),axis[2],-835,-30)
sample=node('TextureSample',-650,-110,texture=cube)
wire(uv,sample,'')
tint=node('VectorParameter',-650,220,parameter_name='Himmelsfarbe',default_value=u.LinearColor(.00165,.0022,.0035,1))
tinted=pair('Multiply',sample,tint,-405,-35)
# Compress the moon without bleaching nearby stars or causing an intense bloom.
result=node('Clamp',-212,-42,min_default=0.,max_default=.24)
wire(tinted,result,'')
assert ed.connect_material_property(result,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
ed.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)
u.log('Rotunde sky ready')
