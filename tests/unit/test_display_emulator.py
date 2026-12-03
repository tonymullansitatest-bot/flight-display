import sys
import types

import pytest

from portable_flight_display.config import DisplaySettings
from portable_flight_display.display.emulator import EmulatorDisplay
from portable_flight_display.display.factory import create_display


def test_factory_creates_emulator_without_importing_optional_dependency():
    settings = DisplaySettings(led_rows=32, led_cols=64, led_brightness=35)

    display = create_display(settings, "emulator")

    assert isinstance(display, EmulatorDisplay)
    assert display.rows == 32
    assert display.cols == 64
    assert display.brightness == 35


def test_emulator_initialise_uses_rgbmatrixemulator_and_shared_renderer(monkeypatch):
    calls = {"font_path": None, "options": None, "matrix": None}

    class FakeOptions:
        pass

    class FakeFont:
        def LoadFont(self, path):
            calls["font_path"] = path

    class FakeGraphics:
        Font = FakeFont

        @staticmethod
        def Color(*args):
            return args

        @staticmethod
        def DrawText(*args):
            pass

    class FakeCanvas:
        def Clear(self):
            pass

    class FakeMatrix:
        def __init__(self, options):
            calls["options"] = options
            calls["matrix"] = self

        def CreateFrameCanvas(self):
            return FakeCanvas()

        def SwapOnVSync(self, canvas):
            return canvas

        def Clear(self):
            pass

    fake_module = types.ModuleType("RGBMatrixEmulator")
    fake_module.RGBMatrix = FakeMatrix
    fake_module.RGBMatrixOptions = FakeOptions
    fake_module.graphics = FakeGraphics
    monkeypatch.setitem(sys.modules, "RGBMatrixEmulator", fake_module)

    display = EmulatorDisplay(rows=32, cols=64, brightness=40, font_path="test-font.bdf")
    display.initialise()

    options = calls["options"]
    assert options.rows == 32
    assert options.cols == 64
    assert options.brightness == 40
    assert options.emulator_title == "Portable Flight Display (64x32)"
    assert calls["font_path"] == "test-font.bdf"
    assert display.matrix is calls["matrix"]

    display.shutdown()
    assert display.matrix is None


def test_emulator_initialise_has_clear_optional_dependency_error(monkeypatch):
    monkeypatch.delitem(sys.modules, "RGBMatrixEmulator", raising=False)
    monkeypatch.setitem(sys.modules, "RGBMatrixEmulator", None)

    display = EmulatorDisplay()
    with pytest.raises(RuntimeError, match=r'Install it with.*\[emulator\]'):
        display.initialise()
