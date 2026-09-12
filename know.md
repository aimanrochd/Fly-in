# Fly-In Project Handbook

A complete explanation of every file, method, and design decision — plus graph theory and pathfinding fundamentals.

---

## Table of Contents

- **Part 1** — The 5 Core Concepts
- **Part 2** — File-by-File Walkthrough
- **Part 3** — Design Principles
- **Part 4** — The 3 Rules for the Defense
- **Part 5** — The 30-Second Elevator Pitch
- **Part 6** — Live Coding Task
- **Part 7** — Common Traps and Answers
- **Part 8** — Graph Theory & Pathfinding Fundamentals

---

# Part 1 — The 5 Core Concepts

## 1. Parsing — How It Works

### 30-second answer
The parser reads the map file line by line, top to bottom, in a single pass. Each line has a tag before a colon — nb_drones, start_hub, end_hub, hub, or connection. The parser checks the syntax of each line: is there a colon, is there a space after it, is the tag recognized, are the fields the right count, are the coordinates integers, is the metadata block well-formed. When a line is valid, it builds a Zone or Connection object and hands it to the Graph, which then checks collection-level rules — duplicate names, duplicate start or end hubs, connections referencing undefined zones. The single pass enforces the subject's rule that connections may only link previously defined zones. If anything is wrong, the parser raises a ParseError with the line number, and main catches it once, prints the message, and exits with code 1.


### Deep answer
- **Why single pass?** The subject requires connections to only link previously defined zones. A single forward pass enforces this naturally.
- **Parser validates (syntax):** colon present, space after colon, valid tag, field count, integer coordinates, metadata block shape, allowed metadata keys.
- **Graph validates (semantics):** duplicate zone names, duplicate start/end hubs, undefined endpoints, duplicate connections.
- **Error strategy:** parser raises `ParseError(message, line_number)`. `main` catches once, prints, exits code 1.

### Likely questions
- *Why single pass?* — Subject requires it; enforces forward-reference rejection.
- *What if a connection references a zone defined later?* — Rejected.
- *Why separate parser and graph validation?* — Parser sees one line; graph sees the collection.

---

## 2. Graph Fundamentals

### 30-second answer
A graph has two parts: nodes and edges. In my project, nodes are zones and edges are connections. Each zone has a name, coordinates, and a type — normal, restricted, priority, or blocked. Each connection is bidirectional and has a capacity. I store zones in a dictionary keyed by name, so lookups are O(1). I store connections in a list because I only iterate them once, when building adjacency. I keep a set of connection keys to detect duplicates in O(1) — A-B and B-A normalize to the same key because I sort the endpoints. And I precompute an adjacency list: for every zone, a list of its neighbors and the connections to them. That way, when the pathfinder asks "what are the neighbors of this zone?", the answer is O(1) instead of scanning all edges. I build adjacency once, after parsing finishes, so the pathfinder and simulation both get fast lookups.



### Data structures
```python
self.zones: dict[str, Zone]                        # name → Zone
self.connections: list[Connection]                 # all edges
self._connection_keys: set[tuple[str, str]]        # duplicate detection
self._adjacency: dict[str, list[tuple[str, Connection]]]
```

### Why each
- **dict for zones** — O(1) lookup by name, duplicate detection.
- **list for connections** — iterated whole for adjacency.
- **set of keys** — O(1) duplicate detection; `A-B` and `B-A` normalize to same key.
- **adjacency list** — pathfinder calls `neighbours(name)` once per visited zone. Precompute is O(1) instead of O(E).

### Validation flow
1. `add_zone` — reject duplicates, enforce one start/end.
2. `add_connection` — reject undefined endpoints, reject duplicates.
3. `validate` — ensure both start and end exist.
4. `build_adjacency` — precompute neighbors.

### Likely questions
- *Why a graph?* — The map is a network of nodes and edges.
- *What's an adjacency list?* — Per zone, its neighbors and the connections to them.
- *Why add each connection twice?* — Bidirectional.

---

## 3. Pathfinding

### 30-second answer
I use Dijkstra's algorithm to find the shortest path from start to end, where "shortest" means lowest total entry cost. Entering a normal or priority zone costs 1 turn; entering a restricted zone costs 2; blocked zones are forbidden. Priority zones act as a tie-breaker: if two paths have the same total cost, the one with more priority zones wins. I push (cost, -priority, name) into the heap — Python's heap is a min-heap, so negating priority makes higher priority win ties. I call Dijkstra repeatedly to find multiple routes: after finding one, I reduce the capacity of every zone and connection it used. When a zone or link hits zero remaining capacity, it's skipped. I stop when no more paths exist or I've found enough routes. This surfaces overlapping routes, not just fully disjoint ones — two routes can share a zone if the zone's capacity allows it.



### Key details
- **Why Dijkstra, not BFS?** Non-uniform node costs.
- **Heap key:** `(cost, -priority, name)`. `-priority` makes higher priority win ties (min-heap).
- **Blocked zones:** checked via `is_blocked()` before `entry_cost()`.
- **Multiple routes:** after finding a route, reduce capacity of every zone and connection used. Repeat.

### Complexity
`O(E log V)` per run, multiplied by the number of routes.

### Likely questions
- *Why Dijkstra?* — Non-uniform node costs.
- *How does priority affect pathfinding?* — Tie-breaker: same cost → more priority zones wins.
- *How do you find multiple routes?* — Repeated Dijkstra, capacity consumed each time.

---

## 4. Simulation

