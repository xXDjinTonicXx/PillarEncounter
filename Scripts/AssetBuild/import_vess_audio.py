"""Import the Rotunde story one-shots using Unreal's PythonScript commandlet."""
from pathlib import Path
import sys
import wave

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import assets, ingest, project, root
import unreal as u


def import_vess_audio():
    folder=root+'/Rotunde/Audio'
    source=project/'SourceAssets'/'Rotunde'/'VessAudio'
    if not assets.does_directory_exist(folder):
        assets.make_directory(folder)
    steps=u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'StepsOnly')
    work=[] if steps else [('S_Quake',2.4),('S_Burn',4)]
    work+=[(f'S_Step{i:02d}',.28) for i in range(1,7)]
    if u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(),'GhostOnly'):work=[]
    if not steps:
        work+=[('S_Naehe01',5.4),('S_Naehe02',5.8)]
    for name,seconds in work:
        if name.startswith('S_Naehe'):source=project/'SourceAssets'/'Rotunde'/'Spuk'
        if name.startswith('S_Step'):
            source=project/'SourceAssets'/'Rotunde'/'Schritte'
        path=source/(name+'.wav')
        with wave.open(str(path),'rb') as wav:
            assert wav.getparams()[:4]==(1,2,48000,int(48000*seconds)),name
        cue=ingest(path,folder)
        if not isinstance(cue,u.SoundWave):
            raise RuntimeError(f'Failed to import {name} as a SoundWave')
        cue.set_editor_property('looping',False)
        if name.startswith('S_Step'):
            cue.set_editor_property('sound_group',u.SoundGroup.SOUNDGROUP_EFFECTS)
            cue.set_editor_property('compression_quality',95)
        if not assets.save_loaded_asset(cue,False):
            raise RuntimeError(f'Failed to save {name}')
        u.log(f"Vess audio {cue.get_path_name()} looping={cue.get_editor_property('looping')}")
    u.log('Vess audio import complete')


if __name__=='__main__':
    import_vess_audio()
