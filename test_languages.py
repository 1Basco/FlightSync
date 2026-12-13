import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tkinter import ttk
import app
import languages


class Languages(unittest.TestCase):
    def test_preference(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"FlightSync"/"language.txt"
            for code in ("en", "pt"):
                languages.save_language(code, path)
                self.assertEqual(languages.load_language(path), code)

    @patch("app.load_language", return_value="pt")
    @patch("app.save_language")
    def test_toggle_preserves_input_and_layout(self, save, load):
        def children(widget):
            for item in widget.winfo_children():
                yield item
                yield from children(item)
        gui = app.window()
        gui.withdraw()
        self.addCleanup(gui.destroy)
        widgets = list(children(gui))
        picker, camera, layout, ratio = [w for w in widgets if isinstance(w, ttk.Combobox)]
        buttons = [w for w in widgets if isinstance(w, ttk.Button)]
        with patch("app.filedialog.askopenfilenames", return_value=["input/flight.mp4"]):
            buttons[0].invoke()
            buttons[2].invoke()
        layout.current(1)
        ratio.current(1)
        camera.current(1)
        for index, mode, action in [(1,"Stacked","Create projects"),(0,"Empilhado","Criar projetos")]:
            picker.current(index)
            picker.event_generate("<<ComboboxSelected>>")
            gui.update()
            self.assertEqual(layout.get(),mode)
            self.assertEqual(camera.get(),"Stickcam")
            self.assertEqual(ratio.get(),"9:16")
            self.assertEqual(buttons[-2].cget("text"),action)
            self.assertTrue(buttons[-2].instate(["!disabled"]))
            self.assertTrue(any("input" in str(w.cget("text")) for w in widgets if isinstance(w,ttk.Label)))
        save.assert_called_with("pt")
