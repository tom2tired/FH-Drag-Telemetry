"""
User interface of FH Drag Telemetry: the in-game overlay and the settings window.
The timing logic lives in fh_drag_overlay.py.
"""

import copy
import os
import queue
import re

from fh_drag_overlay import (
    APP_NAME, CLASS_COLORS, CONFIG_FILE, DATA_DIR, DEFAULT_CONFIG, DIST_BY_ID, DIST_PRESETS, ICON_FILE,
    MOD_ALT, MOD_CONTROL, MOD_SHIFT, MODIFIER_VKS, SOUND_STYLES, UNIT_PRESETS, UNITS, VERSION, fmt_t,
    play_sound, save_json, vk_key_name,
)


def open_data_folder():
    try:
        os.startfile(str(DATA_DIR))
    except OSError as e:
        print(f"[Warning] could not open data folder: {e}")

# --------------------------------------------------------------------------- Colours & fonts

BG = "#0e1116"        # window background
SURFACE = "#151a21"   # cards
SURFACE2 = "#1c222b"  # inputs, inactive buttons
HEADER = "#12161c"    # title bar / sidebar
ROW_ALT = "#12161c"
LINE = "#262d38"
FG = "#f4f6f9"
FG2 = "#d3d8e0"
DIM = "#a0a9b8"
ACCENT = "#ff6b1a"
GOOD = "#3ddc84"
PURPLE = "#c77dff"
WARN = "#ffcc4d"
BAD = "#ff5c5c"
BLUE = "#4fa3ff"

MONO = "Consolas"
UI = "Segoe UI"              # used with "bold" for headings
UI_SB = "Segoe UI Semibold"  # normal text (semibold reads much better on dark backgrounds)

# --------------------------------------------------------------------------- Texts