### 30-second answer
Each turn, I do two things. First, I move all active drones — those already in flight or sitting in a zone. I sort them by path_index descending, so leaders clear their zones before followers check for room. For each drone, if it's in a zone, I check whether the next zone on its path has room and whether the connection to it has capacity. If both pass, the drone reserves its destination and the link, and starts moving. A normal zone lands the drone immediately; a restricted zone takes two turns, so the drone spends the first turn on the link and lands on the second. Then I try to launch new drones from the waiting queue — at most one per path per turn. Capacity is tracked in two dicts: drones_in_zone and drones_on_link. Link counts persist across the whole transit, so a two-turn restricted crossing holds its link for both turns. The simulation stops when every drone has reached the end hub.



### Two-phase movement
- `start_moving(turns, link)` — sets `arriving_in = turns`.
- `start_crossing()` — decrements; when 0, lands.

### Capacity
- **Zone:** `occupied_counts[zone] < zone.capacity()`. Hubs have `inf`.
- **Link:** `link_occupied[conn.key()] < conn.max_link_capacity`. Counts persist across the whole transit.

### Why sort drones by `path_index` descending?
Leaders clear zones before followers check capacity.

### Likely questions
- *Why descending order?* — Leaders free zones before followers check.
- *Restricted zones?* — Two-turn crossing; one turn on the link.
- *Two drones landing in same zone?* — Prevented by reserving destination at departure.

---

## 5. Justifying Code — Checklist

For each file, know:
- What it does
- Why it exists
- When it's called
- What would break without it

| File | Key points |
|------|-----------|
| errors.py | One exception, line numbers, `super().__init__` |
| zone.py | Enum, is_blocked, entry_cost raises on blocked, capacity inf for hubs |
| connection.py | Store names, other_end, key() for order independence |
| drone.py | Two-phase movement, on_link, start_moving, start_crossing, is_finished |
| graph.py | add_zone, add_connection, close_zone_name, validate, build_adjacency, neighbours, connection_between |
| parser.py | Single pass, helpers: _positive_int, _split_metadata, _parse_zone_fields, _parse_metadata, _parse_connection_head |
| pathfinder.py | Dijkstra, priority tie-breaker, find_paths consumes capacity |
| scheduler.py | _spacing, distribute greedy, Simulation.play_turn |
| render.py | Colors, isatty check, partition('-') |

---

# Part 2 — File-by-File Walkthrough

## errors.py

### Purpose
One custom exception type — `ParseError`.

### Why it exists
- **Line numbers.** Python's built-ins don't carry line info.
- **One type.** `main` catches once.
- **Optional line number.** Some errors are file-level.
- **No traceback reaches the user.**

### Design
- `message: str` + `line_number: int | None = None`
- `super().__init__(text)` so `str(err)` returns the formatted message.

---

## zone.py

### Purpose
One node in the drone network.

### ZoneType (Enum)
`NORMAL`, `BLOCKED`, `RESTRICTED`, `PRIORITY` — fail-fast, typo-proof.

### Zone class
**Attributes:** `name`, `x`, `y`, `zone_type`, `color`, `max_drones`, `is_start`, `is_end`.

**Methods:**
- `is_blocked()` — derived from `zone_type`.
- `entry_cost()` — 1 for normal/priority, 2 for restricted, raises on blocked.
- `capacity()` — `inf` for hubs, `max_drones` otherwise.

### Why entry_cost raises on blocked
A path through a blocked zone is invalid, not expensive. Raising forces the pathfinder to skip blocked zones.

### Why capacity returns inf for hubs
Subject exempts start/end from capacity. `inf` puts the rule in one place.

---

## connection.py

### Purpose
One edge in the graph — a bidirectional link.

### Connection class
**Attributes:** `zone_a`, `zone_b`, `max_link_capacity`.

**Methods:**
- `other_end(name)` — returns the far endpoint; raises `ValueError` on unknown name.
- `key()` — returns sorted tuple for order-independent identity.

### Why store names, not Zone objects
Decoupling. Pure data object. No circular refs.

### Why key() normalizes
`A-B` and `B-A` are the same connection to the subject. Sorting gives one canonical form.

---

## drone.py

### Purpose
A single drone traveling along a fixed path.

### Attributes
- `drone_id`, `path`, `path_index`, `location`, `arriving_in`, `transit_link`.

### Methods
- `drone_name()` — returns `"D1"`, `"D2"`.
- `on_link()` — `True` if `arriving_in > 0`.
- `start_moving(turns, link)` — begin crossing.
- `start_crossing()` — advance one turn; `True` if landed.
- `is_finished()` — `path_index == len(path) - 1`.

### Two-phase movement
Restricted zones take 2 turns. `location` stays at the last landed zone; `transit_link` tracks the current crossing.

---

## graph.py

### Purpose
Collection of all zones and connections. Validates rules needing the whole map.

### Attributes
- `zones: dict[str, Zone]`
- `connections: list[Connection]`
- `_connection_keys: set[tuple[str, str]]`
- `_start_name`, `_end_name`
- `_adjacency`

### Methods
- `add_zone(zone, index)` — reject duplicates, enforce one start/end.
- `close_zone_name(name)` — typo suggestion.
- `add_connection(conn, index)` — reject undefined endpoints, reject duplicates.
- `start()`, `end()` — raise if missing.
- `validate()` — ensure both hubs exist.
- `build_adjacency()` — precompute neighbors.
- `neighbours(name)` — O(1) lookup.
- `connection_between(a, b)` — find connection; raises `ValueError`.

### Why validate() duplicates start/end checks
So missing hubs surface during parsing, not deep in the pathfinder.

---

## parser.py

### Purpose
Reads a map file, builds a `Graph`.

### Single pass
Enforces "connections only link previously defined zones."

