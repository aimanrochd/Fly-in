# TODO
README add ALGO EXPL


*This project has been created as part of the 42 curriculum by &lt;your_login&gt;.*

# Fly-in

## Description

Fly-in is a multi-drone routing simulator. Given a map describing a network
of connected zones, a start hub, and an end hub, it routes a fleet of drones
from start to end in the fewest possible simulation turns, while respecting
zone movement costs and zone/connection capacity limits.

The graph is built from scratch (no graph libraries), the pathfinding uses
Dijkstra weighted by zone entry cost, and the code is fully object-oriented
and type-checked.

## Instructions

Requires Python 3.10 or later.

```bash
make install                 # install dev dependencies
make run MAP=maps/easy_linear.txt   # parse and summarise a map
make lint                    # flake8 + mypy
make clean                   # remove caches
```

You can also run it directly:

```bash
python main.py maps/easy_linear.txt
```

## Algorithm explanation

*To be completed as the pathfinding and scheduling phases are built.*

## Visual representation

*To be completed when the visualisation layer is added.*

## Resources

*Classic pathfinding references and a note on AI usage will be added here.*
