"""Prestige requirements and confirmation page.

Programmers: Han Zheng (release integration, with Codex assistance).
Revision: 2026-12-05, implemented Rebirth and campaign reset messaging.
Preconditions: the game supplies an active campaign and upgrade tree.
Postconditions: confirmation delegates an eligible reset to the controller.
Errors: disabled or canceled actions leave the run unchanged.
"""

import tkinter as tk
from tkinter import messagebox

from theme import COLOR_BACK, COLOR_PANEL, COLOR_REP, COLOR_REQ, COLOR_TITLE

REBIRTH_BASE_COST = 250_000
REBIRTH_REPUTATION = 25
REBIRTH_BONUS = .25
REBIRTH_PRODUCER = "hired_tutor"


class RebirthTab:
    def __init__(self, game):
        self.game = game

    @property
    def cost(self):
        return REBIRTH_BASE_COST * (self.game.rebirths + 1)

    def can_rebirth(self):
        return (not self.game.campaign.lost and self.game.funds >= self.cost
                and self.game.reputation >= REBIRTH_REPUTATION
                and self.game.tree.owned[REBIRTH_PRODUCER] > 0)

    def build(self, parent):
        tk.Button(parent, text="< Back to Homework", command=lambda: self.game.show_page("home"),
                  bg=COLOR_BACK, fg="white").pack(anchor="w", pady=(0, 5))
        box = tk.LabelFrame(parent, text="Rebirth", padx=20, pady=18,
                            bg=COLOR_PANEL, fg=COLOR_REP, font=("Arial", 12, "bold"))
        box.pack(fill="both", expand=True)
        self.progress = tk.Label(box, bg=COLOR_PANEL, fg=COLOR_TITLE,
                                 justify="left", font=("Arial", 12))
        self.progress.pack(anchor="w")
        tk.Label(box, text="Gain a permanent 25 percentage points of bonus to homework and passive income.\n"
                           "Your funds, reputation, producers, upgrades and campaign reset. Cosmetics stay.",
                 bg=COLOR_PANEL, fg=COLOR_REQ, justify="left", wraplength=530).pack(anchor="w", pady=16)
        self.button = tk.Button(box, text="Rebirth", command=self.confirm, bg=COLOR_REP, fg="white")
        self.button.pack(anchor="w")
        self.update()

    def update(self):
        game = self.game
        tutor = "owned" if game.tree.owned[REBIRTH_PRODUCER] else "required"
        self.progress.config(text=f"Rebirths: {game.rebirths} | Permanent bonus: +{game.rebirths * REBIRTH_BONUS:.0%}\n\n"
                                  f"Funds: ${game.funds:,.0f} / ${self.cost:,}\n"
                                  f"Reputation: {game.reputation} / {REBIRTH_REPUTATION}\nHired Tutor: {tutor}")
        self.button.config(state="normal" if self.can_rebirth() else "disabled")

    def confirm(self):
        if self.can_rebirth() and messagebox.askyesno(
            "Rebirth", "Reset this run and gain a permanent income bonus? Cosmetics will stay.",
            parent=self.game.root,
        ):
            self.game.rebirth()