### Helpers
- `_positive_int` — shared by `nb_drones`, `max_drones`, `max_link_capacity`.
- `_split_metadata` — splits fields from `[...]` block. Splits on field count, not bracket.
- `_parse_zone_fields` — 3 fields, no `-` in name, integer coords.
- `_parse_metadata` — `key=value` tokens into dict. Values stay strings.
- `_parse_connection_head` — splits `A-B` on exactly one dash.

### Why split on field count
Brackets inside zone names stay harmless.

### Why values stay strings
Caller knows which keys are ints.

---

## pathfinder.py

### Purpose
Finds routes.

### shortest_path (Dijkstra)
- Heap: `(cost, -priority, name)`.
- Skips blocked and excluded zones.
- `new_cost = current_cost + entry_cost(neighbour)`.

### find_paths
- Runs `shortest_path` repeatedly, consuming capacity each time.
- Returns list of `(cost, path)`.

### Why -priority
Python's heap is a min-heap. `-priority` makes higher priority win ties.

---

## scheduler.py

### Scheduler
- `_spacing(path)` — max entry cost along the path.
- `distribute()` — greedy assignment to minimize finish time.
- `assignments()` — route index per drone.

### Simulation
- `play_turn()` — move active drones + launch waiting drones.
- `_move_active_drones()` — sort by `path_index` descending.
- `_start_waiting_drones()` — at most one per path per turn.
- `is_complete()` — all drones finished.

### Capacity tracking
- `drones_in_zone: dict[str, int]`
- `drones_on_link: dict[tuple[str, str], int]`
- `_drone_link: dict[int, tuple[str, str]]` — which link each drone holds.

### Why descending order
Leaders clear zones before followers check capacity.

---

## render.py

### Purpose
Format moves with ANSI colors.

### Key details
- `COLORS` dict maps names to ANSI codes.
- `use_color = sys.stdout.isatty()` — colors only when piped to terminal.
- `render(moves)` — splits each token on first `-`.

### Why isatty
Piped output stays plain and parseable.

---

# Part 3 — Design Principles

1. **One responsibility per class.** Parser validates syntax, graph validates semantics, pathfinder finds routes, simulation runs turns.
2. **Derived state is computed, not stored.** `entry_cost`, `on_link`, `key`.
3. **Fail loud on caller confusion.** `ValueError` for graph misuse; `ParseError` for input errors.
4. **Error messages are specific.** Line numbers, hints, clear descriptions.
5. **Data objects are pure.** Zone, Connection, Drone store names, not objects.

---

# Part 4 — The 3 Rules for the Defense

## Rule 1 — If you don't know, don't guess
Say: "I'm not sure about that specific detail. Let me think about it."

## Rule 2 — Trace one example end to end
Pick a small map. Walk through parse → graph → pathfinding → schedule → simulate → output.

## Rule 3 — The 3-part formula for "why" questions
1. What it does
2. Why it's needed
3. How it works

---

# Part 5 — The 30-Second Elevator Pitch

The project is a drone simulation over a graph. The map file is parsed by Parser into a Graph of Zone and Connection objects. The graph validates collection-level rules — duplicate names, unique start and end hubs, defined connection endpoints — and precomputes an adjacency list for O(1) neighbor lookups. PathFinder runs Dijkstra to find the cheapest route, then calls it repeatedly, consuming capacity each time, to find multiple routes across the network. Scheduler distributes drones across those routes greedily, using the maximum entry cost along each path as its spacing. Simulation runs turn-by-turn: active drones move furthest-along first, respecting zone and connection capacity; new drones launch at most one per path per turn. Restricted zones take two turns, so a drone can be in transit on a link. Renderer adds ANSI colors from zone metadata — but only when output is a terminal, so piped output stays plain and parseable. Errors are reported as ParseError with line numbers.



---

# Part 6 — Live Coding Task

## The task
Add `--capacity-info` flag showing capacity per turn.

## The 3 changes to main.py
1. Parse the flag: `show_capacity = "--capacity-info" in sys.argv`
2. Strip it from args: `args = [a for a in sys.argv[1:] if a != "--capacity-info"]`
3. After printing moves, print capacity info:
   ```python
   if show_capacity:
       for zone, count in sim.drones_in_zone.items():
           if count:
               cap = graph.zones[zone].capacity()
               print(f"Zone {zone}: {count}/{cap} drones")
       for (a, b), count in sim.drones_on_link.items():
           if count:
               cap = graph.connection_between(a, b).max_link_capacity
               print(f"Connection {a}-{b}: {count}/{cap} capacity used")
   ```

## What to say while typing
"I parse the flag, strip it from args, and after each turn's moves I print every zone and connection with non-zero usage."

---

# Part 7 — Common Traps and Answers

### Trap 1 — "Why does entry_cost raise instead of returning a large number?"
Because a path through a blocked zone is invalid, not expensive. A sentinel would let the pathfinder route through it. Raising forces the pathfinder to check is_blocked first.

### Trap 2 — "Why store zone names, not Zone objects?"
Decoupling. Pure data objects. No circular refs.

### Trap 3 — "Why does key() sort?"
A-B and B-A are the same connection to the subject, but different tuples in Python. Sorting normalizes.

### Trap 4 — "Why validate() if start() and end() already raise?"
So missing hubs surface during parsing, not deep in the pathfinder.

### Trap 5 — "Why does capacity return inf for hubs?"
Subject exempts hubs from capacity. inf puts the rule in one place.

### Trap 6 — "Why sort drones by path_index descending?"
Leaders clear zones before followers check capacity.

### Trap 7 — "Why -priority in the heap?"
Python's heap is a min-heap. Negating priority makes higher priority win ties.

