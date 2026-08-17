*This project has been created as part of the 42 curriculum by arochd.*

# Fly-in

## Description

Fly-in is a multi-drone routing simulator. Given a map describing a network of
connected zones, a start hub and an end hub, it routes a fleet of drones from
start to end in as few simulation turns as possible, while respecting zone
movement costs, zone capacity and connection capacity.

The graph is built from scratch — no graph libraries are used. Pathfinding is
Dijkstra weighted by zone entry cost, several vertex-disjoint routes are
extracted, drones are distributed across those routes, and a turn-by-turn
simulation executes the plan. The project is fully object-oriented and passes
both `flake8` and `mypy`.

## Instructions

Requires Python 3.10 or later and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                              # install dependencies
uv run python main.py maps/example.txt
```

Or through the Makefile:

```bash
make install                         # uv sync
make run MAP=maps/example.txt        # run a map
make debug MAP=maps/example.txt      # run under pdb
make lint                            # flake8 + mypy
make lint-strict                     # flake8 + mypy --strict
make clean                           # remove caches
```

## Example usage

Input — `maps/example.txt`:

```
# The example map from the subject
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

Output:

```
D1-corridorA D5-hub-roof1
D1-tunnelB D5-roof1 D2-corridorA
D1-goal D5-roof2 D2-tunnelB D3-corridorA
D5-goal D2-goal D3-tunnelB D4-corridorA
D3-goal D4-tunnelB
D4-goal
```

Five drones are delivered in six turns. `D5-hub-roof1` on the first line is a
drone in transit toward `roof1`: that zone is restricted, so entering it takes
two turns and the drone occupies the connection in between.

On a malformed map the program prints a single message naming the line and the
cause, and exits with status 1:

```
$ uv run python main.py maps/bad/bad_type.txt
Parse error on line 4: invalid zone type 'teleport'
```

## Algorithm explanation

The program runs as a pipeline of five stages.

**1. Parsing.** `parse_file` reads the map line by line, strips comments,
classifies each line by its prefix and delegates to a small helper per line
type. Validation is split deliberately: the parser checks what a *single line*
can tell you (field counts, integer coordinates, bracket matching, `key=value`
shape, dashes in names), while `Graph` checks what only the *whole collection*
can tell you (duplicate names, duplicate connections, connections referencing
undefined zones, exactly one start and one end hub). Every failure raises
`ParseError` carrying a line number; `main` catches it in one place, so no
traceback ever reaches the user.

**2. Shortest path — Dijkstra.** BFS would find the fewest hops, but the goal
is the fewest *turns*, and a restricted zone costs two. The cost lives on the
node being entered rather than on the edge, so the weight of moving from `u` to
`v` is `v.entry_cost`. A min-heap of `(cost, -priority_count, name)` drives the
search: costs decide first, and the negated priority count only breaks ties, so
priority zones are preferred without ever making the turn count fractional.

**3. Disjoint routes.** One route is not enough. Zones hold a limited number of
drones, so a fleet queuing along a single path finishes far later than the path
length suggests. `disjoint_paths` runs Dijkstra repeatedly, each time excluding
the interior zones of every route already found, until no route remains. The
resulting routes share no zones, which means drones on different routes can
never contend for the same zone.

**4. Distribution.** A route of cost `L` carrying `n` drones delivers its last
drone at turn `L + (n - 1) * spacing`, where `spacing` is the gap the route
forces between consecutive drones. The fleet finishes when the slowest route
finishes, so the total is the maximum of that expression across routes. Drones
are assigned greedily: each one joins the route with the smallest current
`L + n * spacing`. For a fixed set of routes this is optimal.

`spacing` is the largest `entry_cost` along the route. A drone reserves its
destination for the whole of its transit, so a restricted zone on a route
limits that route to one drone every two turns, not every turn.

**5. Simulation.** Each turn has two phases. Active drones are processed
furthest-along-first, so a leading drone frees its zone before the drone behind
it checks for room. A drone either advances its transit counter, or — if it is
standing still — checks the destination zone's capacity and the connection's
capacity, reserves both, and departs. Then new drones launch from the start
hub, one per route per turn, skipping routes that are already blocked rather
than stalling the whole queue.

## Design decisions

