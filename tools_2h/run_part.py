import sys, json, os, math
sys.path.insert(0, os.path.dirname(__file__))
from mio import load, to_trimesh
from plan import slice_file, profile, choose_cuts
from cutter import split_part

SRC = '/home/claude/work/src/abs_asa/stl'
OUT = '/home/claude/work/out/stl'
LIMIT = 1.95 * 3600
NO_LIP = {'C1_nose_camera', 'C2a_battery_bay_front', 'C2b_battery_bay_rear'}   # battery / camera path
REAR_DOWN = {'C2a_battery_bay_front', 'C2b_battery_bay_rear', 'R1_outer_front_R', 'L1_outer_front_L'}

name = sys.argv[1]
f = f'{SRC}/{name}.stl'
M, _ = load(f)
s, g, m, txt = slice_file(f)
res = {'name': name, 'orig_s': s, 'orig_g': g, 'pieces': []}
os.makedirs(OUT, exist_ok=True)
if s <= LIMIT:
    to_trimesh(M).export(f'{OUT}/{name}.stl')
    res['pieces'] = [{'file': f'{name}.stl', 's': s, 'g': g, 'm': m, 'h': M.bounding_box()[5]}]
else:
    prof = profile(txt, s)
    h = M.bounding_box()[5]
    n = math.ceil(prof[-1, 1] / (1.7 * 3600))
    for attempt in range(4):
        cuts = choose_cuts(prof, h, None, n=n)
        pieces = split_part(M, cuts, lip=False)
        if name in REAR_DOWN:
            pieces = pieces[::-1]           # number front to rear
        rows, worst = [], 0
        for i, p in enumerate(pieces):
            fn = f'{name.split("_")[0]}-{i + 1}_{name.split("_", 1)[1]}.stl'
            to_trimesh(p).export(f'{OUT}/{fn}')
            ps, pg, pm, _ = slice_file(f'{OUT}/{fn}')
            rows.append({'file': fn, 's': ps, 'g': pg, 'm': pm, 'h': p.bounding_box()[5],
                         'status': str(p.status())})
            worst = max(worst, ps)
        if worst <= LIMIT:
            break
        if attempt == 3:
            break
        for r in rows:
            os.remove(f'{OUT}/{r["file"]}')
        n += 1
    res['cuts'] = cuts
    res['pieces'] = rows
json.dump(res, open(f'/home/claude/work/out/{name}.json', 'w'), indent=1)
print(name, round(s / 3600, 2), '->', [round(r['s'] / 3600, 2) for r in res['pieces']])
