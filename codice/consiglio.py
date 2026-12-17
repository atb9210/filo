"""Riga per ccstatusline: conviene /clear? Legge su stdin il JSON di Claude Code."""
import json, math, sys, time
from datetime import datetime

DOPO_CLEAR = 40_000  # stima del contesto dopo /clear + /riprendi


def consiglio(usage, quando, lunga, adesso):
    """(colore ANSI, verdetto). Soglie a occhio: si ritoccano qui."""
    contesto = sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    scade = quando + (3600 if lunga else 300)
    k = f"{contesto // 1000}k"
    if contesto <= DOPO_CLEAR + 10_000:
        return 32, f"{k} · CONTINUA"
    if adesso >= scade:
        return 31, f"{k} · cache scaduta: FAI /clear"
    fino = time.strftime("%H:%M", time.localtime(scade))
    if contesto < 100_000:
        return 32, f"{k} · CONTINUA"
    if contesto < 250_000:
        return 33, f"{k} · finito il lavoro /clear (o dopo le {fino})"
    return 31, f"{k} · FAI /clear ora"


def main():
    file = json.load(sys.stdin).get("transcript_path")
    ultimo, lunga = None, False
    for line in open(file, errors="replace"):
        if '"usage"' not in line:
            continue
        d = json.loads(line)
        u = d.get("message", {}).get("usage") if d.get("type") == "assistant" and not d.get("isSidechain") else None
        if u and (u.get("cache_read_input_tokens") or u.get("cache_creation_input_tokens")):
            lunga = lunga or bool(u.get("cache_creation", {}).get("ephemeral_1h_input_tokens"))
            ultimo = (u, datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp())
    if ultimo:
        colore, testo = consiglio(*ultimo, lunga, time.time())
        print(f"\033[{colore}m● {testo}\033[0m")


if __name__ == "__main__":
    if "prova" in sys.argv:
        u = lambda n: {"cache_read_input_tokens": n}
        assert consiglio(u(70_000), 0, True, 1) == (32, "70k · CONTINUA")
        assert consiglio(u(200_000), 0, True, 1)[0] == 33
        assert consiglio(u(300_000), 0, True, 1)[0] == 31
        assert "scaduta" in consiglio(u(70_000), 0, True, 3600)[1]
        print("ok")
    else:
        main()