### Trap 8 — "Why is at most one drone launched per path per turn?"
Otherwise two drones would compete for the same departure link on the same turn.

### Trap 9 — "Why does link capacity persist across transit?"
A restricted zone takes 2 turns; the drone occupies the link for both. A per-turn counter would under-count.

### Trap 10 — "What if there's no path?"
find_paths returns an empty list; main prints "no route from start to end" and exits with code 1.

---

# Part 8 — Graph Theory & Pathfinding Fundamentals

## 8.1 What is a graph?

A graph is a mathematical structure made of:

- **Nodes** (vertices) — the "things"
- **Edges** (links) — the connections between things

```
   A ---- B
   |      |
   C ---- D
```

Nodes: A, B, C, D. Edges: A-B, A-C, B-D, C-D.

**In your project:** Nodes = zones. Edges = connections.

### Why graphs matter

| Real world | Nodes | Edges |
|-----------|-------|-------|
| Road maps | Cities | Roads |
| Social networks | People | Friendships |
| The internet | Computers | Cables |
| **Your project** | **Zones** | **Connections** |

If your problem is "things connected to other things," you have a graph.

---

## 8.2 Directed vs. undirected

**Undirected graph** — edges go both ways:
```
A ---- B
```
You can go A → B and B → A.

**Directed graph (digraph)** — edges have direction:
```
A ---> B
```
A → B works, B → A doesn't (unless there's a separate edge).

**In your project:** Connections are **undirected**. `connection: A-B` allows both directions. That's why `Connection.key()` sorts endpoints — `A-B` and `B-A` are the same edge.

---

## 8.3 Weighted vs. unweighted

**Unweighted** — every edge has the same cost (usually 1).

**Weighted** — edges have different costs.

**In your project:** Weighted, but the weight is on the **nodes**, not the edges:
- Entering a normal zone costs 1
- Entering a restricted zone costs 2
- Entering a priority zone costs 1
- Entering a blocked zone is forbidden

When Dijkstra relaxes an edge, it adds the **destination's** cost, not the edge's.

---

## 8.4 Degree of a node

The **degree** of a node is how many edges touch it.

```
   A ---- B ---- D
          |
          C
```

- Degree of A = 1
- Degree of B = 3
- Degree of C = 1
- Degree of D = 1

**In your project:** Degree of a zone = how many connections it has.

---

## 8.5 Path, cycle, connected

**Path** — a sequence of nodes where each consecutive pair is connected:
```
A → B → D
```

**Cycle** — a path that returns to its start:
```
A → B → C → A
```

**Connected graph** — a path exists between every pair of nodes.

**Disconnected graph** — some nodes are unreachable:
```
A ---- B      C ---- D
```

**In your project:** If start and end are in different components, `find_paths` returns `None` → `main` prints "no route from start to end."

---

## 8.6 Graph representations

### 1. Adjacency matrix
A 2D grid: `matrix[i][j] = 1` if there's an edge between node i and node j.

```
     A  B  C  D
A [  0  1  1  0 ]
B [  1  0  0  1 ]
C [  1  0  0  1 ]
D [  0  1  1  0 ]
```

- **Lookup:** O(1)
- **Space:** O(V²) — wasteful for sparse graphs

### 2. Adjacency list
For each node, a list of its neighbors.

```
A: [B, C]
B: [A, D]
C: [A, D]
D: [B, C]
```

- **Lookup:** O(degree)
- **Space:** O(V + E)
- **Iterating neighbors:** easy

### 3. Edge list
Just a list of all edges.

```
[A-B, A-C, B-D, C-D]
```

- **Lookup:** O(E)
- **Space:** O(E)

**In your project:** You use an **adjacency list** (`Graph._adjacency`). It makes "what are the neighbors of this node?" O(degree) instead of O(E). Precomputing it once via `build_adjacency` makes the pathfinder efficient.

---

## 8.7 Pathfinding — the problem

**Given:** A graph, a start node, an end node.
**Find:** The best path.

"Best" can mean:
- **Shortest** (fewest edges)
- **Cheapest** (lowest total weight)
- **Fastest** (lowest time)

**In your project:** Cheapest — minimize the sum of entry costs along the path.

---

## 8.8 BFS — Breadth-First Search

**What it does:** Explores the graph level by level.

```
Start:      A
Level 1:    B, C
Level 2:    D, E, F
```

**How:** Use a **queue** (FIFO).

**Cost:** O(V + E).

**Finds:** The path with the **fewest edges**.

**Works only when:** Every edge has the same weight.

---

## 8.9 DFS — Depth-First Search

**What it does:** Goes as deep as possible before backtracking.

```
A → B → D → (dead end) → back to B → E
```

**How:** Use a **stack** (LIFO) or recursion.

**Cost:** O(V + E).

**Finds:** *A* path — not necessarily the shortest.

**Used for:** Cycle detection, topological sort, connectivity.

---

## 8.10 Dijkstra's Algorithm

**What it does:** Finds the **cheapest path** in a weighted graph.

**How:** Use a **priority queue**. Repeatedly pop the node with the lowest known cost. Relax its neighbors. Repeat until the end node is popped.

**Cost:** O((V + E) log V) with a binary heap.

**Finds:** The path with the lowest total weight.

**In your project:** You use Dijkstra because zone entry costs differ (restricted = 2).

---

## 8.11 Why BFS is not enough

BFS assumes every step costs the same. If restricted zones cost 2 turns, BFS counts them as 1 step — wrong answer.

**Example:**
```
A -- B -- D
     \
      C -- D
```

