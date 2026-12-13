import re,sys,configparser
src='/usr/share/PrusaSlicer/profiles/PrusaResearch.ini'
secs={};cur=None
for line in open(src,encoding='utf-8'):
    line=line.rstrip('\n')
    m=re.match(r'^\[(\w+):(.*)\]\s*$',line)
    if m: cur=(m.group(1),m.group(2)); secs[cur]={}; continue
    if cur and '=' in line and not line.lstrip().startswith('#'):
        k,v=line.split('=',1); secs[cur][k.strip()]=v.strip()
def res(kind,name,seen=()):
    d=secs[(kind,name)]; out={}
    inh=d.get('inherits','')
    for p in [x.strip() for x in inh.split(';') if x.strip()]:
        out.update(res(kind,p.strip('"')))
    out.update(d); out.pop('inherits',None); return out
cfg={}
for kind,name in [('printer','Original Prusa i3 MK3S & MK3S+'),('print','0.20mm QUALITY @MK3'),('filament','Prusament ASA')]:
    cfg.update(res(kind,name))
# design's settings (BUILD_GUIDE section 2)
cfg.update({'perimeters':'1','perimeter_generator':'arachne','perimeter_extrusion_width':'0.45','external_perimeter_extrusion_width':'0.45',
 'fill_density':'10%','fill_pattern':'gyroid','top_solid_layers':'3','bottom_solid_layers':'3','support_material':'0',
 'brim_type':'outer_only','brim_width':'8','external_perimeter_speed':'30','perimeter_speed':'40','small_perimeter_speed':'25',
 'temperature':'255','first_layer_temperature':'255','bed_temperature':'105','first_layer_bed_temperature':'105',
 'filament_shrinkage_compensation_xy':'0.6%','gcode_flavor':'marlin2' if False else cfg.get('gcode_flavor','marlin')})
for k in ['compatible_printers','compatible_printers_condition','compatible_prints','compatible_prints_condition','renamed_from','printer_model','printer_variant','printer_vendor']:
    cfg.pop(k,None)
with open(sys.argv[1],'w') as f:
    for k,v in cfg.items(): f.write(f'{k} = {v}\n')
