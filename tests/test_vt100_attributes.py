import unittest
from pathlib import Path
import pyTelnetClient as client

Emulator = client.TerminalEmulator
B, U, K = Emulator.ATTR_BOLD, Emulator.ATTR_UNDERLINE, Emulator.ATTR_BLINK
FIXTURES = Path(__file__).parent / "vt100"

# Row, column, length, rendition flags, inverse state.
RUNS = {
    "attributes": [(7,19,9,B,False), (9,19,9,U,False), (11,19,9,K,False),
                   (13,19,9,0,True), (15,19,9,B|U,True), (17,19,9,B|U|K,True)],
    "attribute-reset": [(5,20,6,B|U,True), (7,20,6,B|U,True), (9,20,1,B,False),
                        (9,21,2,B|U,False), (9,23,3,B|U,True),
                        (11,20,14,B|U,False), (17,21,2,0,True)],
    "attribute-cursor": [(5,25,8,U,True), (12,25,4,B,False),
                         (18,1,len("Underline on row 18"),U,False),
                         (19,8,len("Underline after CUP"),U,False)],
    "attribute-scroll": [(7,1,3,U,False), (8,1,5,0,True),
                         (9,1,4,K,False), (10,1,4,B,True)],
    "attribute-graphics": [
        (row,col,6,flags,inverse) for row in (6,7,8)
        for col,flags,inverse in [(5,B,False), (29,0,True), (53,B,True)]
    ],
}


class FakeCanvas:
    def __init__(self):
        self.items = {}

    def itemconfig(self, item, **properties):
        self.items.setdefault(item, {}).update(properties)


class FakeRoot:
    def __init__(self):
        self.callbacks = []

    def after(self, delay, callback):
        self.callbacks.append((delay, callback))


def renderer(terminal):
    """Exercise the renderer without a GUI or network connection."""
    app = client.TerminalApp.__new__(client.TerminalApp)
    app.term = terminal
    app.canvas = FakeCanvas()
    app.root = FakeRoot()
    app.cell_items = [[(r,c,"text") for c in range(80)] for r in range(24)]
    app.cell_bg_items = [[(r,c,"background") for c in range(80)] for r in range(24)]
    app.mono, app.underline_mono = "normal-font", "underlined-font"
    app.fg, app.bg, app.bright_fg = "#E6E6E6", "#000000", "#FFFFFF"
    app.selection_fg, app.selection_bg = "#FFFFFF", "#2A62D5"
    app.selection_start = app.selection_end = None
    app.view_offset = 0
    app._text_blink_on = app._cursor_blink_on = True
    app._visible_blink = False
    app.cursor_item, app.cursor_color = "cursor", "#33FF33"
    return app


