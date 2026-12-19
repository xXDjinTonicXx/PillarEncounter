from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from import_asylum import ingest,project,root
for name in ['Diesel','Release','Trace','Return']:
    ingest(project/'SourceAssets'/'AsylumAudio'/('S_'+name+'.wav'),root+'/Audio')
print('Sound import complete')
