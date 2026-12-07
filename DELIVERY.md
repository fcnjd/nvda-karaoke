# Abgabe: NVDA-Add-on „Karaoke“ — Bericht

Stand: 30.11.2026. Erstellt aus dem Konzept und der GUI der Liedtext-/Karaoke-App
für das Braille-Notizbuch, neu aufgesetzt als NVDA-Global-Plugin.

## 1. Was das Add-on tut

* **NVDA-Menü → Werkzeuge → „Karaoke...“** öffnet ein
  eigenes Fenster mit richtiger Menüleiste (Datei / Karaoke / Text).
* **Online-Suche** über LRCLIB mit Live-Vorschlagsliste; Treffer aus dem
  Zwischenspeicher werden eingemischt und mit `· Offline` gekennzeichnet.
* **Zwei Quellen**, beide schlüsselfrei: zuerst der lrcmux-Aggregator
  (meist wortgenau synchronisiert), LRCLIB als Trefferliste und Rückfall.
* **Karaoke-Modus**: aktuelle Zeile hervorgehoben und in den sichtbaren
  Bereich gescrollt, `Strg+F5` Start, `Strg+F6` Stopp, `Strg+F7` Zeile
  wiederholen, `Strg+F8` aktuelle Zeile vorlesen, `Strg+Umschalt+←/→`
  Zeitversatz ±0,5 s, `Strg+Umschalt+0` zurücksetzen.
* **Offline-Zwischenspeicher** (JSON), **Export** als `.txt` nach
  `Dokumente/Karaoke/`, **Einstellungskategorie „Karaoke“** in den
  NVDA-Einstellungen.
* Vollständig deutsch und englisch lokalisiert.

## 2. Entfernte Fremd-Anteile

Kein Geräte-Code mehr im Add-on. Konkret ersetzt bzw. entfernt:

| vorher | jetzt |
| --- | --- |
| `bnote.apps.*`, `bnote.ui`, `bnote.tools.*` | NVDA: `globalPluginHandler`, `gui`/wxPython, `speech`, `ui`, `config` |
| Braille-Tastatur-Modifier (`BRAILLE_FLAG_CTRL`, `BRAMIGRAPH_F5` …) | echte Tastenkürzel (`Ctrl+F5` …) als Menü-Beschleuniger |
| Funktionen-Queue + App-Timer des Geräts | `wx.Timer` + `wx.CallAfter` aus Worker-Threads |
| Gerätepfade (`~/.bnote/karaoke-cache`, `bnote-documents/Karaoke`) | `<NVDA-Konfiguration>/karaoke/cache`, `Dokumente/Karaoke` |
| Geräte-Menümodell (`UiMenuBar`, Accelerator-Tricks) | `wx.MenuBar` mit Datei/Karaoke/Text |
| `requests`-Aufrufe im App-Code | eigenes Modul `providers.py`, `requests` bringt NVDA mit |

`core.py` enthält nur noch reine Logik (LRC-Parser, Dokumentaufbau,
Karaoke-Index, Cache-Schlüssel, Dateinamen, Such-Faltung) und importiert
weder NVDA noch wxPython — dadurch vollständig ohne NVDA testbar.

**Dabei einen geerbten Fehler behoben:** `[mm:ss:xx]`-Zeitstempel (LRC mit
Doppelpunkt als Bruchteil-Trenner) ließen sich vorher nicht umrechnen
(`float("02:50")` → `ValueError`). Jetzt werden `02.50`, `02,50` und `02:50`
korrekt behandelt (Test `test_lrc_timestamp_to_ms`).

## 3. Aufbau

```
addon/globalPlugins/karaoke/
    __init__.py     GlobalPlugin: Werkzeug-Menüeintrag, Gestik, Einstellungs-Panel
    window.py       wx.Frame mit Menüleiste, Suchdialog, Karaoke-Zustandsmaschine, Export
    providers.py    LRCLIB + lrcmux
    store.py        JSON-Zwischenspeicher
    settings.py     config-Abschnitt + NVDA-Einstellungskategorie
    core.py         reine Logik
addon/doc/{en,de}/readme.md
addon/locale/de/LC_MESSAGES/nvda.po   (72/72 Strings übersetzt)
tests/    test_core.py, test_translation.py, gui_smoke.py, live_providers.py, nvda_stub.py
tools/    check_nvda_api.py, make_de_po.py
```