If B is normal (cost 1) and C is restricted (cost 2):
- BFS picks `A-B-D` (2 hops) and `A-C-D` (2 hops) — treats them equally.
- Dijkstra picks `A-B-D` (cost 2) over `A-C-D` (cost 3).

---

## 8.12 How Dijkstra works — step by step

**Setup:**
- `cost[start] = 0`, everything else `∞`
- `visited = {}`
- Priority queue with `(0, start)`

**Loop:**
1. Pop node with lowest cost.
2. If visited, skip.
3. Mark visited.
4. If it's the end, stop.
5. For each neighbor:
   - `new_cost = cost[current] + weight`
   - If `new_cost < cost[neighbor]`:
     - Update `cost[neighbor] = new_cost`
     - Record `previous[neighbor] = current`
     - Push `(new_cost, neighbor)`

**Why it works:** Greedy — always processes the cheapest node next. When you pop a node, its cost is final because any other path would go through a higher-cost node.

**Reconstructing the path:** Walk backward from end using `previous`.

---

## 8.13 Hand-traced example

```
Graph:
   A --1-- B --3-- D
   |               |
   2               1
   |               |
   C ------2------ E
```

Start = A, End = E.

**Setup:** `cost = {A:0, B:∞, C:∞, D:∞, E:∞}`, heap = `[(0, A)]`

**Iter 1:** Pop `(0, A)`.
- Neighbors: B (0+1=1), C (0+2=2).
- Update: `cost[B]=1`, `cost[C]=2`.
- Push `(1, B)`, `(2, C)`.

**Iter 2:** Pop `(1, B)`.
- Neighbors: A (visited), D (1+3=4).
- Update: `cost[D]=4`.
- Push `(4, D)`.

**Iter 3:** Pop `(2, C)`.
- Neighbors: A (visited), E (2+2=4).
- Update: `cost[E]=4`.
- Push `(4, E)`.

**Iter 4:** Pop `(4, D)`.
- Neighbors: B (visited), E (4+1=5 > 4, skip).

**Iter 5:** Pop `(4, E)`.
- It's the end. Stop.
- Path: `A → C → E`. Cost 4.

The alternative `A → B → D → E` costs 5. Dijkstra found the cheaper 4.

---

## 8.14 Why use a priority queue?

Without a heap: O(V) per iteration → O(V²) total.
With a heap: O(log V) per operation → O((V + E) log V) total.

**In your project:** Python's `heapq`. The tuple is `(cost, -priority, name)`.

---

## 8.15 Ties and tie-breakers

Two paths with the same cost? The one with more **priority zones** wins.

Why: heap tuple is `(cost, -priority, name)`. Python compares left-to-right:
1. Lower cost wins.
2. If tie, smaller `-priority` wins — since negated, higher priority wins.
3. If still tie, alphabetical name order — deterministic.

---

## 8.16 Heuristic search — A* (for completeness)

A* is Dijkstra with a **heuristic** — an estimate of remaining distance.

Priority: `f(n) = cost_so_far + heuristic(n)`.

**Advantage:** Explores fewer nodes.
**Requirement:** Heuristic must never overestimate.

**You don't use A* because:**
- Map sizes are small.
- A heuristic respecting zone costs is complex.
- Dijkstra is simpler and correct.
- The subject doesn't require it.

---

## 8.17 Multiple paths — beyond single-path search

One path is enough for one drone. With many drones, one path becomes a bottleneck.

**Your approach:** Run Dijkstra multiple times, reducing capacity each time.

```
Iter 1: find A → B → D (cost 3)
        reduce capacity of B, D, A-B, B-D

Iter 2: find A → C → E → F (cost 5)
        reduce capacity of C, E, F, ...

Iter 3: no more paths
```

**Why this helps:** Drones split across routes so they don't queue on one bottleneck.

**Limitation:** Greedy — not guaranteed optimal. The optimal version is the maximum disjoint paths problem, which is harder. Greedy works well in practice.

---

## 8.18 How it all fits in your project

### The pipeline
```
Map file
  ↓ (Parser)
Graph (zones + connections + adjacency list)
  ↓ (PathFinder — Dijkstra repeated)
Routes (list of paths, cheapest first)
  ↓ (Scheduler — greedy distribution)
Assignments (drones per route)
  ↓ (Simulation — turn by turn)
Moves (D1-A-B D2-C, ...)
  ↓ (Renderer)
Colored output
```

### Where each concept appears

| Concept | Where |
|---------|-------|
| Nodes = zones | `Graph.zones`, `Zone` class |
| Edges = connections | `Graph.connections`, `Connection` class |
| Undirected edges | `Connection.key()` sorts endpoints |
| Weighted nodes | `Zone.entry_cost()` returns 1 or 2 |
| Adjacency list | `Graph._adjacency`, built by `build_adjacency` |
| Dijkstra | `PathFinder.shortest_path` |
| Priority queue | `heapq` in `shortest_path` |
| Tie-breaker | `-priority` in heap tuple |
| Multiple paths | `PathFinder.find_paths` — repeated Dijkstra |
| Capacity | Tracked by `Simulation` |

---

## 8.19 Graph theory — likely defense questions

**Q: "What is a graph?"**
A: A set of nodes and a set of edges connecting them. In my project, nodes are zones and edges are connections.

**Q: "Directed or undirected?"**
A: Undirected. `connection: A-B` allows both ways. That's why `Connection.key()` sorts endpoints — `A-B` and `B-A` are the same edge.

**Q: "Weighted or unweighted?"**
A: Weighted, but the weight is on the **nodes**. Normal costs 1, restricted costs 2, priority costs 1, blocked is forbidden. Dijkstra adds the destination node's cost when relaxing an edge.

