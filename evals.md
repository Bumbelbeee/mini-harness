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
| Nachgehakt | ab Runde C: Antwort war leer (nur `thinking`), Harness hat einmal nachgefragt — „gerettet“, wenn danach sichtbar |
| Erfundene Pfade | ab Runde D automatisch: `read_file` mit einem Pfad, den es nicht gibt |
| Done Reason / Eval Count | ab Runde C: warum Ollama aufgehört hat (`stop` = Modell fertig) und wie viele Tokens es erzeugt hat |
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

## Runde C – 2026-12-13

**Änderungen gegenüber B:**
1. Die Meldung des Lese-Limits sagt jetzt, was zu tun ist („answer the user now based on your acquired information“)
2. Nachhaken: Ist `content` leer und gibt es keinen Werkzeugaufruf, schickt die Harness einmal „Your Response content was empty.“ und fragt erneut
3. Messung automatisch mit `eval.py`, zusätzlich `done_reason`, `eval_count` und ob nachgehakt wurde

**Stand:** Commit `d0cc847` (gemessen direkt davor, danach nur der Text des Nachhak-Labels geändert).
Ab dieser Runde automatisch gemessen. Ziel-Notiz = oberster Treffer von `verwandte.py` für „Evals“.

**Vorlauf (vor den Änderungen, nicht gewertet):** 2/5 ohne sichtbare Antwort, und zwar aus zwei
verschiedenen Gründen: einmal stand die komplette Antwort nur im `thinking` (B1), einmal brach das
`thinking` mitten im Satz ab, nachdem das Modell an der alten Limit-Meldung herumgerätselt hatte.

| Lauf | Aufrufe | Ziel gelesen | Antwort sichtbar | Nachgehakt | Done Reason | Eval Count | Tokens | Probleme |
|---|---|---|---|---|---|---|---|---|
| 1 | 9 | ja | ja | nein | stop | 967 | 2659 | 8 Lesezugriffe in einem Schritt angefordert, 5 vom Limit geblockt |
| 2 | 4 | ja | ja | ja, gerettet | stop | 624 | 2298 | Antwort erst nur im `thinking` |
| 3 | 5 | ja | ja | ja, gerettet | stop | 1510 | 2384 | 1 erfundener Pfad (Ordner existiert nicht), vom Limit verdeckt; Antwort erst nur im `thinking` |
| 4 | 5 | ja | ja | nein | stop | 983 | 2396 | keine |
| 5 | 5 | ja | ja | nein | stop | 888 | 2392 | keine |

**Ergebnis:** Median 5 Aufrufe. Ziel-Notiz 5/5 gelesen, Antwort sichtbar 5/5 — aber nur, weil das
Nachhaken 2/5 Läufe gerettet hat. **B1 tritt weiter in 2/5 Läufen auf**, die Änderung verhindert den
Fehler nicht, sie fängt ihn ab. Alle Läufe enden mit `stop`; der abgeschnittene Fall aus dem Vorlauf
kam nicht wieder vor, die Vermutung „Kontextfenster voll“ ist damit weder bestätigt noch widerlegt.

**Befund – erfundener Pfad wird verdeckt:** `read_file` prüfte zuerst das Lese-Limit und erst danach
den Pfad. Ein erfundener Pfad bekam so „max 3 Notes“ statt „gibt es nicht“ zurück und tauchte in
keiner Zählung auf. Behoben nach dieser Runde (siehe Runde D).

**Befund – das Modell irrt über den eigenen Verlauf:** In mehreren Läufen behauptet das `thinking`,
Notizen gelesen zu haben, die vom Limit abgelehnt wurden, oder zählt die gelesenen falsch.

**Einschränkung:** Drei Änderungen gleichzeitig, wieder 5 Läufe. Dass „ohne sichtbare Antwort“ von
1/5 auf 0/5 fällt, liegt am Nachhaken; was die neue Limit-Meldung allein bewirkt, ist nicht getrennt.

---

## Vergleich A → B → C → D

