"""Lift street pedestrians. Actor groups in cm, local facing +X. See WardCrowd.cpp."""
# Mesh suffixes and joint offsets relative to the hip centre, in bind pose.
JOINTS = (
    ('Rumpf', 'Rumpf', 0, 0),
    ('Oberschenkel', 'Oberschenkel', 8, 0),
    ('Unterschenkel', 'Schienbein', 8, -44),
    ('Schuh', 'Schuh', 8, -88),
    ('Oberarm', 'Oberarm', 20, 53),
    ('Unterarm', 'Unterarm', 20, 22),
)

# Outfit, starting x, sidewalk y, signed speed (cm/s), height factor, step phase.
# Stagger crossings at the lift opening at approx. 1.3, 2.6, 3.9 and 5.3 s.
WALKS = (
    ('Parka',    -154, 290,  116, .96, .08),
    ('Jacke',     324, 445, -124, 1.04, .27),
    ('Rucksack', -531, 290,  136, 1.00, .44),
    ('Parka',     640, 445, -120, .92, .33),
    ('Jacke',    -770, 1620, 119, .99, .61),
    ('Rucksack',   85, 1755,-130, .97, .12),
    ('Parka',     830, 1755,-120, 1.0, .51),
    ('Rucksack',  -90, 1620, 106, 1.04, .21),
    ('Jacke',    1320, 1755,-140, 1.03, .72),
)


def crowd(r):
    old_group = r.group
    for person, (outfit, x, y, speed, scale, phase) in enumerate(WALKS):
        r.group = f'Passanten/{person + 1:02} {outfit}'
        yaw = 0 if speed > 0 else 180
        for kind, label, offset, z in JOINTS:
            for side in (-1, 1) if offset else (0,):
                suffix = (' links' if side < 0 else ' rechts') if side else ''
                side_y = side * offset * scale * (1 if speed > 0 else -1)
                # The 11 joints stay editable. One metadata tag identifies a
                # part and records the speed and initial gait of its owner.
                walk = f'Walk|{person}|{kind}|{side}|{abs(speed)}|{phase}'
                r.place(f'SM_Passant_{outfit}_{kind}', x, y + side_y, yaw,
                        (96 + z) * scale, f'{outfit} {label}{suffix}',
                        (scale,) * 3, solid=False, tags=['WardCrowd', walk])
    r.group = old_group
