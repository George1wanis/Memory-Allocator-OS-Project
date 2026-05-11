"""
=============================================================================
  MEMORY ALLOCATION PROJECT — SEGMENTATION
  CS / Operating Systems — MIT
  Author: Senior Implementation (25+ years experience)
=============================================================================

CONCEPT OVERVIEW (Read this first!)
-------------------------------------
In real operating systems, programs don't occupy one big chunk of memory.
Instead, they are split into logical SEGMENTS: Code, Data, Stack, Heap, etc.
Each segment is placed INDEPENDENTLY into physical memory wherever there is
room. This is called SEGMENTATION.

The OS keeps track of two things:
  1. HOLES (free regions) — where no process lives yet.
  2. ALLOCATED PARTITIONS — which segment of which process is where.

Every time a process requests memory, the OS must find holes big enough
for each segment. Two classic strategies exist:
  • FIRST-FIT  → grab the first hole that is large enough. Fast.
  • BEST-FIT   → grab the smallest hole that still fits. Less waste.

When a process finishes (deallocation), its segments are released back
as holes. Adjacent holes are MERGED ("coalesced") to avoid fragmentation.
=============================================================================
"""

# ─────────────────────────────────────────────────────────────────────────────
# DATA STRUCTURES
# ─────────────────────────────────────────────────────────────────────────────