**Q: "How do you represent the graph?"**
A: An adjacency list. For each zone, a list of `(neighbor_name, connection)` pairs. Built once with `build_adjacency` for O(1) lookups.

**Q: "Why Dijkstra and not BFS?"**
A: BFS assumes uniform edge costs. My zones have different costs (restricted = 2), so BFS gives wrong answers. Dijkstra handles non-uniform costs.

**Q: "How does Dijkstra work?"**
A: Priority queue. Repeatedly pop the cheapest unvisited node, relax neighbors, push updated costs. When the end node is popped, the cheapest path is found. Greedy but correct because costs are non-negative.

**Q: "What's a priority queue?"**
A: A data structure that always gives the smallest element in O(log n). I use Python's `heapq`. Tuple is `(cost, -priority, name)` — cost first, `-priority` as tie-breaker.

**Q: "How do you find multiple paths?"**
A: Run Dijkstra repeatedly, reducing capacity of every zone and connection the path used. When a zone or link hits 0, it's skipped. Stop when no more paths exist or enough routes are found.

**Q: "What's the complexity?"**
A: Dijkstra is O((V + E) log V). Running it R times: O(R × (V + E) log V).

---

## 8.20 Graph theory — TL;DR cheat sheet

| Concept | Definition | In your project |
|---------|-----------|-----------------|
| Graph | Nodes + edges | Zones + connections |
| Node | A "thing" | A zone |
| Edge | A connection | A `connection:` line |
| Directed | One-way edges | No — undirected |
| Weighted | Edges have costs | Yes — costs on nodes |
| Degree | Number of edges at a node | Number of connections |
| Path | Sequence of connected nodes | A drone's route |
| Connected | Path between every pair | Start and end must be connected |
| Adjacency list | Neighbors per node | `Graph._adjacency` |
| BFS | Level-by-level, unweighted | Not used |
| Dijkstra | Cheapest path, weighted | `PathFinder.shortest_path` |
| Priority queue | Always gives smallest | `heapq` |
| Tie-breaker | Break equal costs | `-priority` |
| Multiple paths | Several routes | `find_paths` |

---

---

# Part 9 — Efficiency, Complexity, and Design Trade-offs

The evaluator will ask about performance, scalability, complexity, caching, memory, and visualization. Here are the answers, organized by question.

---

## Q1 — How efficient is your algorithm?

### 30-second answer
The pipeline is efficient for the benchmark sizes. Parsing is linear in the number of lines. Graph construction and adjacency-building are linear in zones and connections, because every dict insert, set check, and list append is O(1). Pathfinding uses Dijkstra — O((V + E) log V) per call — and I call it once per route, which is a small number, usually 2 to 5. Scheduling is O(N × R), where N is the number of drones and R is the number of routes. The simulation dominates: each turn, I sort the active drones by path index, which is O(A log A) where A is the active drone count, then process each. Over T turns, that's O(T × N log N). For the project's scale — up to 15 drones and a few dozen zones — the whole run finishes in milliseconds. For much larger inputs, the simulation cost grows linearly with drones and turns, but the algorithm itself stays correct.



### Deep answer — Stage by stage

| Stage | Complexity | Notes |
|-------|-----------|-------|
| Parsing | O(L) | L = number of lines. One pass, no backtracking. |
| Graph construction | O(V + E) | V = zones, E = connections. Dict inserts and set lookups are O(1). |
| Adjacency build | O(V + E) | One pass over connections, each added twice. |
| Pathfinding (one call) | O((V + E) log V) | Dijkstra with a binary heap. |
| Pathfinding (R calls) | O(R × (V + E) log V) | R = number of routes found. Typically 2–5. |
| Scheduling | O(N × R) | N = drones. Greedy distribution loop. |
| Simulation | O(T × N log N) | T = total turns. Per turn: sort active drones, move each. |
| Renderer | O(moves per turn) | Linear in the output size. |

**Dominant cost:** For large N, the simulation. For large graphs, the pathfinding.

---

## Q2 — Can it work with a large number of drones?

### 30-second answer
Yes, up to the project's scale, and beyond for small maps. The scheduler's distribution loop is linear in drone count, so assigning many drones to a handful of routes is fast. The pathfinder is called up to max_paths=drones times, but in practice capacity limits it to a small number of routes — usually two to five — because zones and links saturate quickly. The simulation processes each active drone every turn, so its total cost is proportional to turns times drones, plus a sort of the active list per turn. That means for thousands of drones the simulation would slow down linearly, though it wouldn't break. Memory grows linearly too: one Drone object per drone, each holding a reference to a shared route list. For the benchmark maps with up to 15 drones, every stage is trivial. The design scales gracefully until inputs become very large.



### Where large N hurts

- **Pathfinding**: `find_paths` is called with `max_paths=drones`. If there are 1000 drones and 1000 possible routes, it runs Dijkstra up to 1000 times. This is the worst case, but in practice capacity limits the number of routes to a small number (2–10) because zones and links saturate quickly.
- **Scheduling**: `distribute()` is O(N × R). For N = 1000, R = 10, this is 10,000 operations. Negligible.
- **Simulation**: each turn, all active drones are processed. If 1000 drones are all active, that's 1000 operations per turn. Over, say, 100 turns, that's 100,000 operations. Still fast, but the sort is O(A log A) per turn — the biggest per-turn cost.
- **Memory**: each drone is one `Drone` object with a path list. 1000 drones × path length 10 = 10,000 strings referenced. Fine.

### Would it scale to millions of drones?
No — the simulation would be too slow for real-time, and memory would grow linearly. But for this project's scope, the algorithm is more than sufficient.

---

## Q3 — What is the complexity?

