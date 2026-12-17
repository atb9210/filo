"""Gira su un server (ssh <server> python3 -) o in locale (argomento «locale»): per ogni sessione tmux, contesto usato e ultimi messaggi, in JSON."""
import json, re, subprocess, sys
from datetime import datetime
from pathlib import Path

IMMAGINE = "[immagine o documento, stima 1600 token]"
ELENCHI = {"skill_listing", "agent_listing_delta", "mcp_instructions_delta", "deferred_tools_delta", "deferred_tools_record"}


def testo_di(x):
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return "\n".join(testo_di(i) for i in x)
    if isinstance(x, dict):
        if x.get("type") in ("image", "document"):
            return IMMAGINE
        return x.get("text") or x.get("content") if isinstance(x.get("text") or x.get("content"), str) else json.dumps(x, ensure_ascii=False)
    return str(x)


def composizione(file):
    """Cosa c'è nel contesto attuale: tutto ciò che viene dopo l'ultima compattazione, diviso per categoria."""
    fissi, pezzi, nomi = {}, [], {}
    forme, ultima = {}, None

    def voce(cat, titolo, testo):
        return {"cat": cat, "titolo": titolo, "testo": testo, "token": len(testo) // 4 + 1600 * testo.count(IMMAGINE)}

    for line in file.open(errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("subtype") == "compact_boundary":
            pezzi = []
        # La richiesta vera mandata al modello: prompt di sistema e definizioni dei tool.
        if d.get("type") == "api-request-shape":
            forme[d.get("shapeHash")] = d.get("shape", {})
        elif d.get("type") == "api-request" and d.get("querySource") == "repl_main_thread":
            ultima = d.get("shapeHash")
        if d.get("isSidechain"):
            continue
        a = d.get("attachment")
        if a:
            t = a.get("type")
            if t == "prompt_snapshot":
                fissi["sistema"] = voce("Prompt di sistema", "system prompt", testo_di(a.get("systemPrompt", "")))
            elif t == "instructions":
                for i, f in enumerate(a.get("files", [])):
                    f = f if isinstance(f, dict) else {"content": f}
                    fissi["istr%d" % i] = voce("CLAUDE.md e memoria", str(f.get("path", "file")), testo_di(f.get("content", "")))
            elif t in ELENCHI:
                corpo = a.get("content") or a.get("addedBlocks") or a.get("addedLines") or a.get("entries") or ""
                fissi[t] = voce("Elenchi di skill, agenti, MCP e tool", t, testo_di(corpo))
            elif t.startswith("hook"):
                pezzi.append(voce("Hook e promemoria", a.get("hookName", t), testo_di(a.get("content", ""))))
            continue
        if d.get("type") not in ("user", "assistant"):
            continue
        c = d.get("message", {}).get("content")
        for b in [{"type": "text", "text": c}] if isinstance(c, str) else c or []:
            tipo = b.get("type")
            if tipo == "text":
                testo = b.get("text", "")
                cat = "Riassunto compattazione" if d.get("isCompactSummary") else (
                    "Messaggi tuoi e di sistema" if d["type"] == "user" else "Risposte di Claude")
                pezzi.append(voce(cat, testo.strip()[:80], testo))
            elif tipo == "thinking":
                pezzi.append(voce("Ragionamento", "ragionamento", b.get("thinking", "")))
            elif tipo == "tool_use":
                testo = json.dumps(b.get("input"), ensure_ascii=False)
                nomi[b.get("id")] = b.get("name", "?")
                pezzi.append(voce("Chiamate ai tool", b.get("name", "?") + " " + testo[:80], testo))
            elif tipo == "tool_result":
                testo = testo_di(b.get("content", ""))
                pezzi.append(voce("Risultati dei tool", nomi.get(b.get("tool_use_id"), "?") + " " + testo[:80], testo))

    forma = forme.get(ultima) or (list(forme.values()) or [{}])[-1]
    if forma.get("system"):
        fissi["sistema"] = voce("Prompt di sistema", "system prompt", testo_di(forma["system"]))
    for t in forma.get("tools", []):
        fissi["tool " + t.get("name", "?")] = voce("Definizioni dei tool", t.get("name", "?"), json.dumps(t, ensure_ascii=False, indent=1))

    gruppi = {}
    for v in list(fissi.values()) + pezzi:
        if v["token"]:
            gruppi.setdefault(v.pop("cat"), []).append(v)
    out = []
    for nome, voci in gruppi.items():
        voci.sort(key=lambda v: -v["token"])
        # solo le 30 voci più grosse, testo tagliato: la pagina deve restare leggera
        out.append({"nome": nome, "token": sum(v["token"] for v in voci), "quante": len(voci),
                    "voci": [{**v, "testo": v["testo"][:3000]} for v in voci[:30]]})
    return sorted(out, key=lambda g: -g["token"])


def dal_server():
    righe = subprocess.check_output(["tmux", "list-panes", "-a", "-F", "#{session_name}\t#{pane_current_path}"], text=True)
    for riga in righe.splitlines():
        nome, cartella = riga.split("\t", 1)
        progetto = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", cartella)
        # ponytail: la trascrizione più recente della cartella = quella della sessione; due sessioni nella stessa cartella si confondono
        yield nome, cartella, max(progetto.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, default=None)


def locali():
    """Sul Mac non c'è tmux: le 12 trascrizioni usate più di recente, escluse quelle delle cartelle temporanee."""
    tutte = [p for p in (Path.home() / ".claude/projects").glob("*/*.jsonl") if not p.parent.name.startswith("-private-")]
    for file in sorted(tutte, key=lambda p: -p.stat().st_mtime)[:12]:
        cartella, titolo, scelto = file.parent.name, "", ""
        for line in file.open(errors="replace"):
            if '"cwd"' in line or '-title"' in line:
                d = json.loads(line)
                cartella = d.get("cwd", cartella)
                titolo = d.get("aiTitle", titolo)
                scelto = d.get("customTitle", scelto)  # /rename e /branch: vince sul titolo automatico
        yield scelto or titolo or file.stem[:8], cartella, file


esito = []
for nome, cartella, file in locali() if "locale" in sys.argv else dal_server():
    s = {"nome": nome, "cartella": cartella, "token": 0, "modello": "", "aggiornata": 0, "messaggi": [], "gruppi": [], "cache": None}
    if file:
        s["aggiornata"] = file.stat().st_mtime
        s["gruppi"] = composizione(file)
        for line in file.open(errors="replace"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("isSidechain") or d.get("isMeta") or d.get("type") not in ("user", "assistant"):
                continue
            m = d.get("message", {})
            u = m.get("usage")
            if u:
                t = sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                if t:
                    s["token"], s["modello"] = t, m.get("model", "")
                    # la cache dura 5 minuti o 1 ora dall'ultima chiamata che l'ha usata
                    durata = 3600 if u.get("cache_creation", {}).get("ephemeral_1h_input_tokens") or (s["cache"] or {}).get("durata") == 3600 else 300
                    quando = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
                    s["cache"] = {"letta": u.get("cache_read_input_tokens", 0), "durata": durata, "scade": quando + durata}
            c = m.get("content")
            testo = c if isinstance(c, str) else "\n".join(b.get("text", "") for b in c or [] if b.get("type") == "text")
            if testo.strip():
                s["messaggi"] = (s["messaggi"] + [{"chi": d["type"], "testo": testo.strip()[:2000]}])[-12:]
    esito.append(s)
print(json.dumps(esito))