Bauen: `scons` → `karaoke-1.0.1.nvda-addon` (SCons-AddonTemplate von NV Access).

## 4. Verifikation — was tatsächlich gelaufen ist

| Prüfung | Ergebnis |
| --- | --- |
| `pytest tests/` (reine Logik + Katalog) | **22/22 grün** |
| `tests/live_providers.py` — echte Netzanfragen | **9/9 grün** |
| `tests/gui_smoke.py` — wx-GUI unter Xvfb | **49/49 grün** |
| `tools/check_nvda_api.py` gegen NVDA-Quelle | **15/15 NVDA-Symbole belegt** |
| `ruff check` über `addon/`, `tests/`, `tools/` | sauber |

Details:

* **Live-Netzabruf** (`tests/live_providers.py`, echte APIs):
  „Radiohead – Creep“ → 37 Zeilen, 37 mit Zeitstempel, Quelle
  „Deezer (lrcmux, word)“; „Adele – Hello“ → 44 Zeilen, 44 mit Zeitstempel.
* **GUI-Smoke-Test**: erzeugt das echte Fenster mit echtem wxPython 4.2.4
  (Ubuntu-Paket `python3-wxgtk4.0`, gleiche wxPython-Version wie NVDA 2026.3)
  unter Xvfb und fährt Menüaufbau, Karaoke-Zustandsmaschine (Zeilenwechsel,
  Wiederholen, Vorlesen, Zeitversatz, Hervorhebung), Suchen/Springen,
  Speichern, Zwischenspeicher, Suchdialog und Einstellungs-Panel durch.
  NVDA-APIs sind in `tests/nvda_stub.py` nachgebildet.
  Dabei wurden drei echte Fehler gefunden und behoben (Tippfehler
  `_highlightStyle` vs. `_highlight_style`, `PositionToXY` liefert ein
  3-Tupel, falsche `initTranslation`-Annahme).
* **API-Prüfung**: gegen den offiziellen NVDA-Quellstand Tag
  `release-2026.3.1`, Commit `08788e9`. Alle 15 verwendeten NVDA-Symbole
  wurden dort aufgelöst (`GlobalPlugin`, `scriptHandler.script`,
  `addonHandler.initTranslation`, `gui.mainFrame.sysTrayIcon.toolsMenu`,
  `gui.messageBox`, `gui.guiHelper.BoxSizerHelper`,
  `gui.nvdaControls.SelectOnFocusSpinCtrl`,
  `gui.settingsDialogs.SettingsPanel`, `.NVDASettingsDialog.categoryClasses`,
  `speech.speakMessage`, `ui.message`, `config.conf`, `globalVars.appArgs`).

## 5. Ehrliche Grenzen — was NICHT geprüft ist

* **Das Add-on lief nicht in NVDA.** Dafür braucht es Windows mit NVDA; die
  Bauumgebung ist Linux/ARM. Damit sind unbedingt am Gerät zu prüfen:
  Ansage von Fenstertitel, Menüleiste und Textfeld durch NVDA,
  Fokusverhalten beim Öffnen, Sprachausgabe im Karaoke-Modus, Braille-Ausgabe
  und Einstellungs-Kategorie.
* `lastTestedNVDAVersion = 2026.3.1` im Manifest bedeutet: **statisch** gegen
  diesen Quellstand geprüft — nicht in NVDA ausgeführt. Nach dem ersten
  echten Test bitte auf die eigene NVDA-Version setzen.
* `url = None` im Manifest ist der Vorgabewert des AddonTemplate; es gibt noch
  keine Homepage/Repo-URL. Vor einer Veröffentlichung im Add-on-Store sollte
  ein echter `https://`-Link gesetzt werden.
