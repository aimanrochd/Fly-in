import sys
from fly_in.errors import ParseError
from fly_in.parser import parse_file
from fly_in.pathfinder import PathFinder
from fly_in.scheduler import Simulation


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <map_file>", file=sys.stderr)
        return 1
    
    try:
        drones, graph = parse_file(sys.argv[1])
    except ParseError as err:
        print(err, file=sys.stderr)
        return 1

    # 1. Find the disjoint paths using your PathFinder
    finder = PathFinder(graph)
    routes = finder.disjoint_paths()  # Returns list of (cost, path) tuples
    
    if not routes:
        print("Error: No valid path found from start to end hub.", file=sys.stderr)
        return 1

    # Extract just the path lists for the simulation paths argument
    paths = [path for _, path in routes]

    # 2. Initialize the simulation (it accepts paths and uses Scheduler internally)
    sim = Simulation(drones, paths, graph)

    # 3. Run the simulation turn by turn and print the output moves
    while not sim.is_complete():
        turn_moves = sim.play_turn()
        if turn_moves:
            print(" ".join(turn_moves))

    return 0


if __name__ == "__main__":
    sys.exit(main())