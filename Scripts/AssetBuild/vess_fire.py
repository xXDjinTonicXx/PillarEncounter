"""Translucent moving flame sheet material with editable colour and speed."""
import sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,assets,load_or_create,ed

def fire():
    mat=load_or_create(root+'/Rotunde','M_Flammenlicht',u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('two_sided',False)
    def node(kind,x,y,**attrs):
        result=ed.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for k,v in attrs.items():result.set_editor_property(k,v)
        return result
    def wire(a,b,pin=''):
        assert ed.connect_material_expressions(a,'',b,pin)
        return b
    def op(name,a,b,x,y):
        n=node(name,x,y)
        wire(a,n,'A')
        wire(b,n,'B')
        return n
    def scale(a,value,x,y):return wire(a,node('Multiply',x,y,const_b=value),'A')
    pos=node('WorldPosition',-2380,280)
    origin=node('ActorPositionWS',-2380,523)
    height=wire(op('Subtract',pos,origin,-2090,467),node('ComponentMask',-1880,439,r=False,g=False,b=True,a=False))
    height=wire(scale(height,.013,-1680,445),node('Saturate',-1480,445))
    time=node('Time',-2300,42)
    speed=node('ScalarParameter',-2250,-138,parameter_name='Tempo',default_value=1.87)
    t=op('Multiply',time,speed,-2050,-10)
    mixed=node('Constant3Vector',-2300,777,constant=u.LinearColor(.064,.037,.044,1))
    phase=op('DotProduct',pos,mixed,-1840,728)
    wave=wire(op('Subtract',phase,t,-1510,715),node('Sine',-1280,659))
    opacity=wire(wire(scale(wave,.21,-1100,653),node('Add',-868,625,const_b=.84),'A'),node('Saturate',-647,624))
    opacity=op('Multiply',opacity,wire(height,node('OneMinus',-1090,403)),-340,533)
    tint=node('LinearInterpolate',-500,32)
    for pin,key,y,c in [('A','Kern',-180,(4.65,.91,.043)),('B','Saum',47,(2.03,.024,.002))]:
        wire(node('VectorParameter',-870,y,parameter_name=key,default_value=u.LinearColor(*c,1)),tint,pin)
    wire(height,tint,'Alpha')
    assert ed.connect_material_property(tint,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert ed.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY)
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    u.log('Vess fire ready')

if __name__=='__main__':fire()
