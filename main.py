"""Entry point: parse a map file and run the drone simulation."""

import sys

from fly_in.errors import ParseError
from fly_in.parser import parse_file


def main() -> int:
    """Parse the map given on the command line and print a summary.

    Returns:
        Process exit code: 0 on success, 1 on a parse error.
    """
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <map_file>", file=sys.stderr)
        return 1

    try:
        drones, graph = parse_file(sys.argv[1])
    except ParseError as err:
        print(err, file=sys.stderr)
        return 1

    print(drones, len(graph.zones), len(graph.connections))
    return 0


if __name__ == "__main__":
    sys.exit(main())