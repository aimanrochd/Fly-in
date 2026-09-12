"""Entry point: parse a map file and run the drone simulation."""

import sys

from fly_in.errors import ParseError
from fly_in.parser import Parser
from fly_in.pathfinder import PathFinder
from fly_in.render import Renderer
from fly_in.scheduler import Simulation


def main() -> int:
    """Parse the map and simulate the fleet.

    Movement lines go to stdout, the turn count to stderr.
    """
    show_capacity = "--capacity-info" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--capacity-info"]
    if len(args) != 1:
        print("usage: main.py [--capacity-info] <map_file>", file=sys.stderr)
        return 1

    try:
        drones, graph = Parser().parse_file(args[0])
    except ParseError as err:
        print(err, file=sys.stderr)
        return 1

    routes = PathFinder(graph).find_paths(max_paths=drones)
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
        if show_capacity:
            for zone, count in sim.drones_in_zone.items():
                if count:
                    cap = sim.graph.zones[zone].capacity()
                    print(f"Zone {zone}: {count}/{cap} drones")
            for (a, b), count in sim.drones_on_link.items():
                if count:
                    cap = sim.graph.connection_between(a, b).max_link_capacity
                    print(f"Connection {a}-{b}: {count}/{cap} capacity used")

    print(f"turns: {turns}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    main()
