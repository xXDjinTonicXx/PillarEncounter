"""UE 5.8 editor import of the local Poly Haven CC0 surfaces. Run once before building the map."""
from pathlib import Path
import sys
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import root,project,assets,load_or_create,ingest,ed

folder=root+'/Rotunde/Materialien'
texfolder=folder+'/Texturen'
if not assets.does_directory_exist(texfolder):
    assets.make_directory(texfolder)
source=project/'SourceAssets'/'Rotunde'/'Surfaces'
C,S=u.TextureCompressionSettings,u.MaterialSamplerType
channels={'Diffuse':(C.TC_DEFAULT,S.SAMPLERTYPE_COLOR),
          'Rough':(C.TC_MASKS,S.SAMPLERTYPE_MASKS),
          'nor_dx':(C.TC_NORMALMAP,S.SAMPLERTYPE_NORMAL)}
textures={}
for f in sorted(source.glob('*.jpg')):
    path=texfolder+'/'+f.stem
    tex=assets.load_asset(path) if assets.does_asset_exist(path) else ingest(f,texfolder)
    channel=next(k for k in channels if f.stem.endswith('_'+k))
    tex.set_editor_property('compression_settings',channels[channel][0])
    tex.set_editor_property('srgb',channel=='Diffuse')
    assert assets.save_loaded_asset(tex,False)
    textures[f.stem]=tex
assert len(textures)==15


def finish(title,key,scale,tint,wall=False,paint=False,wet=.45):
    mat=load_or_create(folder,'M_'+title,u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(mat)

    def node(kind,x,y,**attrs):
        result=ed.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for k,v in attrs.items():result.set_editor_property(k,v)
        return result

    def wire(value,obj,pin='',channel=''):
        assert ed.connect_material_expressions(value,channel,obj,pin),(title,obj,pin)
        return obj

    def op(kind,a,b,x,y):
        return wire(b,wire(a,node(kind,x,y),'A'),'B')

    def const(x,y,n):
        return node('Constant',x,y,r=n)

    def param(x,y,label,n):
        return node('ScalarParameter',x,y,parameter_name=label,default_value=n)

    def rgb(x,y,color,label=None):
        value=u.LinearColor(*color,1)
        if label:return node('VectorParameter',x,y,parameter_name=label,default_value=value)
        return node('Constant3Vector',x,y,constant=value)

    def dot(sample,weights,x,y):
        return op('DotProduct',sample,rgb(x-250,y+114,weights),x,y)

    def sample(uv,material,channel,x,y):
        return wire(uv,node('TextureSample',x,y,texture=textures[material+'_'+channel],
                            sampler_type=channels[channel][1]))

    def mix(a,b,alpha,x,y):
        return wire(alpha,op('LinearInterpolate',a,b,x,y),'Alpha')

    def out(a,target):
        assert ed.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+target))

    # World coordinates in cm. A long wall can be resized without stretching its finish.
    # The return hall is rotated around the gate. Undo its half turn for
    # texture space so each chip and joint stays in place during the crossing.
    world=node('WorldPosition',-4500,-177)
    hinge=node('VectorParameter',-4500,86,parameter_name='Torkopie',default_value=u.LinearColor(0,0,0,0),
               use_custom_primitive_data=True,primitive_data_index=12)
    copy=wire(hinge,node('ComponentMask',-4080,271,r=False,g=False,b=True,a=False))
    delta=op('Subtract',hinge,world,-4100,-157)
    offset=op('Multiply',delta,rgb(-4060,-443,(2,2,0)),-3770,-162)
    pos=op('Add',world,op('Multiply',offset,copy,-3520,55),-3230,-209)
    if wall:
        plane=op('AppendVector',dot(pos,(1,-1,0),-2570,-510),dot(pos,(0,0,-1),-2570,-75),-2350,-185)
    else:
        plane=wire(pos,node('ComponentMask',-2350,-185,r=True,g=True,b=False,a=False))
    uv=op('Divide',plane,param(-2360,141,'Rapport cm',scale),-2100,28)
    moss_uv=op('Divide',plane,param(-2370,615,'Feuchtefelder cm',673.),-2080,485)
    diff=sample(uv,key,'Diffuse',-1820,-660)
    normal=sample(uv,key,'nor_dx',-1640,1010)
    rough=sample(uv,key,'Rough',-1780,622)
    grime=sample(moss_uv,'worn_mossy_plasterwall','Diffuse',-1800,127)
    moss=dot(grime,(.72,2.52,.36),-1280,146)
    stains=wire(moss,node('OneMinus',-1090,131))
    wetmask=wire(op('Multiply',stains,param(-1100,310,'Feuchtigkeit',wet),-865,147),
                 node('Saturate',-662,146))
    shade=mix(const(-711,358,1.),const(-711,474,.43),wetmask,-508,106)
    if paint:
        # Red paint and its exposed mineral base have different chroma in the source.
        peeled=wire(dot(diff,(8.,-8.,0.),-1290,-944),node('Saturate',-1080,-932))
        lum=dot(diff,(1.04,2.64,.32),-1270,-430)
        band=dot(node('VertexColor',-1610,-1302),(.26,.64,.1),-1230,-1300)
        band=op('Subtract',band,const(-1190,-1510,.315),-1035,-1311)
        band=wire(op('Multiply',band,const(-1000,-1460,2.1),-857,-1384),node('Saturate',-638,-1403))
        low=rgb(-730,-1840,(.156,.289,.227),'Sockelfarbe')
        high=rgb(-730,-1646,tint,'Wandfarbe')
        paintcolor=mix(low,high,band,-411,-1403)
        pigment=mix(rgb(-942,-1083,(.41,.365,.303),'Unterputz'),paintcolor,peeled,-537,-1000)
        color=op('Multiply',pigment,lum,-395,-646)
    else:
        color=op('Multiply',diff,rgb(-1000,-466,tint,'Farbton'),-644,-651)
    out(op('Multiply',color,shade,-231,-186),'BASE_COLOR')
    rr=wire(rough,node('ComponentMask',-908,700,r=True,g=False,b=False,a=False))
    out(mix(rr,param(-685,795,'Nasse Rauheit',.23),wetmask,-295,624),'ROUGHNESS')
    out(normal,'NORMAL')
    out(param(-226,335,'Glanz',.32),'SPECULAR')
    ed.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    # Each instance can be duplicated and edited in the Content Browser.
    if not assets.does_asset_exist(folder+'/MI_'+title):
        inst=load_or_create(folder,'MI_'+title,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        ed.set_material_instance_parent(inst,mat)
        ed.update_material_instance(inst)
        assert assets.save_loaded_asset(inst,False)
    u.log('Rotunde surface: '+title)


finish('Klinikputz','peeling_painted_wall',315.,(.566,.673,.583),True,True,.85)
finish('Kellerputz','damaged_plaster',342.,(.69,.78,.73),True,False,.81)
finish('Steinboden','worn_tile_floor',206.,(1.34,1.52,1.59),wet=.85)
finish('Steinplatten','large_grey_tiles',238.,(.48,.53,.52),wet=.83)
finish('Deckenputz','worn_mossy_plasterwall',476.,(.62,.67,.59),wet=.29)
u.log('Rotunde surfaces ready')
