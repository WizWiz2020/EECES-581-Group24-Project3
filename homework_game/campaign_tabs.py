"""Build the Business and Research pages.

Programmer: Han Zheng (final release integration, with Codex assistance).
Revision: 2026-12-05, added debt, event, research and outcome controls.
Preconditions: build both pages before update and supply a HomeworkGame controller.
Postconditions: buttons reflect the available actions in the current campaign.
Errors: the controller reports save failures, and unavailable actions stay disabled.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from campaign import CLOUD_COST, CLOUD_SECONDS, COMPUTE_GOAL, EVENTS, LOCAL_COST, RESEARCH
from theme import COLOR_ACCENT, COLOR_BACK, COLOR_LOCKED, COLOR_OWNED, COLOR_PANEL, COLOR_REQ, COLOR_TITLE


def clock(seconds):
    minutes, remainder = divmod(int(seconds + .999), 60)
    return f"{minutes:02d}:{remainder:02d}"


class CampaignTabs:
    def __init__(self, game):
        self.game = game

    def panel(self, parent, title):
        back = tk.Button(parent, text="< Back to Homework", command=lambda: self.game.show_page("home"),
                         bg=COLOR_BACK, fg="white")
        back.pack(anchor="w", pady=(0, 5))
        box = tk.LabelFrame(parent, text=title, padx=12, pady=5,
                            bg=COLOR_PANEL, fg=COLOR_ACCENT, font=("Arial", 12, "bold"))
        box.pack(fill="both", expand=True)
        return back, box

    def label(self, parent, **options):
        return tk.Label(parent, bg=COLOR_PANEL, fg=COLOR_TITLE, justify="left", **options)

    def build_business(self, parent):
        self.back, box = self.panel(parent, "Business Office")
        self.debt_status = self.label(box, font=("Arial", 13, "bold"))
        self.debt_status.pack(anchor="w")
        self.debt_message = self.label(box, wraplength=520)
        self.debt_message.pack(anchor="w", pady=(4, 8))
        self.payments = tk.Frame(box, bg=COLOR_PANEL)
        self.pay25 = tk.Button(self.payments, text="Pay up to $25", command=lambda: self.repay(25))
        self.pay25.pack(side="left")
        self.pay_all = tk.Button(self.payments, text="Pay available amount",
                                 command=lambda: self.repay(self.game.campaign.debt))
        self.pay_all.pack(side="left", padx=8)
        self.payments.pack(anchor="w")

        self.events_box = tk.LabelFrame(box, text="Business Events", padx=8, pady=8, bg=COLOR_PANEL)
        self.events_box.pack(fill="x", pady=(14, 0))
        self.event_status = self.label(self.events_box, wraplength=490)
        self.event_status.pack(anchor="w")
        self.event_buttons = []
        for index in range(2):
            button = tk.Button(self.events_box, command=lambda i=index: self.resolve(i))
            self.event_buttons.append(button)
        self.restart = tk.Button(box, text="Start a New Run", bg=COLOR_ACCENT, fg="white", command=self.confirm_restart)

    def build_research(self, parent):
        _, box = self.panel(parent, "Research & Computing")
        self.research_status = self.label(box, font=("Arial", 11, "bold"))
        self.research_status.pack(anchor="w")
        self.research_help = self.label(box, text="Secondhand Laptop unlocks research and +2 RP per correct answer.")
        self.research_help.pack(anchor="w", pady=(1, 6))

        tree = tk.Frame(box, bg=COLOR_PANEL)
        tree.pack(fill="x")
        tree.columnconfigure(0, weight=1)
        self.node_buttons = {}
        for row, (key, (title, price, prerequisite, effect)) in enumerate(RESEARCH.items()):
            need = f" | after {RESEARCH[prerequisite][0]}" if prerequisite else ""
            self.label(tree, text=f"{title} · {price} RP{need}\n{effect}", anchor="w",
                       font=("Arial", 9)).grid(row=row, column=0, sticky="ew", pady=0)
            button = tk.Button(tree, width=9, text="Research", command=lambda item=key: self.unlock(item))
            button.grid(row=row, column=1, sticky="e", padx=(5, 0))
            self.node_buttons[key] = button

        equipment = tk.Frame(box, bg=COLOR_PANEL)
        equipment.pack(fill="x", pady=(4, 2))
        self.local = tk.Button(equipment, command=lambda: self.buy_compute("local"))
        self.local.pack(side="left")
        self.cloud = tk.Button(equipment, command=lambda: self.buy_compute("cloud"))
        self.cloud.pack(side="left", padx=8)
        self.compute_status = self.label(box)
        self.compute_status.pack(anchor="w")
        self.compute_bar = ttk.Progressbar(box, maximum=COMPUTE_GOAL)
        self.compute_bar.pack(fill="x", pady=3)
        self.finish = tk.Button(box, text="Complete Singularity", command=self.game.finish_campaign,
                                bg=COLOR_ACCENT, fg="white")
        self.finish.pack(anchor="w")

    def repay(self, request):
        game = self.game
        campaign = game.campaign
        cleared = campaign.debt_cleared
        game.funds -= campaign.repayment(game.funds, request)
        if not cleared and campaign.debt_cleared:
            game.perform_save()
        self.update_business()

    def resolve(self, index):
        result = self.game.campaign.event_choice(index, self.game.funds)
        if result is not None:
            cash, reputation = result
            self.game.funds += cash
            self.game.reputation = max(0, self.game.reputation + reputation)
            self.game.perform_save()
        self.update_business()

    def unlock(self, key):
        if self.game.campaign.unlock(key):
            self.game.tree.apply_stats(self.game)
        self.update_research()

    def buy_compute(self, source):
        self.game.funds -= self.game.campaign.buy_compute(source, self.game.funds)
        self.update_research()

    def confirm_restart(self):
        if messagebox.askyesno("Start a New Run", "Reset this run? Cosmetics and Rebirth bonuses will stay.",
                               parent=self.game.root):
            self.game.reset_run()

    def update_business(self):
        game = self.game
        state = game.campaign
        if state.lost:
            self.debt_status.config(text="Bad Ending · Loan Default", fg=COLOR_LOCKED)
            self.debt_message.config(text="The loan deadline passed with a balance. This run has ended.")
            self.back.config(state="disabled")
            self.payments.pack_forget()
            self.events_box.pack_forget()
            if not self.restart.winfo_manager():
                self.restart.pack(anchor="w")
            return

        self.restart.pack_forget()
        self.back.config(state="normal")
        if not self.payments.winfo_manager():
            self.payments.pack(anchor="w")
        if not self.events_box.winfo_manager():
            self.events_box.pack(fill="x", pady=(14, 0))
        if state.debt_cleared:
            self.debt_status.config(text="Loan Paid · Debt Victory", fg=COLOR_OWNED)
            self.debt_message.config(text="Your business is debt-free. Keep playing to reach Singularity.")
        else:
            warning = state.debt_time <= 90
            self.debt_status.config(text=f"Loan balance: ${state.debt:,.2f} | Due in {clock(state.debt_time)}",
                                    fg=COLOR_LOCKED if warning else COLOR_TITLE)
            self.debt_message.config(text="Repay the loan before the deadline." if warning
                                     else "Make payments from your funds. The clock runs during play.")
        for button in (self.pay_all, self.pay25):
            button.config(state="normal" if state.debt and game.funds else "disabled")
        if state.event:
            prompt, options = EVENTS[state.event]
            self.event_status.config(text=prompt)
            for button, (label, cash, _, _) in zip(self.event_buttons, options):
                button.config(text=label, state="normal" if game.funds + cash >= 0 else "disabled")
                if not button.winfo_manager():
                    button.pack(anchor="w", pady=(4, 0))
        else:
            self.event_status.config(text="No decision pending.")
            for button in self.event_buttons:
                button.pack_forget()

    def update_research(self):
        game = self.game
        state = game.campaign
        rate = state.research_rate(game.has_laptop)
        self.research_status.config(text=f"Research: {state.research:,.1f} RP | +{rate} RP/s")
        self.research_help.config(text="Correct homework earns +2 RP." if game.has_laptop
                                  else "Secondhand Laptop unlocks research and +2 RP per correct answer.")
        for key, button in self.node_buttons.items():
            button.config(text="Owned" if key in state.nodes else "Research",
                          state="normal" if state.can_research(key) else "disabled")
        self.local.config(text="Local cluster active" if state.local_cluster else f"Local cluster (5/s) · ${LOCAL_COST:,}",
                          state="normal" if state.can_buy_compute("local", game.funds) else "disabled")
        self.cloud.config(text=f"Cloud active · {clock(state.cloud_time)}" if state.cloud_time
                          else f"Rent cloud (3/s, {CLOUD_SECONDS // 60}m) · ${CLOUD_COST:,}",
                          state="normal" if state.can_buy_compute("cloud", game.funds) else "disabled")
        self.compute_bar["value"] = state.compute
        if state.ending == "singularity":
            self.compute_status.config(text="Good Ending · Singularity achieved", fg=COLOR_OWNED)
        else:
            missing = [label for done, label in ((state.debt_cleared, "paid loan"),
                                                 ("models" in state.nodes, "Advanced Models")) if not done]
            suffix = f" | Also requires {' and '.join(missing)}" if missing else ""
            self.compute_status.config(text=f"Compute: {state.compute:,.0f}/{COMPUTE_GOAL}{suffix}", fg=COLOR_TITLE)
        self.finish.config(state="normal" if state.can_finish() else "disabled")