class AttributeTests(unittest.TestCase):
    def test_shared_fixtures_in_whole_and_split_streams(self):
        for name, runs in RUNS.items():
            data = (FIXTURES / (name + ".vt")).read_bytes()
            expected_text = (FIXTURES / (name + ".txt")).read_text(encoding="utf-8").rstrip("\n")
            expected_flags = [[0] * 80 for _ in range(24)]
            expected_inverse = [[False] * 80 for _ in range(24)]
            for row, col, count, flags, inverse in runs:
                for c in range(col - 1, col - 1 + count):
                    expected_flags[row - 1][c] = flags
                    expected_inverse[row - 1][c] = inverse
            for size in [1, 7, len(data)]:
                with self.subTest(fixture=name, chunk_size=size):
                    terminal = Emulator()
                    for offset in range(0, len(data), size):
                        terminal.write(data[offset:offset + size])
                    actual = "\n".join("".join(row).rstrip() for row in terminal.buf).rstrip("\n")
                    self.assertEqual(actual, expected_text)
                    self.assertEqual(terminal.attributes, expected_flags)
                    self.assertEqual(terminal.inverse, expected_inverse)

    def test_wrap_and_erase_clear_only_erased_cells(self):
        terminal = Emulator()
        terminal.write(b"\x1b[1;4;5;7m\x1b[1;80HX\x1b[mY")
        self.assertEqual(terminal.buf[0][79], "X")
        self.assertEqual(terminal.attributes[0][79], B | U | K)
        self.assertTrue(terminal.inverse[0][79])
        self.assertEqual(terminal.buf[1][0], "Y")
        self.assertEqual(terminal.attributes[1][0], 0)
        terminal.write(b"\x1b[1;80H\x1b[K")
        self.assertEqual(terminal.attributes[0][79], 0)
        self.assertFalse(terminal.inverse[0][79])
        self.assertEqual(terminal.buf[1][0], "Y")
        terminal.write(b"\x1b[2J")
        self.assertFalse(any(any(row) for row in terminal.attributes))
        self.assertFalse(any(any(row) for row in terminal.inverse))

    def test_scrollback_attributes_trim_and_clear(self):
        terminal = Emulator()
        terminal.SCROLLBACK_MAX = 2
        for params, letter in [(b"1;7",b"X"), (b"4",b"Y"), (b"5",b"Z")]:
            terminal.write(b"\x1b[1;1H\x1b[" + params + b"m" + letter)
            terminal.write(b"\x1b[0m\x1b[24;1H\n")
        self.assertEqual(len(terminal.history), 2)
        self.assertEqual(len(terminal.attribute_history), 2)
        self.assertEqual(terminal.line_at(0)[0][0], "Y")
        self.assertEqual(terminal.line_at(1)[0][0], "Z")
        self.assertEqual(terminal.attributes_at(0)[0], U)
        self.assertEqual(terminal.attributes_at(1)[0], K)
        self.assertEqual(terminal.take_history_trimmed(), 1)
        terminal.clear_scrollback()
        self.assertEqual(terminal.history, [])
        self.assertEqual(terminal.attribute_history, [])
        terminal.clear()
        self.assertFalse(any(any(row) for row in terminal.attributes))

    def test_existing_reverse_reset_preserves_other_attributes(self):
        terminal = Emulator()
        terminal.write(b"\x1b[1;4;5;7mA\x1b[27mB\x1b[mC")
        self.assertEqual(terminal.attributes[0][:3], [B|U|K, B|U|K, 0])
        self.assertEqual(terminal.inverse[0][:3], [True, False, False])

    def test_renderer_combinations_blink_and_selection(self):
        terminal = Emulator()
        terminal.write(b"\x1b[1;4;5;7mX\x1b[mY")
        app = renderer(terminal)
        app._redraw()
        first = app.canvas.items[(0,0,"text")]
        self.assertEqual(first["fill"], "#000000")
        self.assertEqual(first["font"], "underlined-font")
        self.assertEqual(app.canvas.items[(0,0,"background")]["fill"], "#FFFFFF")
        app._text_blink_on = False
        app._redraw()
        self.assertEqual(first["fill"], "#FFFFFF")
        self.assertEqual(first["font"], "normal-font")
        self.assertEqual(terminal.buf[0][:2], ["X","Y"])
        self.assertEqual(app.canvas.items[(0,1,"text")]["fill"], "#E6E6E6")
        app.selection_start = app.selection_end = (0,0)
        app._redraw()
        self.assertEqual(first["fill"], app.selection_fg)
        self.assertEqual(first["font"], "underlined-font")
        self.assertEqual(app.canvas.items[(0,0,"background")]["fill"], app.selection_bg)
        self.assertEqual(app._selected_text(), "X")

    def test_blink_scheduler_requests_redraw(self):
        terminal = Emulator()
        terminal.write(b"\x1b[5mX")
        app = renderer(terminal)
        app._redraw()
        terminal.dirty = False
        app._schedule_blink()
        self.assertFalse(app._text_blink_on)
        self.assertTrue(terminal.dirty)
        self.assertEqual(app.root.callbacks[0][0], 500)

    def test_renderer_keeps_scrollback_rendition(self):
        terminal = Emulator()
        terminal.write(b"\x1b[1;4;7mX\x1b[m\x1b[24;1H\n")
        app = renderer(terminal)
        app.view_offset = 1
        app._redraw()
        self.assertEqual(app.canvas.items[(0,0,"text")]["fill"], "#000000")
        self.assertEqual(app.canvas.items[(0,0,"text")]["font"], "underlined-font")
        self.assertEqual(app.canvas.items[(0,0,"background")]["fill"], "#FFFFFF")


if __name__ == "__main__":
    unittest.main()
