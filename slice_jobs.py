"""Slice every print job with PrusaSlicer (CLI) using Prusa's own MK3S
profiles plus this design's settings, and report time and filament.

    python3 slice_jobs.py      -> print_jobs/<set>/job_NN.gcode, print_jobs/slicing_report.txt

Profiles come from the PrusaResearch vendor bundle that ships with PrusaSlicer
(inheritance resolved here). Override values are listed in OVERRIDES.
"""
import configparser
import glob
import os
import sys
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = "/usr/share/PrusaSlicer/profiles/PrusaResearch.ini"

PRINTER = "printer:Original Prusa i3 MK3S & MK3S+"
PRINT = "print:0.20mm QUALITY @MK3"
COMMON = {
    "perimeters": "1", "top_solid_layers": "3", "bottom_solid_layers": "3",
    "fill_density": "10%", "fill_pattern": "gyroid", "support_material": "0",
    "perimeter_generator": "arachne", "ensure_vertical_shell_thickness": "1",
    "brim_type": "outer_only", "thin_walls": "1", "complete_objects": "0",
}
SETS = {
    "abs_asa": dict(filament="filament:Prusament ASA", over=dict(
        COMMON, perimeter_extrusion_width="0.45", external_perimeter_extrusion_width="0.45",
        brim_width="8", perimeter_speed="35", external_perimeter_speed="30",
        temperature="255", first_layer_temperature="255", bed_temperature="105",
        first_layer_bed_temperature="105", min_fan_speed="10", max_fan_speed="15",
        bridge_fan_speed="35", filament_shrinkage_compensation_xy="0.6%")),
    "lwpla": dict(filament="filament:Generic PLA", over=dict(
        COMMON, perimeter_extrusion_width="0.6", external_perimeter_extrusion_width="0.6",
        brim_width="6", perimeter_speed="35", external_perimeter_speed="30",
        temperature="240", first_layer_temperature="240", extrusion_multiplier="0.5",
        filament_settings_id="LW-PLA (Generic PLA base, foaming)")),
}


SETS["abs_asa_2h"] = SETS["abs_asa"]      # 2-hour split: same ASA profile


def load_vendor():
    cp = configparser.RawConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    with open(VENDOR, encoding="utf-8") as fh:
        cp.read_file(fh)
    return cp


def resolve(cp, section, kind):
    """Flatten a vendor section with its 'inherits' chain."""
    out = {}
    sec = cp[section]
    for parent in [p.strip() for p in sec.get("inherits", "").split(";") if p.strip()]:
        out.update(resolve(cp, f"{kind}:{parent}", kind))
    for k, v in sec.items():
        if k != "inherits":
            out[k] = v
    return out


def write_config(cp, set_key, path):
    cfg = {}
    cfg.update(resolve(cp, PRINTER, "printer"))
    cfg.update(resolve(cp, PRINT, "print"))
    cfg.update(resolve(cp, SETS[set_key]["filament"], "filament"))
    cfg.update(SETS[set_key]["over"])
    # drop vendor-only bookkeeping keys the slicer would warn about
    for k in ("renamed_from", "compatible_printers_condition", "compatible_prints_condition",
              "compatible_printers", "compatible_prints", "printer_model", "printer_variant",
              "default_print_profile", "default_filament_profile"):
        cfg.pop(k, None)
    with open(path, "w") as fh:
        for k, v in sorted(cfg.items()):
            fh.write(f"{k} = {v}\n")


def parse_gcode(path):
    t, mm, g = None, None, None
    with open(path, errors="ignore") as fh:
        tail = fh.readlines()[-400:] + open(path, errors="ignore").readlines()[:400]
    for line in tail:
        if "estimated printing time (normal mode)" in line:
            t = line.split("=")[1].strip()
        elif line.startswith("; filament used [mm]"):
            mm = float(line.split("=")[1])
        elif line.startswith("; filament used [g]"):
            g = float(line.split("=")[1])
    return t, mm, g


def to_hours(s):
    h = 0.0
    for val, unit in re.findall(r"(\d+)([dhms])", s or ""):
        h += int(val) * {"d": 24, "h": 1, "m": 1 / 60, "s": 1 / 3600}[unit]
    return h


def main():
    cp = load_vendor()
    lines = []
    want = [a for a in sys.argv[1:] if a in SETS] or ["abs_asa", "lwpla"]
    report = "slicing_report.txt" if want == ["abs_asa", "lwpla"] else f"slicing_report_{'_'.join(want)}.txt"
    for set_key in want:
        jdir = os.path.join(HERE, "print_jobs", set_key)
        cfg_path = os.path.join(jdir, f"prusaslicer_{set_key}.ini")
        write_config(cp, set_key, cfg_path)
        tot_h = tot_m = tot_g = 0.0
        lines.append(f"== {set_key}  (PrusaSlicer, Original Prusa i3 MK3S/MK3S+, 0.20mm QUALITY base, "
                     f"{SETS[set_key]['filament'].split(':')[1]} base)")
        for f in sorted(glob.glob(os.path.join(jdir, "job_*.3mf"))):
            out = f[:-4] + ".gcode"
            r = subprocess.run(["prusa-slicer", "--export-gcode", "--dont-arrange", "--load", cfg_path,
                                "--output", out, f], capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(out):
                lines.append(f"  {os.path.basename(f)}: slicing FAILED: {r.stderr.strip()[-300:]}")
                continue
            t, mm, g = parse_gcode(out)
            h = to_hours(t)
            tot_h += h
            tot_m += (mm or 0) / 1000
            tot_g += g or 0
            lines.append(f"  {os.path.basename(f)}: {t:>14s}  ({h:5.1f} h)  filament {mm/1000:6.1f} m  {g:6.1f} g")
        lines.append(f"  TOTAL: {tot_h:5.1f} h   {tot_m:6.1f} m of 1.75 mm filament   {tot_g:6.1f} g "
                     f"(includes brims; LW-PLA grams are filament weight before foaming)")
        lines.append("")
    rep = "\n".join(lines)
    print(rep)
    open(os.path.join(HERE, "print_jobs", report), "w").write(rep + "\n")


if __name__ == "__main__":
    main()
