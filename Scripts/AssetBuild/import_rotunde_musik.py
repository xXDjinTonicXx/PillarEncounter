"""Only reimport music, leaving existing one-shots and maps intact."""
from pathlib import Path
import sys
import wave
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import assets, ingest, project, root

target=root+'/Rotunde/Audio/Musik'
if not assets.does_directory_exist(target): assets.make_directory(target)
for name in ['Hilferuf','Lotte','Brief','Nachtwache','Jagd','Fahrt','Rueckkehr','Vess','Heimweg']:
    if u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'MissingOnly') and assets.does_asset_exist(target+'/S_'+name):
        continue
    path=project/'SourceAssets'/'Rotunde'/'Musik'/('S_'+name+'.wav')
    with wave.open(str(path),'rb') as wav:
        assert wav.getparams()[:3]==(2,2,48000) and wav.getnframes()>48000,name
    sound=ingest(path,target)
    assert isinstance(sound,u.SoundWave),name
    sound.set_editor_property('looping',False)
    sound.set_editor_property('sound_group',u.SoundGroup.SOUNDGROUP_MUSIC)
    sound.set_editor_property('compression_quality',90)
    assert assets.save_loaded_asset(sound,False)
    u.log('Score import '+sound.get_path_name())
u.log('Rotunde music import complete')
