"""One-off local sky inside the exit set, independent of the hospital sky."""
import sys
from pathlib import Path
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,assets,load_or_create,ed
mat=load_or_create(root+'/Rotunde','M_Stadthimmel',u.Material,u.MaterialFactoryNew())
ed.delete_all_material_expressions(mat)
mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property('two_sided',True)
mat.set_editor_property('is_sky',True)

def node(kind,x,y,**attrs):
    result=ed.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
    for k,v in attrs.items():result.set_editor_property(k,v)
    return result

def wire(a,b,pin=''):
    assert ed.connect_material_expressions(a,'',b,pin)
    return b


angle=wire(node('CameraVectorWS',-1700,200),node('ComponentMask',-1470,200,r=False,g=False,b=True,a=False))
blend=wire(wire(angle,node('Multiply',-1240,210,const_b=-1.85),'A'),node('Saturate',-1030,210))
sky=node('LinearInterpolate',-355,0)
for pos,name,c,pin in [(-360,'Horizont',(.16,.27,.39),'A'),(-130,'Zenit',(.016,.043,.115),'B')]:
    wire(node('VectorParameter',-764,pos,parameter_name=name,default_value=u.LinearColor(*c,1)),sky,pin)
wire(blend,sky,'Alpha')
assert ed.connect_material_property(sky,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
ed.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)
u.log('Lift sky ready')
