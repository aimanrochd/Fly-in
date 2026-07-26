import sys
from fly_in.errors import ParseError
from fly_in.parser import parse_file


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <map_file>", file=sys.stderr)
        return 1
    try:
        drones, zones, connections = parse_file(sys.argv[1])
    except ParseError as err:
        print(err, file=sys.stderr)
        return 1
    print(drones, len(zones), len(connections))
    return 0


if __name__ == "__main__":
    sys.exit(main())