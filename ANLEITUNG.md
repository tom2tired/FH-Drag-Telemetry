# FH Drag Telemetry – Anleitung (Deutsch)

Drag-Racing-Timer als Overlay für Forza Horizon. Er misst bei jedem Start aus dem Stand automatisch 0-100, 100-200, 1/8 und 1/4 Meile, Trap-Speeds und mehr und speichert deine Bestzeiten pro Auto.
Das Programm liest nur die offizielle **Data Out**-Telemetrie des Spiels. Das Spiel selbst wird **nicht verändert**.

## Installation
- **Installer (empfohlen):** `FH_Drag_Telemetry_x.y.z_Setup.exe` ausführen. Admin-Rechte sind nicht nötig.
- **Portable:** `FH_Drag_Telemetry_x.y.z_Portable.zip` entpacken und `FH Drag Telemetry.exe` starten.

Python oder andere Software braucht man nicht.

> Zeigt Windows „Der Computer wurde durch Windows geschützt“, klick auf **Weitere Informationen → Trotzdem ausführen**. Die Meldung kommt, weil die App neu und nicht signiert ist.

## Einrichtung im Spiel (einmalig)
1. In Forza Horizon unter **Einstellungen → HUD und Gameplay → Data Out** einstellen:
   - Data Out: **An**
   - IP-Adresse: **127.0.0.1**
   - Port: **5300**
2. Das Spiel im **randlosen Fenster** laufen lassen. Über exklusivem Vollbild kann Windows kein Overlay anzeigen.
3. **Nur Xbox-App / Game Pass:** Einmal PowerShell **als Administrator** öffnen und ausführen:
   ```
   Get-AppxPackage *forza* | Select Name, PackageFamilyName
   CheckNetIsolation LoopbackExempt -a -n=<PackageFamilyName von Forza Horizon>
   ```
   Die Steam-Version braucht das nicht.

## Bedienung
| Taste (Standard) | Funktion |
|---|---|
| **O** | Overlay ein/aus |
| **Shift+O** | aktuellen Lauf zurücksetzen |
| **Strg+Shift+O** (zweimal drücken) | alles für das aktuelle Auto zurücksetzen, auch die Bestzeiten |
| **Strg+O** | Einstellungen öffnen (auch über den Knopf „Settings“ oben rechts) |
| Ziehen mit der linken Maustaste | Overlay verschieben |
| Rechtsklick aufs Overlay | Menü: Auto benennen, Bestzeiten löschen, Einstellungen, Beenden |
| Symbol im Infobereich | Linksklick: ein/aus · Rechtsklick: Menü mit Beenden |
| Knopf unten rechts | Kompaktmodus ein/aus |

**So läuft ein Lauf:** Komplett anhalten → grün **„Ready – launch!“** → Vollgas. Der Lauf endet, wenn du bremst oder anhältst.

- Lila = neue Bestzeit, grün = gespeicherte Bestzeit, „vs. best“ = Abstand zur bisherigen Bestzeit.
- Die Leistung in der Autozeile ist die höchste bei Vollgas gemessene Leistung, weil das Spiel keine Nennleistung sendet.
- Unbekanntes Auto? Rechtsklick → **Auto benennen**.
- Die Sprache stellst du in den Einstellungen unter **General → Language** auf Deutsch um.

## Deine Daten
Einstellungen, Bestzeiten, Autonamen und die Logdatei liegen in `%APPDATA%\FH Drag Telemetry`. Den Ordner öffnest du über Einstellungen → General → **Open data folder**. Beim Deinstallieren bleiben sie erhalten.

## Fehlersuche
| Problem | Lösung |
|---|---|
| „No data“ | Data Out ist aus, oder IP/Port stimmen nicht. Bei Game Pass Schritt 3 ausführen. |
| „Port 5300 unavailable“ | Ein anderes Telemetrie-Tool nutzt den Port. Im Spiel und unter Settings → Connection einen anderen Port wählen. |
| „Hotkey not available“ | Ein anderes Programm nutzt die Taste. Unter Settings → Hotkeys eine andere wählen. |
| Overlay im Spiel unsichtbar | Randloses Fenster verwenden. |