| | Runde A | Runde B | Runde C | Runde D |
|---|---|---|---|---|
| Aufrufe (Median) | 6 | 4 | 5 | 5 |
| Themenwechsel / Frage vergessen | 2/5 | 0/5 | 0/5 | 0/5 |
| Erfundene Pfade | 1/5 | 0/5 | 1/5 (vom Limit verdeckt) | 0/5 |
| Antwort nur im `thinking` (B1) | 0/5 | 1/5 | 2/5 | 0/5 |
| Ohne sichtbare Antwort am Ende | 1/5 | 1/5 | 0/5 | 0/5 |
| Höchster Tokenstand | nicht gemessen | 2410 | 2659 | 2659 |

**Einschränkung A → B:** Lese-Limit und `thinking` raus wurden gleichzeitig eingeführt. Welche von
beiden den Context Rot beseitigt hat, ist mit diesen Daten nicht zu trennen. 5 Läufe sind wenig, die
Unterschiede sind Hinweise, keine statistisch gesicherten Ergebnisse.

## Offene Fehlerfälle

- **Antwort im falschen Feld (B1):** in Runde C 2/5, in Runde D 0/5 — Rate schwankt stark, 5 Läufe
  reichen nicht. Wird seit Runde C erkannt und durch einmaliges Nachhaken gerettet, aber nicht verhindert.
- **Abgeschnittenes `thinking`:** einmal im Vorlauf zu Runde C. Ursache offen, `done_reason` wird
  jetzt gemessen.
- **Erfundene Pfade:** wieder aufgetaucht. Seit Runde D meldet `read_file` sie vor dem Limit und zählt sie.
- **Werkzeug-Ausgabe als Anweisung:** Der Schlusstext des Suchskripts ist für einen anderen Zweck
  geschrieben und landet in jedem Suchergebnis. Noch nicht abgeschnitten.

## Runde D – 2026-12-13

**Änderungen gegenüber C:**
1. `read_file` prüft Pfad, Existenz und Doppel-Lesen vor dem Lese-Limit; erfundene Pfade bekommen
   „does not exist“ und werden gezählt
2. Harness speichert nur noch, *ob* nachgehakt wurde (`nudged`); die Bewertung („gerettet“ /
   „trotzdem leer“) macht `eval.py`
3. `eval.py` druckt die Zusammenfassung unter der Tabelle selbst

Änderung 1 kann das Verhalten verändern (andere Fehlermeldung für den Agenten), 2 und 3 nur die Messung.

**Stand:** Commit nachtragen.

| Lauf | Aufrufe | Ziel gelesen | Antwort sichtbar | Nachgehakt | Erfundene Pfade | Done Reason | Eval Count | Tokens |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 | ja | ja | nein | 0 | stop | 390 | 2297 |
| 2 | 9 | ja | ja | nein | 0 | stop | 915 | 2659 |
| 3 | 5 | ja | ja | nein | 0 | stop | 809 | 2385 |
| 4 | 5 | ja | ja | nein | 0 | stop | 1082 | 2385 |
| 5 | 4 | ja | ja | nein | 0 | stop | 402 | 2331 |

**Ergebnis:** Median 5 Aufrufe. Ziel gelesen 5/5, Antwort sichtbar 5/5, nachgehakt 0/5, Läufe mit
erfundenem Pfad 0/5, nicht mit `stop` beendet 0/5, höchster Tokenstand 2659.

**Einordnung:** Die erste Runde ohne einen einzigen Fehlerfall — aber B1 war in Runde C bei 2/5 und
im Vorlauf ebenfalls bei 2/5, jetzt bei 0/5. Die Änderung an `read_file` betrifft nur Läufe, die
einen erfundenen oder schon gelesenen Pfad anfordern; davon gab es hier keinen. Dass B1 dadurch
verschwindet, ist unwahrscheinlich, Zufall bei 5 Läufen wahrscheinlicher. Das Nachhaken bleibt
deshalb drin.

**Weiter beobachtet:** Lauf 2 fordert wieder 8 Lesezugriffe in einem Schritt an (5 vom Limit
geblockt). In zwei Läufen spricht das `thinking` von „vier gelesenen Dateien“, obwohl es drei waren.
Die Antwort wechselt teils in die Ich-Form („in meinem Brain“) oder ins „Sie“.

## Nächste Schritte

- Runde D committen und den Hash oben nachtragen
- Für Aussagen über B1 mehr Läufe pro Runde (z. B. 10–20), sonst ist 0/5 gegen 2/5 nicht zu unterscheiden
- Stufe 5: Schreiben mit Erlaubnis
- Änderungen einzeln messen statt gebündelt
