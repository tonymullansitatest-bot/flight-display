from portable_flight_display.display.led_matrix import LedMatrixDisplay


class EmulatorDisplay(LedMatrixDisplay):
    """RGBMatrixEmulator backend using the same renderer as the physical LED panel.

    RGBMatrixEmulator's default browser adapter serves the emulated panel locally
    (normally at http://localhost:8888). The emulator package is optional and is
    imported only when this display backend is selected.
    """

    def initialise(self) -> None:
        try:
            from RGBMatrixEmulator import RGBMatrix, RGBMatrixOptions, graphics
        except ImportError as exc:
            raise RuntimeError(
                "Emulator mode requires RGBMatrixEmulator. Install it with "
                '`pip install -e ".[emulator]"`'
            ) from exc

        options = RGBMatrixOptions()
        options.rows = self.rows
        options.cols = self.cols
        options.chain_length = self.chain_length
        options.parallel = self.parallel
        options.brightness = self.brightness
        options.emulator_title = f"Portable Flight Display ({self.cols}x{self.rows})"

        self.matrix = RGBMatrix(options=options)
        self.canvas = self.matrix.CreateFrameCanvas()
        self.graphics = graphics
        self.font = graphics.Font()
        try:
            self.font.LoadFont(self.font_path)
        except Exception as exc:
            self.matrix = None
            self.canvas = None
            raise RuntimeError(
                f"Unable to load emulator font '{self.font_path}'. Set display.led_font_path "
                "to a valid BDF font file."
            ) from exc
