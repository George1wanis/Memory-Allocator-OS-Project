"""
=============================================================================
  main.py — Interactive Entry Point
  Memory Allocation Project using Segmentation
  MIT Operating Systems Assignment
=============================================================================

HOW TO RUN
----------
  python main.py

QUICK DEMO (follow these steps once the program starts)
  1. Enter total memory: 1000
  2. Enter number of holes: 2
     Hole 1 → start=0,   size=200
     Hole 2 → start=500, size=300
  3. Allocate P1 (first-fit):  2 segments — Code:50, Data:150
  4. Allocate P2 (best-fit):   3 segments — Code:80, Data:200, Stack:100
  5. Deallocate P1
  6. See memory diagram after each step
=============================================================================
"""

# We import our MemoryManager class from the other file we wrote.
# Python lets you split a program across multiple files — good software design!
from memory_allocator import MemoryManager


# ─────────────────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS  (small utilities that make main() easier to read)
# ─────────────────────────────────────────────────────────────────────────────

def print_banner():
    """Print a decorative welcome banner when the program starts."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║       MEMORY ALLOCATION SIMULATOR — SEGMENTATION             ║
║       CS / Operating Systems — MIT                           ║
║                                                              ║
║  Concepts:  First-Fit  |  Best-Fit  |  Hole Coalescing       ║
╚══════════════════════════════════════════════════════════════╝
""")


def get_int(prompt: str, min_val: int = 1) -> int:
    """
    Prompt the user for an integer and keep asking until they give a valid one.
    This is called INPUT VALIDATION — never trust raw user input!

    Parameters
    ----------
    prompt  : The message shown to the user.
    min_val : The minimum acceptable value (default 1, so size is always > 0).
    """
    while True:
        try:
            value = int(input(prompt))
            if value < min_val:
                print(f"  Please enter a value ≥ {min_val}.")
            else:
                return value
        except ValueError:
            # int("abc") raises ValueError — catch it and ask again
            print("  Invalid input. Please enter a whole number.")


def get_choice(prompt: str, valid_choices: list[str]) -> str:
    """
    Prompt the user to pick one of the valid choices (case-insensitive).
    Keeps looping until a valid option is chosen.
    """
    choices_str = "/".join(valid_choices)
    while True:
        answer = input(f"{prompt} ({choices_str}): ").strip().lower()
        if answer in valid_choices:
            return answer
        print(f"  Please enter one of: {choices_str}")


def setup_memory() -> MemoryManager:
    """
    Walk the user through the initial memory configuration:
      1. Total memory size
      2. Initial free holes

    Returns a freshly constructed MemoryManager object.
    """
    print("\n── STEP 1: Configure Physical Memory ─────────────────────────")
    total = get_int("  Enter total memory size (bytes): ")

    # Create the manager with the given total size.
    # At this point the memory has NO holes yet (no free space defined).
    manager = MemoryManager(total)

    print("\n── STEP 2: Define Initial Free Holes ─────────────────────────")
    print("  (Holes are the free regions that already exist before any process runs)")
    num_holes = get_int("  How many initial holes? ", min_val=0)

    for i in range(num_holes):
        print(f"\n  Hole {i + 1}:")
        while True:
            start = get_int("    Start address: ", min_val=0)
            size  = get_int("    Size (bytes):  ")
            if manager.add_initial_hole(start, size):
                break   # hole accepted, move to next
            # If add_initial_hole returned False it already printed an error;
            # just loop and let the user try again.

    # Show what we have so far
    manager.display_all()
    return manager


def menu_allocate(manager: MemoryManager):
    """
    Ask the user for a process name, its segments, and the allocation
    algorithm, then attempt the allocation.
    """
    print("\n── ALLOCATE A PROCESS ─────────────────────────────────────────")

    process_name = input("  Process name (e.g. P1): ").strip().upper()
    if not process_name:
        print("  [ERROR] Process name cannot be empty.")
        return

    num_segments = get_int("  Number of segments: ")

    segments = []   # will hold (segment_name, size) tuples
    print("  Enter each segment's name and size:")
    for i in range(num_segments):
        seg_name = input(f"    Segment {i + 1} name (e.g. Code, Data, Stack): ").strip()
        if not seg_name:
            seg_name = f"Seg{i + 1}"
        seg_size = get_int(f"    Size of '{seg_name}' (bytes): ")
        segments.append((seg_name, seg_size))

    # Ask which algorithm to use
    algo = get_choice("  Allocation algorithm", ["first", "best"])

    # Attempt the allocation — the MemoryManager does all the heavy lifting
    success = manager.allocate_process(process_name, segments, algo)

    if success:
        # Show the updated memory state after successful allocation
        manager.display_all()
        print(f"\n  Segment table for '{process_name}':")
        manager.display_segment_tables(process_name)


def menu_deallocate(manager: MemoryManager):
    """
    Ask the user which process to deallocate, then remove it from memory.
    """
    print("\n── DEALLOCATE A PROCESS ───────────────────────────────────────")

    if not manager.segment_tables:
        print("  No processes are currently in memory.")
        return

    # Show which processes are loaded so the user knows what to pick
    print("  Processes in memory:", ", ".join(manager.segment_tables.keys()))

    process_name = input("  Enter process name to deallocate: ").strip().upper()
    success = manager.deallocate_process(process_name)

    if success:
        manager.display_all()


def menu_show(manager: MemoryManager):
    """Display the current state without changing anything."""
    print("\n── CURRENT MEMORY STATE ───────────────────────────────────────")
    manager.display_all()


def menu_segment_table(manager: MemoryManager):
    """Display the segment table for a specific process."""
    if not manager.segment_tables:
        print("  No processes are currently in memory.")
        return
    print("  Processes in memory:", ", ".join(manager.segment_tables.keys()))
    pname = input("  Enter process name: ").strip().upper()
    manager.display_segment_tables(pname)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN LOOP
# ─────────────────────────────────────────────────────────────────────────────

def main():
    """
    The entry point of the program.

    Pattern used here: SETUP ONCE, then loop forever on a MENU until the
    user decides to quit. This is called a REPL-style interface
    (Read-Eval-Print Loop) and is very common in OS demos and shells.
    """
    print_banner()

    # Step 1 & 2: configure memory size and initial holes
    manager = setup_memory()

    # ── Main menu loop ────────────────────────────────────────────────────────
    while True:
        print("""
┌─────────────────────────────────────────┐
│               MAIN MENU                 │
│  1. Allocate a process                  │
│  2. Deallocate a process                │
│  3. Show memory layout & tables         │
│  4. Show segment table for one process  │
│  5. Exit                                │
└─────────────────────────────────────────┘""")

        choice = input("  Your choice: ").strip()

        if choice == "1":
            menu_allocate(manager)
        elif choice == "2":
            menu_deallocate(manager)
        elif choice == "3":
            menu_show(manager)
        elif choice == "4":
            menu_segment_table(manager)
        elif choice == "5":
            print("\n  Goodbye! Memory simulation ended.\n")
            break
        else:
            print("  Invalid choice. Please enter 1–5.")


# ─────────────────────────────────────────────────────────────────────────────
# Python idiom: only call main() when THIS file is run directly,
# not when it is imported as a module by another file.
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()
