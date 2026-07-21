"""Entry point: parse a map file and print a summary."""

import sys

from fly_in.errors import ParseError
from fly_in.parser import Parser


def main() -> int:
    """Parse the map file given on the command line and print a summary.

    Returns:
        Process exit code: 0 on success, 1 on a parse error.
    """
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <map_file>", file=sys.stderr)
        return 1

    try:
        result = Parser().parse_file(sys.argv[1])
    except ParseError as err:
        print(err, file=sys.stderr)
        return 1

    graph = result.graph
    print(f"drones: {result.nb_drones}")
    print(f"zones: {len(graph.zones)}")
    print(f"connections: {len(graph.connections)}")
    print(f"start: {graph.start.name}")
    print(f"end: {graph.end.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
