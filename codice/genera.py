#!/usr/bin/env python3
"""Genera www/memoria.html: grafo delle note in ~/lavori/memorie (nodi = note, archi = [[link]])."""
import json, re, sys
from pathlib import Path

MEM = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "lavori/memorie")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "www/memoria.html"
LINK = re.compile(r"\[\[([^\]|#]+)")


def leggi(p):
    testo = p.read_text(encoding="utf-8", errors="replace")
    meta, corpo = {}, testo
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", testo, re.S)
    if m:
        corpo = m.group(2)
        for riga in m.group(1).splitlines():
            k, _, v = riga.strip().partition(":")
            if v.strip():
                meta[k.strip()] = v.strip().strip('"')
    return meta, corpo


def costruisci(cartella):
    note = {}
    for p in sorted(cartella.glob("*.md")):
        if p.name == "MEMORY.md":
            continue
        meta, corpo = leggi(p)
        nome = meta.get("name", p.stem)
        note[nome] = {"id": nome, "file": p.name, "tipo": meta.get("type", "altro"),
                      "desc": meta.get("description", ""), "testo": corpo.strip(),
                      "modificato": meta.get("modified", "")[:10]}
    # anche il nome file vale come chiave del link
    alias = {v["file"][:-3]: k for k, v in note.items()}
    archi, mancanti = set(), set()
    for k, n in note.items():
        for dest in LINK.findall(n["testo"]):
            dest = dest.strip()
            dest = dest if dest in note else alias.get(dest, dest)
            if dest == k:
                continue
            if dest not in note:
                mancanti.add(dest)
            archi.add(tuple(sorted((k, dest))))
    nodi = list(note.values()) + [{"id": m, "tipo": "da-scrivere", "desc": "Nota citata ma non ancora scritta",
                                    "testo": "", "file": "", "modificato": ""} for m in sorted(mancanti)]
    return {"nodes": nodi, "links": [{"source": a, "target": b} for a, b in sorted(archi)]}


PAGINA = """<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Memoria agenti</title>
<style>
 body{margin:0;background:#111;color:#ddd;font:14px -apple-system,system-ui,sans-serif;overflow:hidden}
 #info{position:fixed;left:0;right:0;bottom:0;max-height:45vh;overflow:auto;background:#1c1c1ee6;
  padding:12px 16px;display:none;border-top:1px solid #333;white-space:pre-wrap}
 #info h2{margin:0 0 4px;font-size:16px;color:#fff}
 #barra{position:fixed;top:8px;left:8px;right:8px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
 #cerca{flex:1;min-width:140px;padding:8px;border-radius:8px;border:1px solid #444;background:#222;color:#fff;font-size:16px}
 .leg{font-size:12px;display:flex;gap:10px;flex-wrap:wrap}
 .leg span::before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;background:var(--c)}
</style></head><body>
<div id="g"></div>
<div id="barra"><input id="cerca" placeholder="Cerca nota..."><div class="leg" id="leg"></div></div>
<div id="info"></div>
<script src="force-graph.min.js"></script>
<script>
const DATI = __DATI__;
const COL = {project:"#4f9dff",feedback:"#ffb340",user:"#5ed47a",reference:"#c38bff",altro:"#999","da-scrivere":"#555"};
const grado = {}; DATI.links.forEach(l=>{grado[l.source]=(grado[l.source]||0)+1;grado[l.target]=(grado[l.target]||0)+1});
document.getElementById("leg").innerHTML = Object.entries(COL).map(([k,c])=>`<span style="--c:${c}">${k}</span>`).join("");
const info = document.getElementById("info");
let evid = null;
const G = ForceGraph()(document.getElementById("g"))
 .graphData(DATI).nodeId("id").backgroundColor("#111")
 .nodeVal(n=>1+(grado[n.id]||0)*1.5)
 .nodeColor(n=>evid && !evid.has(n.id) ? "#333" : COL[n.tipo]||"#999")
 .linkColor(()=>"#ffffff30")
 .nodeCanvasObjectMode(()=>"after")
 .nodeCanvasObject((n,ctx,s)=>{ if(s<1.2 && !(grado[n.id]>3)) return;
   ctx.font=`${11/s}px sans-serif`; ctx.fillStyle=evid&&!evid.has(n.id)?"#555":"#ddd";
   ctx.textAlign="center"; ctx.fillText(n.id, n.x, n.y+8/s+Math.sqrt(1+(grado[n.id]||0)*1.5)*2); })
 .onNodeClick(n=>{
   evid = new Set([n.id]); DATI.links.forEach(l=>{ if(l.source.id===n.id) evid.add(l.target.id); if(l.target.id===n.id) evid.add(l.source.id); });
   info.style.display="block";
   info.innerHTML = `<h2>${esc(n.id)}</h2><div style="color:#999">${esc(n.tipo)} ${esc(n.modificato)} ${esc(n.file)}</div><p><b>${esc(n.desc)}</b></p>${esc(n.testo)}`;
   G.centerAt(n.x,n.y,500); })
 .onBackgroundClick(()=>{evid=null;info.style.display="none"})
 .cooldownTicks(150).onEngineStop(()=>{ if(!G._fit){G._fit=1;G.zoomToFit(400,40)} });
function esc(s){return (s||"").replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]))}
document.getElementById("cerca").oninput=e=>{
 const q=e.target.value.toLowerCase(); if(!q){evid=null;return}
 evid=new Set(DATI.nodes.filter(n=>(n.id+" "+n.desc+" "+n.testo).toLowerCase().includes(q)).map(n=>n.id)); };
</script></body></html>"""

if __name__ == "__main__":
    dati = costruisci(MEM)
    # self-check: ogni arco punta a nodi esistenti
    ids = {n["id"] for n in dati["nodes"]}
    assert all(l["source"] in ids and l["target"] in ids for l in dati["links"])
    js = json.dumps(dati, ensure_ascii=False).replace("</", "<\\/")
    OUT.write_text(PAGINA.replace("__DATI__", js), encoding="utf-8")
    isolate = len(ids - {x for l in dati["links"] for x in (l["source"], l["target"])})
    print(f"{len(dati['nodes'])} nodi, {len(dati['links'])} collegamenti, {isolate} isolati -> {OUT}")
