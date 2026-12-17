
import math
import time

from portable_flight_display.core.models import FlightSnapshot
from portable_flight_display.display.base import DisplayInterface
from datetime import datetime


class LedMatrixDisplay(DisplayInterface):
    """HUB75 flight display with automatic two-aircraft page rotation."""

    def __init__(
        self,
        rows=32,
        cols=64,
        chain_length=1,
        parallel=1,
        brightness=45,
        font_path="fonts/5x8.bdf",
        page_duration_seconds=5,
    ):
        self.rows = rows
        self.cols = cols
        self.chain_length = chain_length
        self.parallel = parallel
        self.brightness = brightness
        self.font_path = font_path
        self.page_duration_seconds = max(1, page_duration_seconds)

        self.matrix = None
        self.canvas = None
        self.graphics = None
        self.font = None

        self.page_started_at = None

    def initialise(self) -> None:
        try:
            from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics
        except ImportError as exc:
            raise RuntimeError(
                "LED mode requires the rgbmatrix Python binding."
            ) from exc

        options = RGBMatrixOptions()
        options.rows = self.rows
        options.cols = self.cols
        options.chain_length = self.chain_length
        options.parallel = self.parallel
        options.brightness = self.brightness

        self.matrix = RGBMatrix(options=options)
        self.canvas = self.matrix.CreateFrameCanvas()

        self.graphics = graphics
        self.font = graphics.Font()

        try:
            self.font.LoadFont(self.font_path)
        except Exception as exc:
            raise RuntimeError(
                f"Unable to load LED font '{self.font_path}'."
            ) from exc

        self.page_started_at = time.monotonic()

    def _colour(self, red, green, blue):
        return self.graphics.Color(red, green, blue)

    @staticmethod
    def _aircraft_ident(aircraft):
        ident = (aircraft.ident or aircraft.flight_id or "UNKNOWN")
        return ident.strip().upper()[:4]

    @staticmethod
    def _altitude(aircraft):
        if aircraft.altitude_ft is None:
            return "---"

        flight_level = aircraft.altitude_ft // 100
        return f"{flight_level:03d}"[-3:]

    @staticmethod
    def _distance(aircraft):
        if aircraft.distance_km is None:
            return "--"

        return f"{int(round(aircraft.distance_km)):02d}"[-2:]

    @staticmethod
    def _sort_aircraft(aircraft):
        """Overhead candidates first, then nearest aircraft."""

        return (
            not aircraft.is_overhead_candidate,
            (
                aircraft.distance_km
                if aircraft.distance_km is not None
                else math.inf
            ),
        )

    def _get_page(self, aircraft):
        page_size = 2
        total_aircraft = len(aircraft)

        if total_aircraft == 0:
            return [], 0, 0

        total_pages = math.ceil(total_aircraft / page_size)

        elapsed = time.monotonic() - self.page_started_at
        page_index = (
            int(elapsed // self.page_duration_seconds) % total_pages
        )

        start = page_index * page_size
        visible = aircraft[start:start + page_size]

        return visible, page_index + 1, total_pages

    def render(self, snapshot: FlightSnapshot) -> None:
        if self.matrix is None or self.graphics is None:
            raise RuntimeError("LED matrix has not been initialised")

        self.canvas.Clear()

        cyan = self._colour(0, 180, 255)
        white = self._colour(255, 255, 255)
        green = self._colour(0, 255, 80)
        yellow = self._colour(255, 200, 0)

        aircraft = sorted(
            snapshot.aircraft,
            key=self._sort_aircraft,
        )

        count = len(aircraft)
        current_time = datetime.now().strftime("%H:%M")

        # Header
        self.graphics.DrawText(
            self.canvas, self.font, 1, 7, green, current_time
        )

        if count:
            visible, current_page, total_pages = self._get_page(aircraft)

            self.graphics.DrawText(
                self.canvas,
                self.font,
                26,
                7,
                white,
                f"{current_page}/{total_pages}",
            )
        else:
            visible = []

        self.graphics.DrawText(
            self.canvas,
            self.font,
            42,
            7,
            cyan,
            f"AC{count:02d}"[-4:],
        )

        # Header separator
        self.graphics.DrawLine(
            self.canvas, 0, 9, 63, 9, cyan
        )

        if not aircraft:
            self.graphics.DrawText(
                self.canvas,
                self.font,
                1,
                21,
                yellow,
                "NO AIRCRAFT",
            )
        else:
            # Two aircraft per page
            for index, item in enumerate(visible):
                baseline = 18 + (index * 10)

                ident = self._aircraft_ident(item)
                altitude = self._altitude(item)
                distance = self._distance(item)

                colour = (
                    green if item.is_overhead_candidate else yellow
                )

                # Callsign
                self.graphics.DrawText(
                    self.canvas,
                    self.font,
                    1,
                    baseline,
                    colour,
                    ident,
                )

                # Altitude in flight levels (hundreds of feet)
                self.graphics.DrawText(
                    self.canvas,
                    self.font,
                    29,
                    baseline,
                    white,
                    altitude,
                )

                # Distance in kilometres
                self.graphics.DrawText(
                    self.canvas,
                    self.font,
                    51,
                    baseline,
                    cyan,
                    distance,
                )

        self.canvas = self.matrix.SwapOnVSync(self.canvas)

    def shutdown(self) -> None:
        if self.matrix is not None:
            self.matrix.Clear()
            self.matrix = None
            self.canvas = None
            self.font = None
            self.graphics = None
            self.page_started_at = None

