"""Games tab -- placeholder page for homework_empire_tkinter.py. Mini-games go here later."""

import tkinter as tk

from theme import COLOR_ACCENT, COLOR_BACK, COLOR_PANEL, COLOR_REQ


def build_games_page(parent, show_home):
    #parent is this page's (empty) tk.Frame, already created by homework_empire_tkinter.py;
    #show_home is a no-arg callback that switches back to the Home page (self.show_page("home"))
    tk.Button(
        parent, text="< Back to Homework", font=("Arial", 12), command=show_home,
        bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", padx=8,
    ).pack(anchor="w", pady=(0, 5))

    box = tk.LabelFrame(parent, text="Games", padx=15, pady=15, bg=COLOR_PANEL, fg=COLOR_ACCENT, font=("Arial", 12, "bold"))
    box.pack(fill="both", expand=True)
    tk.Label(box, text="Mini-games are coming soon!", font=("Arial", 13), bg=COLOR_PANEL, fg=COLOR_REQ).pack(expand=True)