class MemoryManager:
    """
    The central brain of this simulation.

    Internal state (three lists that are always kept sorted and consistent):
      self.total_memory   — total bytes of RAM in this simulation
      self.holes          — list of free memory blocks (sorted by start address)
      self.allocated      — list of placed segments
      self.segment_tables — per-process segment table (base + limit for each seg)

    Think of physical memory as a number line from address 0 to total_memory-1.
    Holes are gaps on that line; allocated segments fill the gaps.
    """

    def __init__(self, total_memory: int):
        """
        Set up a fresh memory system.

        Parameters
        ----------
        total_memory : int
            Total bytes of simulated physical RAM.
        """
        # Total physical memory size (e.g. 1024 bytes)
        self.total_memory = total_memory

        # ── FREE HOLES TABLE ──────────────────────────────────────────────────
        # Each entry: {"start": <address>, "size": <bytes>}
        # Initially the entire memory is one big hole.
        # The user may later pre-define specific holes (see add_initial_hole).
        self.holes: list[dict] = []

        # ── ALLOCATED PARTITIONS TABLE ────────────────────────────────────────
        # Each entry: {"process": "P1", "segment": "Code", "start": 100, "size": 50}
        self.allocated: list[dict] = []

        # ── SEGMENT TABLES (one per process) ──────────────────────────────────
        # segment_tables["P1"] = [{"segment": "Code", "base": 100, "limit": 50}, ...]
        # "base"  = physical start address of the segment
        # "limit" = size of the segment (CPU uses base+limit for bounds checking)
        self.segment_tables: dict[str, list[dict]] = {}

    # ─────────────────────────────────────────────────────────────────────────
    # SETUP HELPERS
    # ─────────────────────────────────────────────────────────────────────────

    def add_initial_hole(self, start: int, size: int) -> bool:
        """
        Register a pre-existing free hole at the given start address.

        This lets the user manually describe the initial memory layout
        (e.g., "there is already a hole from address 0, size 200").

        The method validates that the hole fits inside total memory and
        does not overlap with any already-registered hole.

        Returns True on success, False if the hole is invalid.
        """
        end = start + size  # one-past-the-end address of this hole

        # Guard: hole must not exceed physical memory
        if end > self.total_memory:
            print(f"  [ERROR] Hole {start}–{end-1} exceeds total memory ({self.total_memory}).")
            return False

        # Guard: hole must not overlap with an existing hole
        for h in self.holes:
            h_end = h["start"] + h["size"]
            # Two intervals [a,b) and [c,d) overlap when a < d and c < b
            if start < h_end and h["start"] < end:
                print(f"  [ERROR] Hole {start}–{end-1} overlaps with existing hole "
                      f"{h['start']}–{h_end-1}.")
                return False

        # All good — add it and keep the list sorted by start address
        self.holes.append({"start": start, "size": size})
        self.holes.sort(key=lambda h: h["start"])
        return True

    # ─────────────────────────────────────────────────────────────────────────
    # ALLOCATION ALGORITHMS
    # ─────────────────────────────────────────────────────────────────────────

    def allocate_process(self, process_name: str,
                         segments: list[tuple[str, int]],
                         algorithm: str) -> bool:
        """
        Try to place ALL segments of a process into free holes.

        Parameters
        ----------
        process_name : str
            E.g. "P1"
        segments : list of (segment_name, size)
            E.g. [("Code", 50), ("Data", 200), ("Stack", 100)]
        algorithm : str
            "first" for First-Fit, "best" for Best-Fit

        Returns True if ALL segments were placed successfully.
        Returns False (and rolls back any partial allocation) if even one
        segment cannot be placed.

        WHY roll back?
        If P1 needs Code=50 and Data=200, and Code fits but Data doesn't,
        we must NOT leave Code floating in memory — the whole process fails.
        This is called an ATOMIC operation (all-or-nothing).
        """
        if process_name in self.segment_tables:
            print(f"  [ERROR] Process '{process_name}' is already in memory.")
            return False

        # Work on a COPY of the holes list so we can roll back if anything fails.
        # This is a classic "tentative commit" pattern used in OS kernels.
        tentative_holes = [h.copy() for h in self.holes]
        placements: list[dict] = []     # segments we successfully place

        for seg_name, seg_size in segments:
            # ── pick the right search function ────────────────────────────────
            if algorithm == "first":
                hole_idx = self._first_fit(tentative_holes, seg_size)
            else:  # "best"
                hole_idx = self._best_fit(tentative_holes, seg_size)

            if hole_idx == -1:
                # This segment has no home → entire process fails
                print(f"  [FAIL] Segment '{seg_name}' (size={seg_size}) of process "
                      f"'{process_name}' cannot fit in any hole. "
                      f"Process allocation aborted.")
                return False  # tentative_holes is discarded; self.holes unchanged

            # ── carve the segment out of the chosen hole ───────────────────
            chosen_hole = tentative_holes[hole_idx]
            seg_start   = chosen_hole["start"]

            # Record where this segment landed
            placements.append({
                "process":  process_name,
                "segment":  seg_name,
                "start":    seg_start,
                "size":     seg_size
            })

            # Shrink the hole from the left
            #   Before:  [  hole_start ............. hole_end ]
            #   After:   [ seg ] [  remaining_hole ........... ]
            remaining = chosen_hole["size"] - seg_size
            if remaining == 0:
                # Hole is fully consumed — remove it
                tentative_holes.pop(hole_idx)
            else:
                # Hole still has leftover space — update its start and size
                tentative_holes[hole_idx]["start"] += seg_size
                tentative_holes[hole_idx]["size"]   = remaining

        # ── All segments placed successfully → COMMIT ──────────────────────
        self.holes = tentative_holes                # replace the real hole list
        self.allocated.extend(placements)           # register all new segments

        # Build the segment table for this process
        self.segment_tables[process_name] = [
            {"segment": p["segment"], "base": p["start"], "limit": p["size"]}
            for p in placements
        ]

        print(f"  [OK] Process '{process_name}' allocated successfully "
              f"using {'First-Fit' if algorithm == 'first' else 'Best-Fit'}.")
        return True

    # ─────────────────────────────────────────────────────────────────────────
    # FIRST-FIT ALGORITHM
    # ─────────────────────────────────────────────────────────────────────────

    def _first_fit(self, holes: list[dict], size: int) -> int:
        """
        Scan the holes list from the beginning (lowest address) and return
        the INDEX of the FIRST hole whose size >= requested size.

        Returns -1 if no such hole exists.

        TIME COMPLEXITY: O(n) where n = number of holes.

        ADVANTAGE : Very fast — stops as soon as it finds a fit.
        DISADVANTAGE: May leave many small leftover fragments at low addresses,
                      causing external fragmentation over time.
        """
        for i, hole in enumerate(holes):
            if hole["size"] >= size:
                return i        # found it — return index, stop immediately
        return -1               # no hole is large enough

    # ─────────────────────────────────────────────────────────────────────────
    # BEST-FIT ALGORITHM
    # ─────────────────────────────────────────────────────────────────────────

    def _best_fit(self, holes: list[dict], size: int) -> int:
        """
        Scan ALL holes and return the INDEX of the hole whose size is the
        SMALLEST value that is still >= requested size.

        Returns -1 if no hole is large enough.

        TIME COMPLEXITY: O(n) — must look at every hole, unlike First-Fit.

        ADVANTAGE : Leaves the smallest possible leftover fragment, so large
                    holes stay large for future big allocations.
        DISADVANTAGE: The tiny leftover fragments it creates may be too small
                      ever to be reused → "unusable slivers" problem.
        """
        best_idx  = -1          # index of the best candidate found so far
        best_size = float("inf")  # size of that candidate (start absurdly large)

        for i, hole in enumerate(holes):
            if hole["size"] >= size:            # hole fits at all?
                if hole["size"] < best_size:    # is it smaller than our best so far?
                    best_size = hole["size"]
                    best_idx  = i

        return best_idx

    # ─────────────────────────────────────────────────────────────────────────
    # DEALLOCATION
    # ─────────────────────────────────────────────────────────────────────────

    def deallocate_process(self, process_name: str) -> bool:
        """
        Remove ALL segments of the named process from memory and return
        their address ranges back to the holes list.

        After releasing, adjacent holes are MERGED (coalesced) into one
        larger hole.  This is critical — without merging, you end up with
        many small holes that together could satisfy a request but
        individually cannot (EXTERNAL FRAGMENTATION).

        Returns True on success, False if the process is not in memory.
        """
        if process_name not in self.segment_tables:
            print(f"  [ERROR] Process '{process_name}' is not in memory.")
            return False

        # Collect all segments belonging to this process
        freed_segments = [
            entry for entry in self.allocated
            if entry["process"] == process_name
        ]

        # Remove them from the allocated list
        self.allocated = [
            entry for entry in self.allocated
            if entry["process"] != process_name
        ]

        # Convert each freed segment into a new hole
        for seg in freed_segments:
            self.holes.append({"start": seg["start"], "size": seg["size"]})

        # Remove the process's segment table
        del self.segment_tables[process_name]

        # Re-sort all holes by start address (necessary before merging)
        self.holes.sort(key=lambda h: h["start"])

        # ── MERGE ADJACENT HOLES ──────────────────────────────────────────
        # Example before merge: [hole(50,100), hole(150,80), hole(230,200)]
        #                         start=50 size=100 end=150
        #                                  start=150 size=80 end=230
        # These two are adjacent (50+100 == 150) → merge into hole(50,180)
        self.holes = self._merge_holes(self.holes)

        print(f"  [OK] Process '{process_name}' deallocated. "
              f"Freed {len(freed_segments)} segment(s), holes coalesced.")
        return True

    def _merge_holes(self, holes: list[dict]) -> list[dict]:
        """
        Given a list of holes SORTED by start address, merge any pair
        of holes that are physically adjacent in memory.

        Example:
          Input : [{start:0, size:50}, {start:50, size:30}, {start:100, size:40}]
          Output: [{start:0, size:80}, {start:100, size:40}]
          (first two are adjacent: 0+50=50 == start of second hole)

        This is a classic LINEAR SCAN merge — O(n).
        """
        if not holes:
            return []

        merged = [holes[0].copy()]   # start with the first hole as our accumulator

        for i in range(1, len(holes)):
            current  = holes[i]
            previous = merged[-1]    # the last hole in our merged list

            prev_end = previous["start"] + previous["size"]

            if prev_end == current["start"]:
                # Adjacent! Extend the previous hole to swallow this one.
                previous["size"] += current["size"]
            else:
                # Not adjacent — start a new entry in the merged list.
                merged.append(current.copy())

        return merged

    # ─────────────────────────────────────────────────────────────────────────
    # DISPLAY / VISUALIZATION
    # ─────────────────────────────────────────────────────────────────────────

    def display_memory_layout(self):
        """
        Print an ASCII art drawing of physical memory from address 0 at the
        top to total_memory-1 at the bottom.

        Each block shows its start address, contents (process+segment or FREE),
        and end address.  The height of each block is proportional to its size
        relative to total memory (scaled to a fixed canvas height).
        """
        CANVAS_HEIGHT = 40  # total character rows for the diagram

        print("\n" + "=" * 50)
        print("        PHYSICAL MEMORY LAYOUT")
        print("=" * 50)
        print(f"  Address 0 (top) → {self.total_memory - 1} (bottom)")
        print("-" * 50)

        # Build a unified, sorted list of ALL regions (allocated + holes)
        regions = []

        for seg in self.allocated:
            regions.append({
                "start":   seg["start"],
                "size":    seg["size"],
                "label":   f"{seg['process']}: {seg['segment']}",
                "is_free": False
            })

        for hole in self.holes:
            regions.append({
                "start":   hole["start"],
                "size":    hole["size"],
                "label":   "FREE",
                "is_free": True
            })

        # Sort by start address so we draw from top to bottom
        regions.sort(key=lambda r: r["start"])

        # Draw each region
        for region in regions:
            # How many character rows should this region occupy?
            # We scale relative to total memory.
            height = max(1, round(region["size"] / self.total_memory * CANVAS_HEIGHT))

            start_addr = region["start"]
            end_addr   = region["start"] + region["size"] - 1
            label      = region["label"]
            filler     = "░░░" if region["is_free"] else "███"

            # Top border of this region
            print(f"  {start_addr:>6} ┌{'─' * 34}┐")

            # Middle rows (content)
            # Center the label on a middle row
            mid = height // 2
            for row in range(height):
                if row == mid:
                    # Print the label centered in the block
                    content = f" {label} ".center(34)
                    print(f"         │{content}│")
                else:
                    print(f"         │{'  ' + filler * 10 + '  ':^34}│")

            # Bottom border
            print(f"  {end_addr:>6} └{'─' * 34}┘")

        print("=" * 50)

    def display_holes_table(self):
        """
        Print the FREE PARTITIONS (Holes) Table.
        Shows every free region: its index, start address, size, and end address.
        """
        print("\n┌─────────────────────────────────────────────┐")
        print("│           FREE PARTITIONS (HOLES) TABLE      │")
        print("├──────┬────────────────┬──────────┬───────────┤")
        print("│  #   │  Start Address │   Size   │    End    │")
        print("├──────┼────────────────┼──────────┼───────────┤")

        if not self.holes:
            print("│              (no free holes)                  │")
        else:
            for i, hole in enumerate(self.holes):
                end = hole["start"] + hole["size"] - 1
                print(f"│  {i:<3} │  {hole['start']:<14} │  {hole['size']:<7} │  {end:<8} │")

        print("└──────┴────────────────┴──────────┴───────────┘")

    def display_allocated_table(self):
        """
        Print the ALLOCATED PARTITIONS Table.
        Shows every placed segment: which process, which segment, start, size, end.
        """
        print("\n┌──────────────────────────────────────────────────────────────┐")
        print("│                  ALLOCATED PARTITIONS TABLE                   │")
        print("├─────────┬──────────────┬──────────────┬──────────┬────────────┤")
        print("│ Process │   Segment    │    Start     │   Size   │    End     │")
        print("├─────────┼──────────────┼──────────────┼──────────┼────────────┤")

        if not self.allocated:
            print("│                    (nothing allocated)                        │")
        else:
            for entry in self.allocated:
                end = entry["start"] + entry["size"] - 1
                print(f"│ {entry['process']:<7} │ {entry['segment']:<12} │ "
                      f"{entry['start']:<12} │ {entry['size']:<8} │ {end:<10} │")

        print("└─────────┴──────────────┴──────────────┴──────────┴────────────┘")

    def display_segment_tables(self, process_name: str = None):
        """
        Print the SEGMENT TABLE for one process (or all processes if
        process_name is None).

        A segment table is the data structure the CPU/OS uses to translate
        a logical address (segment #, offset) into a physical address:
            physical_address = base + offset
            (offset must be < limit, otherwise it's an illegal access)
        """
        targets = ([process_name] if process_name
                   else list(self.segment_tables.keys()))

        for pname in targets:
            if pname not in self.segment_tables:
                print(f"  [INFO] No segment table for '{pname}'.")
                continue

            print(f"\n  Segment Table for Process: {pname}")
            print(f"  ┌──────┬──────────────┬──────────┬──────────┐")
            print(f"  │  #   │   Seg Name   │  Base    │  Limit   │")
            print(f"  ├──────┼──────────────┼──────────┼──────────┤")

            for idx, entry in enumerate(self.segment_tables[pname]):
                print(f"  │  {idx:<3} │ {entry['segment']:<12} │ "
                      f"{entry['base']:<8} │ {entry['limit']:<8} │")

            print(f"  └──────┴──────────────┴──────────┴──────────┘")
            print(f"    Logical→Physical: physical = base + offset  (offset < limit)")

    def display_all(self, process_name: str = None):
        """
        Convenience: draw memory layout, then both tables, then segment tables.
        Called after every allocation/deallocation so the user always sees the
        current state.
        """
        self.display_memory_layout()
        self.display_holes_table()
        self.display_allocated_table()
        if self.segment_tables:
            print("\n" + "─" * 50)
            print("  SEGMENT TABLES (all active processes)")
            self.display_segment_tables()