* Karaoke läuft **zeilenweise**; wortgenau synchronisierte Quellen werden auf
  den Zeilenanfang reduziert (wie in der Vorlage).
* Moderne Pop-/Rocktitel sind gut abgedeckt; Volks-/Kirchenlieder liefern oft
  keinen Treffer.

## 6. Manueller Testplan in NVDA (kurz)

1. `karaoke-1.0.1.nvda-addon` mit laufendem NVDA öffnen → installieren,
   NVDA neu starten.
2. NVDA-Menü → **Werkzeuge**: Eintrag „Karaoke...“ muss angesagt werden.
   `Enter` öffnet das Fenster; erwartet: Ansage von Titel und Suchfeld.
   (Tastenkombination optional selbst belegen: Einstellungen → Tastenbefehle →
   Kategorie „Karaoke“.)
3. Kurz tippen, z. B. `Creep` → Vorschlagsliste füllt sich, Beschriftung
   nennt die Trefferzahl. `Enter` → erwartet: „Geladen: Creep von Radiohead,
   N Zeilen.“
4. `Strg+F5` → Zeile läuft mit; `Strg+F8` liest die aktuelle Zeile;
   `Strg+F6` stoppt.
5. `Strg+S` → Datei liegt unter `Dokumente\Karaoke\`.
6. Datei → „Offline-Titel...“ (`Strg+O`) ohne Internet → Titel lädt.
7. NVDA-Einstellungen → Kategorie **Karaoke** → Wert ändern, OK, erneut
   öffnen → Wert ist erhalten.
8. Ergebnis bitte zurückmelden; ich ziehe `lastTestedNVDAVersion` und etwaige
   Korrekturen nach.

## 7. Auswertung des mitgeschickten NVDA-Logs (30.11.2026)

Der Log-Ausschnitt enthält **18 Warnungen, keine Fehler**. Alle 18 sind vom
Typ `utils._deprecate.module_getattr` und stammen **nicht** aus dem
Karaoke-Add-on:

| Zugriff | ersetzen durch |
| --- | --- |
| `braille.getFocusContextRegions` | `braille.regions.focus.getFocusContextRegions` |
| `braille.getFocusRegions` | `braille.regions.focus.getFocusRegions` |
| `braille.NVDAObjectRegion` | `braille.regions.NVDAObject.NVDAObjectRegion` |
| `braille.positiveStateLabels` / `negativeStateLabels` / `roleLabels` | `braille.labels.*` |
| `braille.TEXT_SEPARATOR` | `braille.constants.TEXT_SEPARATOR` |
| `braille.NVDAObjectHasUsefulText` | `braille.regions.NVDAObject.NVDAObjectHasUsefulText` |

Verursacher ist das Add-on **`brailleEssentials`** (Dateien
`braille_terminal.py:191-194`, `objectpresentation.py:113-200`,
`structuredbraillemode.py:369`); die Kette läuft über `homerView`,
`goldenCursor` und `showSelectionWhenBrailleTetheredToReview`, die nur
`nextHandler()` weiterreichen.

Unser Add-on steht nur am Anfang der Kette: `karaoke/window.py:427`,
`dialog.ShowModal()`. Das Öffnen des Suchdialogs erzeugt ein Fokus-Ereignis;
NVDA baut daraufhin die Braille-Regionen auf, `brailleEssentials` hakt sich
dort ein und greift auf die in dieser NVDA-Version verschobenen
`braille.*`-Attribute zu. Ergebnis: Warnungen, kein Funktionsausfall.

**Das Karaoke-Add-on selbst hat in diesem Log keinen Fehler erzeugt**, und
der Suchdialog ist nachweislich aufgegangen — NVDA-Menü und Fenster
funktionieren auf dem betroffenen Rechner also. Für die Ursache „geht hier
nicht“ fehlt in dem Ausschnitt die entscheidende Stelle: er beginnt mitten in
der Sitzung bei `10:24:04`. Benötigt wird der Log **ab NVDA-Start**
(`%TEMP%\nvda.log`) bzw. die Zeilen mit `ERROR`/`CRITICAL`/`Traceback`.

## 8. Version 1.1.0 — Suchfeld als Kombinationsfeld

Das Suchfeld ist jetzt ein editierbares `wx.ComboBox` nach dem Muster des
Modellwählers in VisionAssistantPro: tippen, Vorschläge erscheinen im selben
Feld, mit Pfeil auf/ab durchhören, Enter lädt Auswahl oder eingetippten Text.
Darunter eine dauerhafte Statuszeile mit der Trefferzahl, die per
Review-Cursor jederzeit nachlesbar ist.

**Behobener Fehler:** Die Suche blieb bei schnellem Tippen oft leer, weil der
endgültige Suchbegriff nie gesucht wurde. `_onTimer` setzte `_last_query` vor
der `_searching`-Prüfung, sodass weitere Tastendrücke zwar den Text, aber
keinen Lauf aktualisierten — und der frühe `return` danach jeden neuen Versuch
verschluckte. Belegt im NVDA-Debuglog (8 Tastendrücke in 1,06 s → „Vorschläge
(0)"; derselbe Begriff später → 20 Treffer).

**Bewusst weggelassen:** das lokale Nachfiltern der Anbieter-Treffer. Es ergibt
nur bei einer statischen Liste Sinn; bei asynchronen Treffern für genau den
getippten Text wirft es gültige Ergebnisse weg und lässt Liste, Zähler und
Enter auseinanderlaufen.

### Verifikation

* `pytest` 22/22; GUI-Smoke-Test unter Xvfb **70/70**; `ruff check` und
  `ruff format --check` sauber; `scons` baut.
* 16/16 verwendete NVDA-Symbole statisch gegen `release-2026.3.1` geprüft.
* Drei unabhängige Review-Durchgänge durch frischen Kontext mit anderem
  Modellhaus; die gefundenen Punkte sind eingearbeitet (Cursor-/Auswahl-Erhalt
  beim Neuaufbau, Generationszähler gegen veraltete Ergebnisse, Ansage erst
  nach Eintreffen der Treffer, Plural, dauerhafte Statuszeile).

### Was weiterhin am Gerät zu prüfen ist

* **Pfeil auf/ab und Enter** sind auf wxGTK nicht prüfbar
  (`wxTE_PROCESS_ENTER` ist bei `wxComboBox` Windows-only). Am Rechner
  bestätigt: Pfeil klappt die Liste auf, Enter lädt beim ersten Druck.
* Fokusverhalten unter `ShowModal()` auf MSW.
* Der Hinweis „ohne Unterbrechung des Zeichen-Echos" hängt an NVDA's
  Sprachpriorität und ist auf Linux nicht messbar.

## 9. Version 1.2.0 — Vorlauf, Smart Skip und Re-Sync vom b.note

Übernommen aus der b.note-Karaoke-App (Stände 04.12. und 07.12.2026), ohne
Geräte-Code:

* **Vorlauf:** Standard jetzt **1 s früher** (`offsetMs = -1000`), einstellbar
  in den NVDA-Einstellungen (Kategorie „Karaoke“), Bereich −5000 … +5000 ms.
  Anders als auf dem Gerät gibt es **keine** Versatz-Menüpunkte und keine
  Wertanzeige — der Versatz ist ein Einstellungswert. Beim Start des Mitlaufs
  wird er erneut aus den Einstellungen gelesen, damit eine Änderung während
  einer laufenden NVDA-Sitzung greift.
* **Smart Skip:** Liefert die Quelle ein **echtes** Zeilenende (lrcmux), wird
  die nächste Zeile schon ab dem Ende der Vorgängerzeile angezeigt; nur
  aufgefüllte Enden (`end_filled`) verhalten sich wie bisher.
* **Read-ahead-Marker:** Wird eine Zeile mindestens 500 ms vor ihrem Start
  gezeigt, bekommt sie im Textfeld ein `█` vorangestellt. Der Marker steht nur
  in der Anzeige, nie in `_doc_lines` oder im gespeicherten Dokument.
* **Re-Sync:** Karaoke → „Synchronize to current line“ (`Ctrl+F9`) richtet die
  Karaoke-Uhr auf die Zeile am Cursor aus — das Gegenstück zur Routingtaste
  auf dem Gerät.

Nebenbefund und mitbehoben: `wx.TextCtrl.PositionToXY(pos)` liefert
`(result, column, line)`; die alten Aufrufstellen lasen die Spalte als
Zeilennummer und adressierten damit in „aktuelle Zeile vorlesen“ und „Suchen“
die falsche Zeile.

### Verifikation 1.2.0

| Prüfung | Ergebnis |
| --- | --- |
| `pytest tests/` | **24/24 grün** |
| `tests/gui_smoke.py` (wxPython 4.2.4 unter Xvfb) | **86/86 grün** |
| `tests/live_providers.py` (echte Netzanfragen) | **9/9 grün** |
| `tools/check_nvda_api.py ~/nvda-src` (`release-2026.3.1`) | **16/16 Symbole belegt** |
| `ruff check` / `ruff format --check` | sauber |
| `scons` → `karaoke-1.2.0.nvda-addon`, Manifest im Paket | `version = 1.2.0`, `url = https://…` |

