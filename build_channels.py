#!/usr/bin/env python3
"""Lee tu lista M3U, toma los tvg-id y genera un channels.xml para iptv-org/epg
buscando, para cada id, un sitio que tenga su programación."""
import argparse, glob, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict

# Sitios preferidos, en orden (los primeros se usan si ofrecen el canal)
PREFER = ["mi.tv", "gatotv.com", "tvtv.us", "i.mjh.nz", "plex.tv", "directv.com.uy",
          "reportv.com.ar", "tv.movistar.com.pe", "meuguia.tv", "distro.tv", "xumo.tv"]
# Ids de Pluto TV: los cubre la guía de i.mjh.nz que ya trae tu lista en url-tvg
SKIP_PREFIX = ("pluto-",)

ap = argparse.ArgumentParser()
ap.add_argument("--playlist", required=True, help="ruta o URL de tu lista M3U")
ap.add_argument("--epg", default="epg", help="carpeta del repo iptv-org/epg")
ap.add_argument("--out", default="channels.xml")
a = ap.parse_args()

if a.playlist.startswith("http"):
    text = urllib.request.urlopen(a.playlist, timeout=60).read().decode("utf8", "ignore")
else:
    text = open(a.playlist, encoding="utf8", errors="ignore").read()

# tolera comillas tipográficas “ ” en los atributos
ids = []
for m in re.finditer(r'tvg-id=["“”]([^"“”]+)["“”]', text):
    i = m.group(1).strip()
    if i and not i.startswith(SKIP_PREFIX) and i not in ids:
        ids.append(i)

index = defaultdict(list)   # id (completo y sin @feed) -> [elemento]
for f in glob.glob(os.path.join(a.epg, "sites", "**", "*.channels.xml"), recursive=True):
    try:
        root = ET.parse(f).getroot()
    except ET.ParseError:
        continue
    for ch in root.iter("channel"):
        x = ch.get("xmltv_id")
        if x:
            index[x].append(ch)
            index[x.split("@")[0]].append(ch)

def rank(ch):
    s = ch.get("site")
    return PREFER.index(s) if s in PREFER else len(PREFER)

out = ET.Element("channels")
missing = []
for i in ids:
    cands = index.get(i) or index.get(i.split("@")[0])
    if not cands:
        missing.append(i); continue
    best = sorted(cands, key=rank)[0]
    e = ET.SubElement(out, "channel", site=best.get("site"), site_id=best.get("site_id"),
                      lang=best.get("lang") or "es", xmltv_id=i)   # id EXACTO de tu lista
    e.text = best.text or i
ET.indent(out)
ET.ElementTree(out).write(a.out, encoding="utf-8", xml_declaration=True)
open("missing.txt", "w").write("\n".join(missing))
print(f"{len(out)} canales con guía, {len(missing)} sin guía (ver missing.txt)")
