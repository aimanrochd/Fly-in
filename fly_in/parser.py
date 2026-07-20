"""Parser: turn a map file into a Graph plus a drone count."""

from fly_in.connection import Connection
from fly_in.errors import ParseError
from fly_in.graph import Graph
from fly_in.zone import Zone, ZoneType


class ParseResult:
    """Bundle of what the parser produces from one file.

    Attributes:
        nb_drones: Number of drones to route.
        graph: The fully built network graph.
    """

    def __init__(self, nb_drones: int, graph: Graph) -> None:
        self.nb_drones = nb_drones
        self.graph = graph

class Parser:
    """Reads the Fly-in map format and constructs a Graph."""

    def parse_file(self, path: str) -> ParseResult:
        try:
            with open("maps/example.txt", 'r') as map:
                lines = map.readlines()
        except OSError as err:
            raise ParseError(f"cannot read file {path!r}: {err}") from err
        return self.parse_lines(lines)        


    def parse_lines(self, lines: list[str]) -> ParseResult:
        """Parse the map from a list of raw lines.

        Args:
            lines: The file contents, one string per line.

        Returns:
            A ParseResult with the drone count and graph.

        Raises:
            ParseError: On any malformed input.
        """
        graph = Graph()
        nb_drones: int | None = None

        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("nb_drones:"):
                nb_drones = self._parse_nb_drones(line, index)
            elif line.startswith("connection:"):
                self._parse_connection(line, index, graph)
            elif line.startswith(("start_hub:", "end_hub:", "hub:")):
                self._parse_zone(line, index, graph)
            else:
                raise ParseError(f"unrecognised line: {line!r}", index)
        if nb_drones is None:
            raise ParseError("missing 'nb_drones:' declaration")

        _ = graph.start
        _ = graph.end

        graph.build_adjacency()
        return ParseResult(nb_drones, graph)
    






























    # --- one handler per line type (private) ---
    def _parse_nb_drones(self, line: str, index: int) -> int: ...
    def _parse_zone(self, line: str, index: int, graph: Graph) -> None: ...
    def _parse_connection(self, line: str, index: int,
                          graph: Graph) -> None: ...

    # --- shared helpers (private) ---
    def _split_metadata(self, text: str,
                        index: int) -> tuple[str, dict[str, str]]: ...
    def _read_zone_metadata(self, metadata: dict[str, str], index: int,
                            is_hub: bool) -> tuple[ZoneType, str | None, int]:
        ...
    def _read_link_metadata(self, metadata: dict[str, str],
                            index: int) -> int: ...
    def _positive_int(self, value: str, field: str, index: int) -> int: ...