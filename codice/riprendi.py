"""/riprendi: stampa messaggi e risposte della sessione chiusa con /clear, senza gli output dei tool.
Uso: riprendi.py <id sessione attuale> [trascrizione.jsonl da leggere]"""
import json, re, sys
from datetime import datetime
from pathlib import Path

TETTO = 28000  # caratteri, circa 7k token: oltre, l'output di un comando viene tagliato


def voci(file):
    for line in file.open(errors="replace"):
        try:
            yield json.loads(line)
        except ValueError:
            pass


def inizio(file):
    for d in voci(file):
        if d.get("timestamp"):
            return datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
    return file.stat().st_mtime


def precedente(sessione):
    attuale = next((Path.home() / ".claude/projects").glob(f"*/{sessione}.jsonl"))
    limite = inizio(attuale) + 5
    # ponytail: l'ultima scritta prima di questa; con due sessioni nella stessa cartella può sbagliare (si vede dall'intestazione)
    altre = [p for p in attuale.parent.glob("*.jsonl") if p != attuale and p.stat().st_mtime <= limite]
    return max(altre, key=lambda p: p.stat().st_mtime, default=None)


def estrai(file):
    riassunto, scambi, toccati = "", [], {}
    for d in voci(file):
        if d.get("isSidechain") or d.get("isMeta") or d.get("type") not in ("user", "assistant"):
            continue
        c = d.get("message", {}).get("content")
        for b in [{"type": "text", "text": c}] if isinstance(c, str) else c or []:
            if b.get("type") == "tool_use" and b.get("name") in ("Edit", "Write"):
                toccati[b["input"].get("file_path", "?")] = True
            if b.get("type") != "text":
                continue
            t = re.sub(r"<system-reminder>.*?</system-reminder>", "", b.get("text", ""), flags=re.S).strip()
            if d.get("isCompactSummary"):
                riassunto = t
            elif t and not t.startswith(("<", "[Request interrupted", "Another Claude session")):
                scambi.append(("Utente" if d["type"] == "user" else "Claude") + ": " + t)
    testa = ""
    if riassunto:
        testa += "## Riassunto della compattazione\n" + riassunto[:8000] + "\n\n"
    if toccati:
        testa += "## File modificati\n" + "\n".join(list(toccati)[-30:]) + "\n\n"
    corpo = "\n\n".join(scambi)
    resto = TETTO - len(testa)
    return testa + "## Conversazione (parte finale)\n" + corpo[-resto:]


if __name__ == "__main__":
    file = Path(sys.argv[2]) if len(sys.argv) > 2 else precedente(sys.argv[1])
    if not file:
        print("Nessuna sessione precedente in questa cartella.")
    else:
        quando = datetime.fromtimestamp(file.stat().st_mtime).strftime("%d/%m %H:%M")
        print(f"Sessione ripresa: {file.stem}, ultima attività {quando}\n")
        print(estrai(file))
