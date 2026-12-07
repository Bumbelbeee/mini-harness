# Evals – Mini-Harness

Messreihen für den Brain-Agenten. Jede Runde: dieselbe Frage, 5 Läufe, frisch gestartet.
Gezählt wird nicht nur, ob die Antwort stimmt, sondern auch der Weg dorthin.

**Modell:** `qwen3.5:9b` über Ollama, lokal (RTX 3060 Ti, 8 GB VRAM)
**Testfrage (wortgleich in jedem Lauf):** „Was steht in meinem Brain zu Evals?“
**Ziel-Notiz:** der oberste Treffer von `search_in_vault` für diese Frage

> Datenschutz: Diese Datei enthält bewusst keine Notiztitel, Pfade oder Inhalte aus dem Second Brain,
> nur Zählwerte und allgemeine Beschreibungen des Verhaltens.

## Messgrößen

| Spalte | Bedeutung |
|---|---|
| Aufrufe | Anzahl Werkzeugaufrufe bis zur Antwort |
| Ziel gelesen | Wurde die Ziel-Notiz mit `read_file` geöffnet? |
| Antwort sichtbar | Steht die Antwort in `content` (und nicht nur im `thinking`)? |
| Tokens | `prompt_eval_count` beim letzten Modellaufruf |
| Probleme | Was schiefging |

---

## Runde A – 2026-12-07

**Stand:** Basis-Commit `d947959` + nicht committete Änderung „`read_file` kürzt auf 4000 Zeichen“.
Systemnachricht: zuerst suchen, dann lesen. Doppel-Lese-Sperre aktiv. Kein Limit für die Anzahl
gelesener Notizen, `thinking` wird im Verlauf mitgespeichert.

| Lauf | Aufrufe | Ziel gelesen | Antwort sichtbar | Tokens | Probleme |
|---|---|---|---|---|---|
| 1 | 13 | ja | nein | – | alle 8 Treffer gelesen, danach Themenwechsel zu einem anderen Thema, Lauf endet ohne Antwort |
| 2 | 6 | ja | ja | – | 1 erfundener Pfad (Ordner weggelassen) |
| 3 | 4 | ja | ja | – | keine |
| 4 | 5 | ja | ja | – | keine |
| 5 | 12 | ja | ja | – | Frage vergessen („Benutzer stellte keine spezifische Frage“), 3 neue Suchen zu fremden Begriffen, 2 doppelte Lesungen abgefangen |

**Ergebnis:** Median 6 Aufrufe. Ziel-Notiz 5/5 gelesen, aber nur 2/5 Läufe sauber.
**Befund – Context Rot:** Nach vielen langen Notizen verliert das Modell die ursprüngliche Frage und
folgt Begriffen aus den gelesenen Texten. Die Kürzung auf 4000 Zeichen verhindert den Absturz
(vorher: `prompt is longer than the context length`), aber nicht den Verfall.
Tokens wurden in dieser Runde noch nicht gemessen.

---

## Runde B – 2026-12-07

**Änderungen gegenüber A:**
1. Höchstens 3 Notizen pro Frage, erzwungen im Code (nicht im Prompt)
2. `thinking` wird nicht mehr im Verlauf gespeichert (nur `content` und `tool_calls`)
3. Umbau in die Klasse `BrainAgent` (soll das Verhalten nicht ändern)

**Stand:** nicht committet (Commit-Hash nachtragen).

| Lauf | Aufrufe | Ziel gelesen | Antwort sichtbar | Tokens | Probleme |
|---|---|---|---|---|---|
| 1 | 5 | ja | **nein** | 2382 | komplette Antwort im `thinking`, `content` leer |
| 2 | 4 | ja | ja | 2318 | keine |
| 3 | 6 | ja | ja | 2410 | 2 Lesungen vom Limit geblockt, danach sauber geantwortet |
| 4 | 4 | ja | ja | 2318 | keine |
| 5 | 2 | ja | ja | 1457 | nur 1 Notiz gelesen, Antwort dadurch schmaler |

**Ergebnis:** Median 4 Aufrufe. Ziel-Notiz 5/5 gelesen, 4/5 mit sichtbarer Antwort.

---

## Vergleich A → B

| | Runde A | Runde B |
|---|---|---|
| Aufrufe (Median) | 6 | **4** |
| Themenwechsel / Frage vergessen | 2/5 | **0/5** |
| Erfundene Pfade | 1/5 | **0/5** |
| Ohne sichtbare Antwort | 1/5 | 1/5 |
| Höchster Tokenstand | nicht gemessen (vorher ein Absturz) | **2410** |

**Einschränkung:** Änderungen 1 und 2 wurden gleichzeitig eingeführt. Welche von beiden den
Context Rot beseitigt hat, ist mit diesen Daten nicht zu trennen. 5 Läufe sind außerdem wenig,
die Unterschiede sind Hinweise, keine statistisch gesicherten Ergebnisse.

## Offene Fehlerfälle

- **Antwort im falschen Feld:** Das Modell schreibt die Antwort ins `thinking` und lässt `content`
  leer (B1). Die Harness erkennt das noch nicht.
- **Werkzeug-Ausgabe als Anweisung:** Der Schlusstext des Suchskripts ist für einen anderen Zweck
  geschrieben und landete in früheren Läufen als „Rat“ in der Antwort. Noch nicht abgeschnitten.

## Nächste Schritte

- `eval.py`: 5 frische `BrainAgent`-Objekte, dieselbe Frage, Tabelle automatisch ausfüllen
- Änderungen einzeln messen statt gebündelt
