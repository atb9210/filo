// Memoria e file di contesto delle sessioni, letti dal disco. Solo in locale: sono dati privati.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export function fileDiContesto(cartella: string) {
  const dir = join(homedir(), cartella);
  if (!existsSync(dir)) return [];
  return readdirSync(dir)
    .filter((n) => n.endsWith(".md"))
    .sort()
    .map((nome) => {
      const testo = readFileSync(join(dir, nome), "utf8");
      return { nome, testo, token: Math.ceil(testo.length / 4) };
    });
}