### 30-second answer
The overall complexity is O(L + (V + E) + R × (V + E) log V + N × R + T × N log N). Breaking it down: parsing is O(L) in the number of lines. Graph building and adjacency are O(V + E). Pathfinding is Dijkstra, O((V + E) log V) per call, repeated R times for R routes. Scheduling is O(N × R). And the simulation is O(T × N log N), where T is the number of turns and N is the number of drones — the log factor comes from sorting active drones each turn, which keeps leaders moving first so followers see the right capacity. For the benchmark sizes, R is small and T is small, so the dominant term is essentially the simulation, and everything runs in well under a second.


Overall: **O((V + E) log V × R + T × N log N)**, where:
- V = number of zones
- E = number of connections
- R = number of routes (≤ number of drones)
- T = number of turns
- N = number of drones

Parsing and graph building are O(L) and O(V + E). Pathfinding is Dijkstra repeated R times. Simulation is turn-by-turn, sorting drones each turn.

### Detailed complexity per component

| Component | Complexity | Reason |
|-----------|-----------|--------|
| `Parser.parse_file` | O(L) | One pass over lines |
| `Graph.add_zone` | O(1) amortized | Dict insert + set check |
| `Graph.add_connection` | O(1) amortized | Two membership checks + set add |
| `Graph.build_adjacency` | O(V + E) | One pass over connections, each added twice |
| `Graph.neighbours` | O(1) | Dict lookup |
| `Graph.connection_between` | O(deg) | Scan neighbor list — small |
| `PathFinder.shortest_path` | O((V + E) log V) | Dijkstra with heap |
| `PathFinder.find_paths` | O(R × (V + E) log V) | R runs |
| `Scheduler._spacing` | O(path length) | Scan path |
| `Scheduler.distribute` | O(N × R) | N drones × R routes |
| `Simulation.play_turn` | O(A log A + A) | A = active drones |
| `Simulation` total | O(T × A log A) | Over T turns |
| `Renderer.render` | O(moves) | Linear in output size |

**Overall:** O(L + (V + E) + R × (V + E) log V + N × R + T × N log N).

**Simplified for small R and V:** O(L + T × N log N). The simulation dominates.

---

## Q4 — Are you recalculating or caching paths?

### 30-second answer
**Paths are computed once and cached.** The `find_paths` call runs before the simulation starts. It returns a list of routes stored in `Simulation.paths`. Each drone is assigned to one route at creation and follows it without recalculating. The graph's adjacency list is also cached — built once during parsing, looked up O(1) during pathfinding and simulation.

### What is cached

| Item | Where | When built | When used |
|------|-------|-----------|-----------|
| Adjacency list | `Graph._adjacency` | `build_adjacency()` after parsing | Every `neighbours()` call |
| Routes | `Simulation.paths` | `PathFinder.find_paths()` before simulation | Assigning drones, checking next zone |
| Zone capacities | `Zone.capacity()` | On demand (cheap O(1)) | Every `_can_enter_zone` call |
| Link capacities | `Connection.max_link_capacity` | Stored on the object | Every `_link_has_room` call |
| Drone paths | `Drone.path` | At drone creation | Every move |

### What is NOT cached

- **Dynamic occupancy counts** — `drones_in_zone` and `drones_on_link` change every turn. They must be live, so they're updated in place.
- **Next zone names** — `path[path_index + 1]` is an O(1) list lookup, so caching it would be premature optimization.
- **Connections between adjacent zones** — `connection_between(a, b)` scans a neighbor list. The list is short (usually 1–4 entries), so caching the result would add complexity for no real gain.

### Why this matters
- **No recalculation mid-flight.** A drone never changes its route. This makes the simulation deterministic and simple.
- **O(1) lookups in the hot loop.** The simulation runs many turns; every lookup in the inner loop is a dict or list access.
- **Trade-off:** If the map or capacity changed mid-simulation, the cache would be stale. But the map is fixed after parsing, so this never happens.

---

## Q5 — How does it impact memory usage?

### 30-second answer
Memory is linear in the input size and the number of drones. Zones and connections each become one object; adjacency adds two entries per connection — one in each direction. Paths are stored as lists of zone names, and since all drones on the same route share the same list reference, the per-drone cost is just the Drone object itself. Occupancy dicts are O(V) and O(E). The waiting queue is O(N). I never store history: each turn's moves are printed and discarded, so memory doesn't grow with time. For a benchmark map with, say, 50 zones, 100 connections, and 20 drones on paths of length 10, the total footprint is a few kilobytes. Even with thousands of zones and drones, we'd stay in the low megabytes.



### Memory breakdown

| Component | Space | Notes |
|-----------|-------|-------|
| `Graph.zones` | O(V) | One Zone object per zone |
| `Graph.connections` | O(E) | One Connection object per link |
| `Graph._connection_keys` | O(E) | One tuple per connection |
| `Graph._adjacency` | O(V + 2E) | Each connection appears in two neighbor lists |
| `Simulation.paths` | O(R × path_length) | R routes, each a list of zone names |
| `Simulation.active_drones` | O(N) | One Drone per active drone |
| `Simulation.finished_drones` | O(N) | One Drone per finished drone |
| `Simulation.drones_in_zone` | O(V) | Dict of zone → count |
| `Simulation.drones_on_link` | O(E) | Dict of key → count |
| `Simulation._drone_link` | O(N) | Dict of drone_id → link key |
| `Simulation.waiting` | O(N) | List of pending (id, route) pairs |

**Total:** O(V + E + N × path_length).

