"""Inject the ABS/ASA print-job bed layouts (from print_jobs/abs_asa/jobs.json)
into viewer/index.html between the JOBS markers."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "viewer", "index.html")
START, END = "<!-- JOBS:START -->", "<!-- JOBS:END -->"
JOBS = os.environ.get("SR72_VIEW_JOBS", "abs_asa_bambu")          # print_jobs/<set>
W, D = (256, 256) if "bambu" in JOBS else (250, 210)
PRINTER = "Bambu Lab X1/P1S" if "bambu" in JOBS else "MK3"


def path(rings):
    return " ".join("M" + " L".join(f"{x:.1f},{D - y:.1f}" for x, y in r) + " Z" for r in rings)


def plate_svg(job):
    out = [f'<svg viewBox="-6 -6 {W + 12} {D + 12}" role="img" aria-label="Bed layout for print job {job["job"]}">',
           f'<rect x="0" y="0" width="{W}" height="{D}" class="bed"/>']
    for gx in range(50, W, 50):
        out.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{D}" class="grid"/>')
    for gy in range(50, D, 50):
        out.append(f'<line x1="0" y1="{gy}" x2="{W}" y2="{gy}" class="grid"/>')
    for k, p in enumerate(job["parts"], 1):
        out.append(f'<path d="{path(p["proj"])}" class="outline" fill-rule="evenodd"/>')
        if p["base"]:
            out.append(f'<path d="{path(p["base"])}" class="contact" fill-rule="evenodd"/>')
    for k, p in enumerate(job["parts"], 1):
        xs = [x for r in p["proj"] for x, _ in r]
        ys = [y for r in p["proj"] for _, y in r]
        cx, cy = (min(xs) + max(xs)) / 2, D - (min(ys) + max(ys)) / 2
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" class="tag"/>'
                   f'<text x="{cx:.1f}" y="{cy + 3.2:.1f}" class="tagt">{k}</text>')
    out.append("</svg>")
    return "".join(out)


def main():
    jobs = json.load(open(os.path.join(HERE, "print_jobs", JOBS, "jobs.json")))
    cards = []
    for j in jobs:
        items = "".join(f'<li><b>{k}</b> {p["label"]} <span class="n">{p["height"]:.0f} mm · brim {p["brim"]:.0f}</span></li>'
                        for k, p in enumerate(j["parts"], 1))
        cards.append(f'''<figure class="job">
        <figcaption><b>Job {j["job"]}</b><span class="n">{j["material"]} · tallest {j["height"]:.0f} mm · ≈ {j["mass"]:.0f} g</span></figcaption>
        {plate_svg(j)}
        <ol class="joblist">{items}</ol>
      </figure>''')
    total = sum(j["mass"] for j in jobs)
    html = f'''{START}
  <section class="jobs">
    <h2>Print jobs</h2>
    <p>The ABS/ASA set fits on {len(jobs)} plates of the {W} × {D} mm {PRINTER} bed, about {total:.0f} g in parts. Dark areas are first-layer contact, light areas the outline seen from above, and the bed's front edge is at the bottom of each drawing. Each plate has a ready-placed <code>job_NN.3mf</code> and a printable A4 sheet in <code>print_jobs/{JOBS}/</code>.</p>
    <div class="jobgrid">
      {"".join(cards)}
    </div>
  </section>
  {END}'''
    s = open(PAGE).read()
    if START in s:
        a, b = s.index(START), s.index(END) + len(END)
        s = s[:a] + html + s[b:]
    else:
        anchor = "  </div>\n</div>\n\n<script src="
        assert anchor in s
        s = s.replace(anchor, "  </div>\n" + html + "\n</div>\n\n<script src=", 1)
    css = '''.jobs { display: grid; gap: 12px; }
.jobgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }
.job { margin: 0; display: grid; gap: 8px; align-content: start; min-width: 0; }
.job figcaption { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
.job figcaption .n, .joblist .n { font-family: var(--f-mono); font-size: 12px; color: var(--muted); }
.job svg { width: 100%; height: auto; display: block; }
.job .bed { fill: var(--panel); stroke: var(--ink); stroke-width: 0.8; }
.job .grid { stroke: var(--rule); stroke-width: 0.4; }
.job .outline { fill: var(--accent); fill-opacity: 0.22; stroke: var(--accent); stroke-width: 0.5; }
.job .contact { fill: var(--accent); stroke: none; }
.job .tag { fill: var(--panel); stroke: var(--cg); stroke-width: 0.8; }
.job .tagt { fill: var(--cg); font: 600 9px var(--f-mono); text-anchor: middle; }
.joblist { margin: 0; padding-left: 0; list-style: none; display: grid; gap: 2px; font-size: 13px; }
.joblist b { display: inline-block; min-width: 1.4em; color: var(--cg); font-family: var(--f-mono); }
'''
    if ".jobgrid" not in s:
        s = s.replace("@media (max-width: 860px) {", css + "@media (max-width: 860px) {", 1)
    open(PAGE, "w").write(s)
    print("injected", len(jobs), "jobs")


if __name__ == "__main__":
    main()
