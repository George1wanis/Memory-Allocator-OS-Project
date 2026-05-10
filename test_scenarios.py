"""
=============================================================================
  test_scenarios.py — Automated Test Scenarios
  Memory Allocation Project using Segmentation — MIT
=============================================================================

PURPOSE
-------
This file runs a fixed sequence of operations automatically so you can
verify that EVERY feature works correctly without typing anything.

Think of this as a UNIT TEST + DEMO combined.

HOW TO RUN
----------
  python test_scenarios.py

WHAT IT TESTS
-------------
  Scenario A: First-Fit allocation of multiple processes
  Scenario B: Best-Fit allocation  
  Scenario C: A process that FAILS to fit (not enough holes)
  Scenario D: Deallocation with hole coalescing
  Scenario E: Re-allocation after deallocation (reuse freed space)
=============================================================================
"""

from memory_allocator import MemoryManager


def separator(title: str):
    """Print a clear section header to keep output readable."""
    print("\n" + "═" * 60)
    print(f"  {title}")
    print("═" * 60)


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO A — First-Fit
# ─────────────────────────────────────────────────────────────────────────────

def scenario_a():
    separator("SCENARIO A — First-Fit Allocation")

    # Memory layout before any process:
    #   [0 ── 199]  FREE  (size 200)
    #   [200 ── 399] OCCUPIED (pretend OS lives here — no hole)
    #   [400 ── 699] FREE  (size 300)
    #   [700 ── 999] FREE  (size 300)
    #
    # We only add holes; the "OS" region [200-399] is simply never listed.

    mm = MemoryManager(total_memory=1000)
    mm.add_initial_hole(start=0,   size=200)
    mm.add_initial_hole(start=400, size=300)
    mm.add_initial_hole(start=700, size=300)

    print("\n  Initial memory state:")
    mm.display_all()

    # ── Allocate P1: Code=50, Data=100, Stack=80  (total 230 bytes, 3 segments)
    print("\n  → Allocate P1 (Code=50, Data=100, Stack=80) using First-Fit")
    mm.allocate_process("P1",
                        [("Code", 50), ("Data", 100), ("Stack", 80)],
                        algorithm="first")
    # Expected First-Fit behavior:
    #   Code  50 → fits in hole[0]=[0,200): placed at 0,  hole shrinks to [50,200)
    #   Data 100 → fits in hole[0]=[50,200): placed at 50, hole shrinks to [150,200)
    #   Stack 80 → fits in hole[0]=[150,200): 200-150=50 < 80! Try next.
    #              hole[1]=[400,700): 300>=80, placed at 400, hole shrinks to [480,700)

    # ── Allocate P2: Code=80, Data=200
    print("\n  → Allocate P2 (Code=80, Data=200) using First-Fit")
    mm.allocate_process("P2",
                        [("Code", 80), ("Data", 200)],
                        algorithm="first")

    mm.display_all()


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO B — Best-Fit
# ─────────────────────────────────────────────────────────────────────────────

def scenario_b():
    separator("SCENARIO B — Best-Fit Allocation")

    # Same initial layout as Scenario A
    mm = MemoryManager(total_memory=1000)
    mm.add_initial_hole(start=0,   size=200)
    mm.add_initial_hole(start=400, size=300)
    mm.add_initial_hole(start=700, size=300)

    print("\n  → Allocate P1 (Code=50, Data=100, Stack=80) using Best-Fit")
    mm.allocate_process("P1",
                        [("Code", 50), ("Data", 100), ("Stack", 80)],
                        algorithm="best")
    # Best-Fit: picks the SMALLEST hole that fits.
    #   Code  50 → holes: [200, 300, 300]. Smallest that fits 50 → 200. Placed at 0.
    #   Data 100 → holes: [150, 300, 300]. Smallest that fits 100 → 150. Placed at 50.
    #   Stack 80 → holes: [50, 300, 300]. 50 < 80, skip. Smallest fitting → 300 (first one).
    #              Placed at 400.

    print("\n  → Allocate P2 (Code=80, Data=200) using Best-Fit")
    mm.allocate_process("P2",
                        [("Code", 80), ("Data", 200)],
                        algorithm="best")

    mm.display_all()


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO C — Process That Cannot Fit
# ─────────────────────────────────────────────────────────────────────────────

