"""Translucent moving flame sheet material with editable colour and speed."""
import sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,assets,load_or_create,ed

def fire(building=False):
    mat=load_or_create(root+'/Rotunde','M_Klinikbrand' if building else 'M_Flammenlicht',u.Material,u.MaterialFactoryNew())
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
    if building:
        norm=node('ScalarParameter',-1850,640,parameter_name='Falloff',default_value=.0048)
        height=op('Multiply',height,norm,-1660,411)
    else:
        height=scale(height,.013,-1680,445)
    height=wire(height,node('Saturate',-1450,445))
    time=node('Time',-2300,42)
    speed=node('ScalarParameter',-2250,-138,parameter_name='Tempo',default_value=1.87)
    t=op('Multiply',time,speed,-2050,-10)
    mixed=node('Constant3Vector',-2300,777,constant=u.LinearColor(.064,.037,.044,1))
    phase=op('DotProduct',pos,mixed,-1840,728)
    wave=wire(op('Subtract',phase,t,-1510,715),node('Sine',-1280,659))
    if building:
        # The tips bend independently. Keep the roots anchored to the floor.
        slow=op('DotProduct',pos,node('Constant3Vector',-2300,1020,constant=u.LinearColor(.011,.013,.006,1)),-1830,1000)
        gust=wire(op('Subtract',slow,scale(t,.75,-1790,1190),-1520,1000),node('Sine',-1300,1000))
        motion=op('Add',gust,scale(wave,.33,-1100,850),-868,940)
        tip=op('Multiply',motion,height,-635,961)
        displacement=op('Multiply',tip,node('Constant3Vector',-600,1180,constant=u.LinearColor(8.,4.,14.,1)),-355,915)
        assert ed.connect_material_property(displacement,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
        wave=motion
    opacity=wire(wire(scale(wave,.21,-1100,653),node('Add',-868,625,const_b=.84),'A'),node('Saturate',-647,624))
    opacity=op('Multiply',opacity,wire(height,node('OneMinus',-1090,403)),-340,533)
    tint=node('LinearInterpolate',-500,32)
    for pin,key,y,c in [('A','Kern',-180,(1.43,.189,.009) if building else (4.65,.91,.043)),('B','Saum',47,(.43,.012,.001) if building else (2.03,.024,.002))]:
        wire(node('VectorParameter',-870,y,parameter_name=key,default_value=u.LinearColor(*c,1)),tint,pin)
    if building:
        # Keep a bright core and let the gusts break up the orange border.
        edge=op('Add',height,scale(wave,.24,-980,332),-732,322)
        wire(wire(edge,node('Saturate',-512,350)),tint,'Alpha')
    else:
        wire(height,tint,'Alpha')
    assert ed.connect_material_property(tint,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert ed.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY)
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    if not building:return
    # Soot is drawn on instanced, camera-facing planes. Radial falloff and
    # moving ripples soften the silhouette. No depth sampling on mobile.
    mat=load_or_create(root+'/Rotunde','M_Brandrauch',u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('two_sided',True)
    ed.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    uv=op('Subtract',node('TextureCoordinate',-1800,0),node('Constant2Vector',-1800,172,r=.5,g=.5),-1560,0)
    radius=scale(op('DotProduct',uv,uv,-1340,0),4.4,-1130,0)
    falloff=wire(radius,node('OneMinus',-930,0))
    coord=op('DotProduct',node('WorldPosition',-1860,492),
             node('Constant3Vector',-1860,704,constant=u.LinearColor(.019,.011,.016,1)),-1510,492)
    ripple=wire(op('Subtract',coord,scale(node('Time',-1710,916),1.04,-1490,916),-1270,516),node('Sine',-1030,516))
    shape=wire(op('Add',falloff,scale(ripple,.138,-811,513),-586,230),node('Saturate',-405,230))
    density=scale(op('Multiply',shape,shape,-240,230),.45,-80,230)
    assert ed.connect_material_property(density,'',u.MaterialProperty.MP_OPACITY)
    assert ed.connect_material_property(node('Constant3Vector',-320,-137,constant=u.LinearColor(.011,.006,.004,1)),'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    mat=load_or_create(root+'/Rotunde','M_Funken',u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('two_sided',True)
    ed.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    assert ed.connect_material_property(node('Constant3Vector',-355,0,constant=u.LinearColor(2.6,.41,.026,1)),'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    u.log('Vess fire ready')

if __name__=='__main__':fire()
