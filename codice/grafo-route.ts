import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";

// Il grafo lo genera lo stesso script del server (strumenti/genera.py), sulla memoria del Mac. Solo in locale.
export const dynamic = "force-dynamic";

export function GET() {
  const memoria = join(/* turbopackIgnore: true */ homedir(), process.env.CARTELLA_MEMORIA ?? ".claude/memory");
  if (!existsSync(memoria)) return new Response("Il grafo si vede solo in locale.", { status: 404 });
  const out = join(/* turbopackIgnore: true */ tmpdir(), "memoria-grafo.html");
  execFileSync("python3", [join(process.cwd(), "strumenti/genera.py"), memoria, out]);
  const libreria = readFileSync(join(process.cwd(), "strumenti/force-graph.min.js"), "utf8");
  // Funzione come sostituto: nel sorgente minificato i "$" altrimenti verrebbero interpretati.
  const html = readFileSync(out, "utf8").replace(
    '<script src="force-graph.min.js"></script>',
    () => `<script>${libreria}</script>`,
  );
  return new Response(html, { headers: { "content-type": "text/html; charset=utf-8" } });
}
