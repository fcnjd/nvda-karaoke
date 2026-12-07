# Karaoke

* Autor: Julian Dreykorn
* NVDA-Kompatibilität: 2024.1 bis 2026.3.2 (zuletzt getestet)
* Lizenz: GNU General Public License, Version 2

Das Karaoke-Add-on sucht Songtexte im Internet, zeigt sie in einem Fenster
mit richtiger Menüleiste an und kann den Text anhand der LRC-Zeitstempel zum
Lied mitlaufen lassen („Karaoke-Modus“).

## Fenster öffnen

Das Fenster öffnet sich über das NVDA-Menü: Werkzeuge, „Karaoke...“.

Das Add-on belegt bewusst keine eigene Tastenkombination, weil
`NVDA+…`-Gesten oft schon von anderen Add-ons verwendet werden. Zum Belegen
das NVDA-Dialogfeld „Tastenbefehle“ öffnen (`NVDA+N`, Einstellungen,
Tastenbefehle), die Kategorie „Karaoke“ aufklappen und den Befehl „Öffnet das
Karaoke-Fenster zum Suchen und Anzeigen von Liedtexten“ aktivieren, dann die
gewünschten Tasten drücken.

Beim ersten Aufruf öffnet das Fenster direkt die Online-Suche. Jederzeit über
Datei, „Online suchen...“ (`Strg+F`).

## Suchen

Geben Sie einen Teil des Interpreten und/oder des Titels in das Suchfeld ein.
Nach der Suche erscheinen Vorschläge im selben editierbaren Kombinationsfeld.
Der Status darunter zeigt die Trefferzahl; mit der NVDA-Objektnavigation oder
dem Betrachtungscursor können Sie sie lesen. Mit Pfeil hoch und runter hören
und wählen Sie einen Vorschlag. `Enter` lädt den ausgewählten Titel
sofort. Ohne Auswahl lädt `Enter` den eingegebenen Text. Sie können auch
„Interpret - Titel“ eingeben.

Titel, die schon im lokalen Zwischenspeicher liegen, werden in die
Vorschlagsliste gemischt und mit `· Offline` gekennzeichnet. Sie werden
unabhängig von Akzenten und Satzzeichen gefunden, „senorita“ findet also auch
„Señorita“.

Quellen sind die schlüsselfreien öffentlichen Dienste
[lrcmux](https://lrcmux.dev) und [LRCLIB](https://lrclib.net). Ein Konto oder
API-Schlüssel ist nicht nötig.

## Text lesen

Der Text steht in einem schreibgeschützten Textfeld und lässt sich mit den
üblichen Cursortasten durchlaufen. Der Kopf zeigt Titel, Interpret, Album,
Dauer und die Quelle des Textes und sagt, ob Karaoke für diesen Titel möglich
ist (ob also Zeitstempel vorliegen).

## Karaoke-Modus

Mit `Strg+F5` (Karaoke, Start) beginnt das Mitlaufen. Cursor und sichtbarer
Bereich folgen immer jeder Liedzeile, damit die Braillezeile dem Lied folgt.
Der Text folgt den Zeitstempeln des Liedes. `Strg+F6` stoppt den Mitlauf;
danach bleibt der Cursor zum freien Lesen stehen. NVDA meldet Start und Stopp.

* `Strg+F7` - Zeile wiederholen: springt eine Zeile zurück
* `Strg+F8` - aktuelle Zeile vorlesen
* `Strg+F9` - mit aktueller Zeile synchronisieren: während Karaoke läuft, den Cursor auf eine Zeile mit Zeitstempel setzen und die Karaoke-Uhr darauf ausrichten
* `Strg+Umschalt+V` - Sprachausgabe beim Mitlauf an/aus

Die Sprachausgabe beim Mitlauf ist standardmäßig aus, damit die Synthese das
Mitscrollen nicht verzögert; jeder Menübefehl, der sie ändert, sagt den neuen
Zustand an.

Standardmäßig richtet jede Cursorbewegung auf eine Liedzeile mit Zeitstempel
während des Mitlaufs die Karaoke-Uhr auf diese Zeile aus. Das gilt auch für
Braille-Routingtasten, Pfeiltasten und Mausklicks. Auf Zeilen ohne Zeitstempel
passiert nichts. In den Karaoke-Einstellungen lässt sich dies abschalten;
`Strg+F9` bleibt als ausdrücklicher Befehl verfügbar.

Wenn die Quelle ein echtes Zeilenende liefert, zeigt Smart Skip die nächste
Zeile schon beim Ende der vorherigen an. Liegt dieser Zeitpunkt mindestens
500 ms vor ihrem Start, erscheint im Textfeld ein `█` vor der Zeile. Der
Marker verschwindet innerhalb von 500 ms vor dem Zeilenstart oder beim
Stoppen und wird nie in ein Dokument gespeichert. Smart Skip ist standardmäßig
eingeschaltet und lässt sich in den Karaoke-Einstellungen
ausschalten. Dann erscheint jede Zeile erst bei ihrem eigenen Startzeitpunkt;
ein Vorlauf-Marker erscheint nicht.

## Menü „Text“

* `Strg+Umschalt+F` - Text im Liedtext suchen
* `F3` - weitersuchen
* `Strg+G` - zu Zeile springen

## Zwischenspeicher und Export

Jeder abgerufene Titel landet in einem lokalen Zwischenspeicher und lässt sich
damit auch ohne Internet anzeigen und mitsingen.

* Datei, „Offline-Titel...“ (`Strg+O`) listet alles im Zwischenspeicher und
  lädt den gewählten Titel ohne jeden Netzabruf.
* Datei, „Als Dokument speichern...“ (`Strg+S`) schreibt den angezeigten Text
  als einfache `.txt`-Datei in den Ordner `Karaoke` im Dokumente-Ordner.
  Solche Exporte überleben ein Leeren des Zwischenspeichers.
* Datei, „Zwischenspeicher leeren...“ fragt vorher zurück und löscht dann
  alle gespeicherten Titel. Gespeicherte Dokumente bleiben erhalten.

## Einstellungen

Cache-Ordner, Vorlesen der aktuellen Zeile beim Mitlauf, Smart Skip,
Synchronisieren bei Cursorbewegung und der Zeitversatz lassen
sich in den NVDA-Einstellungen in der Kategorie „Karaoke“ ändern.
Der Zeitversatz steht standardmäßig auf −1000 ms: Der Text erscheint eine
Sekunde früher. Der Bereich reicht von −5000 bis +5000 ms; positive Werte
verzögern den Text.

## Hinweise

* Die Texte stammen aus öffentlichen, gemeinschaftlich gepflegten Datenbanken.
  Moderne Pop- und Rocktitel sind meist gut abgedeckt; Volkslieder,
  Kirchenlieder und sehr alte Aufnahmen haben oft keinen Eintrag.
* Karaoke läuft zeilenweise. Wortgenau synchronisierte Quellen werden auf
  ihren Zeilenanfang reduziert.