TEXT = {
    "en": {
        "subtitle": "Drag racing timer",
        "settings_btn": "⚙  Settings",
        "conn_none": "No data", "conn_stale": "Signal lost", "conn_paused": "Paused", "conn_live": "Live",
        "conn_port": "Port {port} unavailable",
        "sec_car": "CURRENT CAR", "sec_live": "LIVE", "sec_results": "RESULTS", "sec_peaks": "PEAKS OF THIS RUN",
        "no_car": "No car detected yet",
        "unknown_car": "Unknown car (ID {id})",
        "rename_hint": "Right-click the overlay → “Name this car” to give it a name.",
        "d_drive": "Drivetrain", "d_power": "Power", "d_engine": "Engine", "d_rev": "Rev limit", "d_id": "Car ID",
        "power_unknown": "full throttle to measure", "cyl": "cyl.", "rpm": "rpm",
        "l_rpm": "RPM", "l_power": "Power", "l_torque": "Torque", "l_boost": "Boost",
        "l_g": "Long. G", "l_slip": "Wheel slip", "l_gear": "Gear", "l_throttle": "Throttle",
        "l_thr_s": "THR", "l_brk_s": "BRK", "l_steer": "steering",
        # status: title + help
        "st_wait_data": "Waiting for telemetry",
        "st_wait_data_h": "Start Forza Horizon and enable Data Out (IP 127.0.0.1, port {port}).",
        "st_stop": "Not armed", "st_stop_h": "Come to a complete stop to arm the next run.",
        "st_ready": "Ready – launch!", "st_ready_h": "Timing starts automatically the moment the car moves.",
        "st_running": "Run in progress", "st_running_h": "Stay on the throttle. The run ends when you brake or stop.",
        "st_done": "Run finished", "st_done_h": "Results are saved. Stop again to start the next run.",
        "st_done_stop": "Run finished", "st_done_stop_h": "Results are saved. Launch again whenever you are ready.",
        "st_done_brake": "Run finished", "st_done_brake_h": "Results are saved. Stop again to start the next run.",
        "st_abort_pause": "Run discarded", "st_abort_pause_h": "The game was paused or a menu was opened.",
        "st_abort_car": "Run discarded", "st_abort_car_h": "You switched to a different car during the run.",
        "st_abort_jump": "Run discarded", "st_abort_jump_h": "{reason} – usually caused by rewind or a teleport.",
        "st_reset": "Run reset", "st_reset_h": "Come to a complete stop to arm the next run.",
        "st_newcar": "New car detected", "st_newcar_h": "Come to a complete stop to arm the next run.",
        "r_time_back": "Game time jumped backwards", "r_gap": "Telemetry gap of {s} s",
        "r_pos": "Car jumped {m} m", "r_speed": "Speed jumped by {v} km/h",
        "elapsed": "time", "distance": "distance",
        "col_cur": "This run", "col_trap": "Trap", "col_delta": "vs. best", "col_last": "Last run",
        "col_best": "Best", "col_btrap": "Best trap",
        "sec_accel": "Acceleration", "sec_accel_u": "seconds",
        "sec_dist": "Distance", "sec_dist_u": "seconds  ·  trap speed in {unit}",
        "legend_pb": "new personal best", "legend_best": "saved best", "pb": "PB",
        "p_top": "Top speed", "p_g": "Peak G", "p_power": "Peak power", "p_torque": "Peak torque",
        "p_boost": "Peak boost",
        "hint": "{t}  show / hide     {r}  reset run     {a}  reset all     {s}  settings",
        "hint_compact": "{t}  show / hide     {r}  reset     {a}  reset all",
        "st_reset_all": "Everything reset", "st_reset_all_h": "All values and best times of this car were deleted.",
        "st_confirm_all": "Reset everything?",
        "st_confirm_all_h": "Press {a} again within 3 seconds to delete all values and best times of this car.",
        "m_reset_all": "Reset everything for this car …",
        "reset_all_q": "Delete everything for\n{car}?\n\nCurrent run, last run, peaks and all best times of this car "
                       "will be removed. A backup of your best times is kept in the data folder.",
        "k_reset_all": "Reset everything", "k_reset_all_d": "Press twice: deletes all values and best times of "
                                                           "the current car.",
        "o_del": "Delete best times", "o_del_d": "Removes saved best times. A backup is kept in the data folder "
                                                 "(drag_bestzeiten.backup.json).",
        "b_del_car": "Current car", "b_del_all": "All cars",
        "del_all_q": "Delete the best times of ALL cars?\n\nA backup is kept in the data folder.",
        "b_compact": "▣  Compact mode", "b_full": "▤  Full view",
        "o_compact": "Compact mode", "o_compact_d": "Shows only the essentials: car, speed, RPM, 0-100, "
                                                   "1/8 and 1/4 mile. Also switchable with the button on the overlay.",
        "hk_failed": "Hotkey not available: {k} – choose another one in Settings → Hotkeys.",
        "m_rename": "Name this car …", "m_reset": "Reset current run", "m_clear": "Clear best times of this car …",
        "m_settings": "Settings …", "m_hide": "Hide overlay", "m_quit": "Quit",
        "rename_title": "Name this car", "rename_prompt": "Name for car ID {id} (class {cls} {pi}):",
        "clear_title": "Clear best times", "clear_q": "Delete all saved best times for\n{car}?\n\nThis cannot be undone.",
        "mod_ctrl": "Ctrl",
        # settings window
        "s_title": "Settings", "s_sub": "Changes apply when you click Save.",
        "nav_general": "General", "nav_display": "Overlay layout", "nav_units": "Units",
        "nav_measure": "Measurement", "nav_sound": "Sounds", "nav_keys": "Hotkeys", "nav_conn": "Connection",
        "pg_general": "General", "pg_general_d": "Language, size and behaviour of the overlay window.",
        "o_lang": "Language", "o_lang_d": "Language of all texts in the overlay and in this window.",
        "o_scale": "Overlay size", "o_scale_d": "Scales text and spacing. Use a larger size on 1440p / 4K screens.",
        "o_alpha": "Opacity", "o_alpha_d": "How strongly the overlay covers the game behind it (in %).",
        "o_visible": "Show overlay on start", "o_visible_d": "If off, the overlay starts hidden – press the hotkey to show it.",
        "o_click": "Click-through mode", "o_click_d": "The mouse passes through the overlay. Open settings with the hotkey then.",
        "o_pos": "Position & data", "o_pos_d": "Move the overlay back to the top-left corner, or open the "
                                               "folder with your settings, best times and log file.",
        "b_resetpos": "Reset position", "b_datafolder": "Open data folder",
        "pg_display": "Overlay layout", "pg_display_d": "Choose which parts of the overlay are shown.",
        "o_live": "Live values", "o_live_d": "Speed, gear, RPM, power, boost and shift light.",
        "o_trap": "Trap speed columns", "o_trap_d": "Speed at the finish line for each distance.",
        "o_delta": "“vs. best” column", "o_delta_d": "Difference to your previous best time.",
        "o_last": "“Last run” column", "o_last_d": "Times of the run before the current one.",
        "o_peaks": "Run peaks", "o_peaks_d": "Top speed, peak G, power, torque and boost of the run.",
        "pg_units": "Units", "pg_units_d": "Pick a preset or set every unit individually.",
        "u_metric": "Metric", "u_imperial": "Imperial", "u_default": "Default",
        "u_speed": "Speed", "u_speed_d": "Live speed, trap speeds and speed intervals.",
        "u_dist": "Distance", "u_dist_d": "Distance covered during a run.",
        "u_power": "Power", "u_power_d": "hp = mechanical horsepower, PS = metric horsepower.",
        "u_torque": "Torque", "u_torque_d": "Engine torque.",
        "u_boost": "Boost", "u_boost_d": "Turbo / supercharger pressure.",
        "pg_measure": "Measurement", "pg_measure_d": "Which times are measured in every run.",
        "o_int": "Speed intervals ({unit})", "o_int_d": "Comma separated, e.g. 0-100, 100-200. Intervals starting "
                                                     "at 0 need a standing start, the others are also measured rolling.",
        "o_dist": "Distances", "o_dist_d": "Measured from a standing start, with trap speed.",
        "pg_sound": "Sounds", "pg_sound_d": "Optional sound effects. All sounds are off by default.",
        "o_snd": "Enable sounds", "o_snd_d": "Master switch for all sound effects.",
        "o_snd_pb": "New personal best", "o_snd_pb_d": "Plays when you set a new best time.",
        "o_snd_ready": "Ready to launch", "o_snd_ready_d": "Plays when a run is armed after a full stop.",
        "o_snd_style": "Sound style", "o_snd_style_d": "Chime = soft bell, Digital = retro bleep, Soft = calm tone.",
        "o_snd_vol": "Volume", "o_snd_vol_d": "Volume of the sound effects.",
        "snd_chime": "Chime", "snd_digital": "Digital", "snd_soft": "Soft",
        "vol_low": "Low", "vol_medium": "Medium", "vol_high": "High",
        "b_test": "▶  Test", "o_test_d": "Plays the sound with the current settings.",
        "pg_keys": "Hotkeys", "pg_keys_d": "Global keys that work while the game is focused.",
        "k_toggle": "Show / hide overlay", "k_toggle_d": "Hides the overlay completely.",
        "k_reset": "Reset current run", "k_reset_d": "Clears the current run, best times are kept.",
        "k_settings": "Open settings", "k_settings_d": "Opens this window.",
        "b_change": "Change", "press": "Press a key …  (Esc = cancel)",
        "pg_conn": "Connection", "pg_conn_d": "How the overlay receives data from the game.",
        "o_port": "UDP port", "o_port_d": "Must match “Data Out IP Port” in the game.",
        "conn_help": "In Forza Horizon: Settings → HUD and Gameplay → Data Out = On, "
                     "Data Out IP Address = 127.0.0.1, Data Out IP Port = the port above.",
        "conn_state": "Status", "conn_state_d": "Telemetry packets received since start.",
        "conn_packets": "{n} packets received", "conn_nopackets": "No packets received yet",
        "b_save": "Save", "b_cancel": "Cancel", "b_defaults": "Restore defaults",
        "err_title": "Invalid input", "err_intervals": "Invalid speed intervals.\nFormat: 0-100, 100-200",
        "err_port": "Invalid port (1024–65535)", "err_dist": "Select at least one distance or interval.",
    },
    "de": {
        "subtitle": "Drag-Racing-Timer",
        "settings_btn": "⚙  Einstellungen",
        "conn_none": "Keine Daten", "conn_stale": "Signal weg", "conn_paused": "Pause", "conn_live": "Live",
        "conn_port": "Port {port} nicht verfügbar",
        "sec_car": "AKTUELLES AUTO", "sec_live": "LIVE", "sec_results": "ERGEBNISSE", "sec_peaks": "SPITZENWERTE DIESES LAUFS",
        "no_car": "Noch kein Auto erkannt",
        "unknown_car": "Unbekanntes Auto (ID {id})",
        "rename_hint": "Rechtsklick aufs Overlay → „Auto benennen“, um einen Namen einzutragen.",
        "d_drive": "Antrieb", "d_power": "Leistung", "d_engine": "Motor", "d_rev": "Drehzahlgrenze", "d_id": "Auto-ID",
        "power_unknown": "Vollgas zum Messen", "cyl": "Zyl.", "rpm": "U/min",
        "l_rpm": "Drehzahl", "l_power": "Leistung", "l_torque": "Drehmoment", "l_boost": "Ladedruck",
        "l_g": "G längs", "l_slip": "Radschlupf", "l_gear": "Gang", "l_throttle": "Gas",
        "l_thr_s": "GAS", "l_brk_s": "BREMSE", "l_steer": "Lenkung",
        "st_wait_data": "Warte auf Telemetrie",
        "st_wait_data_h": "Forza Horizon starten und Data Out aktivieren (IP 127.0.0.1, Port {port}).",
        "st_stop": "Nicht bereit", "st_stop_h": "Komplett anhalten, um den nächsten Lauf scharf zu schalten.",
        "st_ready": "Bereit – Gas geben!", "st_ready_h": "Die Zeit startet automatisch, sobald sich das Auto bewegt.",
        "st_running": "Lauf aktiv", "st_running_h": "Auf dem Gas bleiben. Der Lauf endet beim Bremsen oder Anhalten.",
        "st_done": "Lauf beendet", "st_done_h": "Ergebnisse gespeichert. Erneut anhalten für den nächsten Lauf.",
        "st_done_stop": "Lauf beendet", "st_done_stop_h": "Ergebnisse gespeichert. Starte erneut, wenn du bereit bist.",
        "st_done_brake": "Lauf beendet", "st_done_brake_h": "Ergebnisse gespeichert. Erneut anhalten für den nächsten Lauf.",
        "st_abort_pause": "Lauf verworfen", "st_abort_pause_h": "Das Spiel wurde pausiert oder ein Menü geöffnet.",
        "st_abort_car": "Lauf verworfen", "st_abort_car_h": "Während des Laufs wurde das Auto gewechselt.",
        "st_abort_jump": "Lauf verworfen", "st_abort_jump_h": "{reason} – meist durch Rückspulen oder Teleport.",
        "st_reset": "Lauf zurückgesetzt", "st_reset_h": "Komplett anhalten, um den nächsten Lauf scharf zu schalten.",
        "st_newcar": "Neues Auto erkannt", "st_newcar_h": "Komplett anhalten, um den nächsten Lauf scharf zu schalten.",
        "r_time_back": "Spielzeit ist zurückgesprungen", "r_gap": "Telemetrie-Lücke von {s} s",
        "r_pos": "Auto ist {m} m gesprungen", "r_speed": "Tempo ist um {v} km/h gesprungen",
        "elapsed": "Zeit", "distance": "Strecke",
        "col_cur": "Dieser Lauf", "col_trap": "Trap", "col_delta": "zur Bestzeit", "col_last": "Letzter",
        "col_best": "Bestzeit", "col_btrap": "Best-Trap",
        "sec_accel": "Beschleunigung", "sec_accel_u": "Sekunden",
        "sec_dist": "Distanz", "sec_dist_u": "Sekunden  ·  Trap-Speed in {unit}",
        "legend_pb": "neue Bestzeit", "legend_best": "gespeicherte Bestzeit", "pb": "PB",
        "p_top": "Topspeed", "p_g": "Max. G", "p_power": "Max. Leistung", "p_torque": "Max. Drehmoment",
        "p_boost": "Max. Ladedruck",
        "hint": "{t}  ein / aus     {r}  Lauf zurücksetzen     {a}  alles zurücksetzen     {s}  Einstellungen",
        "hint_compact": "{t}  ein / aus     {r}  zurücksetzen     {a}  alles zurücksetzen",
        "st_reset_all": "Alles zurückgesetzt", "st_reset_all_h": "Alle Werte und Bestzeiten dieses Autos wurden gelöscht.",
        "st_confirm_all": "Alles zurücksetzen?",
        "st_confirm_all_h": "Innerhalb von 3 Sekunden nochmal {a} drücken, um alle Werte und Bestzeiten dieses Autos zu löschen.",
        "m_reset_all": "Alles für dieses Auto zurücksetzen …",
        "reset_all_q": "Alles löschen für\n{car}?\n\nAktueller Lauf, letzter Lauf, Spitzenwerte und alle Bestzeiten "
                       "dieses Autos werden entfernt. Eine Sicherung der Bestzeiten bleibt im Datenordner.",
        "k_reset_all": "Alles zurücksetzen", "k_reset_all_d": "Zweimal drücken: löscht alle Werte und Bestzeiten "
                                                             "des aktuellen Autos.",
        "o_del": "Bestzeiten löschen", "o_del_d": "Entfernt gespeicherte Bestzeiten. Eine Sicherung bleibt im "
                                                  "Datenordner (drag_bestzeiten.backup.json).",
        "b_del_car": "Aktuelles Auto", "b_del_all": "Alle Autos",
        "del_all_q": "Die Bestzeiten ALLER Autos löschen?\n\nEine Sicherung bleibt im Datenordner.",
        "b_compact": "▣  Kompaktmodus", "b_full": "▤  Volle Ansicht",
        "o_compact": "Kompaktmodus", "o_compact_d": "Zeigt nur das Wichtigste: Auto, Tempo, Drehzahl, 0-100, "
                                                    "1/8 und 1/4 Meile. Auch per Knopf im Overlay umschaltbar.",
        "hk_failed": "Hotkey nicht verfügbar: {k} – in Einstellungen → Tasten einen anderen wählen.",
        "m_rename": "Auto benennen …", "m_reset": "Aktuellen Lauf zurücksetzen",
        "m_clear": "Bestzeiten dieses Autos löschen …", "m_settings": "Einstellungen …",
        "m_hide": "Overlay ausblenden", "m_quit": "Beenden",
        "rename_title": "Auto benennen", "rename_prompt": "Name für Auto-ID {id} (Klasse {cls} {pi}):",
        "clear_title": "Bestzeiten löschen",
        "clear_q": "Alle gespeicherten Bestzeiten löschen für\n{car}?\n\nDas kann nicht rückgängig gemacht werden.",
        "mod_ctrl": "Strg",
        "s_title": "Einstellungen", "s_sub": "Änderungen werden mit „Speichern“ übernommen.",
        "nav_general": "Allgemein", "nav_display": "Overlay-Aufbau", "nav_units": "Einheiten",
        "nav_measure": "Messung", "nav_sound": "Sounds", "nav_keys": "Tasten", "nav_conn": "Verbindung",
        "pg_general": "Allgemein", "pg_general_d": "Sprache, Größe und Verhalten des Overlay-Fensters.",
        "o_lang": "Sprache", "o_lang_d": "Sprache aller Texte im Overlay und in diesem Fenster.",
        "o_scale": "Overlay-Größe", "o_scale_d": "Skaliert Schrift und Abstände. Auf 1440p/4K größer wählen.",
        "o_alpha": "Deckkraft", "o_alpha_d": "Wie stark das Overlay das Spiel dahinter verdeckt (in %).",
        "o_visible": "Overlay beim Start zeigen", "o_visible_d": "Wenn aus, startet das Overlay versteckt – per Hotkey einblenden.",
        "o_click": "Klick-durchlässig", "o_click_d": "Die Maus geht durch das Overlay. Einstellungen dann per Hotkey öffnen.",
        "o_pos": "Position & Daten", "o_pos_d": "Overlay zurück in die linke obere Ecke setzen oder den Ordner "
                                                "mit Einstellungen, Bestzeiten und Logdatei öffnen.",
        "b_resetpos": "Position zurücksetzen", "b_datafolder": "Datenordner öffnen",
        "pg_display": "Overlay-Aufbau", "pg_display_d": "Welche Bereiche das Overlay anzeigt.",
        "o_live": "Live-Werte", "o_live_d": "Tempo, Gang, Drehzahl, Leistung, Ladedruck und Schaltblitz.",
        "o_trap": "Trap-Speed-Spalten", "o_trap_d": "Geschwindigkeit an der Ziellinie jeder Distanz.",
        "o_delta": "Spalte „zur Bestzeit“", "o_delta_d": "Abstand zur bisherigen Bestzeit.",
        "o_last": "Spalte „Letzter“", "o_last_d": "Zeiten des vorherigen Laufs.",
        "o_peaks": "Spitzenwerte", "o_peaks_d": "Topspeed, max. G, Leistung, Drehmoment und Ladedruck des Laufs.",
        "pg_units": "Einheiten", "pg_units_d": "Voreinstellung wählen oder jede Einheit einzeln festlegen.",
        "u_metric": "Metrisch", "u_imperial": "Imperial", "u_default": "Standard",
        "u_speed": "Geschwindigkeit", "u_speed_d": "Live-Tempo, Trap-Speeds und Tempo-Intervalle.",
        "u_dist": "Strecke", "u_dist_d": "Zurückgelegte Strecke während eines Laufs.",
        "u_power": "Leistung", "u_power_d": "hp = mechanische PS (US), PS = metrische PS.",
        "u_torque": "Drehmoment", "u_torque_d": "Motordrehmoment.",
        "u_boost": "Ladedruck", "u_boost_d": "Druck von Turbo / Kompressor.",
        "pg_measure": "Messung", "pg_measure_d": "Welche Zeiten in jedem Lauf gemessen werden.",
        "o_int": "Tempo-Intervalle ({unit})", "o_int_d": "Mit Komma getrennt, z. B. 0-100, 100-200. Intervalle ab 0 "
                                                        "brauchen einen stehenden Start, die anderen zählen auch fliegend.",
        "o_dist": "Distanzen", "o_dist_d": "Aus dem Stand gemessen, mit Trap-Speed.",
        "pg_sound": "Sounds", "pg_sound_d": "Optionale Soundeffekte. Standardmäßig sind alle aus.",
        "o_snd": "Sounds aktivieren", "o_snd_d": "Hauptschalter für alle Soundeffekte.",
        "o_snd_pb": "Neue Bestzeit", "o_snd_pb_d": "Ertönt, wenn du eine neue Bestzeit fährst.",
        "o_snd_ready": "Startbereit", "o_snd_ready_d": "Ertönt, wenn ein Lauf nach dem Anhalten scharf ist.",
        "o_snd_style": "Klang", "o_snd_style_d": "Chime = sanfte Glocke, Digital = Retro-Piepen, Soft = ruhiger Ton.",
        "o_snd_vol": "Lautstärke", "o_snd_vol_d": "Lautstärke der Soundeffekte.",
        "snd_chime": "Chime", "snd_digital": "Digital", "snd_soft": "Soft",
        "vol_low": "Leise", "vol_medium": "Mittel", "vol_high": "Laut",
        "b_test": "▶  Testen", "o_test_d": "Spielt den Sound mit den aktuellen Einstellungen ab.",
        "pg_keys": "Tasten", "pg_keys_d": "Globale Tasten, die auch im Spiel funktionieren.",
        "k_toggle": "Overlay ein/aus", "k_toggle_d": "Blendet das Overlay komplett aus.",
        "k_reset": "Aktuellen Lauf zurücksetzen", "k_reset_d": "Löscht den aktuellen Lauf, Bestzeiten bleiben.",
        "k_settings": "Einstellungen öffnen", "k_settings_d": "Öffnet dieses Fenster.",
        "b_change": "Ändern", "press": "Taste drücken …  (Esc = Abbruch)",
        "pg_conn": "Verbindung", "pg_conn_d": "Wie das Overlay die Daten vom Spiel bekommt.",
        "o_port": "UDP-Port", "o_port_d": "Muss mit „Data Out IP-Port“ im Spiel übereinstimmen.",
        "conn_help": "In Forza Horizon: Einstellungen → HUD und Gameplay → Data Out = An, "
                     "Data Out IP-Adresse = 127.0.0.1, Data Out IP-Port = der Port oben.",
        "conn_state": "Status", "conn_state_d": "Empfangene Telemetrie-Pakete seit dem Start.",
        "conn_packets": "{n} Pakete empfangen", "conn_nopackets": "Noch keine Pakete empfangen",
        "b_save": "Speichern", "b_cancel": "Abbrechen", "b_defaults": "Standardwerte",
        "err_title": "Ungültige Eingabe", "err_intervals": "Ungültige Tempo-Intervalle.\nFormat: 0-100, 100-200",
        "err_port": "Ungültiger Port (1024–65535)", "err_dist": "Mindestens eine Distanz oder ein Intervall wählen.",
    },
}