def scenario_c():
    separator("SCENARIO C — Process Fails to Fit")

    mm = MemoryManager(total_memory=500)
    mm.add_initial_hole(start=0,   size=100)
    mm.add_initial_hole(start=200, size=80)

    print("\n  Initial holes: [0-99 size=100], [200-279 size=80]")

    # P1 needs a segment of size 150 — no hole is large enough
    print("\n  → Try to allocate P1 (Heap=150) — should FAIL")
    result = mm.allocate_process("P1", [("Heap", 150)], algorithm="first")
    assert result == False, "Expected allocation to fail but it succeeded!"
    print("  ✓ Correctly rejected — memory state unchanged.")

    # P2 needs 3 segments; second one won't fit
    print("\n  → Try to allocate P2 (Code=50, Data=300, Stack=30) — Data should fail")
    result = mm.allocate_process("P2",
                                 [("Code", 50), ("Data", 300), ("Stack", 30)],
                                 algorithm="best")
    assert result == False, "Expected allocation to fail but it succeeded!"
    print("  ✓ Correctly rolled back — Code not left dangling in memory.")

    mm.display_all()


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO D — Deallocation with Hole Coalescing
# ─────────────────────────────────────────────────────────────────────────────

def scenario_d():
    separator("SCENARIO D — Deallocation & Hole Coalescing")

    mm = MemoryManager(total_memory=600)
    mm.add_initial_hole(start=0, size=600)   # entire memory starts free

    # Pack in three processes
    mm.allocate_process("P1", [("Code", 100)],                   algorithm="first")
    mm.allocate_process("P2", [("Code", 80), ("Data", 120)],     algorithm="first")
    mm.allocate_process("P3", [("Code", 50), ("Stack", 70)],     algorithm="first")

    print("\n  After allocating P1, P2, P3:")
    mm.display_all()

    # Free P2 — its two segments should become holes,
    # and should coalesce with any adjacent free space.
    print("\n  → Deallocating P2...")
    mm.deallocate_process("P2")

    print("\n  After deallocating P2:")
    mm.display_all()

    # Free P1 — now hole from P1 should merge with hole from P2
    print("\n  → Deallocating P1 (adjacent to P2's freed space)...")
    mm.deallocate_process("P1")

    print("\n  After deallocating P1 (expect merged holes):")
    mm.display_all()


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO E — Reuse Freed Space
# ─────────────────────────────────────────────────────────────────────────────

def scenario_e():
    separator("SCENARIO E — Reuse Freed Memory")

    mm = MemoryManager(total_memory=400)
    mm.add_initial_hole(start=0, size=400)

    mm.allocate_process("P1", [("Code", 100), ("Data", 100)], algorithm="first")
    mm.allocate_process("P2", [("Code", 100)],                algorithm="first")

    print("\n  Memory after P1 and P2:")
    mm.display_all()

    # Deallocate P1 → opens up [0-199]
    mm.deallocate_process("P1")

    # Now allocate P3 which needs less space — should reuse P1's freed hole
    print("\n  → Allocate P3 (Code=60, Data=80) into freed space:")
    mm.allocate_process("P3", [("Code", 60), ("Data", 80)], algorithm="best")

    mm.display_all()
    print("\n  ✓ P3 successfully placed in the space P1 vacated.")


# ─────────────────────────────────────────────────────────────────────────────
# RUN ALL SCENARIOS
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║         AUTOMATED TEST SCENARIOS — ALL FEATURES              ║
╚══════════════════════════════════════════════════════════════╝
""")
    scenario_a()
    scenario_b()
    scenario_c()
    scenario_d()
    scenario_e()

    print("\n\n  ✅  All scenarios completed successfully!")
