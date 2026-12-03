import sys
import types

import pytest

from portable_flight_display.config import DisplaySettings
from portable_flight_display.display.emulator import EmulatorDisplay
from portable_flight_display.display.factory import create_display
from portable_flight_display.core.models import FlightSnapshot, Location


def test_factory_creates_emulator_without_importing_optional_dependency():
    settings = DisplaySettings(led_rows=32, led_cols=64, led_brightness=35)

    display = create_display(settings, "emulator")

    assert isinstance(display, EmulatorDisplay)
    assert display.rows == 32
    assert display.cols == 64
    assert display.brightness == 35


def test_emulator_initialise_uses_rgbmatrixemulator_and_shared_renderer(monkeypatch):
    calls = {"options": None, "matrix": None, "image": None}

    class FakeOptions:
        pass

    class FakeCanvas:
        def Clear(self):
            pass

        def SetImage(self, image):
            calls["image"] = image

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
    monkeypatch.setitem(sys.modules, "RGBMatrixEmulator", fake_module)

    display = EmulatorDisplay(rows=32, cols=64, brightness=40, font_path="test-font.bdf")
    display.initialise()
    display.render(FlightSnapshot(location=Location(latitude=53.0, longitude=-6.0), aircraft=[], provider_name="test"))

    options = calls["options"]
    assert options.rows == 32
    assert options.cols == 64
    assert options.brightness == 40
    assert options.emulator_title == "Portable Flight Display (64x32)"
    assert calls["image"].size == (64, 32)
    assert calls["image"].mode == "RGB"
    assert display.matrix is calls["matrix"]

    display.shutdown()
    assert display.matrix is None



def test_emulator_does_not_depend_on_linux_bdf_font_path(monkeypatch):
    calls = {"image": None}

    class FakeOptions:
        pass

    class FakeCanvas:
        def SetImage(self, image):
            calls["image"] = image

        def Clear(self):
            pass

    class FakeMatrix:
        def __init__(self, options):
            pass

        def CreateFrameCanvas(self):
            return FakeCanvas()

        def SwapOnVSync(self, canvas):
            return canvas

        def Clear(self):
            pass

    fake_module = types.ModuleType("RGBMatrixEmulator")
    fake_module.RGBMatrix = FakeMatrix
    fake_module.RGBMatrixOptions = FakeOptions
    monkeypatch.setitem(sys.modules, "RGBMatrixEmulator", fake_module)

    display = EmulatorDisplay(font_path="/home/pi/rpi-rgb-led-matrix/fonts/5x8.bdf")
    display.initialise()
    display.render(FlightSnapshot(location=Location(latitude=53.0, longitude=-6.0), aircraft=[], provider_name="test"))
    assert calls["image"].size == (64, 32)
    display.shutdown()


def test_emulator_renders_aircraft_snapshot(monkeypatch):
    calls = {"image": None}

    class FakeOptions:
        pass

    class FakeCanvas:
        def SetImage(self, image):
            calls["image"] = image.copy()

        def Clear(self):
            pass

    class FakeMatrix:
        def __init__(self, options):
            pass

        def CreateFrameCanvas(self):
            return FakeCanvas()

        def SwapOnVSync(self, canvas):
            return canvas

        def Clear(self):
            pass

    fake_module = types.ModuleType("RGBMatrixEmulator")
    fake_module.RGBMatrix = FakeMatrix
    fake_module.RGBMatrixOptions = FakeOptions
    monkeypatch.setitem(sys.modules, "RGBMatrixEmulator", fake_module)

    display = EmulatorDisplay(rows=32, cols=64)
    display.initialise()
    snapshot = FlightSnapshot(
        location=Location(latitude=53.0, longitude=-6.0),
        aircraft=[{
            "flight_id": "EIN123",
            "ident": "EIN123",
            "latitude": 53.1,
            "longitude": -6.1,
            "altitude_ft": 12000,
            "distance_km": 4.2,
            "is_overhead_candidate": True,
        }],
        provider_name="test",
    )
    display.render(snapshot)

    assert calls["image"] is not None
    assert calls["image"].size == (64, 32)
    assert calls["image"].getbbox() is not None
    display.shutdown()
