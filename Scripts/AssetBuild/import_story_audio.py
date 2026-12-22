"""Reimport all hospital effects without touching the team's optional S_Story music."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import ingest,project,root
import unreal as u
for file in sorted((project/'SourceAssets'/'AsylumAudio').glob('S_*.wav')):
    if file.stem=='S_Story':
        continue
    cue=ingest(file,root+'/Audio')
    assert isinstance(cue,u.SoundWave),file.name
    u.log('Field audio '+file.name+' '+cue.get_path_name())
u.log('Sound import complete')