Eine Segfault-Serie im Smoke-Test war ein **Harness**-Problem, kein Add-on-Fehler:
Auf wxGTK zerstört das Stylen oder Neufüllen eines `wx.TextCtrl`, das nie
angezeigt wurde, den GTK-Textpuffer; der Prozess stirbt später in einem
unbeteiligten Aufruf. Der Test zeigt das Fenster deshalb jetzt vor dem
Karaoke-Teil an — in NVDA ist das Fenster ohnehin sichtbar, wenn Karaoke läuft.
Belegt über Bisektion: ohne den Marker-Abschnitt läuft der Test durch (76/76),
und mit gezeigtem Fenster die volle Suite (86/86).

**Weiterhin nicht geprüft:** das Add-on lief nie in NVDA. Ansagen, Fokus,
Braille-Verhalten und der 500-ms-Marker im echten NVDA stehen im manuellen
Testplan (Abschnitt 6).

## 10. Version 1.2.1 — Re-Sync bei Cursorbewegung

Das b.note-Gegenstück ist der Routingtasten-Klick: Man zeigt auf die Zeile, die
gerade gesungen wird, und die Karaoke-Uhr springt dorthin. Ein NVDA-Add-on kann
Routingtasten nicht selbst abfangen — NVDA verarbeitet sie im Braille-Modul, das
Add-on sieht nur das Ergebnis, den bewegten Cursor. 1.2.1 wertet deshalb genau
das aus:

