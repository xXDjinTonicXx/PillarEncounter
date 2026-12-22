"""Split one Blender kit into named static meshes with local pivots.

Keep the UVs and vertex colours in kit space. A manifest records how to put
the pieces back together in Unreal, in centimetres (+Y is reversed by FBX).
"""
from collections import Counter
import json

# Also keep complete masters for existing users and runtime phase changes.
ARCHITECTURE = {
    'SM_Room', 'SM_Parlour', 'SM_Spine', 'SM_Passage', 'SM_Gallery',
    'SM_Rib', 'SM_EndLight', 'SM_WinterLight', 'SM_Link', 'SM_Reception',
    'SM_MainGate', 'SM_StairHall', 'SM_Theatre', 'SM_Service', 'SM_Court',
}
UPDATED_MASTERS = ARCHITECTURE | {
    'SM_Diesel','SM_ExitGate','SM_ReceptionDesk','SM_Binding',
    'SM_Bench','SM_Script0','SM_Script1','SM_Script2',
}
MANIFEST = {}


class EditableParts:
    def __init__(self):
        super().__init__()
        self._sections = []

    def part(self, label):
        """Begin a new component. Multiple components may have the same title."""
        start = len(self.faces)
        if self._sections and self._sections[-1][0] == start:
            self._sections.pop()
        self._sections.append((start, label))

    def export_parts(self, name, folder):
        if name not in ARCHITECTURE:
            return
        assert self._sections and self._sections[0][0] == 0, name
        folder.mkdir(parents=True, exist_ok=True)
        sections = self._sections + [(len(self.faces), None)]
        result = []
        counts = Counter()
        for (start, label), (end, _) in zip(sections, sections[1:]):
            if start == end:
                continue
            assert label.isascii() and label.replace('_', '').isalnum(), label
            counts[label] += 1
            suffix = '' if counts[label] == 1 else f'_{counts[label]:02}'
            asset = name + '_' + label + suffix
            part = type(self)()
            indices = {}
            part.faces = [tuple(indices.setdefault(v, len(indices)) for v in face)
                          for face in self.faces[start:end]]
            part.verts = [self.verts[i] for i in indices]
            part.ids = self.ids[start:end]
            # The gameplay anchor must stay exactly at the doorway threshold.
            if name == 'SM_Room' and label == 'Tuerrahmen':
                pivot = (0., 0., 0.)
            else:
                x, y, z = zip(*part.verts)
                pivot = ((min(x)+max(x))/2, (min(y)+max(y))/2, min(z))
            part.write_mesh(asset, folder, pivot)
            result.append(dict(asset=asset, label=label+suffix,
                               offset=[round(c, 5) for c in (pivot[0], -pivot[1], pivot[2])],
                               light=any(material[0]=='Light' for material in part.ids)))
        assert len(result) >= 2, name
        MANIFEST[name] = result


def write_manifest(folder, partial=False):
    path = folder / 'Parts.json'
    if partial:
        current = json.loads(path.read_text(encoding='utf-8'))
        current.update(MANIFEST)
    else:
        current = MANIFEST
    assert set(current) == ARCHITECTURE
    path.write_text(json.dumps(current, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print('Kirkbride parts:', sum(map(len, current.values())), 'from', len(current), 'masters')
