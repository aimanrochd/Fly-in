"""Entry point: parse a map file and run the drone simulation."""

import sys
from fly_in.parser import Parser
from fly_in.errors import ParseError
from fly_in.pathfinder import PathFinder
from fly_in.scheduler import Simulation
from fly_in.render import Renderer


def main() -> int:
    """Parse the map given on the command line and simulate the fleet.

    Movement lines go to stdout in the format the subject specifies.
    The turn count and any error go to stderr, so the output can be
    piped or diffed without interference.

    Returns:
        Process exit code: 0 on success, 1 on any failure.
    """
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <map_file>", file=sys.stderr)
        return 1

    try:
        drones, graph = Parser().parse_file(sys.argv[1])
    except ParseError as err:
        print(err, file=sys.stderr)
        return 1

    routes = PathFinder(graph).find_routes(max_routes=drones)
    if not routes:
        print("no route from start to end", file=sys.stderr)
        return 1

    sim = Simulation(drones, routes, graph)
    renderer = Renderer(graph)
    turns = 0
    while not sim.is_complete():
        moves = sim.play_turn()
        if not moves:
            print("simulation deadlocked: no drone could move",
                  file=sys.stderr)
            return 1
        turns += 1
        print(renderer.render(moves))

    print(f"turns: {turns}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