**Blocked zones raise instead of costing a large number.** An earlier approach
returned `1_000_000` as the entry cost for a blocked zone. That reads as "very
expensive", but the subject says a path through a blocked zone is *invalid*. If
such a zone were the only route to the goal, a sentinel cost would let Dijkstra
use it and report a valid-looking path. `entry_cost` raises instead, so every
caller must check `is_blocked` first, and forgetting that check fails loudly at
the point of the mistake rather than producing a subtly wrong route.

**`capacity` is separate from `max_drones`.** `max_drones` is a faithful record
of what the map file said. `capacity` is what the simulation enforces, and it
returns infinity for the start and end hubs because the subject exempts them.
Keeping both means the exemption lives in one place and no caller has to
remember it.

**`ZoneType` is an enum, not a string.** `ZoneType("teleport")` raises
immediately, inside the parser, with the line number still in scope. A plain
string field would accept the typo silently and the problem would surface far
from its cause — or never, depending on the map.

**Connection identity is the sorted pair of names.** The subject treats `a-b`
and `b-a` as the same connection, but `("a","b") == ("b","a")` is `False` in
Python. Sorting normalises both orderings to one canonical form, and because a
tuple is hashable the resulting keys live in a `set`, making duplicate detection
O(1) rather than a scan.

**Zones are stored in a dict, connections in a list.** Every zone access is by
name, so a dict gives O(1) lookup. Connections are only ever iterated whole, so
a list is enough.

**The adjacency list is built once.** Without it, asking for a zone's
neighbours would scan every connection — O(E) per call, and Dijkstra asks once
per zone visited. Building the list once is O(E) total and every lookup after
that is a single dict access.

**The parser raises and `main` catches.** The parser's job is detecting
problems, not formatting them. One place decides how errors are presented, which
is why no traceback can escape and why the exit status is always correct.

**Disjoint routes over maximum flow.** Extracting vertex-disjoint routes with
repeated Dijkstra is greedy and can miss a better combination — max-flow with
node splitting would find the true maximum number of parallel routes. The
trade-off was deliberate: disjointness makes cross-route conflicts impossible by
construction, which removes an entire class of complexity from the simulation,
and the distribution step remains provably optimal for whatever route set is
found.

**Extraction stops on a direct start-to-end connection.** Such a path has no
interior zones, so it consumes nothing from the excluded set and extraction
would loop forever. The loop records that route and stops. Excluding
*connections* rather than zones would recover the remaining routes on that
topology; zone-level exclusion was chosen for simplicity and the limitation is
documented here.

**The turn count goes to stderr.** Standard output contains exactly the
movement lines the subject specifies and nothing else, so the output can be
diffed or piped without interference.

## Visual representation

Zone names in the movement lines are coloured using the `color` metadata from
the map file, via ANSI escape codes. Colours are emitted only when standard
output is a terminal — `sys.stdout.isatty()` — so piping or redirecting the
output produces plain, parseable text.

This makes each turn readable at a glance: restricted zones stand out in red,
priority zones in green, and the drone identifiers stay uncoloured so the
movement pattern is still easy to follow. Unrecognised colour names are printed
plain rather than treated as an error, since the subject allows any single-word
value.

## Performance analysis

**Complexity.** Dijkstra with a binary heap is `O((V + E) log V)`. Route
extraction runs it once per route found, at most `V` times. Distribution is
`O(D * R)` for `D` drones and `R` routes. The simulation is `O(T * D)` for `T`
turns. Building the adjacency list is `O(E)`, done once.

**Correctness cross-check.** `Scheduler.total_turns()` predicts the finish time
arithmetically, and the simulation produces it by execution. The two agree on
every map tested — six turns on `maps/example.txt`, five on
`maps/restricted.txt`. When they disagreed during development it always meant a
real bug in one of them, which made the comparison the most useful test in the
project.

**Where the estimate was wrong.** The first version of the formula was
`L + n - 1`, assuming drones can follow one turn apart. On a route containing a
restricted zone that is not true, because the destination is reserved for the
whole two-turn transit. Adding per-route spacing fixed both the prediction and
the distribution, which then correctly sends fewer drones down slower routes.

**Known limitations.** Route extraction is greedy rather than optimal, and on a
map whose start and end hubs are directly connected only the direct route is
used. Both are documented under design decisions.

## Testing strategy

