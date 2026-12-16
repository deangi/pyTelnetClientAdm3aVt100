# VT100 attribute fixtures

These byte-for-byte streams are shared with the PcVax VT100 visual tests.
Each restores normal rendition, clears the screen, draws its pattern,
restores normal rendition and scrolling, and parks the cursor on row 21.
The corresponding UTF-8 .txt file describes character placement.

| File | Attribute checks |
|---|---|
| attributes.vt | Increased intensity, underline, text blink, reverse, combinations, and steady normal controls. |
| attribute-reset.vt | Explicit/default resets, accumulated and ordered parameters, and normal N overwriting reversed OLD. |
| attribute-cursor.vt | Rendition restored by ESC 8 and retained across cursor addressing. |
| attribute-scroll.vt | Attributes move with text through forward scrolling and reverse index. |
| attribute-graphics.vt | Connected DEC line drawing with intensity and reverse video, including spaces. |

Run from the project directory.

```powershell
python -m unittest discover -s tests -v
```

For visual review, send each .vt file byte-for-byte over TCP or serial
while the client is in VT-100 mode. Observe the Blink row for several
seconds and compare each attributed sample with its normal control.


Version 2.5 passed all five visual screens on December 16, 2026 over a
localhost TCP fixture connection. Intensity, underline, reverse, their
combinations, and both text-blink phases were observed. Saved rendition
returned at the restored cursor position, styles moved with scrolling,
and reversed line-drawing boxes included their interior spaces.
All seven parser/renderer regression tests passed.
