import re, subprocess, tempfile, os, math, numpy as np

INI = '/home/claude/work/tools/abs_asa.ini'


def slice_file(stl, keep=None):
    d = tempfile.mkdtemp()
    g = keep or os.path.join(d, 'x.gcode')
    subprocess.run(['prusa-slicer', '--load', INI, '--center', '125,105', '--export-gcode', '-o', g, stl],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    txt = open(g).read()
    t = re.search(r'estimated printing time \(normal mode\) = (.*)', txt).group(1)
    s = sum(int(v) * {'d': 86400, 'h': 3600, 'm': 60, 's': 1}[u] for v, u in re.findall(r'(\d+)([dhms])', t))
    grams = float(re.search(r'^; total filament used \[g\] = ([\d.]+)', txt, re.M).group(1))
    metres = float(re.search(r'^; filament used \[mm\] = ([\d.]+)', txt, re.M).group(1)) / 1000
    return s, grams, metres, txt


def profile(txt, total_s):
    """(z, elapsed seconds) at each layer change, from M73 remaining-time marks."""
    z, rem, out = 0.0, total_s / 60, []
    for line in txt.splitlines():
        if line.startswith(';Z:'):
            z = float(line[3:]); out.append((z, total_s - rem * 60))
        elif line.startswith('M73 P'):
            m = re.search(r'R(\d+)', line)
            if m: rem = int(m.group(1))
    return np.array(out)


def choose_cuts(prof, height, target_s, n=None, margin=9.0, gap=12.0):
    total = prof[-1, 1]
    if n is None:
        n = max(1, math.ceil(total / target_s))
    if n <= 1:
        return []
    cuts = []
    for k in range(1, n):
        tz = total * k / n
        z = float(np.interp(tz, prof[:, 1], prof[:, 0]))
        z = round(z / 0.2) * 0.2 + 0.1        # sit between layers
        z = min(max(z, margin), height - margin)
        if cuts and z - cuts[-1] < gap:
            z = cuts[-1] + gap
        cuts.append(round(z, 2))
    return [c for c in cuts if c <= height - margin]