* Neue Einstellung `resyncOnCursorMove` (Vorgabe: **an**), Kontrollkästchen
  „Karaoke bei Cursorbewegung synchronisieren“ in der Kategorie „Karaoke“.
  Sie wird beim Start des Mitlaufs neu aus `settings.conf()` gelesen.
* Läuft Karaoke und die Einstellung ist an, richtet jede Cursorbewegung auf eine
  getaktete Liedzeile die Uhr auf diese Zeile aus (Routingtasten, Pfeiltasten,
  Mausklick). Auf Zeilen ohne Zeitstempel und bei gestopptem Karaoke passiert
  nichts.
* Cursor-Bewegungen, die das Add-on selbst verursacht (Wiederherstellung nach
  dem Marker-Neuaufbau in `_setMarker`), lösen keinen Re-Sync aus.
* `Ctrl+F9` bleibt als ausdrücklicher Befehl erhalten.

### Verifikation 1.2.1

| Prüfung | Ergebnis |
| --- | --- |
| `pytest tests/` | **24/24 grün** |
| `tests/gui_smoke.py` (wxPython 4.2.4 unter Xvfb) | **97/97 grün** |
| `ruff check` / `ruff format --check` | sauber |
| `msgfmt -v` deutscher Katalog | 70 Einträge, keine fuzzy/obsolete |
| `scons` → `karaoke-1.2.1.nvda-addon`, Manifest im Paket | `version = 1.2.1` |

