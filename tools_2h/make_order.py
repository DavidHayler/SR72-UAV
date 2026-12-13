"""Number every piece in print order, copy STLs, write PRINT_ORDER.md."""
import json, os, shutil, glob

OUT = '/home/claude/work/out'
DST = '/home/claude/work/deliver/sr72_abs_asa_2h'
shutil.rmtree(DST, ignore_errors=True)
os.makedirs(f'{DST}/stl', exist_ok=True)

LABEL = {
    'C1': 'Nose / camera', 'C2a': 'Battery bay front', 'C2b': 'Battery bay rear',
    'C3a': 'Avionics bay front', 'C3b': 'Avionics bay mid', 'C3c': 'Avionics bay rear',
    'C4': 'Tail + motor pods', 'R1': 'Right outer wing, front', 'R2': 'Right outer wing, rear',
    'L1': 'Left outer wing, front', 'L2': 'Left outer wing, rear',
    'S_sharklet_root_R': 'Right sharklet root', 'S_sharklet_root_L': 'Left sharklet root',
    'T_sharklet_blade_R': 'Right sharklet blade', 'T_sharklet_blade_L': 'Left sharklet blade',
    'E_elevon_R': 'Right elevon', 'E_elevon_L': 'Left elevon',
    'H1_hatch_front': 'Hatch front', 'H2_hatch_rear': 'Hatch rear',
    'M_motor_plate_M3_16x16_16x19': 'Motor plate (22xx/23xx motors)',
}
ORDER = ['M_motor_plate_M3_16x16_16x19', 'M_motor_plate_M3_16x16_16x19',
         'C1_nose_camera', 'C2a_battery_bay_front', 'C2b_battery_bay_rear',
         'C3a_avionics_bay_front', 'C3b_avionics_bay_mid', 'C3c_avionics_bay_rear', 'C4_tail_nacelles',
         'R1_outer_front_R', 'R2_outer_rear_R', 'L1_outer_front_L', 'L2_outer_rear_L',
         'S_sharklet_root_R', 'T_sharklet_blade_R', 'S_sharklet_root_L', 'T_sharklet_blade_L',
         'E_elevon_R', 'E_elevon_L', 'H1_hatch_front', 'H2_hatch_rear']


def label(name):
    if name in LABEL: return LABEL[name]
    return LABEL[name.split('_')[0]]


rows, n, tot_s, tot_g, tot_m = [], 0, 0, 0, 0
module_pieces = {}
for name in ORDER:
    r = json.load(open(f'{OUT}/{name}.json'))
    pcs = r['pieces']
    for k, p in enumerate(pcs):
        n += 1
        code = p['file'][:-4].split('_')[0] if len(pcs) > 1 else name.split('_')[0]
        piece = f'piece {k + 1} of {len(pcs)}' if len(pcs) > 1 else 'whole part'
        new = f'{n:02d}_{p["file"]}' if len(pcs) > 1 else f'{n:02d}_{name}.stl'
        shutil.copy(f'{OUT}/stl/{p["file"]}', f'{DST}/stl/{new}')
        rows.append((n, new, label(name), piece, p['s'], p['m'], p['g'], round(p['h'], 1)))
        module_pieces.setdefault(name, []).append(n)
        tot_s += p['s']; tot_g += p['g']; tot_m += p['m']


def hm(s):
    return f'{s // 3600}h {round(s % 3600 / 60):02d}m'


L = []
L.append('# SR-72 UAV: ABS/ASA print order (every print 2 hours or less)\n')
L.append(f'**{n} prints, one at a time, in this order.** Every print is one STL file, already turned to its '
         f'printing position. Open it in PrusaSlicer, check it says under 2 hours, and print.\n')
L.append(f'Total: **{tot_s / 3600:.1f} h**, {tot_m:.1f} m of filament, about {tot_g:.0f} g. '
         f'Longest print: **{hm(max(r[4] for r in rows))}**.\n')
L.append('Times are PrusaSlicer 2.7 estimates on the Original Prusa MK3S, 0.20 mm QUALITY, with this '
         'design\'s ABS/ASA settings (1 perimeter 0.45 mm Arachne, 10 % gyroid, 3 top/3 bottom, '
         '8 mm outer brim, supports off). Heating up adds about 5 to 10 minutes per print.\n')
L.append('## Print list\n')
L.append('| # | File | Part | Piece | Time | Filament |')
L.append('|---|---|---|---|---|---|')
for r in rows:
    L.append(f'| {r[0]} | `{r[1]}` | {r[2]} | {r[3]} | {hm(r[4])} | {r[5]:.1f} m · {r[6]:.0f} g |')
L.append('')
open(f'{DST}/print_rows.json', 'w').write(json.dumps({'rows': rows, 'modules': module_pieces,
                                                      'tot': [tot_s, tot_m, tot_g]}))
open(f'{DST}/_table.md', 'w').write('\n'.join(L))
print(n, tot_s / 3600, tot_g, max(r[4] for r in rows) / 3600)
