# OmniProbe Rev A – Gehäuse (3D-Druck)

Parametrisches OpenSCAD-Gehäuse für die OmniProbe-Platine (92 × 60 × 1,6 mm, 4 × M3).
Außenmaß **96,8 × 64,8 × 22,9 mm**.

![Explosionsansicht](preview/exploded.png)

## Teile

| Datei | Teil | Druckorientierung |
|---|---|---|
| `stl/omniprobe_base.stl` | Unterschale (Platine liegt in einer Tasche, Schrauben von unten) | Boden aufs Bett |
| `stl/omniprobe_lid.stl` | Deckel mit Displayfenster, Steckeröffnungen, Lichtschächten, Beschriftung | bereits umgedreht exportiert, Oberseite aufs Bett |
| `stl/omniprobe_buttons.stl` | 3 Tasterkappen (BOOT, RESET, USER) | Kopf aufs Bett |

Alle Teile drucken ohne Stützmaterial (PLA/PETG, 0,2 mm Schicht, 3 Wände). Die Senkungen der Schrauben in der
Unterschale haben eine kleine ringförmige Brücke, das schafft jeder Drucker.

## Montage

1. 4 × Gewindeeinsatz M3 (z. B. Ruthex M3 × 5,7, Bohrung 4,0 mm) von der Platinenseite in die Dome des Deckels einschmelzen.
   Ohne Einsätze: `fastening = "tap"` setzen, dann schneidet sich die Schraube in eine 2,6-mm-Bohrung.
2. Tasterkappen von innen in den Deckel stecken (der Kegel hält sie fest).
3. Display-Modul auf J13 stecken, Platine in die Unterschale legen, Deckel aufsetzen.
4. 4 × **M3 × 10** Zylinderkopf (ISO 4762 oder 7380) von unten einschrauben. Optional 4 Gummifüße (8 mm) in die Mulden.

Der Deckel hält das Display-Modul mit 0,4 mm Luft in seiner Buchse.

## Öffnungen

- Unterkante: eine durchgehende Aussparung für STDC14, Cortex-10, ESP-JTAG, PROG 1,27, RPi-SWD und RPi-UART (JST-SH von der Seite steckbar).
- Oberkante: Aussparung für ESP-PROG 2,54 (Wanne), SWD-Leiste (Nucleo) und ESP-UART-Leiste.
- Im Deckel: Fenster für die ARM-JTAG-20-Wanne und die Logikanalysator-Leiste J14.
- Linke Seite: USB-C (13 × 7,5 mm, Platz für Stecker-Umspritzung) und Qwiic.
- Lichtschächte über D1 (Status) und D2 (VOUT), Displayfenster (sichtbare Fläche + 0,3 mm, gerundete Ecken) mit Fase.
- Über der Antenne (oben links) ist nur Kunststoff, kein Metall.

## Anpassen

Alle Maße stehen oben in `omniprobe_case.scad` (Wandstärke, Luft, Display-Stapel, Fenstergröße, Schraubenart,
welche Stecker welche Öffnung bekommen, Beschriftung). Die Platinendaten kommen aus `board_data.scad`.
Wenn sich die Platine ändert:

```
python3 tools/gen_board_data.py ../hardware/exports/omniprobe_mechanical.json board_data.scad
openscad -o stl/omniprobe_base.stl    -D 'part="base"'    -D print_orient=true omniprobe_case.scad
openscad -o stl/omniprobe_lid.stl     -D 'part="lid"'     -D print_orient=true omniprobe_case.scad
openscad -o stl/omniprobe_buttons.stl -D 'part="buttons"' -D print_orient=true omniprobe_case.scad
openscad -o collide.stl -D 'part="collide"' omniprobe_case.scad   # muss "top level object is empty" melden
```

`part = "assembly"` bzw. `"exploded"` zeigt den Zusammenbau mit einem einfachen Platinen-Dummy.

## Stand und geplante Layoutänderungen

Die STLs passen zum ersten Layoutentwurf (Stand 29.11.2026). Für das überarbeitete Layout ist das Modell schon vorbereitet:
Bauteile, die in der JSON fehlen (z. B. J3 ARM-20), erzeugen keine Öffnung und keine Beschriftung mehr. Beschriftungen
hängen an den Bauteilen und wandern mit. 6x6-Taster mit langem Betätiger bekommen in `buttons` die Art `"direct"`
(nur ein 4,2-mm-Loch, keine Kappe). Neue Stecker (z. B. die LA-Leiste an der rechten Kante) werden in `pockets` eingetragen.

## Annahmen, bitte am echten Teil prüfen

- **Display**: Modulmaße, Stapelhöhe (Unterseite 11,0 mm über der Platine, Modulplatine 1,2 mm, LCD 1,56 mm) und die
  sichtbare Fläche 17,79 × 32,75 mm kommen aus `display.module` der Mechanik-JSON. Das Fenster ist die sichtbare Fläche
  plus 0,3 mm je Seite; die Ausrichtung (Stiftleiste zeigt zu J13) wird automatisch bestimmt. Feinkorrektur: `disp_window_offset`.
- Bauteilhöhen im Dummy: Wannen 9,1 mm, 2,54-Leisten 8,5 mm, 1,27-SMD-Leisten 5 mm, TL3342 2,5 mm.
- Die Aussparungen an Ober- und Unterkante gehen bis durch die Wand, damit man die Kabelstecker greifen kann. Nur J3 (ARM-20) und J14 (LA) werden durch ein Fenster im Deckel gesteckt; ihre Stecker sitzen ca. 6 mm unter der Deckeloberfläche.