Zusätzlich vom Supervisor empirisch geprüft (nicht nur gelesen):
`wx.TextCtrl.ShowPosition` und `SetStyle` bewegen den Einfügepunkt auf wxGTK
**nicht** — die Karaoke-Hervorhebung kann also keine Nutzerbewegung vortäuschen.
Und: nach dem Marker-Neuaufbau steht der Cursor unverändert auf derselben Zeile
(auch wenn er auf der markierten Zeile selbst liegt und um die zwei Zeichen des
Markers verschoben wird).

**Weiterhin nicht geprüft:** echtes NVDA. Ob die Routingtasten auf den Fokus
oder auf den Review-Cursor zeigen, hängt von NVDA's Braille-Kopplung ab; bei
„Review“ sieht das Add-on die Bewegung nicht. Das ist der erste Punkt für den
Test am Gerät.

## 11. Version 1.2.2 — Cursor folgt der Zeile, Start/Stopp-Meldung

Julians Test in echtem NVDA zu 1.2.1: „Der Karaokemodus scheint nichts zu
bewegen, Cursor bleibt an seiner Stelle“ — und es fehlte jede Rückmeldung, ob
Start bzw. Stopp ausgelöst wurde.

Ursache, am Quelltext belegt: `_karaoke_step` der b.note-App ruft bei jedem
Zeilenwechsel `_goto_line(...)` → `editor.set_caret_on_paragraph(...)` und
zeichnet danach die Braillezeile neu. Das Add-on setzte nur `_highlightLine()`
— Hintergrundfarbe und Bildlauf, für einen Braille-Leser unsichtbar. Der Cursor
ist die einzige Größe, die eine Braillezeile mitführt.

* `_moveCaretToLine()` setzt den Einfügepunkt bei jedem Zeilenwechsel auf den
  Anfang der laufenden Liedzeile. Unbedingt, auch bei ausgeschaltetem
  `scrollDuringPlayback` (das steuert weiterhin nur den sichtbaren Bildlauf).
  Trägt die Zeile den Vorlauf-Marker, wird Spalte 2 gewählt, also der echte
  Liedtextanfang hinter „█ “.
* Der eigene Cursorzug setzt die Schutzflagge und zieht `_last_caret_position`
  nach; die Re-Sync-Erkennung aus 1.2.1 bleibt unverändert wirksam.
* `_pointsAtOtherLine()` übernimmt die Schutzregel der Vorlage: Ein Zeigen
  **innerhalb** der laufenden Zeile startet sie nicht neu, nur eine andere Zeile
  synchronisiert. `Ctrl+F9` richtet weiterhin ausdrücklich aus, auch auf
  derselben Zeile.
* `_startKaraoke` meldet „Karaoke started.“, `_stopKaraoke` meldet
  „Karaoke stopped.“ — je einmal als UI-Meldung **und** Statuszeile, und nur
  bei einem echten Übergang (Fenster schließen oder Neuladen melden nichts).
  Die bisherige zweite Sprachausgabe in `_onKaraokeStopCommand` entfällt.

### Verifikation 1.2.2

| Prüfung | Ergebnis |
| --- | --- |
| `pytest tests/` | **24/24 grün** |
| `tests/gui_smoke.py` (Xvfb) | **104/104 grün** |
| `ruff check` / `ruff format --check` | sauber |
| `msgfmt -c` deutscher Katalog | sauber, keine fuzzy/obsolete |
| `scons` → `karaoke-1.2.2.nvda-addon`, Manifest im Paket | `version = 1.2.2` |
| Release-Asset zurückgeladen und verglichen | byte-identisch, `sha256 fbbf0bdb…731d` |