def tr(lang, key, **kw):
    s = TEXT.get(lang, TEXT["en"]).get(key) or TEXT["en"].get(key, key)
    kw = {k: (tr(lang, v[0], **v[1]) if isinstance(v, tuple) else v) for k, v in kw.items()}
    try:
        return s.format(**kw) if kw else s
    except (KeyError, IndexError):
        return s


def dist_label(dist_id, lang):
    d = DIST_BY_ID.get(dist_id)
    return dist_id if not d else (d[2] if lang == "de" else d[3])


def hotkey_label(hk, lang):
    if not hk or not hk.get("vk"):
        return "—"
    parts = []
    if hk["mods"] & MOD_CONTROL:
        parts.append(tr(lang, "mod_ctrl"))
    if hk["mods"] & MOD_ALT:
        parts.append("Alt")
    if hk["mods"] & MOD_SHIFT:
        parts.append("Shift")
    parts.append(hk.get("key") or vk_key_name(hk["vk"]))
    return "+".join(parts)


# =========================================================================== Overlay

class Overlay:
    def __init__(self, engine, cfg, hotkey_queue, hotkeys, udp):
        import tkinter as tk
        self.tk = tk
        self.engine, self.cfg = engine, cfg
        self.hk_queue, self.hotkeys, self.udp = hotkey_queue, hotkeys, udp
        self.visible = False
        self.outer = None
        self.settings_win = None
        self._tick_n = 0
        self._seen = None   # (best_events, ready_events) of last tick

        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

        root = self.root = tk.Tk()
        root.title(f"{APP_NAME} {VERSION}")
        try:
            if ICON_FILE.exists():
                root.iconbitmap(default=str(ICON_FILE))   # also used by settings window and dialogs
        except tk.TclError:
            pass
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg=BG)
        root.geometry(f"+{int(cfg['window_x'])}+{int(cfg['window_y'])}")
        self.build()
        root.update_idletasks()
        self.hwnd = None
        self._setup_win32()
        self.show() if cfg.get("start_visible", True) else self.hide()
        root.after(50, self._tick)

    # ---- helpers
    @property
    def lang(self):
        return self.cfg.get("language", "en")

    def t(self, key, **kw):
        return tr(self.lang, key, **kw)

    def F(self, size, bold=False, mono=False):
        """Overlay fonts: semibold text, bold headings, bold numbers; tiny sizes one step larger."""
        if size <= 8:
            size += 1
        px = max(7, round(size * float(self.cfg.get("scale", 1.0))))
        if mono:
            return (MONO, px, "bold")
        return (UI, px, "bold") if bold else (UI_SB, px)

    def P(self, px):
        return max(1, round(px * float(self.cfg.get("scale", 1.0))))

    def unit(self, kind):
        return UNITS[kind][self.cfg["units"][kind]]

    def conv(self, kind, value):
        return value * self.unit(kind)[1]

    def speed_disp(self, kmh):
        return None if kmh is None else (kmh / 3.6) * self.unit("speed")[1]

    # ---- building blocks
    def _card(self, parent, title, right_widget=None):
        tk = self.tk
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="x", pady=(self.P(10), 0))
        head = tk.Frame(wrap, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text=title, font=self.F(8, bold=True), fg=DIM, bg=BG).pack(side="left")
        inner = tk.Frame(wrap, bg=SURFACE, padx=self.P(12), pady=self.P(9),
                         highlightthickness=1, highlightbackground=LINE)
        inner.pack(fill="x", pady=(self.P(4), 0))
        return inner, head

    def _stat(self, parent, label, width=8, big=False):
        tk = self.tk
        f = tk.Frame(parent, bg=parent["bg"])
        tk.Label(f, text=label, font=self.F(7), fg=DIM, bg=parent["bg"]).pack(anchor="w")
        v = tk.Label(f, text="—", font=self.F(12 if big else 10, mono=True), fg=FG, bg=parent["bg"],
                     width=width, anchor="w")
        v.pack(anchor="w")
        return f, v

    # ---- build UI
    def build(self):
        tk = self.tk
        if self.outer is not None:
            self.outer.destroy()
        root = self.root
        root.attributes("-alpha", float(self.cfg.get("alpha", 0.93)))
        outer = self.outer = tk.Frame(root, bg=BG, highlightthickness=1, highlightbackground=LINE)
        outer.pack(fill="both", expand=True)

        # title bar
        bar = tk.Frame(outer, bg=HEADER, padx=self.P(12), pady=self.P(7))
        bar.pack(fill="x")
        tk.Frame(bar, bg=ACCENT, width=self.P(4), height=self.P(22)).pack(side="left", padx=(0, self.P(9)))
        titles = tk.Frame(bar, bg=HEADER)
        titles.pack(side="left")
        tk.Label(titles, text=APP_NAME, font=self.F(11, bold=True), fg=FG, bg=HEADER).pack(anchor="w")
        tk.Label(titles, text=self.t("subtitle"), font=self.F(7), fg=DIM, bg=HEADER).pack(anchor="w")
        self.b_settings = tk.Label(bar, text=self.t("settings_btn"), font=self.F(8), fg=FG2, bg=SURFACE2,
                                   padx=self.P(9), pady=self.P(3), cursor="hand2")
        self.b_settings.pack(side="right")
        self.b_settings.bind("<Enter>", lambda e: self.b_settings.config(fg=BG, bg=ACCENT))
        self.b_settings.bind("<Leave>", lambda e: self.b_settings.config(fg=FG2, bg=SURFACE2))
        self.b_settings.bind("<Button-1>", lambda e: self.open_settings())
        self.l_conn = tk.Label(bar, text="", font=self.F(8, bold=True), fg=BAD, bg=SURFACE2,
                               padx=self.P(8), pady=self.P(3))
        self.l_conn.pack(side="right", padx=(0, self.P(8)))

        body = tk.Frame(outer, bg=BG, padx=self.P(14), pady=self.P(2))
        body.pack(fill="both", expand=True)

        # ---- car card
        card, _ = self._card(body, self.t("sec_car"))
        top = tk.Frame(card, bg=SURFACE)
        top.pack(fill="x")
        self.l_badge = tk.Label(top, text="—", font=self.F(9, bold=True), fg=BG, bg=DIM, padx=self.P(7))
        self.l_badge.pack(side="left", padx=(0, self.P(9)))
        self.l_car = tk.Label(top, text="", font=self.F(12, bold=True), fg=FG, bg=SURFACE, anchor="w")
        self.l_car.pack(side="left", fill="x")
        det = tk.Frame(card, bg=SURFACE)
        det.pack(fill="x", pady=(self.P(8), 0))
        self.car_vals = {}
        for i, key in enumerate(["d_drive", "d_power", "d_engine", "d_rev", "d_id"]):
            f, v = self._stat(det, self.t(key), width=9 if key != "d_power" else 14)
            v.config(font=self.F(9, mono=False), fg=FG2)
            f.grid(row=0, column=i, sticky="w", padx=(0, self.P(14)))
            self.car_vals[key] = v
        self.l_carhint = tk.Label(card, text="", font=self.F(8), fg=WARN, bg=SURFACE, anchor="w", justify="left")
        self.l_carhint.pack(fill="x")

        # ---- live card
        compact = self.compact = bool(self.cfg.get("compact", False))
        self.l_speed = None
        if self.cfg.get("show_live", True) or compact:
            card, _ = self._card(body, self.t("sec_live"))
            row = tk.Frame(card, bg=SURFACE)
            row.pack(fill="x")
            sp = tk.Frame(row, bg=SURFACE)
            sp.pack(side="left")
            self.l_speed = tk.Label(sp, text="0", font=self.F(30, bold=True, mono=True), fg=FG, bg=SURFACE,
                                    width=3, anchor="e")
            self.l_speed.pack(side="left")
            tk.Label(sp, text=self.unit("speed")[0], font=self.F(9), fg=DIM, bg=SURFACE).pack(
                side="left", anchor="s", pady=(0, self.P(9)), padx=(self.P(4), 0))
            gb = tk.Frame(row, bg=SURFACE)
            gb.pack(side="left", padx=self.P(14))
            tk.Label(gb, text=self.t("l_gear"), font=self.F(7), fg=DIM, bg=SURFACE).pack()
            gbox = tk.Frame(gb, bg=SURFACE2, highlightthickness=1, highlightbackground=LINE)
            gbox.pack()
            self.l_gear = tk.Label(gbox, text="N", font=self.F(20, bold=True, mono=True), fg=ACCENT,
                                   bg=SURFACE2, width=2)
            self.l_gear.pack(padx=self.P(4))

            # pedals (throttle + brake, vertical) with a small steering indicator below - right of the stats
            ped = tk.Frame(row, bg=SURFACE)
            ped.pack(side="right", padx=(self.P(8), 0))
            bw, bh = self.P(16), self.P(40)
            self.pedals = {}
            for col, (key, label, color) in enumerate([("throttle", self.t("l_thr_s"), GOOD),
                                                       ("brake", self.t("l_brk_s"), BAD)]):
                tk.Label(ped, text=label, font=self.F(7), fg=DIM, bg=SURFACE).grid(row=0, column=col,
                                                                                padx=self.P(4))
                cv = tk.Canvas(ped, width=bw, height=bh, bg=SURFACE2, highlightthickness=0)
                cv.grid(row=1, column=col, padx=self.P(4))
                rect = cv.create_rectangle(0, bh, bw, bh, fill=color, width=0)
                val = tk.Label(ped, text="0%", font=self.F(8, mono=True), fg=DIM, bg=SURFACE, width=4)
                val.grid(row=2, column=col)
                self.pedals[key] = (cv, rect, val, color)
            sw, sh = self.P(52), self.P(6)
            self.steer_cv = tk.Canvas(ped, width=sw, height=sh, bg=SURFACE2, highlightthickness=0)
            self.steer_cv.grid(row=3, column=0, columnspan=2, pady=(self.P(3), 0))
            self.steer_cv.create_line(sw // 2, 0, sw // 2, sh, fill=DIM)
            self.steer_rect = self.steer_cv.create_rectangle(sw // 2, 0, sw // 2, sh, fill=ACCENT, width=0)
            self.steer_size = (sw, sh)
            tk.Label(ped, text=self.t("l_steer"), font=self.F(6), fg=DIM, bg=SURFACE).grid(
                row=4, column=0, columnspan=2)

            grid = tk.Frame(row, bg=SURFACE)
            grid.pack(side="left", fill="x", expand=True)
            self.live_vals = {}
            stats = [("rpm", self.t("l_rpm")), ("w", f"{self.t('l_power')} ({self.unit('power')[0]})"),
                     ("nm", f"{self.t('l_torque')} ({self.unit('torque')[0]})"),
                     ("psi", f"{self.t('l_boost')} ({self.unit('boost')[0]})"),
                     ("g", self.t("l_g")), ("slip", self.t("l_slip"))]
            if compact:
                stats = stats[:1]   # RPM only
            for i, (key, label) in enumerate(stats):
                f, v = self._stat(grid, label, width=6)
                r, c = divmod(i, 3)
                f.grid(row=r, column=c, sticky="w", padx=(0, self.P(8)), pady=(0, self.P(2)))
                self.live_vals[key] = v
            self.shift = tk.Canvas(card, height=self.P(6), bg=SURFACE, highlightthickness=0)
            self.shift.pack(fill="x", pady=(self.P(8), 0))

        # ---- status banner
        st = tk.Frame(body, bg=SURFACE, highlightthickness=1, highlightbackground=LINE)
        st.pack(fill="x", pady=(self.P(10), 0))
        self.st_bar = tk.Frame(st, bg=WARN, width=self.P(5))
        self.st_bar.pack(side="left", fill="y")
        stx = tk.Frame(st, bg=SURFACE, padx=self.P(11), pady=self.P(7))
        stx.pack(side="left", fill="x", expand=True)
        self.l_status = tk.Label(stx, text="", font=self.F(11, bold=True), fg=WARN, bg=SURFACE, anchor="w")
        self.l_status.pack(fill="x")
        self.l_status_h = None
        if not compact:
            self.l_status_h = tk.Label(stx, text="", font=self.F(8), fg=FG2, bg=SURFACE, anchor="w",
                                       justify="left", wraplength=self.P(320))
            self.l_status_h.pack(fill="x")
        runbox = tk.Frame(st, bg=SURFACE, padx=self.P(12))
        runbox.pack(side="right")
        f, self.l_elapsed = self._stat(runbox, self.t("elapsed"), width=8, big=True)
        f.grid(row=0, column=0, padx=(0, self.P(10)))
        self.l_dist = None
        if not compact:
            f, self.l_dist = self._stat(runbox, self.t("distance"), width=8, big=True)
            f.grid(row=0, column=1)

        # ---- results card
        card, head = self._card(body, self.t("sec_results"))
        if not compact:
            leg = tk.Frame(head, bg=BG)
            leg.pack(side="right")
            for color, key in ((PURPLE, "legend_pb"), (GOOD, "legend_best")):
                tk.Label(leg, text="■", font=self.F(8), fg=color, bg=BG).pack(side="left")
                tk.Label(leg, text=self.t(key), font=self.F(7), fg=DIM, bg=BG).pack(
                    side="left", padx=(self.P(2), self.P(10)))
        if compact:
            cols = ["cur", "trap", "best"]
        else:
            cols = ["cur"]
            if self.cfg.get("show_trap", True):
                cols.append("trap")
            if self.cfg.get("show_delta", True):
                cols.append("delta")
            if self.cfg.get("show_last", True):
                cols.append("last")
            cols.append("best")
            if self.cfg.get("show_trap", True):
                cols.append("btrap")
        self.cols = cols
        heads = {"cur": "col_cur", "trap": "col_trap", "delta": "col_delta", "last": "col_last",
                 "best": "col_best", "btrap": "col_btrap"}
        tbl = tk.Frame(card, bg=SURFACE)
        tbl.pack(fill="x")
        tbl.grid_columnconfigure(0, weight=1)
        tk.Label(tbl, text="", bg=SURFACE).grid(row=0, column=0)
        for c, col in enumerate(cols, start=1):
            tk.Label(tbl, text=self.t(heads[col]), font=self.F(8, bold=True), fg=DIM, bg=SURFACE,
                     anchor="e").grid(row=0, column=c, sticky="e", padx=(self.P(10), self.P(4)))
        self.rows = {}
        eng = self.engine
        int_keys = list(eng.interval_keys)
        dist_ids = [d for d, _ in eng.distances]
        if compact:
            # essentials: first standing-start interval (0-100 km/h / 0-60 mph), 1/8 and 1/4 mile
            int_keys = [k for (a, b), k in zip(eng.intervals, eng.interval_keys) if a == 0][:1]
            dist_ids = [d for d in dist_ids if d in ("1/8mi", "1/4mi")] or dist_ids[:1]
        r = 1
        if int_keys:
            r = self._section(tbl, r, self.t("sec_accel"), self.t("sec_accel_u"))
            for k in int_keys:
                r = self._row(tbl, r, k, k, has_trap=False)
        if dist_ids:
            r = self._section(tbl, r, self.t("sec_dist"), self.t("sec_dist_u", unit=self.unit("speed")[0]))
            for d in dist_ids:
                r = self._row(tbl, r, d, dist_label(d, self.lang), has_trap=True)

        # ---- peaks
        self.peak_vals = None
        if self.cfg.get("show_peaks", True) and not compact:
            card, _ = self._card(body, self.t("sec_peaks"))
            self.peak_vals = {}
            for i, (key, label) in enumerate([("kmh", "p_top"), ("g", "p_g"), ("w", "p_power"),
                                              ("nm", "p_torque"), ("psi", "p_boost")]):
                f, v = self._stat(card, self.t(label), width=10)
                f.grid(row=0, column=i, sticky="w", padx=(0, self.P(12)))
                self.peak_vals[key] = v

        # ---- footer: hotkey hint + compact-mode button (bottom right)
        foot = tk.Frame(body, bg=BG)
        foot.pack(fill="x", pady=(self.P(10), self.P(10)))
        self.b_compact = tk.Label(foot, text=self.t("b_full" if compact else "b_compact"),
                                  font=self.F(9, bold=True), fg=ACCENT, bg=SURFACE2, cursor="hand2",
                                  padx=self.P(12), pady=self.P(5), highlightthickness=1,
                                  highlightbackground=ACCENT)
        self.b_compact.pack(side="right")
        self.b_compact.bind("<Enter>", lambda e: self.b_compact.config(fg=BG, bg=ACCENT))
        self.b_compact.bind("<Leave>", lambda e: self.b_compact.config(fg=ACCENT, bg=SURFACE2))
        self.b_compact.bind("<Button-1>", lambda e: self.toggle_compact())
        self.l_hint = tk.Label(foot, text="", font=self.F(7), fg=DIM, bg=BG, anchor="w", justify="left",
                               wraplength=self.P(300 if compact else 360))
        self.l_hint.pack(side="left", fill="x", expand=True)
        self.update_hint()

        # dragging + context menu
        for w in self._all_children(root):
            if w is self.b_settings or w is self.b_compact:
                continue
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<ButtonRelease-1>", self._drag_end)
            w.bind("<Button-3>", self._menu)
        self.menu = tk.Menu(root, tearoff=0, bg=SURFACE, fg=FG, activebackground=ACCENT,
                            activeforeground=BG, font=self.F(9))
        self.menu.add_command(label=self.t("m_rename"), command=self._rename_car)
        self.menu.add_command(label=self.t("m_reset"), command=self.engine.reset_run)
        self.menu.add_command(label=self.t("m_clear"), command=self._clear_bests)
        self.menu.add_command(label=self.t("m_reset_all"), command=self._reset_all_from_menu)
        self.menu.add_separator()
        self.menu.add_command(label=self.t("m_settings"), command=self.open_settings)
        self.menu.add_command(label=self.t("m_hide"), command=self.hide)
        self.menu.add_command(label=self.t("m_quit"), command=self.quit)

    def update_hint(self):
        hk = self.cfg["hotkeys"]
        failed = getattr(self.hotkeys, "failed", []) if self.hotkeys else []
        if failed:
            names = ", ".join(hotkey_label(hk.get(n), self.lang) for n in failed)
            self.l_hint.config(text=self.t("hk_failed", k=names), fg=WARN)
        else:
            key = "hint_compact" if getattr(self, "compact", False) else "hint"
            text = self.t(key, t=hotkey_label(hk.get("toggle"), self.lang),
                          r=hotkey_label(hk.get("reset"), self.lang),
                          a=hotkey_label(hk.get("reset_all"), self.lang),
                          s=hotkey_label(hk.get("settings"), self.lang))
            # keep "key + description" together when the line wraps (non-breaking spaces inside each pair)
            pairs = [p.strip().replace(" ", " ") for p in text.split("     ") if p.strip()]
            self.l_hint.config(text="    ".join(pairs), fg=DIM)

    # ---- reset everything (hotkey must be pressed twice within 3 s)
    CONFIRM_SECONDS = 3.0

    def request_reset_all(self):
        import time
        now = time.monotonic()
        if now < getattr(self, "_reset_armed_until", 0):
            self._reset_armed_until = 0
            self.engine.reset_all_current_car()
        else:
            self._reset_armed_until = now + self.CONFIRM_SECONDS
            if not self.visible:
                self.show()   # the warning must be visible

    def reset_all_armed(self):
        import time
        return time.monotonic() < getattr(self, "_reset_armed_until", 0)

    def _reset_all_from_menu(self):
        from tkinter import messagebox
        car = self.engine.snapshot()["car"]
        name = (car.get("name") or self.t("unknown_car", id=car["ordinal"])) if car else "—"
        if messagebox.askyesno(self.t("m_reset_all").rstrip(" …"), self.t("reset_all_q", car=name),
                               icon="warning", parent=self.root):
            self.engine.reset_all_current_car()

    def toggle_compact(self):
        self.cfg["compact"] = not self.cfg.get("compact", False)
        save_json(CONFIG_FILE, self.cfg)
        self.build()
        self._apply_exstyle()
        if self.visible:
            self.show()

    def _all_children(self, w):
        out = [w]
        for c in w.winfo_children():
            out.extend(self._all_children(c))
        return out

    def _section(self, tbl, r, text, unit_text):
        tk = self.tk
        f = tk.Frame(tbl, bg=SURFACE)
        f.grid(row=r, column=0, columnspan=len(self.cols) + 1, sticky="ew", pady=(self.P(8), self.P(3)))
        tk.Label(f, text=text, font=self.F(9, bold=True), fg=ACCENT, bg=SURFACE).pack(side="left")
        tk.Label(f, text="  " + unit_text, font=self.F(7), fg=DIM, bg=SURFACE).pack(side="left")
        tk.Frame(f, bg=LINE, height=1).pack(side="left", fill="x", expand=True, padx=(self.P(8), 0))
        return r + 1

    def _row(self, tbl, r, key, label, has_trap):
        tk = self.tk
        bg = ROW_ALT if r % 2 else SURFACE
        tk.Label(tbl, text=label, font=self.F(9), fg=FG, bg=bg, anchor="w",
                 padx=self.P(5), pady=self.P(1)).grid(row=r, column=0, sticky="ew")
        cells = {}
        for c, col in enumerate(self.cols, start=1):
            blank = (not has_trap) and col in ("trap", "btrap")
            lbl = tk.Label(tbl, text="" if blank else "—", font=self.F(10, mono=True), fg=DIM, bg=bg,
                           anchor="e", width=7)
            lbl.grid(row=r, column=c, sticky="ew", ipadx=self.P(4), padx=(self.P(6), 0))
            cells[col] = lbl
        self.rows[key] = (cells, has_trap)
        return r + 1

    # ---- window behaviour
    def _setup_win32(self):
        try:
            import ctypes
            user32 = ctypes.windll.user32
            self.hwnd = user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            self._apply_exstyle()
        except Exception as e:
            print(f"[Warning] could not set window style: {e}")

    def _apply_exstyle(self):
        if not self.hwnd:
            return
        import ctypes
        user32 = ctypes.windll.user32
        GWL_EXSTYLE = -20
        WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE, WS_EX_TOPMOST = 0x80, 0x08000000, 0x8
        WS_EX_TRANSPARENT, WS_EX_LAYERED = 0x20, 0x80000
        user32.GetWindowLongW.restype = ctypes.c_long
        style = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        style |= WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_LAYERED
        if self.cfg.get("click_through"):
            style |= WS_EX_TRANSPARENT
        else:
            style &= ~WS_EX_TRANSPARENT
        user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, style)

    def show(self):
        self.visible = True
        if self.hwnd:
            import ctypes
            ctypes.windll.user32.ShowWindow(self.hwnd, 4)  # SW_SHOWNOACTIVATE
            self._keep_topmost()
        else:
            self.root.deiconify()

    def hide(self):
        self.visible = False
        if self.hwnd:
            import ctypes
            ctypes.windll.user32.ShowWindow(self.hwnd, 0)
        else:
            self.root.withdraw()

    def _keep_topmost(self):
        if self.hwnd:
            import ctypes
            ctypes.windll.user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10)

    def quit(self):
        self.root.destroy()

    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _drag_end(self, _e):
        self.cfg["window_x"], self.cfg["window_y"] = self.root.winfo_x(), self.root.winfo_y()
        save_json(CONFIG_FILE, self.cfg)

    def _menu(self, e):
        self.menu.tk_popup(e.x_root, e.y_root)

    def _rename_car(self):
        from tkinter import simpledialog
        car = self.engine.snapshot()["car"]
        if not car:
            return
        name = simpledialog.askstring(self.t("rename_title"),
                                      self.t("rename_prompt", id=car["ordinal"], cls=car["cls"], pi=car["pi"]),
                                      initialvalue=car.get("name") or "", parent=self.root)
        if name and name.strip():
            self.engine.set_car_name(name.strip())

    def _clear_bests(self):
        from tkinter import messagebox
        car = self.engine.snapshot()["car"]
        if not car:
            return
        name = car.get("name") or self.t("unknown_car", id=car["ordinal"])
        if messagebox.askyesno(self.t("clear_title"), self.t("clear_q", car=f"{name} ({car['cls']} {car['pi']})"),
                               parent=self.root):
            self.engine.clear_bests_current_car()

    def open_settings(self):
        if self.settings_win and self.settings_win.alive():
            self.settings_win.focus()
            return
        self.settings_win = SettingsWindow(self)

    def apply_settings(self, new_cfg):
        old = copy.deepcopy(self.cfg)
        self.cfg.update(new_cfg)
        save_json(CONFIG_FILE, self.cfg)
        spd = self.cfg["units"]["speed"]
        if (old["units"]["speed"] != spd or old["distances"] != self.cfg["distances"]
                or old[f"speed_intervals_{spd}"] != self.cfg[f"speed_intervals_{spd}"]):
            self.engine.reconfigure(self.cfg[f"speed_intervals_{spd}"], self.cfg["distances"], spd)
        if int(old["udp_port"]) != int(self.cfg["udp_port"]):
            self.udp.start(int(self.cfg["udp_port"]))
        self.apply_hotkeys()
        self.build()
        self._apply_exstyle()
        if self.visible:
            self.show()

    def apply_hotkeys(self):
        if self.hotkeys:
            self.hotkeys.set(self.cfg["hotkeys"])
            self.root.after(300, self.update_hint)

    def play(self, event):
        if self.cfg.get("sound_enabled"):
            play_sound(event, self.cfg.get("sound_style", "chime"), self.cfg.get("sound_volume", "medium"))

    # ---- update loop
    def _tick(self):
        try:
            while True:
                cmd = self.hk_queue.get_nowait()
                if cmd == "toggle":
                    self.hide() if self.visible else self.show()
                elif cmd == "show":
                    self.show()
                elif cmd == "reset":
                    self.engine.reset_run()
                elif cmd == "reset_all":
                    self.request_reset_all()
                elif cmd == "settings":
                    self.open_settings()
                elif cmd == "datafolder":
                    open_data_folder()
                elif cmd == "quit":
                    self.quit()
                    return
        except queue.Empty:
            pass
        snap = self.engine.snapshot()
        seen = (snap["best_events"], snap["ready_events"])
        if self._seen is not None:
            if seen[0] > self._seen[0] and self.cfg.get("sound_on_pb", True):
                self.play("pb")
            elif seen[1] > self._seen[1] and self.cfg.get("sound_on_ready", False):
                self.play("ready")
        self._seen = seen
        if self.visible:
            self._tick_n += 1
            try:
                self._render(snap)
            except self.tk.TclError:
                pass
            except Exception as e:   # never let one bad frame stop the update loop
                if not getattr(self, "_render_err_shown", False):
                    self._render_err_shown = True
                    print(f"[Error] display update failed: {e!r}")
            if self._tick_n % 20 == 0:
                self._keep_topmost()
        self.root.after(50, self._tick)

    def _render(self, s):
        port = self.cfg["udp_port"]
        if self.udp and self.udp.error:
            self.l_conn.config(fg=BAD, text="● " + self.t("conn_port", port=port))
        elif s["packets"] == 0:
            self.l_conn.config(fg=BAD, text="● " + self.t("conn_none"))
        elif s["age"] is not None and s["age"] > 1.0:
            self.l_conn.config(fg=WARN, text="● " + self.t("conn_stale"))
        elif s["paused"]:
            self.l_conn.config(fg=WARN, text="● " + self.t("conn_paused"))
        else:
            self.l_conn.config(fg=GOOD, text="● " + self.t("conn_live"))

        # car
        car = s["car"]
        cv = self.car_vals
        if car:
            self.l_badge.config(text=f"{car['cls']} {car['pi']}", bg=CLASS_COLORS.get(car["cls"], DIM))
            self.l_car.config(text=car.get("name") or self.t("unknown_car", id=car["ordinal"]),
                              fg=FG if car.get("name") else WARN)
            cv["d_drive"].config(text=car["drive"])
            if s["car_peak_w"]:
                cv["d_power"].config(text=f"{self.conv('power', s['car_peak_w']):.0f} {self.unit('power')[0]}", fg=FG2)
            else:
                cv["d_power"].config(text=self.t("power_unknown"), fg=DIM)
            cv["d_engine"].config(text=f"{car['cyl']} {self.t('cyl')}")
            cv["d_rev"].config(text=f"{car['max_rpm']:.0f} {self.t('rpm')}")
            cv["d_id"].config(text=str(car["ordinal"]))
            self.l_carhint.config(text="" if car.get("name") else self.t("rename_hint"))
            self.l_carhint.pack_configure(pady=(self.P(6), 0) if not car.get("name") else 0)
        else:
            self.l_badge.config(text="—", bg=DIM)
            self.l_car.config(text=self.t("no_car"), fg=FG2)
            for v in cv.values():
                v.config(text="—")
            self.l_carhint.config(text="")

        # live
        lv = s["live"]
        if lv and self.l_speed is not None:
            self.l_speed.config(text=f"{self.conv('speed', lv['ms']):.0f}")
            g = lv["gear"]
            self.l_gear.config(text="R" if g == 0 else ("N" if g >= 11 else str(g)))
            v = self.live_vals
            b = self.conv("boost", lv["psi"])
            texts = {
                "rpm": (f"{lv['rpm']:.0f}", FG),
                "w": (f"{self.conv('power', lv['w']):.0f}", FG),
                "nm": (f"{self.conv('torque', lv['nm']):.0f}", FG),
                "psi": (f"{b:+.2f}" if self.cfg["units"]["boost"] == "bar" else f"{b:+.1f}", FG),
                "g": (f"{lv['g']:+.2f}", FG),
                "slip": (f"{lv['slip']:.2f}", BAD if lv["slip"] > 1.0 else (WARN if lv["slip"] > 0.3 else FG)),
            }
            for key, lbl in v.items():
                lbl.config(text=texts[key][0], fg=texts[key][1])
            for key, (cv, rect, val, color) in self.pedals.items():
                pct = max(0.0, min(100.0, lv[key]))
                h = int(cv["height"])
                cv.coords(rect, 0, h - h * pct / 100.0, int(cv["width"]), h)
                val.config(text=f"{pct:.0f}%", fg=color if pct >= 1 else DIM)
            sw, sh = self.steer_size
            st = lv.get("steer", 0.0)
            cx = sw / 2
            self.steer_cv.coords(self.steer_rect, min(cx, cx + st * cx), 0, max(cx, cx + st * cx), sh)
            self._draw_shift(lv)

        # status
        state = s["state"]
        col = {"bereit": GOOD, "läuft": ACCENT, "fertig": BLUE, "abgebrochen": BAD}.get(state, WARN)
        key, kw = s["status"]
        if state == "warte" and s["packets"] and key in ("st_wait_data", "st_newcar"):
            key, kw = "st_stop", {}
        kw = dict(kw)
        kw.setdefault("port", port)
        if self.reset_all_armed():
            key, col = "st_confirm_all", BAD
            kw["a"] = hotkey_label(self.cfg["hotkeys"].get("reset_all"), self.lang)
        self.l_status.config(text=self.t(key, **kw), fg=col)
        if self.l_status_h is not None:
            self.l_status_h.config(text=self.t(key + "_h", **kw))
        self.st_bar.config(bg=col)
        if state in ("läuft", "fertig"):
            self.l_elapsed.config(text=f"{s['run_elapsed']:.2f} s", fg=FG)
            if self.l_dist is not None:
                self.l_dist.config(text=f"{self.conv('dist', s['run_dist']):.0f} {self.unit('dist')[0]}", fg=FG)
        else:
            self.l_elapsed.config(text="—", fg=DIM)
            if self.l_dist is not None:
                self.l_dist.config(text="—", fg=DIM)

        # results
        last_t = s["last"].get("times", {}) if s["last"] else {}
        best_t, best_tr = s["best"]["times"], s["best"]["traps"]
        for key, (cells, has_trap) in self.rows.items():
            cur = s["cur"].get(key)
            is_pb = key in s["new_best"]
            cur_col = PURPLE if is_pb else FG
            cells["cur"].config(text=fmt_t(cur), fg=cur_col if cur is not None else DIM)
            if "last" in cells:
                cells["last"].config(text=fmt_t(last_t.get(key)), fg=FG2 if last_t.get(key) is not None else DIM)
            cells["best"].config(text=fmt_t(best_t.get(key)), fg=GOOD if best_t.get(key) is not None else DIM)
            if "delta" in cells:
                if cur is None:
                    cells["delta"].config(text="—", fg=DIM)
                else:
                    d = s["cur_delta"].get(key)
                    if d is None:
                        cells["delta"].config(text=self.t("pb"), fg=PURPLE)
                    else:
                        cells["delta"].config(text=f"{d:+.3f}", fg=PURPLE if d < 0 else BAD)
            if has_trap and "trap" in cells:
                tr_ = self.speed_disp(s["cur_trap"].get(key))
                cells["trap"].config(text=f"{tr_:.1f}" if tr_ is not None else "—",
                                     fg=cur_col if tr_ is not None else DIM)
            if has_trap and "btrap" in cells:
                btr = self.speed_disp(best_tr.get(key))
                cells["btrap"].config(text=f"{btr:.1f}" if btr is not None else "—",
                                      fg=GOOD if btr is not None else DIM)

        # peaks
        if self.peak_vals:
            pk = s["peak"]
            pv = self.peak_vals
            if pk["kmh"] > 0:
                pv["kmh"].config(text=f"{self.speed_disp(pk['kmh']):.1f} {self.unit('speed')[0]}", fg=FG)
                pv["g"].config(text=f"{pk['g']:.2f} g", fg=FG)
                pv["w"].config(text=f"{self.conv('power', pk['w']):.0f} {self.unit('power')[0]}", fg=FG)
                pv["nm"].config(text=f"{self.conv('torque', pk['nm']):.0f} {self.unit('torque')[0]}", fg=FG)
                b = self.conv("boost", pk["psi"])
                pv["psi"].config(text=f"{b:+.2f} {self.unit('boost')[0]}", fg=FG)
            else:
                for v in pv.values():
                    v.config(text="—", fg=DIM)

    def _draw_shift(self, lv):
        c = self.shift
        w = c.winfo_width()
        h = self.P(6)
        n = 24
        gap = self.P(2)
        seg = (w - gap * (n - 1)) / n
        frac = min(1.0, lv["rpm"] / lv["max_rpm"]) if lv["max_rpm"] > 0 else 0
        lit = round(frac * n)
        blink_off = frac > 0.97 and (self._tick_n // 3) % 2 == 0
        c.delete("all")
        for i in range(n):
            x0 = i * (seg + gap)
            if i < lit and not blink_off:
                pos = i / n
                col = GOOD if pos < 0.7 else (WARN if pos < 0.88 else BAD)
            else:
                col = SURFACE2
            c.create_rectangle(x0, 0, x0 + seg, h, fill=col, width=0)

    def run(self):
        self.root.mainloop()


# =========================================================================== Settings window

class SettingsWindow:
    PAGES = ["general", "display", "units", "measure", "sound", "keys", "conn"]

    def __init__(self, ov):
        import tkinter as tk
        self.tk, self.ov = tk, ov
        self.cfg = copy.deepcopy(ov.cfg)
        self.lang = self.cfg["language"]
        self.capturing = None
        self.page = "general"
        if ov.hotkeys:
            ov.hotkeys.set({})   # suspend global hotkeys so keys can be captured

        w = self.win = tk.Toplevel(ov.root)
        w.configure(bg=BG)
        w.resizable(False, False)
        w.attributes("-topmost", True)
        w.protocol("WM_DELETE_WINDOW", self.cancel)
        w.bind("<KeyPress>", self._on_key)
        self._build()
        w.update_idletasks()
        x = ov.root.winfo_x() + ov.root.winfo_width() + 12
        if x + w.winfo_width() > w.winfo_screenwidth():
            x = max(0, ov.root.winfo_x() - w.winfo_width() - 12)
        w.geometry(f"+{x}+{max(0, ov.root.winfo_y())}")
        self.focus()

    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except self.tk.TclError:
            return False

    def focus(self):
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def t(self, key, **kw):
        return tr(self.lang, key, **kw)

    # ---- widget helpers
    def _button(self, parent, text, cmd, primary=False, small=False):
        return self.tk.Button(parent, text=text, command=cmd, font=(UI, 8 if small else 9, "bold") if primary else (UI_SB, 9 if small else 10),
                              fg=BG if primary else FG, bg=ACCENT if primary else SURFACE2,
                              activebackground=FG if primary else LINE, activeforeground=BG if primary else FG,
                              relief="flat", bd=0, padx=10 if small else 16, pady=3 if small else 6,
                              cursor="hand2")

    def _entry(self, parent, value, width):
        e = self.tk.Entry(parent, font=(MONO, 10, "bold"), fg=FG, bg=SURFACE2, insertbackground=FG, relief="flat",
                          highlightthickness=1, highlightbackground=LINE, highlightcolor=ACCENT, width=width)
        e.insert(0, value)
        return e

    def _seg(self, parent, var, options):
        """Segmented button group bound to a Tk variable."""
        f = self.tk.Frame(parent, bg=SURFACE)
        for value, text in options:
            b = self.tk.Radiobutton(f, text=text, variable=var, value=value, font=(UI_SB, 9), fg=FG, bg=SURFACE2,
                                    selectcolor=ACCENT, activebackground=LINE, activeforeground=FG,
                                    highlightthickness=0, bd=0, indicatoron=False, padx=9, pady=4,
                                    offrelief="flat", relief="flat", cursor="hand2")
            b.pack(side="left", padx=(0, 2))

            def upd(*_a, b=b, value=value):
                try:
                    b.config(fg=BG if var.get() == value else FG)
                except self.tk.TclError:
                    pass
            var.trace_add("write", upd)
            upd()
        return f

    def _switch(self, parent, key):
        var = self.tk.BooleanVar(value=bool(self.cfg.get(key)))
        self.vars[key] = var
        return self._seg(parent, var, [(True, "On" if self.lang == "en" else "An"),
                                       (False, "Off" if self.lang == "en" else "Aus")])

    def _option(self, page, title, desc):
        """One settings row: title + description on the left, control area on the right."""
        tk = self.tk
        row = tk.Frame(page, bg=SURFACE, padx=14, pady=10)
        row.pack(fill="x", pady=(0, 1))
        left = tk.Frame(row, bg=SURFACE)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=title, font=(UI, 9, "bold"), fg=FG, bg=SURFACE, anchor="w").pack(fill="x")
        if desc:
            tk.Label(left, text=desc, font=(UI_SB, 9), fg=DIM, bg=SURFACE, anchor="w", justify="left",
                     wraplength=300).pack(fill="x")
        right = tk.Frame(row, bg=SURFACE)
        right.pack(side="right", padx=(16, 0))
        return right

    # ---- layout
    def _build(self):
        tk = self.tk
        w = self.win
        for child in w.winfo_children():
            child.destroy()
        w.title(f"{self.t('s_title')} – {APP_NAME}")
        self.vars = {}
        tk.Frame(w, bg=ACCENT, height=3).pack(fill="x")
        main = tk.Frame(w, bg=BG)
        main.pack(fill="both", expand=True)

        # sidebar
        side = tk.Frame(main, bg=HEADER, width=200)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text=APP_NAME, font=(UI, 11, "bold"), fg=FG, bg=HEADER, anchor="w").pack(
            fill="x", padx=18, pady=(18, 0))
        tk.Label(side, text=self.t("s_title"), font=(UI_SB, 9), fg=DIM, bg=HEADER, anchor="w").pack(
            fill="x", padx=18, pady=(0, 16))
        tk.Label(side, text=f"Version {VERSION}", font=(UI_SB, 9), fg=DIM, bg=HEADER, anchor="w").pack(
            side="bottom", fill="x", padx=18, pady=(0, 14))
        self.nav = {}
        icons = {"general": "◧", "display": "▤", "units": "⇄", "measure": "⏱", "sound": "♪", "keys": "⌨",
                 "conn": "⇅"}
        for p in self.PAGES:
            row = tk.Frame(side, bg=HEADER, cursor="hand2")
            row.pack(fill="x")
            bar = tk.Frame(row, bg=HEADER, width=3)
            bar.pack(side="left", fill="y")
            lbl = tk.Label(row, text=f"{icons[p]}   {self.t('nav_' + p)}", font=(UI_SB, 10), fg=FG2, bg=HEADER,
                           anchor="w", padx=15, pady=8)
            lbl.pack(side="left", fill="x", expand=True)
            for wdg in (row, lbl):
                wdg.bind("<Button-1>", lambda e, p=p: self.show_page(p))
            self.nav[p] = (row, bar, lbl)

        # content
        right = tk.Frame(main, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(right, bg=BG, padx=24, pady=18, width=700, height=610)
        self.content.pack(fill="both", expand=True)
        self.content.pack_propagate(False)
        self.pages = {}
        for p in self.PAGES:
            frame = tk.Frame(self.content, bg=BG)
            getattr(self, f"_page_{p}")(frame)
            self.pages[p] = frame

        # bottom bar
        tk.Frame(right, bg=LINE, height=1).pack(fill="x")
        bottom = tk.Frame(right, bg=BG, padx=24, pady=12)
        bottom.pack(fill="x")
        self._button(bottom, self.t("b_defaults"), self._defaults).pack(side="left")
        self._button(bottom, self.t("b_save"), self.save, primary=True).pack(side="right")
        self._button(bottom, self.t("b_cancel"), self.cancel).pack(side="right", padx=8)
        tk.Label(bottom, text=self.t("s_sub"), font=(UI_SB, 9), fg=DIM, bg=BG).pack(side="right", padx=12)
        self.show_page(self.page)

    def show_page(self, p):
        self.page = p
        for name, frame in self.pages.items():
            frame.pack_forget()
        self.pages[p].pack(fill="both", expand=True)
        for name, (row, bar, lbl) in self.nav.items():
            active = name == p
            bg = SURFACE if active else HEADER
            row.config(bg=bg)
            lbl.config(bg=bg, fg=FG if active else FG2, font=(UI, 10, "bold") if active else (UI_SB, 10))
            bar.config(bg=ACCENT if active else HEADER)

    def _page_head(self, page, key):
        tk = self.tk
        tk.Label(page, text=self.t(key), font=(UI, 15, "bold"), fg=FG, bg=BG, anchor="w").pack(fill="x")
        tk.Label(page, text=self.t(key + "_d"), font=(UI_SB, 9), fg=DIM, bg=BG, anchor="w").pack(fill="x", pady=(0, 14))

    # ---- pages
    def _page_general(self, page):
        tk = self.tk
        self._page_head(page, "pg_general")
        self.v_lang = tk.StringVar(value=self.lang)
        self._seg(self._option(page, self.t("o_lang"), self.t("o_lang_d")), self.v_lang,
                  [("en", "English"), ("de", "Deutsch")]).pack()
        self.v_lang.trace_add("write", lambda *_: self.win.after(10, self._switch_lang))
        sizes = [90, 100, 115, 130, 150]
        self.v_scale = tk.IntVar(value=min(sizes, key=lambda x: abs(x - float(self.cfg["scale"]) * 100)))
        self._seg(self._option(page, self.t("o_scale"), self.t("o_scale_d")), self.v_scale,
                  [(x, f"{x}%") for x in sizes]).pack()
        alphas = [70, 80, 90, 100]
        self.v_alpha = tk.IntVar(value=min(alphas, key=lambda x: abs(x - float(self.cfg["alpha"]) * 100)))
        self._seg(self._option(page, self.t("o_alpha"), self.t("o_alpha_d")), self.v_alpha,
                  [(x, f"{x}%") for x in alphas]).pack()
        self._switch(self._option(page, self.t("o_visible"), self.t("o_visible_d")), "start_visible").pack()
        self._switch(self._option(page, self.t("o_click"), self.t("o_click_d")), "click_through").pack()
        ctrl = self._option(page, self.t("o_pos"), self.t("o_pos_d"))
        self._button(ctrl, self.t("b_resetpos"), self._reset_pos, small=True).pack(side="left", padx=(0, 6))
        self._button(ctrl, self.t("b_datafolder"), open_data_folder, small=True).pack(side="left")

    def _page_display(self, page):
        self._page_head(page, "pg_display")
        for key, t in [("compact", "o_compact"), ("show_live", "o_live"), ("show_trap", "o_trap"),
                       ("show_delta", "o_delta"),
                       ("show_last", "o_last"), ("show_peaks", "o_peaks")]:
            self._switch(self._option(page, self.t(t), self.t(t + "_d")), key).pack()

    def _page_units(self, page):
        tk = self.tk
        self._page_head(page, "pg_units")
        presets = tk.Frame(page, bg=BG)
        presets.pack(fill="x", pady=(0, 10))
        self._button(presets, self.t("u_default"), lambda: self._preset(None), small=True).pack(side="left")
        self._button(presets, self.t("u_metric"), lambda: self._preset("metric"), small=True).pack(side="left", padx=6)
        self._button(presets, self.t("u_imperial"), lambda: self._preset("imperial"), small=True).pack(side="left")
        self.v_units = {}
        for kind in ["speed", "dist", "power", "torque", "boost"]:
            var = tk.StringVar(value=self.cfg["units"][kind])
            self.v_units[kind] = var
            self._seg(self._option(page, self.t(f"u_{kind}"), self.t(f"u_{kind}_d")), var,
                      [(k, v[0]) for k, v in UNITS[kind].items()]).pack()
        self._speed_unit_shown = self.cfg["units"]["speed"]
        self.v_units["speed"].trace_add("write", lambda *_: self._speed_unit_changed())

    def _page_measure(self, page):
        tk = self.tk
        self._page_head(page, "pg_measure")
        row = tk.Frame(page, bg=SURFACE, padx=14, pady=10)
        row.pack(fill="x", pady=(0, 1))
        self.l_int = tk.Label(row, text=self.t("o_int", unit=UNITS["speed"][self._speed_unit_shown][0]),
                              font=(UI, 9, "bold"), fg=FG, bg=SURFACE, anchor="w")
        self.l_int.pack(fill="x")
        tk.Label(row, text=self.t("o_int_d"), font=(UI_SB, 9), fg=DIM, bg=SURFACE, anchor="w", justify="left",
                 wraplength=600).pack(fill="x", pady=(0, 6))
        self.e_int = self._entry(row, self._fmt_intervals(self.cfg[f"speed_intervals_{self._speed_unit_shown}"]), 70)
        self.e_int.pack(fill="x", ipady=3)
        row = tk.Frame(page, bg=SURFACE, padx=14, pady=10)
        row.pack(fill="x")
        tk.Label(row, text=self.t("o_dist"), font=(UI, 9, "bold"), fg=FG, bg=SURFACE, anchor="w").pack(fill="x")
        tk.Label(row, text=self.t("o_dist_d"), font=(UI_SB, 9), fg=DIM, bg=SURFACE, anchor="w").pack(fill="x", pady=(0, 6))
        grid = tk.Frame(row, bg=SURFACE)
        grid.pack(fill="x")
        self.v_dist = {}
        for i, (did, _m, de, en) in enumerate(DIST_PRESETS):
            var = tk.BooleanVar(value=did in self.cfg["distances"])
            self.v_dist[did] = var
            tk.Checkbutton(grid, text=de if self.lang == "de" else en, variable=var, font=(UI_SB, 9), fg=FG,
                           bg=SURFACE, selectcolor=SURFACE2, activebackground=SURFACE, activeforeground=FG,
                           highlightthickness=0, bd=0, anchor="w", width=12).grid(
                row=i // 4, column=i % 4, sticky="w", pady=2)
        tk.Frame(page, bg=BG, height=12).pack(fill="x")
        ctrl = self._option(page, self.t("o_del"), self.t("o_del_d"))
        self._button(ctrl, self.t("b_del_car"), self._delete_car_bests, small=True).pack(side="left", padx=(0, 6))
        self._button(ctrl, self.t("b_del_all"), self._delete_all_bests, small=True).pack(side="left")

    def _delete_car_bests(self):
        from tkinter import messagebox
        car = self.ov.engine.snapshot()["car"]
        if not car:
            return
        name = car.get("name") or self.t("unknown_car", id=car["ordinal"])
        if messagebox.askyesno(self.t("clear_title"), self.t("clear_q", car=f"{name} ({car['cls']} {car['pi']})"),
                               icon="warning", parent=self.win):
            self.ov.engine.clear_bests_current_car()

    def _delete_all_bests(self):
        from tkinter import messagebox
        if messagebox.askyesno(self.t("clear_title"), self.t("del_all_q"), icon="warning", parent=self.win):
            self.ov.engine.clear_all_bests()

    def _page_sound(self, page):
        tk = self.tk
        self._page_head(page, "pg_sound")
        self._switch(self._option(page, self.t("o_snd"), self.t("o_snd_d")), "sound_enabled").pack()
        self._switch(self._option(page, self.t("o_snd_pb"), self.t("o_snd_pb_d")), "sound_on_pb").pack()
        self._switch(self._option(page, self.t("o_snd_ready"), self.t("o_snd_ready_d")), "sound_on_ready").pack()
        self.v_style = tk.StringVar(value=self.cfg.get("sound_style", "chime"))
        self._seg(self._option(page, self.t("o_snd_style"), self.t("o_snd_style_d")), self.v_style,
                  [(s, self.t(f"snd_{s}")) for s in SOUND_STYLES]).pack()
        self.v_vol = tk.StringVar(value=self.cfg.get("sound_volume", "medium"))
        self._seg(self._option(page, self.t("o_snd_vol"), self.t("o_snd_vol_d")), self.v_vol,
                  [(v, self.t(f"vol_{v}")) for v in ("low", "medium", "high")]).pack()
        ctrl = self._option(page, self.t("b_test").replace("▶", "").strip(), self.t("o_test_d"))
        self._button(ctrl, self.t("b_test") + "  PB", lambda: play_sound("pb", self.v_style.get(), self.v_vol.get()),
                     small=True).pack(side="left", padx=(0, 6))
        self._button(ctrl, self.t("b_test") + "  Ready",
                     lambda: play_sound("ready", self.v_style.get(), self.v_vol.get()), small=True).pack(side="left")

    def _page_keys(self, page):
        tk = self.tk
        self._page_head(page, "pg_keys")
        self.hk_labels = {}
        for name, key in [("toggle", "k_toggle"), ("reset", "k_reset"), ("reset_all", "k_reset_all"),
                          ("settings", "k_settings")]:
            ctrl = self._option(page, self.t(key), self.t(key + "_d"))
            lab = tk.Label(ctrl, text=hotkey_label(self.cfg["hotkeys"].get(name), self.lang), font=(MONO, 10, "bold"),
                           fg=ACCENT, bg=SURFACE2, width=22, pady=4)
            lab.pack(side="left", padx=(0, 8))
            self.hk_labels[name] = lab
            self._button(ctrl, self.t("b_change"), lambda n=name: self._capture(n), small=True).pack(side="left")

    def _page_conn(self, page):
        tk = self.tk
        self._page_head(page, "pg_conn")
        ctrl = self._option(page, self.t("o_port"), self.t("o_port_d"))
        self.e_port = self._entry(ctrl, str(self.cfg["udp_port"]), 8)
        self.e_port.pack(ipady=3)
        n = self.ov.engine.snapshot()["packets"]
        ctrl = self._option(page, self.t("conn_state"), self.t("conn_state_d"))
        tk.Label(ctrl, text=self.t("conn_packets", n=n) if n else self.t("conn_nopackets"), font=(UI, 9, "bold"),
                 fg=GOOD if n else WARN, bg=SURFACE).pack()
        box = tk.Frame(page, bg=SURFACE, padx=14, pady=10, highlightthickness=1, highlightbackground=LINE)
        box.pack(fill="x", pady=(12, 0))
        tk.Label(box, text="ℹ  " + self.t("conn_help"), font=(UI_SB, 9), fg=FG2, bg=SURFACE, justify="left",
                 anchor="w", wraplength=600).pack(fill="x")

    # ---- helpers
    @staticmethod
    def _fmt_intervals(lst):
        return ", ".join(f"{a}-{b}" for a, b in lst)

    @staticmethod
    def _parse_intervals(text):
        pairs = re.findall(r"(\d+)\s*[-–]\s*(\d+)", text)
        out = []
        for a, b in pairs:
            a, b = int(a), int(b)
            if a >= b or b > 2000:
                return None
            out.append([a, b])
        return out if 0 < len(out) <= 14 else None

    def _collect(self):
        c = self.cfg
        c["language"] = self.v_lang.get()
        c["scale"] = self.v_scale.get() / 100
        c["alpha"] = self.v_alpha.get() / 100
        for k, v in self.vars.items():
            c[k] = bool(v.get())
        c["units"] = {k: v.get() for k, v in self.v_units.items()}
        c["distances"] = [d for d, v in self.v_dist.items() if v.get()]
        c["sound_style"] = self.v_style.get()
        c["sound_volume"] = self.v_vol.get()
        parsed = self._parse_intervals(self.e_int.get())
        if parsed:
            c[f"speed_intervals_{self._speed_unit_shown}"] = parsed
        try:
            c["udp_port"] = int(self.e_port.get())
        except ValueError:
            pass

    def _switch_lang(self):
        if self.v_lang.get() == self.lang:
            return
        self._collect()
        self.lang = self.cfg["language"]
        page = self.page
        self._build()
        self.show_page(page)

    def _speed_unit_changed(self):
        parsed = self._parse_intervals(self.e_int.get())
        if parsed:
            self.cfg[f"speed_intervals_{self._speed_unit_shown}"] = parsed
        self._speed_unit_shown = self.v_units["speed"].get()
        self.e_int.delete(0, "end")
        self.e_int.insert(0, self._fmt_intervals(self.cfg[f"speed_intervals_{self._speed_unit_shown}"]))
        self.l_int.config(text=self.t("o_int", unit=UNITS["speed"][self._speed_unit_shown][0]))

    def _preset(self, name):
        from fh_drag_overlay import DEFAULT_UNITS
        for k, v in (UNIT_PRESETS[name] if name else DEFAULT_UNITS).items():
            self.v_units[k].set(v)

    def _defaults(self):
        keep = {k: self.cfg[k] for k in ("window_x", "window_y", "language")}
        self.cfg = copy.deepcopy(DEFAULT_CONFIG)
        self.cfg.update(keep)
        page = self.page
        self._build()
        self.show_page(page)

    def _reset_pos(self):
        self.ov.root.geometry("+40+40")
        self.ov.cfg["window_x"] = self.ov.cfg["window_y"] = self.cfg["window_x"] = self.cfg["window_y"] = 40
        save_json(CONFIG_FILE, self.ov.cfg)

    def _capture(self, name):
        self.capturing = name
        self.hk_labels[name].config(text=self.t("press"), fg=WARN)
        self.win.focus_force()

    def _on_key(self, e):
        if not self.capturing:
            return
        name = self.capturing
        vk = e.keycode
        if vk in MODIFIER_VKS:
            return
        if vk == 0x1B:
            self.capturing = None
            self.hk_labels[name].config(text=hotkey_label(self.cfg["hotkeys"].get(name), self.lang), fg=ACCENT)
            return "break"
        import ctypes
        gks = ctypes.windll.user32.GetKeyState
        mods = 0
        if gks(0x10) & 0x8000:
            mods |= MOD_SHIFT
        if gks(0x11) & 0x8000:
            mods |= MOD_CONTROL
        if gks(0x12) & 0x8000:
            mods |= MOD_ALT
        self.cfg["hotkeys"][name] = {"vk": vk, "mods": mods, "key": vk_key_name(vk)}
        self.capturing = None
        self.hk_labels[name].config(text=hotkey_label(self.cfg["hotkeys"][name], self.lang), fg=ACCENT)
        return "break"

    # ---- close
    def save(self):
        from tkinter import messagebox
        ints = self._parse_intervals(self.e_int.get())
        if ints is None:
            self.show_page("measure")
            messagebox.showerror(self.t("err_title"), self.t("err_intervals"), parent=self.win)
            return
        try:
            port = int(self.e_port.get())
            if not 1024 <= port <= 65535:
                raise ValueError
        except ValueError:
            self.show_page("conn")
            messagebox.showerror(self.t("err_title"), self.t("err_port"), parent=self.win)
            return
        self._collect()
        self.cfg[f"speed_intervals_{self.cfg['units']['speed']}"] = ints
        self.cfg["udp_port"] = port
        self.win.destroy()
        self.ov.apply_settings(self.cfg)

    def cancel(self):
        self.win.destroy()
        self.ov.apply_hotkeys()