### What is NOT stored
- **No history of previous turns.** Each turn's moves are printed and discarded. Memory doesn't grow with time.
- **No copies of zones or connections.** Every reference points to the same object.
- **No redundant path copies.** All drones on the same route share the same `path` list.

### Practical numbers
- V = 50, E = 100, N = 20, path_length = 10 → ~3 KB of dict entries + ~2 KB of strings.
- V = 1000, E = 5000, N = 1000, path_length = 20 → ~1 MB total.

For any realistic fly-in map, memory is a non-issue.

---

## Q6 — How does your visual representation enhance understanding of the simulation?

### 30-second answer
Every zone can declare a color in its metadata block. The renderer looks up that color in a dictionary of ANSI codes and wraps the destination zone name in it, so zones appear in their assigned color in the terminal. This makes routes visually distinguishable — you can follow a drone's path by watching which colors appear in sequence, and it's especially useful when several routes converge on the same hub. A drone on a link prints with no color, which visually separates "in transit" from "landed." I check sys.stdout.isatty() before emitting any codes, so piped output stays plain — meaning tests, greps, and file diffs all work on clean text. If a color name is unknown, COLORS.get(name, "") returns an empty string, so the renderer falls back to plain text without crashing. The result: pretty in the terminal, safe everywhere else.



### Why this matters

**1. Route distinction.**
On a complex map with several routes, colors make each zone visually distinct. You can follow a drone's path by watching which colors appear in sequence.

**2. Instant recognition of in-transit state.**
A drone on a link prints as `D1-A-B` (no zone color), while a landed drone prints as `D1-zoneA` (colored). This makes the two-turn restricted-zone crossing visually obvious.

**3. Debugging aid.**
When a drone doesn't move as expected, colors reveal whether it's stuck in a zone or blocked on a link.

**4. Terminal-aware.**
`sys.stdout.isatty()` returns `True` only when output goes to a terminal. So:
- Interactive runs → colors, easy to read.
- Piped to a file or another program → no escape codes, clean output.
- Captured by a test → exact string comparison works without stripping ANSI codes.

**5. Color names come from the map.**
The subject allows a `color=` metadata key on zones. The renderer uses exactly that name (`red`, `blue`, `purple`, ...), so the map author controls the visualization. If a color is unknown, the renderer silently falls back to plain text (`COLORS.get(name, "")`) — no crash.

### Code sketch

```python
COLORS = {"red": "\033[31m", "blue": "\033[34m", ...}
RESET = "\033[0m"

def render(self, moves):
    result = []
    for move in moves:
        drone, _, destination = move.partition('-')
        zone = self.graph.zones.get(destination)
        if zone and zone.color and self.use_color:
            code = COLORS.get(zone.color.lower(), "")
            result.append(f"{drone}-{code}{destination}{RESET}")
        else:
            result.append(move)
    return " ".join(result)
```

### Trade-off
ANSI codes are terminal-specific. If the output were piped to a non-terminal (say, a file used as a golden reference), the codes would corrupt it. The `isatty()` check eliminates this risk. The result: pretty in the terminal, clean everywhere else.

---

## Q7 — What are the main design trade-offs?

### 30-second answer
Three trade-offs. First, single-pass parsing versus two-pass: single-pass enforces the subject's rule that connections only link previously defined zones, at the cost of rejecting forward references — which the subject wants. Second, greedy multiple-path search versus optimal disjoint paths: greedy Dijkstra is simple, fast, and hits the benchmark targets; finding the true maximum set of disjoint paths requires Suurballe's algorithm, which is significantly more complex. Third, greedy drone distribution versus optimal load balancing: my scheduler assigns each drone to the route where it finishes earliest — O(N × R) and deterministic; optimal distribution would need a load-balancing solver. In each case, I prioritized simplicity and correctness over theoretical optimality, which matches the project's scope and lets the entire simulation finish in milliseconds on every benchmark map.



1. **Single-pass parsing vs. two-pass.** Single-pass enforces the subject's rule that connections only link previously defined zones, at the cost of rejecting forward references. This matches the spec.

2. **Greedy multiple-path search vs. optimal disjoint paths.** Greedy Dijkstra is simple, fast, and works well on benchmark maps. Finding the true maximum set of disjoint paths is a harder problem (Suurballe's algorithm) that I chose not to implement.

3. **Greedy drone distribution vs. optimal load balancing.** The scheduler assigns each drone to the route where it finishes earliest. This is O(N × R) and hits the benchmark targets. Optimal distribution would require solving a load-balancing problem.

In each case, the choice prioritizes **simplicity and correctness** over **optimality**, matching the project's scope.

### Why these trade-offs are acceptable

- **Single-pass:** required by the subject.
- **Greedy paths:** R is small (≤ number of drones). Even if greedy finds fewer routes than optimal, the scheduler distributes drones across what it does find, and the benchmarks pass.
- **Greedy distribution:** the marginal gain from optimal distribution is small; the complexity isn't worth it.

---

## Q8 — Defense-ready one-liners

| Question | One-line answer |
|----------|-----------------|
| How efficient? | Linear in input, O((V + E) log V) per route, O(T × N log N) total for simulation. |
| Large number of drones? | Yes for the project's scale. Simulation cost is linear in drones; pathfinding is bounded by route count. |
| Complexity? | O(L + (V + E) + R × (V + E) log V + N × R + T × N log N). |
| Recalculating or caching? | Paths and adjacency are cached once. Occupancy counts are live. |
| Memory usage? | O(V + E + N × path_length). A few KB for benchmark maps. |
| Visualization? | Colors from map metadata; `isatty()` guards so piped output stays plain. |
| Design trade-offs? | Greedy where optimal is complex; single-pass where required by spec. |

---

# End of Part 9