Neue Prüfungen im GUI-Smoke: Cursor folgt der Zeile, eigener Cursorzug
synchronisiert nicht, Zeigen innerhalb der laufenden Zeile startet sie nicht
neu, Cursor folgt auch bei ausgeschaltetem Mitscrollen, Start genau einmal
gemeldet, Stopp genau einmal ohne zusätzliche Sprachausgabe, Stopp ohne
laufenden Mitlauf bleibt still.

**Weiterhin nicht geprüft (kein Windows hier):** ob NVDAs Braillezeile einem
programmatischen Cursorzug in einem schreibgeschützten Textfeld folgt — genau
das ist der Kern dieser Version — und ob die Routingtasten auf den Fokus oder
den Review-Cursor zeigen.

## 12. Version 1.3.0 — Smart Skip abschaltbar, Mitführen immer an, aktuelle APIs

Julian hat 1.2.2 in NVDA 2026.3.2 (neueste Stable) getestet: läuft, Cursor und
Braillezeile folgen. Danach zwei Entscheidungen: Das Mitführen soll **keine**
Einstellung sein (wer frei lesen will, beendet den Mitlauf mit `Strg+F6`), und
Smart Skip soll **nur** als Kontrollkästchen in den Einstellungen existieren,
nicht zusätzlich im Karaoke-Menü. Außerdem: keine deprecateten NVDA-APIs.

Änderungen:

* Der Konfigurationseintrag `scrollDuringPlayback` wird **nicht mehr gelesen**
  (bleibt nur im `confspec`, damit bestehende Profile ohne Validierungswarnung
  laden). Einstellung, Menüpunkt und `Strg+Umschalt+S` sind entfallen;
  `_moveCaretToLine` und `ShowPosition` laufen unbedingt.
* Neue Einstellung `smartSkip` (Vorgabe an), nur als Kontrollkästchen; beim
  Start des Mitlaufs neu gelesen. `core.current_line_index(..., smart_skip=)`:
  aus heißt, jede Zeile erscheint zu ihrem eigenen Start, und es erscheint kein
  Vorlauf-Marker (nichts wird mehr vorzeitig gezeigt).
* **Absturz beseitigt.** Der Liedtext wird nicht mehr innerhalb von
  `Freeze()`/`Thaw()` ersetzt. Auf wxGTK korrumpiert das den GtkTextBuffer; der
  Prozess stirbt später in einem fremden `SetInsertionPoint`
  (`gtk_text_buffer_select_range`). Der Fehler ist **ohne Add-on reproduzierbar**
  und wurde bisektiert: nötig sind *beides* – die Freeze-Klammer und der
  `SetValue` (je 500 Durchläufe: ohne Freeze oder ohne `SetValue` läuft es
  durch; ohne Freeze 3000 Durchläufe stabil, mit der ursprünglichen Kombination
  Absturz). Der Flackerschutz war den Absturz nicht wert, und ein Braille-Leser
  sieht das Flackern nicht.
* Aktuelle APIs: `settings.defaultCacheDirectory()` liest
  `NVDAState.WritePaths.configDir` statt `globalVars.appArgs.configPath`
  (`globalVars` ist „scheduled for deprecation“); `NVDAState.WritePaths` gibt es
  bereits in 2024.1.0, das Minimum bleibt also. Stub und API-Prüfer folgen.
* `lastTestedNVDAVersion = 2026.3.2` — diesmal kein statischer Wert, sondern die
  Version, mit der wirklich getestet wurde. Kein anderes benutztes Symbol ist in
  2026.3.2 deprecatet (die Deprecations der Version betreffen nur Braille,
  `touchTracker`, die entfernten `ui`-COM-Konstanten und `languageHandler`).

### Verifikation 1.3.0

| Prüfung | Ergebnis |
| --- | --- |
| `pytest tests/` | **24/24 grün** |
| `tests/gui_smoke.py` (Xvfb, `PYTHONFAULTHANDLER=1`) | **114/114 grün**, kein Absturz |
| `ruff check` / `ruff format --check` | sauber |
| NVDA-_API-Prüfer gegen `release-2026.3.2` (Tag `41a081d3`, echt ausgepackt) | **16/16 vorhanden** |
| `scons` → `karaoke-1.3.0.nvda-addon`, Manifest im Paket | `version = 1.3.0`, `lastTestedNVDAVersion = 2026.3.2`, `minimumNVDAVersion = 2024.1.0` |
| Release-Asset zurückgeladen und verglichen | byte-identisch, `sha256 b1fb8b08…c3645` |