**Error fixtures.** `maps/bad/` holds fifteen small maps, each broken in
exactly one way: missing `nb_drones`, zero and non-numeric drone counts, two
start hubs, no start hub, no end hub, a duplicate zone name, a connection to an
undefined zone, the same connection declared in both directions, an invalid zone
type, a zero capacity, a dash inside a zone name, an unclosed metadata bracket,
an unknown metadata key, and a line with no colon. Running the whole directory
confirms each produces a clean message with the correct line number and exit
status 1, and never a traceback:

```bash
for f in maps/bad/*.txt; do echo "--- $f"; uv run python main.py "$f"; done
```

**Behavioural maps.** `maps/restricted.txt` isolates two-turn transit,
`maps/blocked_route.txt` forces the pathfinder around a blocked zone,
`maps/priority_test.txt` gives two equal-cost routes so the priority tie-break
can be observed, and `maps/direct.txt` covers the direct start-to-end topology
that once caused an infinite loop.

**Hand simulation.** Dijkstra was traced on paper on the example map — heap
contents, cost table and previous table at every step — before any code was
written, and the implementation was checked against that trace.

**Estimate against simulation.** Comparing `total_turns()` with the simulated
turn count on every map is the strongest single check, because the two numbers
are produced by completely independent means.

**Static checks.** `flake8` and `mypy` with the flags in the Makefile both pass
across all source files.

## Challenges faced

**An indentation bug that produced correct answers.** The relaxation block in
Dijkstra ended up at the same level as the `for` loop rather than inside it, so
it ran once per popped zone using whatever neighbour was left over from the last
iteration. On the example map it happened to return the right cost, so the
passing test proved nothing. It was found by printing every update as it
happened and reading the trace. In Python indentation *is* control flow, and a
single passing test on a single map is not evidence of correctness.

**Twenty minutes debugging correct code.** A `sed` command used for testing had
written its output back into `maps/example.txt`, changing `roof1` from
restricted to priority. The parser and the pathfinder were both correct; the
input had changed underneath them. The lesson was to check `git diff` on the
fixtures before suspecting the logic, and to always write `sed` output to a new
file.

**An infinite loop from an empty slice.** `disjoint_paths` never terminated on a
map whose start and end hubs were directly connected: the path had no interior
zones, so `path[1:-1]` was empty, nothing was added to the excluded set, and the
same route was found forever. The fix records the route and then stops, which
guarantees termination at the cost of missing alternative routes on exactly that
topology.

**Restricted zones cost more than two turns.** The simulation and the estimate
disagreed — three turns against four — on a map with a single restricted zone.
Tracing it showed that entering a restricted zone does not only take two turns;
it also forces a two-turn gap between consecutive drones, because a drone
reserves its destination for the whole transit and cannot wait on the
connection. Adding a per-route spacing term to the scheduler made the estimate
match the simulation and improved the distribution at the same time.

**Reservation on departure, not arrival.** If a zone were only marked occupied
when a drone arrived, two drones could both begin a two-turn transit toward a
capacity-1 zone and would then both be forced to land there, with no legal move
available to either. Incrementing the occupancy count at departure makes that
state unreachable.

## Resources

- Dijkstra's algorithm — William Fiset's graph theory series, and the
  interactive explanation at
  [redblobgames.com/pathfinding](https://www.redblobgames.com/pathfinding/a-star/introduction.html)
- Python `heapq` documentation, for the min-heap and tuple ordering used in the
  priority queue
- PEP 8 and PEP 257, for style and docstring conventions
- The project subject, for the map format and the movement, capacity and
  scoring rules

### How AI was used

An AI assistant was used throughout as a tutor rather than a code generator. It
explained concepts I had not met before — Dijkstra's pop-is-final property,
mutable default arguments, tuple ordering in a heap, normalisation for
order-independent keys — and it reviewed code I had written, pointing out bugs
such as the indentation problem described above and the difference between
`in` on a string and `in` on a tuple.

Design decisions were discussed with it before implementation: whether blocked
zones should raise or return a sentinel cost, whether to use max-flow or
disjoint-path extraction, and whether a drone in transit should reserve its
destination. In each case the trade-offs were laid out and I chose. The parser,
graph, pathfinder, scheduler and simulation were typed by me and debugged by
running them, which is how most of the bugs listed above were found.