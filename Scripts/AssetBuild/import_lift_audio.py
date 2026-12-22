"""Import the Rotunde lift and street recordings with Unreal's PythonScript commandlet."""
from pathlib import Path
import sys
import wave

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from import_asylum import assets, ingest, project, root
import unreal as u


def import_lift_audio():
    folder = root + '/Rotunde/Audio'
    source = project / 'SourceAssets' / 'Rotunde' / 'LiftAudio'
    names = ('S_LiftDoor', 'S_LiftRide', 'S_LiftDing', 'S_City')
    for name in names:
        with wave.open(str(source / (name + '.wav')), 'rb') as wav:
            channels = 2 if name == 'S_City' else 1
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (channels, 2, 48000):
                raise ValueError(f'Invalid recording format for {name}')
    if not assets.does_directory_exist(folder):
        assets.make_directory(folder)
    for name in names:
        cue = ingest(source / (name + '.wav'), folder)
        if not isinstance(cue, u.SoundWave):
            raise RuntimeError(f'Failed to import {name} as a SoundWave')
        cue.set_editor_property('looping', name == 'S_City')
        if not assets.save_loaded_asset(cue, False):
            raise RuntimeError(f'Failed to save {name}')
        u.log(f"Lift audio {cue.get_path_name()} looping={cue.get_editor_property('looping')}")
    u.log('Lift audio import complete')


if __name__ == '__main__':
    import_lift_audio()