**Gegenprobe (Test-Qualität):** Wird der Smart-Skip-Schalter im Timer ignoriert,
scheitert genau die passende Prüfung (113/114) – die Verdrahtung ist also
wirklich abgedeckt und nicht bloß zugesichert.

**Vom unabhängigen Review benannte, bewusst hingenommene Punkte:** Die Prüfung
„Smart Skip has no menu item“ sucht zusätzlich nach dem Text im Menü (nicht nur
nach dem Attributnamen); die Prüfung „cursor sits on the marked lyric line“ ist
so umbenannt, weil sie nicht allein die Cursor-Wiederherstellung aus `_setMarker`
beweist (das tun „marker keeps cursor paragraph“ und „marker keeps highlight“).

**Offen (nur am Gerät):** Wirkt sich das Entfernen der `Freeze`-Klammer unter
Windows anders aus? Dort ist das Textfeld ein natives Edit-Control, der
GTK-Textpuffer-Fehler sollte nicht auftreten — das ist eine begründete Annahme,
kein Beleg. Ebenso offen: Re-Sync bei Braille-Kopplung auf den Review-Cursor.

## 13. Version 1.3.1 — Sprachausgabe nur noch in den Einstellungen

Julians Entscheidung nach dem 1.3.0-Test: die letzte Doppelung entfernen.
„Voice during playback“ lebt jetzt ausschließlich als Kontrollkästchen in den
Karaoke-Einstellungen.

* Menüpunkt, `Ctrl+Shift+V`, `_onToggleSpeakCommand` und die Ansagen
  „Voice output on./off.“ entfernt; ebenso die danach unbenutzten Helfer
  `_addCheckItem` und `_updateKaraokeMenuChecks` samt Aufrufstellen. Das
  Karaoke-Menü enthält nur noch Befehle.
* **Folgewirkung behoben:** `_karaoke_speak` wurde bisher nur im Konstruktor
  gelesen — als Menüpunkt fiel das nicht auf. Jetzt wird der Wert beim Start des
  Mitlaufs neu gelesen, wie Versatz, Re-Sync und Smart Skip; eine Änderung in den
  Einstellungen wirkt ab dem nächsten Start ohne NVDA-Neustart.
* Doku (en/de-readme) ohne die `Ctrl+Shift+V`-Zeile, mit Verweis auf die
  Einstellungen; deutscher Katalog neu erzeugt, keine verwaisten Einträge.

### Verifikation 1.3.1

| Prüfung | Ergebnis |
| --- | --- |
| `pytest tests/` | **24/24 grün** |
| `tests/gui_smoke.py` (Xvfb, `PYTHONFAULTHANDLER=1`) | **116/116 grün**, kein Absturz |
| `ruff check` / `ruff format --check` | sauber |
| NVDA-API-Prüfer gegen `release-2026.3.2` | **16/16 vorhanden** |
| `msgfmt -c` deutscher Katalog | sauber, 65 übersetzte Einträge |
| `scons` → `karaoke-1.3.1.nvda-addon`, Manifest im Paket | `version = 1.3.1`, `lastTestedNVDAVersion = 2026.3.2` |
| Release-Asset zurückgeladen und verglichen | byte-identisch, `sha256 2cffca66…78ff` |

Neue Prüfungen: kein Sprach-Menüpunkt (per Attribut **und** per Menütitel),
Vorgabe des Kästchens aus, und „Sprachausgabe beim Start neu gelesen“. Das
unabhängige Review hat bestätigt, dass die letzte Prüfung wirklich ausschlägt,
wenn die Neulese-Zeile fehlt.

**Offen (nur am Gerät):** wie bisher echtes NVDA-Verhalten (kein Windows hier).
