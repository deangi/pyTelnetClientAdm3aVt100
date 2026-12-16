# pyTelnetClient

A telnet client for a 1970's 1980's machine like CP/M, MSDOS, PDP-11, emulating an ADM-3A or DEC VT100 terminal as was common in those years.

The ADM-3A emulation is needed for programs like WordStar and other non-console applications such as SuperCalc. Version 2.5 includes VT-100 keyboard handling, line drawing characters, inverse video, TCP and serial connection profiles, automatic reconnect, an 80×24 display, an escape-controlled four-line status panel, up to 1000 lines of selectable scrollback, and passes ASCII control characters (including Ctrl+C) through to the host.   The ADM3A will work with older programs from CPM and MSDOS days.   The VT100 will work with Digital Equipment Corp (DEC) programs used on PDP-11 and VAX machines.

Display is **80×24** with up to **1000 lines** of scrollback (mouse wheel or scrollbar). Select and copy work across the live screen and scrollback.

![pyTelnetClient VT-100 session](TelnetClient.png)

## Running

Run from an Anaconda prompt:

```powershell
python pyTelnetClient.py
```

## Version

Dean Gienger, 13 May 2026

Version 2.5, 16 December 2026

## Saved Connections

Saved connections are stored in:

```text
%APPDATA%\pyTelnetClient\connections.json
```

## Serial Connections

Select `serial` as the connection type, then enter a COM port (for example, `COM3`) and baud rate. Serial support uses [pyserial](https://pyserial.readthedocs.io/); install it once with `pip install pyserial`. A dropped serial connection is retried automatically every four seconds, like a TCP connection.

## Status Panel Escape Codes

Ordinary received bytes continue to the 80×24 terminal. The separate four-line status panel is updated only by commands beginning with `ESC**`; those commands are removed from the terminal byte stream.

- `ESC**BGxxx` sets the whole status-panel background. `xxx` is RGB: one hexadecimal nibble each for red, green, and blue. Each nibble is shifted left four bits when rendered, so `F12` becomes `#F01020`.
- `ESC**TXfff,bbb,row,col,text<EOT>` places text at `row` 0–3 and `col` 0–79, with foreground `fff` and background `bbb` RGB colours. Text is clipped at column 79. `<EOT>` is byte `0x04`.

For example, `ESC**TXfff,000,0,0,Ready<EOT>` writes white `Ready` on black in the upper-left status cell.


## VT100 attributes

SGR increased intensity, underline, text blink, reverse video, and combinations
are stored per cell. Cursor save/restore retains rendition. Scrolling and
scrollback preserve each cell's attributes. Erasure clears attributes in
the erased cells. Bold changes intensity while retaining the fixed cell width.
Text blinking preserves the underlying text for selection and copying.

The shared [VT100 fixtures](tests/vt100/README.md) and regression suite cover
split input streams, saved rendition, scrolling, scrollback trimming,
erasure, wrap boundaries, and blink rendering.

```powershell
python -m unittest discover -s tests -v
```
