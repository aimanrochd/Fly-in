*This project has been created as part of the 42 curriculum by arochd.*

# Fly-in

## Description

Fly-in is a drone-routing simulator. Given a map of zones connected by
links, it routes a fleet of drones from a single start hub to a single
end hub in as few simulation turns as possible, respecting per-zone and
per-connection capacity limits and per-zone-type movement costs.

The project is fully object-oriented, type-safe (passes `mypy --strict`
with no errors), and implements its own graph and pathfinding logic
with no external graph libraries.

## Instructions

Requires Python 3.10+.

```bash
make install   # install dependencies
make run       # run main.py on the default map
make lint      # flake8 + mypy
make debug     # run under pdb
make clean     # remove caches
```

To run on a specific map:

```bash
python3 main.py <path/to/map.txt>
```

Movement is printed to stdout, one line per turn. The total turn count
and any error message are printed to stderr, so stdout stays clean for
piping or diffing.

## Algorithm Explanation

- **Graph** (`fly_in/graph.py`): a custom, dependency-free graph — an
  adjacency list built once from the parsed zones and connections.
- **Pathfinding** (`fly_in/pathfinder.py`): Dijkstra's algorithm on
  turn-cost as the primary weight, with a secondary tie-break that
  prefers routes through more `priority` zones when two routes cost the
  same number of turns. `find_paths` repeatedly extracts the cheapest
  remaining path and decrements zone/connection capacity as it goes,
  producing up to one path per drone — this lets overlapping (not just
  fully disjoint) routes share a junction that has room for both.
- **Scheduling** (`fly_in/scheduler.py`): `Scheduler` greedily assigns
  each drone to whichever discovered route currently has the lowest
  projected finish turn. `Simulation` then runs the turn loop: in-flight
  drones advance first (furthest along their path first, so a leading
  drone frees its zone before the drone behind it checks for room),
  then newly-queued drones attempt to launch. Zone capacity is reserved
  for a drone's whole stay in a zone; connection capacity is reserved
  for a drone's whole transit across a link, not just the turn it
  departed — this is what correctly serializes drones on a low-capacity
  connection during a multi-turn `restricted`-zone crossing.
- **Complexity**: each shortest-path search is `O((V+E) log V)`;
  `find_paths` runs it up to `nb_drones` times, so route discovery is
  `O(nb_drones · (V+E) log V)`. The simulation loop is `O(turns ·
  nb_drones)`.

## Visual Representation

Terminal output is colored using the `color` metadata on each zone
(ANSI escape codes), so a drone's destination is visibly highlighted in
its declared color as it moves. Color is applied only when stdout is a
real terminal, so piped or redirected output stays plain and
machine-parseable.

## Example

Given this map:

```
nb_drones: 5
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: roof2 6 2 [zone=normal color=blue]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]
hub: tunnelB 7 4 [zone=normal color=red]
hub: obstacleX 5 5 [zone=blocked color=gray]
connection: hub-roof1
connection: hub-corridorA
connection: roof1-roof2
connection: roof2-goal
connection: corridorA-tunnelB [max_link_capacity=2]
connection: tunnelB-goal
```

`python3 main.py map.txt` prints:

```
D1-corridorA D2-corridorA D5-hub-roof1
D1-tunnelB D5-roof1 D3-corridorA
D1-goal D2-tunnelB D5-roof2 D4-corridorA
D2-goal D5-goal D3-tunnelB
D3-goal D4-tunnelB
D4-goal
turns: 6
```

## Resources

- [Dijkstra's algorithm — Wikipedia](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [PEP 257 — Docstring Conventions](https://peps.python.org/pep-0257/)

**AI usage:** *<describe honestly and specifically what you used AI
for — e.g. "Used an AI assistant to help debug a crash in the
drone-landing detection logic in `scheduler.py`, and to review
connection-capacity handling for multi-turn crossings. All suggested
changes were reviewed, tested against custom map files, and understood
before being committed." Replace this with what you actually did —
you'll be asked to explain it live.>*