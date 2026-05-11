"""
=============================================================================
  gui.py — Desktop GUI for the Memory Allocation Simulator
  Memory Allocation Project using Segmentation — MIT OS Course
=============================================================================

HOW TO RUN
----------
  python gui.py

REQUIRES
--------
  Python 3.10+   (tkinter is included — no pip install needed)
  memory_allocator.py in the same folder

CONVERT TO EXE
--------------
  pyinstaller --onefile --windowed --name MemoryAllocator gui.py
  (--windowed hides the terminal window since we have a GUI)
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import math

# Import our core engine from the other file
from memory_allocator import MemoryManager


# ─────────────────────────────────────────────────────────────────────────────
# DESIGN TOKENS  (change these to retheme the whole app)
# ─────────────────────────────────────────────────────────────────────────────

# Background colours
BG_DARK      = "#0D1117"   # app background (very dark)
BG_PANEL     = "#161B22"   # panel / sidebar background
BG_CARD      = "#21262D"   # card / inner panel
BG_INPUT     = "#2D333B"   # entry / combobox background
BG_HOVER     = "#30363D"   # button hover

# Text colours
FG_PRIMARY   = "#E6EDF3"   # main text
FG_SECONDARY = "#8B949E"   # dimmed / label text
FG_ACCENT    = "#58A6FF"   # blue accent
FG_SUCCESS   = "#3FB950"   # green (success)
FG_WARNING   = "#D29922"   # amber (warning)
FG_DANGER    = "#F85149"   # red (error)

# Border / separator colour
BORDER       = "#30363D"

# Process block colours (10 distinct colours for up to 10 simultaneous processes)
PROCESS_PALETTE = [
    "#388BFD",  # blue
    "#3FB950",  # green
    "#D2A8FF",  # purple
    "#FFA657",  # orange
    "#FF7B72",  # red-coral
    "#79C0FF",  # sky
    "#56D364",  # lime
    "#E3B341",  # gold
    "#BC8CFF",  # violet
    "#FF9492",  # pink
]

# Free hole colour
FREE_COLOR   = "#2D3748"   # dark slate (drawn on the canvas)
FREE_FG      = "#8B949E"   # text on free blocks

# Fonts
FONT_MONO    = ("Consolas", 10)
FONT_LABEL   = ("Segoe UI", 10)
FONT_BOLD    = ("Segoe UI", 10, "bold")
FONT_TITLE   = ("Segoe UI", 13, "bold")
FONT_SMALL   = ("Segoe UI", 9)


# ─────────────────────────────────────────────────────────────────────────────
# SETUP DIALOG — shown on startup
# ─────────────────────────────────────────────────────────────────────────────

class SetupDialog(tk.Toplevel):
    """
    Modal dialog that collects:
      • Total memory size
      • Initial free holes (start address + size each)

    On confirmation, sets self.result to a dict:
      {"total": int, "holes": [(start, size), ...]}
    or None if the user cancelled.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.title("New Simulation — Memory Setup")
        self.resizable(False, False)
        self.configure(bg=BG_DARK)
        self.grab_set()          # make modal (blocks the main window)

        self.result = None       # filled when user clicks OK
        self._hole_rows = []     # list of (start_var, size_var) per hole

        self._build()
        self._center(parent)

    def _center(self, parent):
        """Center this dialog over its parent window."""
        self.update_idletasks()
        pw = parent.winfo_rootx() + parent.winfo_width() // 2
        ph = parent.winfo_rooty() + parent.winfo_height() // 2
        x  = pw - self.winfo_width() // 2
        y  = ph - self.winfo_height() // 2
        self.geometry(f"+{x}+{y}")

    def _build(self):
        pad = {"padx": 20, "pady": 8}

        # ── Title ─────────────────────────────────────────────────────────────
        tk.Label(self, text="Configure Physical Memory",
                 font=FONT_TITLE, bg=BG_DARK, fg=FG_ACCENT).pack(pady=(20, 4))
        tk.Label(self, text="Set the total size and pre-existing free holes.",
                 font=FONT_SMALL, bg=BG_DARK, fg=FG_SECONDARY).pack()

        sep(self).pack(fill="x", padx=20, pady=10)

        # ── Total memory ──────────────────────────────────────────────────────
        row = tk.Frame(self, bg=BG_DARK)
        row.pack(fill="x", **pad)
        tk.Label(row, text="Total Memory Size (bytes):", font=FONT_LABEL,
                 bg=BG_DARK, fg=FG_PRIMARY, width=26, anchor="w").pack(side="left")
        self._total_var = tk.StringVar(value="1000")
        styled_entry(row, self._total_var, width=12).pack(side="left", padx=(8, 0))

        sep(self).pack(fill="x", padx=20, pady=6)

        # ── Holes section ──────────────────────────────────────────────────────
        tk.Label(self, text="Initial Free Holes", font=FONT_BOLD,
                 bg=BG_DARK, fg=FG_PRIMARY).pack(anchor="w", padx=20)
        tk.Label(self, text="These are regions of free memory that exist before any process runs.",
                 font=FONT_SMALL, bg=BG_DARK, fg=FG_SECONDARY).pack(anchor="w", padx=20)

        # Column headers
        hdr = tk.Frame(self, bg=BG_DARK)
        hdr.pack(fill="x", padx=20, pady=(8, 0))
        tk.Label(hdr, text="#",             width=3,  bg=BG_DARK, fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")
        tk.Label(hdr, text="Start Address", width=16, bg=BG_DARK, fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")
        tk.Label(hdr, text="Size (bytes)",  width=14, bg=BG_DARK, fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")

        # Scrollable hole-row container
        self._holes_frame = tk.Frame(self, bg=BG_DARK)
        self._holes_frame.pack(fill="x", padx=20)

        # Add two default holes to start
        self._add_hole_row("0",   "300")
        self._add_hole_row("500", "300")

        # Add / Remove buttons
        btn_row = tk.Frame(self, bg=BG_DARK)
        btn_row.pack(fill="x", padx=20, pady=(6, 0))
        accent_btn(btn_row, "+ Add Hole",    self._add_hole_row).pack(side="left", padx=(0, 6))
        ghost_btn (btn_row, "– Remove Last", self._remove_hole_row).pack(side="left")

        sep(self).pack(fill="x", padx=20, pady=12)

        # ── OK / Cancel ────────────────────────────────────────────────────────
        btns = tk.Frame(self, bg=BG_DARK)
        btns.pack(pady=(0, 20))
        accent_btn(btns, "Start Simulation", self._ok).pack(side="left", padx=6)
        ghost_btn (btns, "Cancel",           self.destroy).pack(side="left", padx=6)

    def _add_hole_row(self, default_start="", default_size=""):
        """Add one row with Start and Size entry fields."""
        idx = len(self._hole_rows) + 1
        row = tk.Frame(self._holes_frame, bg=BG_DARK)
        row.pack(fill="x", pady=3)

        tk.Label(row, text=str(idx), width=3, bg=BG_DARK, fg=FG_SECONDARY,
                 font=FONT_SMALL).pack(side="left")

        sv = tk.StringVar(value=default_start)
        sized_entry = styled_entry(row, sv, width=14)
        sized_entry.pack(side="left", padx=(0, 6))

        ssz = tk.StringVar(value=default_size)
        styled_entry(row, ssz, width=12).pack(side="left")

        self._hole_rows.append((sv, ssz))

    def _remove_hole_row(self):
        if self._hole_rows:
            self._hole_rows.pop()
            # Destroy the last child of holes_frame
            children = self._holes_frame.winfo_children()
            if children:
                children[-1].destroy()

    def _ok(self):
        # ── Validate total memory ──────────────────────────────────────────────
        try:
            total = int(self._total_var.get())
            assert total >= 1
        except Exception:
            messagebox.showerror("Invalid Input", "Total memory must be a positive integer.",
                                 parent=self)
            return

        # ── Validate holes ────────────────────────────────────────────────────
        holes = []
        for i, (sv, ssz) in enumerate(self._hole_rows):
            try:
                start = int(sv.get())
                size  = int(ssz.get())
                assert start >= 0 and size >= 1
                holes.append((start, size))
            except Exception:
                messagebox.showerror("Invalid Input",
                                     f"Hole {i+1} has invalid start/size values.",
                                     parent=self)
                return

        self.result = {"total": total, "holes": holes}
        self.destroy()


# ─────────────────────────────────────────────────────────────────────────────
# ALLOCATE DIALOG — opened when user clicks "Allocate Process"
# ─────────────────────────────────────────────────────────────────────────────

class AllocateDialog(tk.Toplevel):
    """
    Collects:
      • Process name
      • Number of segments (dynamic rows appear as you type)
      • Each segment: name + size
      • Algorithm choice (first-fit / best-fit)

    self.result = {"process": str, "segments": [(name, size)], "algo": str}
    """

    def __init__(self, parent, existing_processes: list[str]):
        super().__init__(parent)
        self.title("Allocate New Process")
        self.resizable(False, False)
        self.configure(bg=BG_DARK)
        self.grab_set()

        self.result = None
        self._seg_rows = []   # list of (name_var, size_var) per segment

        self._build(existing_processes)
        self._center(parent)

    def _center(self, parent):
        self.update_idletasks()
        pw = parent.winfo_rootx() + parent.winfo_width() // 2
        ph = parent.winfo_rooty() + parent.winfo_height() // 2
        self.geometry(f"+{pw - self.winfo_width() // 2}+{ph - self.winfo_height() // 2}")

    def _build(self, existing):
        pad = {"padx": 20, "pady": 6}

        tk.Label(self, text="Allocate Process", font=FONT_TITLE,
                 bg=BG_DARK, fg=FG_ACCENT).pack(pady=(20, 2))
        tk.Label(self, text="Each segment will be placed independently into a free hole.",
                 font=FONT_SMALL, bg=BG_DARK, fg=FG_SECONDARY).pack()

        sep(self).pack(fill="x", padx=20, pady=10)

        # ── Process name ──────────────────────────────────────────────────────
        row = tk.Frame(self, bg=BG_DARK)
        row.pack(fill="x", **pad)
        tk.Label(row, text="Process Name:", font=FONT_LABEL, bg=BG_DARK,
                 fg=FG_PRIMARY, width=18, anchor="w").pack(side="left")
        self._proc_var = tk.StringVar(value=f"P{len(existing) + 1}")
        styled_entry(row, self._proc_var, width=10).pack(side="left", padx=(8, 0))

        # ── Algorithm ─────────────────────────────────────────────────────────
        row2 = tk.Frame(self, bg=BG_DARK)
        row2.pack(fill="x", **pad)
        tk.Label(row2, text="Algorithm:", font=FONT_LABEL, bg=BG_DARK,
                 fg=FG_PRIMARY, width=18, anchor="w").pack(side="left")

        self._algo_var = tk.StringVar(value="first")
        tk.Radiobutton(row2, text="First-Fit", variable=self._algo_var, value="first",
                       bg=BG_DARK, fg=FG_PRIMARY, selectcolor=BG_CARD,
                       activebackground=BG_DARK, font=FONT_LABEL).pack(side="left", padx=4)
        tk.Radiobutton(row2, text="Best-Fit",  variable=self._algo_var, value="best",
                       bg=BG_DARK, fg=FG_PRIMARY, selectcolor=BG_CARD,
                       activebackground=BG_DARK, font=FONT_LABEL).pack(side="left", padx=4)

        sep(self).pack(fill="x", padx=20, pady=6)

        # ── Segments ──────────────────────────────────────────────────────────
        tk.Label(self, text="Segments", font=FONT_BOLD,
                 bg=BG_DARK, fg=FG_PRIMARY).pack(anchor="w", padx=20)

        hdr = tk.Frame(self, bg=BG_DARK)
        hdr.pack(fill="x", padx=20, pady=(4, 0))
        tk.Label(hdr, text="#",            width=3,  bg=BG_DARK, fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")
        tk.Label(hdr, text="Segment Name", width=18, bg=BG_DARK, fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")
        tk.Label(hdr, text="Size (bytes)", width=14, bg=BG_DARK, fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")

        self._segs_frame = tk.Frame(self, bg=BG_DARK)
        self._segs_frame.pack(fill="x", padx=20)

        # Default segments typical for a process
        for name, size in [("Code", "100"), ("Data", "150"), ("Stack", "80")]:
            self._add_seg_row(name, size)

        btn_row = tk.Frame(self, bg=BG_DARK)
        btn_row.pack(fill="x", padx=20, pady=(6, 0))
        accent_btn(btn_row, "+ Add Segment",    self._add_seg_row).pack(side="left", padx=(0, 6))
        ghost_btn (btn_row, "– Remove Last", self._remove_seg_row).pack(side="left")

        sep(self).pack(fill="x", padx=20, pady=12)

        btns = tk.Frame(self, bg=BG_DARK)
        btns.pack(pady=(0, 20))
        accent_btn(btns, "Allocate", self._ok).pack(side="left", padx=6)
        ghost_btn (btns, "Cancel",   self.destroy).pack(side="left", padx=6)

    def _add_seg_row(self, default_name="", default_size=""):
        idx = len(self._seg_rows) + 1
        row = tk.Frame(self._segs_frame, bg=BG_DARK)
        row.pack(fill="x", pady=3)

        tk.Label(row, text=str(idx), width=3, bg=BG_DARK,
                 fg=FG_SECONDARY, font=FONT_SMALL).pack(side="left")

        nv = tk.StringVar(value=default_name)
        styled_entry(row, nv, width=16).pack(side="left", padx=(0, 6))

        sv = tk.StringVar(value=default_size)
        styled_entry(row, sv, width=12).pack(side="left")

        self._seg_rows.append((nv, sv))

    def _remove_seg_row(self):
        if len(self._seg_rows) > 1:
            self._seg_rows.pop()
            children = self._segs_frame.winfo_children()
            if children:
                children[-1].destroy()

    def _ok(self):
        name = self._proc_var.get().strip().upper()
        if not name:
            messagebox.showerror("Invalid", "Process name cannot be empty.", parent=self)
            return

        segs = []
        for i, (nv, sv) in enumerate(self._seg_rows):
            seg_name = nv.get().strip()
            if not seg_name:
                seg_name = f"Seg{i+1}"
            try:
                size = int(sv.get())
                assert size >= 1
            except Exception:
                messagebox.showerror("Invalid", f"Segment '{seg_name}' has an invalid size.", parent=self)
                return
            segs.append((seg_name, size))

        self.result = {
            "process":  name,
            "segments": segs,
            "algo":     self._algo_var.get()
        }
        self.destroy()


# ─────────────────────────────────────────────────────────────────────────────
# WIDGET HELPERS  (small factory functions to keep code DRY)
# ─────────────────────────────────────────────────────────────────────────────

def sep(parent):
    """Thin horizontal separator line."""
    return tk.Frame(parent, height=1, bg=BORDER)

def styled_entry(parent, textvariable, width=12):
    """A dark-themed Entry widget."""
    e = tk.Entry(parent, textvariable=textvariable, width=width,
                 bg=BG_INPUT, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
                 relief="flat", font=FONT_MONO, bd=4)
    return e

def accent_btn(parent, text, command):
    """Blue filled button (primary action)."""
    return tk.Button(parent, text=text, command=command,
                     bg=FG_ACCENT, fg=BG_DARK, font=FONT_BOLD,
                     relief="flat", padx=12, pady=5, cursor="hand2",
                     activebackground="#79B8FF", activeforeground=BG_DARK)

def ghost_btn(parent, text, command):
    """Outlined ghost button (secondary action)."""
    return tk.Button(parent, text=text, command=command,
                     bg=BG_CARD, fg=FG_PRIMARY, font=FONT_LABEL,
                     relief="flat", padx=12, pady=5, cursor="hand2",
                     activebackground=BG_HOVER, activeforeground=FG_PRIMARY)

def danger_btn(parent, text, command):
    """Red button for destructive actions."""
    return tk.Button(parent, text=text, command=command,
                     bg="#3D1B1B", fg=FG_DANGER, font=FONT_BOLD,
                     relief="flat", padx=12, pady=5, cursor="hand2",
                     activebackground="#5A2020", activeforeground=FG_DANGER)


# ─────────────────────────────────────────────────────────────────────────────
# MEMORY CANVAS  — draws the visual memory map
# ─────────────────────────────────────────────────────────────────────────────

class MemoryCanvas(tk.Canvas):
    """
    A tk.Canvas subclass that draws a vertical memory map.

    Physical memory is represented as a tall rectangle.
    Each region (hole or allocated segment) gets a proportional
    coloured block with text labels showing address range and content.

    The colour assigned to each process persists as long as that process
    is in memory — stored in self._proc_colors.
    """

    MARGIN_X = 60    # pixels left of the bar (for address labels)
    MARGIN_Y = 20    # pixels top / bottom
    BAR_W    = 220   # width of the memory bar itself
    MIN_H    = 24    # minimum block height in pixels (so tiny segments are still visible)

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=BG_PANEL, highlightthickness=0, **kwargs)
        self._proc_colors: dict[str, str] = {}   # process_name -> hex colour
        self._color_idx = 0

    def _get_proc_color(self, process_name: str) -> str:
        """Return a stable colour for a process, assigning one if not seen before."""
        if process_name not in self._proc_colors:
            self._proc_colors[process_name] = PROCESS_PALETTE[
                self._color_idx % len(PROCESS_PALETTE)
            ]
            self._color_idx += 1
        return self._proc_colors[process_name]

    def release_proc_color(self, process_name: str):
        """Call when a process is deallocated so its colour can be reused."""
        self._proc_colors.pop(process_name, None)

    def redraw(self, manager: MemoryManager):
        """
        Clear and redraw the entire memory map from the current MemoryManager state.
        Called after every allocation or deallocation.
        """
        self.delete("all")    # wipe everything

        canvas_h = self.winfo_height() or 600
        usable_h = canvas_h - 2 * self.MARGIN_Y
        x0 = self.MARGIN_X
        x1 = x0 + self.BAR_W

        total = manager.total_memory

        # ── Build a unified sorted list of all regions ────────────────────────
        regions = []
        for seg in manager.allocated:
            regions.append({
                "start":   seg["start"],
                "size":    seg["size"],
                "label":   f"{seg['process']}  ·  {seg['segment']}",
                "process": seg["process"],
                "is_free": False
            })
        for hole in manager.holes:
            regions.append({
                "start":   hole["start"],
                "size":    hole["size"],
                "label":   "FREE",
                "process": None,
                "is_free": True
            })
        regions.sort(key=lambda r: r["start"])

        # ── Draw each region ──────────────────────────────────────────────────
        y_cursor = self.MARGIN_Y

        for region in regions:
            # Pixel height proportional to region size, minimum MIN_H
            raw_h = (region["size"] / total) * usable_h
            block_h = max(self.MIN_H, raw_h)

            y_top = y_cursor
            y_bot = y_cursor + block_h

            # ── Background fill ────────────────────────────────────────────────
            if region["is_free"]:
                fill = FREE_COLOR
                text_color = FREE_FG
                stripe = True
            else:
                fill = self._get_proc_color(region["process"])
                # Darken for the block background
                fill_bg = self._darken(fill, 0.35)
                text_color = fill
                stripe = False

            fill_color = FREE_COLOR if region["is_free"] else self._darken(fill, 0.35)
            self.create_rectangle(x0, y_top, x1, y_bot,
                                  fill=fill_color, outline=BORDER, width=1)

            # Stripe pattern for free holes (diagonal lines)
            if stripe and block_h > 16:
                self._draw_stripes(x0, y_top, x1, y_bot)

            # Left accent bar (process colour) for allocated segments
            if not region["is_free"]:
                self.create_rectangle(x0, y_top, x0 + 5, y_bot,
                                      fill=fill, outline="", width=0)

            # ── Address label (left side) ──────────────────────────────────────
            self.create_text(x0 - 6, y_top + 2, text=str(region["start"]),
                             anchor="ne", fill=FG_SECONDARY, font=("Consolas", 8))

            # ── Content label (centre of block) ───────────────────────────────
            mid_y = (y_top + y_bot) / 2
            if block_h >= 20:
                self.create_text((x0 + x1) / 2, mid_y,
                                 text=region["label"], fill=text_color,
                                 font=("Consolas", 9, "bold" if not region["is_free"] else "normal"),
                                 anchor="center")

            # ── Size annotation (right side) ──────────────────────────────────
            if block_h >= 14:
                self.create_text(x1 + 6, mid_y,
                                 text=f"{region['size']}b",
                                 anchor="w", fill=FG_SECONDARY, font=("Consolas", 8))

            y_cursor = y_bot

        # ── Bottom address label ───────────────────────────────────────────────
        self.create_text(x0 - 6, y_cursor,
                         text=str(total), anchor="ne",
                         fill=FG_SECONDARY, font=("Consolas", 8))

        # ── Legend ─────────────────────────────────────────────────────────────
        lx, ly = x0, y_cursor + 16
        self.create_rectangle(lx, ly, lx + 12, ly + 10,
                              fill=FREE_COLOR, outline=BORDER)
        self.create_text(lx + 16, ly + 5, text="FREE", anchor="w",
                         fill=FG_SECONDARY, font=("Segoe UI", 8))

        # Active process legend items
        for proc, color in self._proc_colors.items():
            lx += 70
            self.create_rectangle(lx, ly, lx + 12, ly + 10,
                                  fill=color, outline="")
            self.create_text(lx + 16, ly + 5, text=proc, anchor="w",
                             fill=FG_PRIMARY, font=("Segoe UI", 8, "bold"))

    def _draw_stripes(self, x0, y0, x1, y1):
        """Draw diagonal hatching lines inside a free hole block."""
        step = 10
        for i in range(int((x1 - x0 + y1 - y0) / step) + 1):
            sx = x0 + i * step
            sy = y0
            ex = x0
            ey = y0 + i * step
            # Clip to the rectangle bounds
            if sx > x1:
                ey += sx - x1
                sx = x1
            if ey > y1:
                sx -= ey - y1
                ey = y1
            if sx >= x0 and ey <= y1 and sx <= x1 and ey >= y0:
                self.create_line(sx, sy, ex, ey, fill="#1E2530", width=1)

    @staticmethod
    def _darken(hex_color: str, factor: float) -> str:
        """
        Return a darkened version of a hex colour.
        factor=0.0 → black, factor=1.0 → original.
        """
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r = int(r * factor)
        g = int(g * factor)
        b = int(b * factor)
        return f"#{r:02X}{g:02X}{b:02X}"


# ─────────────────────────────────────────────────────────────────────────────
# TABLE PANEL  — three ttk.Treeview tables in a Notebook
# ─────────────────────────────────────────────────────────────────────────────

class TablePanel(ttk.Notebook):
    """
    A tabbed panel with three views:
      Tab 0 — Free Holes Table
      Tab 1 — Allocated Partitions Table
      Tab 2 — Segment Tables (one sub-tab per process)
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        # ── Tab 0: Free Holes ──────────────────────────────────────────────────
        self._holes_frame = tk.Frame(self, bg=BG_CARD)
        self.add(self._holes_frame, text="  Free Holes  ")

        self._holes_tree = self._make_tree(
            self._holes_frame,
            columns=["#", "Start Address", "Size", "End Address"],
            widths=[40, 120, 100, 120]
        )

        # ── Tab 1: Allocated Partitions ────────────────────────────────────────
        self._alloc_frame = tk.Frame(self, bg=BG_CARD)
        self.add(self._alloc_frame, text="  Allocated Partitions  ")

        self._alloc_tree = self._make_tree(
            self._alloc_frame,
            columns=["Process", "Segment", "Start Address", "Size", "End Address"],
            widths=[80, 100, 120, 100, 120]
        )

        # ── Tab 2: Segment Tables ──────────────────────────────────────────────
        self._segtab_frame = tk.Frame(self, bg=BG_CARD)
        self.add(self._segtab_frame, text="  Segment Tables  ")

        self._seg_notebook = ttk.Notebook(self._segtab_frame)
        self._seg_notebook.pack(fill="both", expand=True)
        self._seg_subtabs: dict[str, ttk.Treeview] = {}  # process -> treeview

    def _make_tree(self, parent, columns, widths) -> ttk.Treeview:
        """
        Create a styled ttk.Treeview with given column names and widths.
        Wraps it in a Frame with a scrollbar.
        """
        frame = tk.Frame(parent, bg=BG_CARD)
        frame.pack(fill="both", expand=True, padx=6, pady=6)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.Treeview",
                        background=BG_CARD, fieldbackground=BG_CARD,
                        foreground=FG_PRIMARY, rowheight=26,
                        font=FONT_MONO)
        style.configure("Custom.Treeview.Heading",
                        background=BG_PANEL, foreground=FG_ACCENT,
                        font=FONT_BOLD, relief="flat")
        style.map("Custom.Treeview",
                  background=[("selected", BG_HOVER)],
                  foreground=[("selected", FG_PRIMARY)])

        tree = ttk.Treeview(frame, columns=columns, show="headings",
                            style="Custom.Treeview")

        for col, w in zip(columns, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="center", minwidth=40)

        # Alternate row colours
        tree.tag_configure("even", background=BG_CARD)
        tree.tag_configure("odd",  background=BG_PANEL)

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        return tree

    def refresh(self, manager: MemoryManager):
        """Repopulate all three tabs from the current MemoryManager state."""
        self._refresh_holes(manager)
        self._refresh_alloc(manager)
        self._refresh_seg_tables(manager)

    def _refresh_holes(self, manager: MemoryManager):
        self._holes_tree.delete(*self._holes_tree.get_children())
        for i, hole in enumerate(manager.holes):
            tag = "even" if i % 2 == 0 else "odd"
            end = hole["start"] + hole["size"] - 1
            self._holes_tree.insert("", "end", tags=(tag,),
                values=(i + 1, hole["start"], hole["size"], end))

    def _refresh_alloc(self, manager: MemoryManager):
        self._alloc_tree.delete(*self._alloc_tree.get_children())
        for i, entry in enumerate(manager.allocated):
            tag = "even" if i % 2 == 0 else "odd"
            end = entry["start"] + entry["size"] - 1
            self._alloc_tree.insert("", "end", tags=(tag,),
                values=(entry["process"], entry["segment"],
                        entry["start"], entry["size"], end))

    def _refresh_seg_tables(self, manager: MemoryManager):
        """Rebuild the sub-notebook of per-process segment tables."""
        # Remove tabs for processes no longer in memory
        for proc in list(self._seg_subtabs.keys()):
            if proc not in manager.segment_tables:
                # Find the tab index and remove it
                for tab_id in self._seg_notebook.tabs():
                    if self._seg_notebook.tab(tab_id, "text").strip() == proc:
                        self._seg_notebook.forget(tab_id)
                        break
                del self._seg_subtabs[proc]

        # Add / update tabs for current processes
        for proc, segs in manager.segment_tables.items():
            if proc not in self._seg_subtabs:
                # Create a new sub-tab for this process
                tab_frame = tk.Frame(self._seg_notebook, bg=BG_CARD)
                tree = self._make_tree(tab_frame,
                                       columns=["#", "Segment", "Base", "Limit", "Max Logical Addr"],
                                       widths=[40, 100, 100, 100, 140])
                self._seg_notebook.add(tab_frame, text=f"  {proc}  ")
                self._seg_subtabs[proc] = tree

            tree = self._seg_subtabs[proc]
            tree.delete(*tree.get_children())
            for i, entry in enumerate(segs):
                tag = "even" if i % 2 == 0 else "odd"
                max_addr = entry["base"] + entry["limit"] - 1
                tree.insert("", "end", tags=(tag,),
                    values=(i, entry["segment"], entry["base"],
                            entry["limit"], max_addr))


# ─────────────────────────────────────────────────────────────────────────────
# MAIN APPLICATION WINDOW
# ─────────────────────────────────────────────────────────────────────────────

class App(tk.Tk):
    """
    The root window.

    Layout
    ------
    ┌──────────────────────────────────────────────────────┐
    │  TITLE BAR (app name + memory info)                  │
    ├─────────────┬────────────────────────────────────────┤
    │             │                                        │
    │  LEFT       │   MEMORY CANVAS (visual map)           │
    │  SIDEBAR    │                                        │
    │  (controls) ├────────────────────────────────────────┤
    │             │   TABLE PANEL (tabbed tables)          │
    └─────────────┴────────────────────────────────────────┘
    │  STATUS BAR                                          │
    └──────────────────────────────────────────────────────┘
    """

    def __init__(self):
        super().__init__()
        self.title("Memory Allocation Simulator — Segmentation")
        self.configure(bg=BG_DARK)
        self.geometry("1100x720")
        self.minsize(900, 600)

        # Will be set after setup dialog
        self._manager: MemoryManager | None = None

        self._build_ui()
        self._show_setup()   # open setup dialog immediately

    # ─────────────────────────────────────────────────────────────────────────
    # UI CONSTRUCTION
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Top bar ───────────────────────────────────────────────────────────
        self._topbar = tk.Frame(self, bg=BG_PANEL, height=48)
        self._topbar.pack(fill="x", side="top")
        self._topbar.pack_propagate(False)

        tk.Label(self._topbar, text="⬛  Memory Allocator",
                 font=("Segoe UI", 12, "bold"), bg=BG_PANEL, fg=FG_ACCENT
                 ).pack(side="left", padx=16, pady=10)

        self._mem_info_var = tk.StringVar(value="No simulation loaded")
        tk.Label(self._topbar, textvariable=self._mem_info_var,
                 font=FONT_SMALL, bg=BG_PANEL, fg=FG_SECONDARY
                 ).pack(side="left", padx=8)

        ghost_btn(self._topbar, "⟳  New Simulation", self._show_setup
                  ).pack(side="right", padx=12, pady=8)

        sep(self).pack(fill="x")

        # ── Main content area ─────────────────────────────────────────────────
        content = tk.Frame(self, bg=BG_DARK)
        content.pack(fill="both", expand=True)

        # ── LEFT SIDEBAR ──────────────────────────────────────────────────────
        sidebar = tk.Frame(content, bg=BG_PANEL, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="ACTIONS", font=("Segoe UI", 9, "bold"),
                 bg=BG_PANEL, fg=FG_SECONDARY).pack(anchor="w", padx=16, pady=(16, 8))

        # Allocate button
        accent_btn(sidebar, "＋  Allocate Process", self._open_allocate
                   ).pack(fill="x", padx=12, pady=4)

        # Deallocate section
        tk.Label(sidebar, text="Deallocate:", font=FONT_SMALL,
                 bg=BG_PANEL, fg=FG_SECONDARY).pack(anchor="w", padx=16, pady=(12, 4))

        self._dealloc_var = tk.StringVar()
        self._dealloc_combo = ttk.Combobox(sidebar, textvariable=self._dealloc_var,
                                           state="readonly", font=FONT_LABEL, width=18)
        self._dealloc_combo.pack(padx=12, fill="x")

        danger_btn(sidebar, "✕  Deallocate", self._do_deallocate
                   ).pack(fill="x", padx=12, pady=6)

        sep(sidebar).pack(fill="x", padx=12, pady=10)

        # Memory stats
        tk.Label(sidebar, text="MEMORY STATS", font=("Segoe UI", 9, "bold"),
                 bg=BG_PANEL, fg=FG_SECONDARY).pack(anchor="w", padx=16, pady=(4, 8))

        self._stats_frame = tk.Frame(sidebar, bg=BG_PANEL)
        self._stats_frame.pack(fill="x", padx=12)

        self._stat_vars = {}
        for label in ["Total", "Used", "Free", "Holes", "Processes"]:
            row = tk.Frame(self._stats_frame, bg=BG_PANEL)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label + ":", font=FONT_SMALL, bg=BG_PANEL,
                     fg=FG_SECONDARY, width=10, anchor="w").pack(side="left")
            v = tk.StringVar(value="—")
            tk.Label(row, textvariable=v, font=FONT_MONO, bg=BG_PANEL,
                     fg=FG_PRIMARY).pack(side="left")
            self._stat_vars[label] = v

        sep(sidebar).pack(fill="x", padx=12, pady=10)

        # Legend note
        tk.Label(sidebar, text="Colours are assigned per\nprocess automatically.",
                 font=FONT_SMALL, bg=BG_PANEL, fg=FG_SECONDARY, justify="left"
                 ).pack(anchor="w", padx=16)

        # ── RIGHT AREA: canvas + tables ───────────────────────────────────────
        right = tk.Frame(content, bg=BG_DARK)
        right.pack(side="left", fill="both", expand=True)

        # Memory canvas (top-right)
        canvas_frame = tk.Frame(right, bg=BG_PANEL)
        canvas_frame.pack(side="top", fill="both", expand=True)

        tk.Label(canvas_frame, text="Physical Memory Map",
                 font=FONT_BOLD, bg=BG_PANEL, fg=FG_SECONDARY
                 ).pack(anchor="w", padx=12, pady=(8, 0))

        self._canvas = MemoryCanvas(canvas_frame)
        self._canvas.pack(fill="both", expand=True, padx=12, pady=8)

        # Tables notebook (bottom-right)
        sep(right).pack(fill="x")

        table_container = tk.Frame(right, bg=BG_DARK, height=220)
        table_container.pack(side="bottom", fill="x")
        table_container.pack_propagate(False)

        self._tables = TablePanel(table_container)
        self._tables.pack(fill="both", expand=True, padx=6, pady=6)

        # ── Status bar ────────────────────────────────────────────────────────
        sep(self).pack(fill="x")
        self._status_var = tk.StringVar(value="Welcome! Click 'New Simulation' to begin.")
        tk.Label(self, textvariable=self._status_var,
                 font=FONT_SMALL, bg=BG_PANEL, fg=FG_SECONDARY, anchor="w"
                 ).pack(fill="x", padx=12, pady=4)

    # ─────────────────────────────────────────────────────────────────────────
    # ACTIONS
    # ─────────────────────────────────────────────────────────────────────────

    def _show_setup(self):
        """Open the setup dialog. On confirm, create a fresh MemoryManager."""
        dlg = SetupDialog(self)
        self.wait_window(dlg)   # block until dialog closes

        if dlg.result is None:
            return   # user cancelled

        cfg = dlg.result
        self._manager = MemoryManager(cfg["total"])

        # Reset canvas colour assignments
        self._canvas._proc_colors.clear()
        self._canvas._color_idx = 0

        failed = []
        for start, size in cfg["holes"]:
            if not self._manager.add_initial_hole(start, size):
                failed.append(f"  [{start}, size={size}]")

        if failed:
            messagebox.showwarning("Some Holes Rejected",
                                   "The following holes were invalid and skipped:\n" +
                                   "\n".join(failed), parent=self)

        self._refresh_all()
        self._set_status(f"New simulation started — {cfg['total']} bytes of memory, "
                         f"{len(self._manager.holes)} hole(s) defined.")

    def _open_allocate(self):
        """Open the allocate dialog and, if confirmed, perform the allocation."""
        if not self._manager:
            messagebox.showinfo("No Simulation", "Start a simulation first.", parent=self)
            return

        existing = list(self._manager.segment_tables.keys())
        dlg = AllocateDialog(self, existing)
        self.wait_window(dlg)

        if dlg.result is None:
            return

        r = dlg.result
        success = self._manager.allocate_process(
            r["process"], r["segments"], r["algo"]
        )

        algo_name = "First-Fit" if r["algo"] == "first" else "Best-Fit"

        if success:
            self._set_status(
                f"✔  {r['process']} allocated ({len(r['segments'])} segment(s)) "
                f"using {algo_name}.", color=FG_SUCCESS
            )
        else:
            self._set_status(
                f"✘  {r['process']} could not be allocated — "
                f"one or more segments have no fitting hole.", color=FG_DANGER
            )
            messagebox.showerror("Allocation Failed",
                                 f"Process '{r['process']}' could not be fully allocated.\n"
                                 "One or more segments are too large for any free hole.\n\n"
                                 "The memory state is unchanged (atomic rollback).",
                                 parent=self)

        self._refresh_all()

    def _do_deallocate(self):
        """Deallocate the process selected in the combobox."""
        if not self._manager:
            return
        proc = self._dealloc_var.get().strip()
        if not proc:
            messagebox.showinfo("Select Process",
                                "Choose a process from the dropdown first.", parent=self)
            return

        if not messagebox.askyesno("Confirm Deallocation",
                                   f"Deallocate all segments of '{proc}'?\n"
                                   "Its memory will be returned to the free holes.",
                                   parent=self):
            return

        # Release the colour so it can be reused
        self._canvas.release_proc_color(proc)

        self._manager.deallocate_process(proc)
        self._refresh_all()
        self._set_status(
            f"✔  {proc} deallocated. Freed memory returned to holes (coalesced).",
            color=FG_WARNING
        )

    # ─────────────────────────────────────────────────────────────────────────
    # REFRESH  — called after every state change
    # ─────────────────────────────────────────────────────────────────────────

    def _refresh_all(self):
        """Redraw canvas, update tables, update stats, update combobox."""
        if not self._manager:
            return

        mm = self._manager

        # Memory map canvas
        self.update_idletasks()   # ensure canvas has its final size
        self._canvas.redraw(mm)

        # Tables
        self._tables.refresh(mm)

        # Stats sidebar
        used = sum(e["size"] for e in mm.allocated)
        free = sum(h["size"] for h in mm.holes)
        self._stat_vars["Total"].set(f"{mm.total_memory} B")
        self._stat_vars["Used"].set(f"{used} B")
        self._stat_vars["Free"].set(f"{free} B")
        self._stat_vars["Holes"].set(str(len(mm.holes)))
        self._stat_vars["Processes"].set(str(len(mm.segment_tables)))

        # Top-bar memory info
        pct_used = (used / mm.total_memory * 100) if mm.total_memory else 0
        self._mem_info_var.set(
            f"Total: {mm.total_memory} B  |  Used: {used} B ({pct_used:.0f}%)  |  "
            f"Free: {free} B  |  Holes: {len(mm.holes)}"
        )

        # Deallocate combobox
        procs = list(mm.segment_tables.keys())
        self._dealloc_combo["values"] = procs
        if procs:
            if self._dealloc_var.get() not in procs:
                self._dealloc_var.set(procs[0])
        else:
            self._dealloc_var.set("")

    def _set_status(self, msg: str, color: str = FG_SECONDARY):
        """Update the status bar message and colour."""
        self._status_var.set(msg)
        # Find the status label and update its colour
        for widget in self.pack_slaves():
            if isinstance(widget, tk.Label) and widget.cget("textvariable") == str(self._status_var):
                widget.configure(fg=color)


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = App()
    app.mainloop()
