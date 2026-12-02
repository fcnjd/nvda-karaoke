# Plan: Suchfeld auf ComboBox umbauen + Race-Condition beheben

Status: **eingefroren** — Entscheidungen von Julian liegen vor, Umsetzung durch Codex.

## 0. Entscheidungen (Julian, 02.12.2026)

1. Die Suche **bleibt in einem eigenen Dialog** (kein Inline-Feld im Hauptfenster).
2. **Enter lädt sofort** — die aktuell markierte Auswahl, sonst der eingetippte Text.

## 1. Ziel

Die Liedtext-Suche soll sich wie der Modellwähler in VisionAssistantPro
bedienen: **ein** editierbares Eingabefeld mit Vorschlagsliste, in dem man
tippt, mit Pfeil hoch/runter durch die Treffer läuft und mit NVDA bei jedem
Schritt eine Ansage bekommt.

## 2. Definition of Done

1. Tippen filtert die Vorschläge sofort; die Trefferzahl wird per NVDA
   angesagt.
2. Pfeil hoch/runter navigiert durch die Vorschläge, NVDA sagt den jeweils
   fokussierten Eintrag an.
3. Enter übernimmt die Auswahl (oder den eingetippten Text) und lädt den
   Titel.
4. **Ein** Suchvorgang mit N Tastendrücken innerhalb einer Sekunde liefert
   zuverlässig Treffer für den **vollständigen** Text — reproduzierbar, nicht
   zeitabhängig.
5. Der Fokus steht nach dem Öffnen im Suchfeld, nicht auf „OK".
6. Alle bestehenden Tests bleiben grün; für den Fehler aus 2.4 gibt es einen
   neuen Test, der vor dem Fix rot ist.

## 3. Belegter Fehler (Ursache des gemeldeten Verhaltens)

NVDA-Debuglog `debug.log`, Lauf 1 (10:45:38.024–10:45:39.083):

```
Input: kb(laptop):s / e / n / o / r / i / t / a        (8 Tasten, ~1,06 s)
10:45:40.845  Speaking 'Vorschläge (0)', 'Liste'        <- Liste bleibt leer
```

Lauf 2, gleiche Eingabe (10:47): `Vorschläge (17)` bzw. `(20)` mit
`Shawn Mendes, Camila Cabello - Señorita – Señorita (3:11)`.

Ursache in `addon/globalPlugins/karaoke/window.py`, `SearchDialog`:

```python
def _onTimer(self, event):
    query = self.queryField.GetValue().strip()
    if query == self._last_query:
        return
    self._last_query = query          # <-- wird VOR der Prüfung gesetzt
    ...
    with self._search_lock:
        if self._searching:
            return                    # <-- Kommentar behauptet "wird beim
                                      #     nächsten Tick aufgegriffen" — falsch
```

Während ein Lauf läuft (0,4 s Debounce + Netz), setzen weitere Tastendrücke
zwar `_last_query` auf den neuen Text, starten aber keinen Lauf. Danach ist
`query == self._last_query`, also greift der frühe `return` — der endgültige
Suchbegriff wird **nie** gesucht. Nur wenn zwischen zwei Läufen getippt wird,
funktioniert es. Genau das erklärt „triggert erst nicht, später dann schon".

## 4. Lösungsskizze

`SearchDialog` umbauen:

* Statt `wx.TextCtrl` + `wx.ListBox` **ein** `wx.ComboBox` mit
  `wx.TE_PROCESS_ENTER` (wie VisionAssistantPro), Vorschläge als Items mit
  `SetClientData(record)`.
* Filterung bei `EVT_TEXT` über eine gemerkte Gesamtliste (Muster
  `apply_model_filter`), inklusive `ChangeValue(query)` +
  `SetInsertionPointEnd()` und Aussetzen der Filterung, solange ein
  Listeneintrag ausgewählt ist.
* Statusansage über `ui.message(_("{count} suggestions"))` — die Ansage läuft
  gedrosselt (nicht bei jedem Tastendruck), damit es nicht plappert.
* Der `_searching`-Zähler entfällt. Jeder Textwechsel startet einen Worker,
  der nach dem Debounce abbricht, wenn sein Suchbegriff nicht mehr aktuell
  ist; Ergebnisse werden nur übernommen, wenn `query == self._last_query`.
* `log.debug` in `_onTimer`, `_searchWorker` und `_applyResults`, damit der
  nächste Debuglog den Ablauf tatsächlich zeigt (fehlte bisher komplett).
* Fokus nach dem Öffnen ins Eingabefeld (`wx.CallAfter(self.queryField.SetFocus)`).

Nebenbei in `core.py`: `match_record`/`fold` werden für das Filtern
wiederverwendet — keine neue Suchlogik.

## 5. Testplan

* Neuer Test in `tests/gui_smoke.py`: Ablauf „s, e, n, o, r, i, t, a"
  innerhalb eines Ticks nachstellen, danach `_onTimer` mehrfach feuern und
  prüfen, dass für den Endtext Treffer ankommen. Vor dem Fix rot.
* Bestehende 50 Smoke-Checks und 22 pytest-Tests bleiben grün.
* `ruff check` sauber.

## 6. Hinweis an den Implementer (Codex)

`AGENTS.md` im Repo lesen. Wenn etwas entscheidend unklar ist: **nicht raten** —
die Frage an den Anfang der Endnachricht stellen, mit den Optionen und dem, was
du ohne Antwort annehmen würdest. Sonst die Skizze umsetzen, Tests ergänzen und
am Ende die Testausgabe zeigen.
