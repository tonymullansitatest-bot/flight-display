from PIL import Image, ImageDraw, ImageFont

from portable_flight_display.core.models import FlightSnapshot
from portable_flight_display.display.led_matrix import LedMatrixDisplay


class EmulatorDisplay(LedMatrixDisplay):
    """RGBMatrixEmulator backend with a portable Pillow-based renderer.

    The emulator uses its browser adapter by default. It is initialised by
    ``main`` before the application's asyncio loop starts because the
    browser adapter owns a Tornado event loop on its server thread.

    Pillow rendering avoids requiring the Linux-only BDF font path used by
    the physical HUB75 renderer.
    """

    def initialise(self) -> None:
        try:
            from RGBMatrixEmulator import RGBMatrix, RGBMatrixOptions
        except ImportError as exc:
            raise RuntimeError(
                "Emulator mode requires RGBMatrixEmulator. Install it with "
                '`pip install -e ".[emulator]"'
            ) from exc

        options = RGBMatrixOptions()
        options.rows = self.rows
        options.cols = self.cols
        options.chain_length = self.chain_length
        options.parallel = self.parallel
        options.brightness = self.brightness
        options.emulator_title = f"Portable Flight Display ({self.cols}x{self.rows})"

        try:
            self.matrix = RGBMatrix(options=options)
            self.canvas = self.matrix.CreateFrameCanvas()
        except Exception as exc:
            self.matrix = None
            self.canvas = None
            raise RuntimeError(
                "Unable to start RGBMatrixEmulator. Check that its browser adapter "
                "can bind to the configured local port (default 8888)."
            ) from exc

    def render(self, snapshot: FlightSnapshot) -> None:
        if self.matrix is None or self.canvas is None:
            raise RuntimeError("Emulator has not been initialised")

        image = Image.new("RGB", (self.cols, self.rows), (0, 0, 0))
        draw = ImageDraw.Draw(image)
        title_font = ImageFont.load_default(size=6)
        body_font = ImageFont.load_default(size=7)

        draw.text((1, 1), "FLIGHT DISPLAY", font=title_font, fill=(0, 180, 255))
        if not snapshot.aircraft:
            draw.text((1, 13), "NO AIRCRAFT", font=body_font, fill=(255, 255, 255))
        else:
            first = snapshot.aircraft[0]
            colour = (0, 255, 80) if first.is_overhead_candidate else (255, 220, 0)
            ident = (first.ident or first.flight_id)[:9]
            altitude = (
                f"{first.altitude_ft // 100}FL"
                if first.altitude_ft is not None
                else "ALT --"
            )
            distance = (
                f"{first.distance_km:.1f}KM"
                if first.distance_km is not None
                else "--KM"
            )
            draw.text((1, 10), ident, font=body_font, fill=colour)
            draw.text((1, 21), f"{altitude} {distance}", font=body_font, fill=(255, 255, 255))

        # FrameCanvas exposes SetImage in RGBMatrixEmulator, matching the
        # upstream rpi-rgb-led-matrix Canvas API.
        self.canvas.SetImage(image)
        self.canvas = self.matrix.SwapOnVSync(self.canvas)

    def shutdown(self) -> None:
        if self.matrix is not None:
            self.matrix.Clear()
            self.matrix = None
            self.canvas = None
