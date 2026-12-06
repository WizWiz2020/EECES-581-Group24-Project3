"""Homework Game -- the main entry point.

Programmers: Caleb Harmsen (Tkinter prototype), Sione Daniels (expanded shell),
Han Zheng (release integration and review, with Codex assistance).
Revisions: 2026-11-17, Tkinter prototype; 2026-12-05, modular pages and release campaign.
Preconditions: Python 3.10+, Tkinter and upgrades.json beside this module.
Postconditions: UI actions update the current run and persist compatible saves.
Errors: malformed saves use defaults; failed writes preserve the previous save.

This is a cookie-clicker-style game: answer homework questions manually for
small amounts of cash, then spend that cash on producers (passive income)
and upgrades in the Upgrade Shop. HomeworkGame is the one class that owns
the overall game state (funds, reputation, the upgrade tree) and most of the
UI, but self-contained pages live in their own files and are just
plugged in here:
    quiz_tab.py       -- QuizTab:       the Pop Quiz page + its own countdown/state
    cosmetics_tab.py  -- CosmeticsTab:  the Cosmetics page + the bouncy ball
    games_tab.py / rebirth_tab.py -- study breaks and permanent progression

How the pieces fit together:
  * Pages ("home", "shop", "cheats", "quiz", ...) are tk.Frame children of
    self.content, all built once up front. show_page(name) just hides every
    frame and packs the one requested -- nothing is destroyed/rebuilt, which
    is what keeps page switches instant and flicker-free.
  * The Upgrade Shop is driven entirely by upgrade_tree.py / upgrades.json:
    this file never hardcodes a producer or upgrade's price or effect, it
    only asks the UpgradeTree what's buyable and draws whatever it returns.
  * update_game() is the single game loop tick, firing every FRAME_MS (10x a
    second). It advances income, refreshes every page's live numbers, and
    autosaves periodically. It's a no-op until self.playing is True (i.e.
    until Play is pressed on the start menu).
  * Saving writes a single JSON file (save.json) with the player's funds/
    reputation/owned items plus whatever each tab's own get_save_data()
    returns -- see save_game()/load_game() below.
"""

import json
import math
import tempfile
import time
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path
import random

from upgrade_tree import UpgradeTree
from theme import (
    COLOR_ACCENT, COLOR_BACK, COLOR_BG, COLOR_BUY, COLOR_CHEAT, COLOR_COST, COLOR_FUNDS,
    COLOR_INCOME, COLOR_LOCKED, COLOR_OWNED, COLOR_PANEL, COLOR_REP, COLOR_REQ, COLOR_SHOP_BTN,
    COLOR_TITLE, COLOR_UPGRADE,
)
from games_tab import GamesTab, REWARD_COOLDOWN
from rebirth_tab import REBIRTH_BONUS, RebirthTab
from quiz_tab import QUIZ_INTERVAL_SECONDS, QuizTab
from cosmetics_tab import CosmeticsTab
from campaign import Campaign, OFFLINE_CAP, saved_number
from campaign_tabs import CampaignTabs, clock

FRAME_MS = 100                      # UI refresh rate: 10 frames/second, so funds visibly count up
PRODUCER_CYCLE_SECONDS = 1.0        # visual cycle; passive earnings accrue continuously
AUTOSAVE_FRAMES = 100                # autosave every 100 frames = 10 seconds
SAVE_FILE = Path(__file__).with_name("save.json")   # player progress -- separate from upgrades.json,
                                                     # which only holds the item definitions/content
HOMEWORK_PENALTY = 2


class HomeworkGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Homework Game")
        self.root.geometry("700x700")
        self.root.minsize(640, 620)
        self.root.configure(bg=COLOR_BG)
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)

        #starting variables that hold the funds, reputation, and value of each correct answer.
        self.funds = 0.0
        self.reputation = 0
        self.rebirths = 0
        self.answer_value = 5
        self.income_per_second = 0.0
        self.playing = False       # becomes True once Play is pressed on the start menu
        self.ticks_since_save = 0
        self.last_save_time = None
        self.save_failed = False
        self.read_error = False
        self.offline_earnings = 0
        self.campaign = Campaign()

        #Games/Quiz/Cosmetics each own their own widgets and state, in their own files
        self.quiz_tab = QuizTab(self)
        self.cosmetics_tab = CosmeticsTab(self)
        self.games_tab = GamesTab(self)
        self.rebirth_tab = RebirthTab(self)
        self.campaign_tabs = CampaignTabs(self)

        #upgrade tree drives producers/upgrades and recomputes answer_value / income_per_second
        self.tree = UpgradeTree.from_file()
        self.tree.apply_stats(self)

        #tier upgrades (Mk II, Mk III, ...) grouped by the producer they boost, so each producer's
        #card in the shop shows its own next upgrade stacked inside it instead of as a separate item.
        #Items are created tier1..tier5 in order in upgrade_tree.py, and dicts preserve insertion
        #order, so this is already the right chain order -- do not re-sort it (tiers 2+ all require
        #the previous tier, not the producer, so sorting by "owned count of the producer" put the
        #first tier last and made it permanently unreachable through the Upgrade button).
        self.tier_upgrades_by_producer = {}
        for iid, item in self.tree.items.items():
            for eff in item.effects:
                pid = eff.get("producer")
                if pid:
                    self.tier_upgrades_by_producer.setdefault(pid, []).append(iid)

        self.producer_bars = {}        # pid -> {"bar": Progressbar, "progress": float}
        self.home_producer_rows = {}   # pid -> widget refs on the Home page, shown once owned > 0
        self.shop_producer_rows = {}   # pid -> widget refs on the Shop page (buy + next tier upgrade)
        self.shop_upgrade_rows = {}    # uid -> widget refs for one-time, non-tier upgrades

        self.build_ui()
        self.generate_question()
        self.update_game()

    def build_ui(self): #Builds every page once (as hidden frames) and starts on the start menu
        #Save button + "last saved" timestamp, pinned to the top-left corner
        self.save_bar = tk.Frame(self.root, bg=COLOR_BG)
        self.save_bar.pack(fill="x", padx=10, pady=(8, 0))

        self.save_button = tk.Button(
            self.save_bar, text="Save", font=("Arial", 10, "bold"), command=self.manual_save,
            bg=COLOR_ACCENT, fg="white", activebackground=COLOR_ACCENT, relief="flat", padx=8,
        )
        self.save_button.pack(side="left")

        self.last_saved_label = tk.Label(self.save_bar, text="Not saved yet", font=("Arial", 9), bg=COLOR_BG, fg=COLOR_REQ)
        self.last_saved_label.pack(side="left", padx=8)

        #Game title
        self.title_label = tk.Label(self.root, text="Homework Game", font=("Arial", 24, "bold"), bg=COLOR_BG, fg=COLOR_TITLE)
        self.title_label.pack(fill="x", padx=10, pady=(6, 2), ipady=6)

        self.stats = tk.Frame(self.root, bg=COLOR_BG)
        self.stats.pack(pady=5)

        self.funds_label = tk.Label(self.stats, text="", font=("Arial", 14, "bold"), bg=COLOR_BG, fg=COLOR_FUNDS)
        self.funds_label.grid(row=0, column=0, padx=15)

        self.income_label = tk.Label(self.stats, text="", font=("Arial", 14, "bold"), bg=COLOR_BG, fg=COLOR_INCOME)
        self.income_label.grid(row=0, column=1, padx=15)

        self.rep_label = tk.Label(self.stats, text="", font=("Arial", 14, "bold"), bg=COLOR_BG, fg=COLOR_REP)
        self.rep_label.grid(row=0, column=2, padx=15)

        #Content area: swaps between the menu, homework, shop, cheat, games, cosmetics, and quiz pages
        self.content = tk.Frame(self.root, bg=COLOR_BG)
        self.content.pack(fill="both", expand=True, padx=10, pady=5)

        self.menu_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.home_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.shop_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.cheat_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.games_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.cosmetics_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.quiz_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.rebirth_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.business_frame = tk.Frame(self.content, bg=COLOR_BG)
        self.research_frame = tk.Frame(self.content, bg=COLOR_BG)

        self.build_menu_page(self.menu_frame)
        self.build_home_page(self.home_frame)
        self.build_shop_page(self.shop_frame)
        self.build_cheat_page(self.cheat_frame)
        self.games_tab.build(self.games_frame)
        self.cosmetics_tab.build(self.cosmetics_frame)
        self.quiz_tab.build(self.quiz_frame)
        self.rebirth_tab.build(self.rebirth_frame)
        self.campaign_tabs.build_business(self.business_frame)
        self.campaign_tabs.build_research(self.research_frame)

        self.pages = {
            "menu": self.menu_frame, "home": self.home_frame, "shop": self.shop_frame,
            "cheats": self.cheat_frame, "games": self.games_frame, "cosmetics": self.cosmetics_frame,
            "quiz": self.quiz_frame, "rebirth": self.rebirth_frame,
            "business": self.business_frame, "research": self.research_frame,
        }
        #The menu comes up first -- the game itself isn't playable until Play is pressed
        self.show_page("menu")

    def build_menu_page(self, parent): #The start menu: Play / Delete Save / Exit, shown before anything else
        tk.Label(
            parent, text="Answer homework, build a study empire.", font=("Arial", 12), bg=COLOR_BG, fg=COLOR_REQ,
        ).pack(pady=(58, 30))

        tk.Button(
            parent, text="Play", font=("Arial", 14, "bold"), width=16, command=self.start_play,
            bg=COLOR_ACCENT, fg="white", activebackground=COLOR_ACCENT, relief="flat", pady=6,
        ).pack(pady=8)
        tk.Button(
            parent, text="Delete Save", font=("Arial", 12), width=16, command=self.confirm_delete_save,
            bg=COLOR_CHEAT, fg="white", activebackground=COLOR_CHEAT, relief="flat", pady=6,
        ).pack(pady=8)
        tk.Button(
            parent, text="Exit Game", font=("Arial", 12), width=16, command=self.on_exit,
            bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", pady=6,
        ).pack(pady=8)

        self.menu_message_label = tk.Label(parent, text="", font=("Arial", 10), bg=COLOR_BG, fg=COLOR_REQ)
        self.menu_message_label.pack(pady=(20, 0))

    def start_play(self): #Loads the save (if any) and enters the game
        loaded = self.load_game()
        if not loaded:
            self.quiz_tab.next_time = time.time() + QUIZ_INTERVAL_SECONDS
        self.playing = True
        self.last_tick = time.monotonic()
        self.menu_message_label.config(text="Save loaded." if loaded else "Starting a new game.")
        self.cosmetics_tab.apply_loaded_state()
        self.show_page("home")
        if self.read_error:
            self.message_label.config(text="Could not read the save file. Started with fresh progress.")
        elif self.offline_earnings:
            self.message_label.config(text=f"Welcome back. You earned ${self.offline_earnings:,.2f} while away.")
        elif not loaded:
            self.message_label.config(text="Start with Flashcards from the shop. Check the loan in Business.")

    def confirm_delete_save(self): #"Delete Save" button on the menu -- asks first, since it's permanent
        if not SAVE_FILE.exists():
            self.menu_message_label.config(text="No save file to delete.")
            return
        if messagebox.askyesno("Delete Save", "Delete your saved game? This cannot be undone."):
            try:
                SAVE_FILE.unlink(missing_ok=True)
            except OSError:
                self.menu_message_label.config(text="Could not delete the save file.")
            else:
                self.menu_message_label.config(text="Save deleted.")

    def save_game(self): #Writes everything needed to resume to save.json (see module docstring)
        data = {
            "funds": self.funds, "reputation": self.reputation, "tree": self.tree.save_state(),
            "quiz": self.quiz_tab.get_save_data(), "cosmetics": self.cosmetics_tab.get_save_data(),
            "rebirths": self.rebirths, "games_next_time": self.games_tab.next_time,
            "campaign": self.campaign.to_dict(), "saved_at": time.time(),
        }
        # An interrupted write leaves the previous save intact.
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=SAVE_FILE.parent,
                                             prefix=".save-", suffix=".tmp", delete=False) as f:
                temporary = Path(f.name)
                json.dump(data, f, indent=2, allow_nan=False)
            temporary.replace(SAVE_FILE)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def load_game(self): #Returns True if an existing save was loaded
        try:
            with open(SAVE_FILE, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return False
        except (ValueError, OSError):
            self.read_error = True
            return False
        if not isinstance(data, dict):
            self.read_error = True
            return False
        self.funds = saved_number(data.get("funds"))
        self.reputation = int(saved_number(data.get("reputation")))
        self.rebirths = int(saved_number(data.get("rebirths"), limit=1_000_000))
        self.games_tab.next_time = saved_number(data.get("games_next_time"), limit=time.time() + REWARD_COOLDOWN)
        self.campaign = Campaign.from_dict(data.get("campaign"))
        self.tree.restore_state(data.get("tree"))
        self.tree.apply_stats(self)
        self.quiz_tab.load_save_data(data.get("quiz"))
        self.cosmetics_tab.load_save_data(data.get("cosmetics"))
        self.last_save_time = saved_number(data.get("saved_at"), None, time.time())
        self.claim_offline_income()
        return True

    def claim_offline_income(self):
        self.offline_earnings = 0
        if self.last_save_time is None or self.campaign.lost:
            return
        elapsed = time.time() - self.last_save_time
        if elapsed < 5 or self.income_per_second <= 0:
            return
        earnings = round(min(elapsed, OFFLINE_CAP) * self.income_per_second, 2)
        previous = self.funds
        self.funds += earnings
        # Save the new timestamp and payout together to prevent a repeated claim.
        if self.perform_save():
            self.offline_earnings = earnings
        else:
            self.funds = previous

    def on_exit(self): #Saves (if a game is in progress) before closing the window
        if self.playing and not self.perform_save() and not messagebox.askyesno(
            "Save failed", "Close the game anyway? Recent progress may be lost.", parent=self.root,
        ):
            return
        self.cosmetics_tab.ball.despawn()
        self.root.destroy()

    def perform_save(self): #Shared by autosave and the manual Save button
        try:
            self.save_game()
        except (OSError, ValueError):
            self.save_failed = True
            self.update_last_saved_label()
            return False
        self.save_failed = False
        self.last_save_time = time.time()
        return True

    def manual_save(self): #Save button: saves now and gives a brief "Saved!" confirmation
        if not self.playing or not self.perform_save():
            return
        self.update_last_saved_label()
        self.save_button.config(text="Saved!")
        self.root.after(1200, lambda: self.save_button.config(text="Save"))

    def update_last_saved_label(self): #Turns the last save's timestamp into "Saved Xs/Xm ago" text
        if self.save_failed:
            self.last_saved_label.config(text="Could not save. Try Save again.")
            return
        if self.last_save_time is None:
            self.last_saved_label.config(text="Not saved yet")
            return
        elapsed = int(time.time() - self.last_save_time)
        if elapsed < 60:
            text = f"Saved {elapsed}s ago"
        else:
            text = f"Saved {elapsed // 60}m {elapsed % 60}s ago"
        self.last_saved_label.config(text=text)

    def build_home_page(self, parent): #The main page: answer questions, see owned producers, and navigate
        manual = tk.LabelFrame(parent, text="Manual Homework", padx=12, pady=4, bg=COLOR_PANEL, fg=COLOR_ACCENT, font=("Arial", 11, "bold"))
        manual.pack(fill="x")

        self.question_label = tk.Label(manual, text="", font=("Arial", 16), bg=COLOR_PANEL, fg=COLOR_TITLE)
        self.question_label.pack()
        self.reward_label = tk.Label(manual, bg=COLOR_PANEL, fg=COLOR_REQ)
        self.reward_label.pack()

        answer_row = tk.Frame(manual, bg=COLOR_PANEL)
        answer_row.pack(pady=3)

        self.answer_entry = tk.Entry(answer_row, font=("Arial", 13), width=10)
        self.answer_entry.pack(side="left", padx=5)
        #Enter submits the current answer, same as clicking the button
        self.answer_entry.bind("<Return>", lambda event: self.submit_answer())

        #Answer Button
        tk.Button(
            answer_row, text="Submit Answer", command=self.submit_answer, font=("Arial", 12, "bold"),
            bg=COLOR_ACCENT, fg="white", activebackground=COLOR_ACCENT, relief="flat", padx=8,
        ).pack(side="left")

        self.message_label = tk.Label(manual, text="", font=("Arial", 11), wraplength=600, justify="left", bg=COLOR_PANEL, fg=COLOR_TITLE)
        self.message_label.pack()

        #Producers you already own live here, actively earning, as soon as you buy your first one
        self.producers_box = tk.LabelFrame(parent, text="Your Producers", padx=10, pady=4, bg=COLOR_PANEL, fg=COLOR_BUY, font=("Arial", 11, "bold"))
        self.producers_box.pack(fill="both", expand=True, pady=(5, 0))

        self.no_producers_label = tk.Label(
            self.producers_box, text="Buy a producer in the Upgrade Shop to start earning passive income.",
            font=("Arial", 10), fg=COLOR_REQ, bg=COLOR_PANEL,
        )
        self.no_producers_label.pack(anchor="w")

        for pid, item in self.tree.items.items():
            if item.kind != "producer":
                continue

            row_frame = tk.Frame(self.producers_box, bg=COLOR_PANEL)
            #not packed yet -- shown once this producer is first bought

            name_label = tk.Label(row_frame, text=item.name, font=("Arial", 11, "bold"), width=20, anchor="w", bg=COLOR_PANEL, fg=COLOR_TITLE)
            name_label.pack(side="left")

            bar = ttk.Progressbar(row_frame, maximum=100, value=0, length=160)
            bar.pack(side="left", padx=10)

            income_label = tk.Label(row_frame, text="", font=("Arial", 10), anchor="w", bg=COLOR_PANEL, fg=COLOR_INCOME)
            income_label.pack(side="left")

            self.home_producer_rows[pid] = {"frame": row_frame, "name_label": name_label,
                                             "income_label": income_label, "packed": False}
            self.producer_bars[pid] = {"bar": bar, "progress": 0.0}

        nav_row = tk.Frame(parent, bg=COLOR_BG)
        nav_row.pack(fill="x", pady=(4, 2), before=self.producers_box)
        self.home_nav = {}
        pages = (("shop", "Upgrade Shop", COLOR_SHOP_BTN), ("business", "Business", COLOR_BUY),
                 ("research", "Research", COLOR_ACCENT), ("quiz", "Quiz", COLOR_ACCENT),
                 ("games", "Games", COLOR_ACCENT), ("cosmetics", "Cosmetics", COLOR_UPGRADE),
                 ("rebirth", "Rebirth", COLOR_REP))
        for index, (key, label, color) in enumerate(pages):
            button = self.quiz_tab.build_nav_button(nav_row) if key == "quiz" else tk.Button(
                nav_row, text=label, font=("Arial", 11, "bold"), command=lambda name=key: self.show_page(name),
                bg=color, fg="white", activebackground=color, relief="flat", pady=3,
            )
            row, column = divmod(index, 4)
            button.grid(row=row, column=column, sticky="ew", padx=3, pady=1)
            nav_row.columnconfigure(column, weight=1, uniform="nav")
            self.home_nav[key] = button
        self.home_goal = tk.Label(parent, bg=COLOR_BG, fg=COLOR_REQ, font=("Arial", 10))
        self.home_goal.pack(anchor="w", before=self.producers_box)

    def build_shop_page(self, parent): #Scrollable container for the shop rows; the rows themselves
        #come from build_shop_rows() below, generated from upgrade_tree.py's items, not hardcoded here
        tk.Button(
            parent, text="< Back to Homework", font=("Arial", 12), command=lambda: self.show_page("home"),
            bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", padx=8,
        ).pack(anchor="w", pady=(0, 5))

        #Upgrade tree shop, built once and updated in place on every tick (no flicker)
        shop_box = tk.LabelFrame(parent, text="Upgrade Shop", padx=5, pady=5, bg=COLOR_BG, fg=COLOR_SHOP_BTN, font=("Arial", 12, "bold"))
        shop_box.pack(fill="both", expand=True)

        canvas = tk.Canvas(shop_box, borderwidth=0, highlightthickness=0, bg=COLOR_BG)
        scrollbar = tk.Scrollbar(shop_box, orient="vertical", command=canvas.yview)
        self.shop_list_frame = tk.Frame(canvas, bg=COLOR_BG)

        self.shop_list_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        window = canvas.create_window((0, 0), window=self.shop_list_frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        self.shop_canvas = canvas
        self.root.bind("<MouseWheel>", self.scroll_shop, add="+")
        self.root.bind("<Button-4>", self.scroll_shop, add="+")
        self.root.bind("<Button-5>", self.scroll_shop, add="+")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.build_shop_rows()

    def scroll_shop(self, event):
        if self.current_page != "shop":
            return
        if event.num in (4, 5):
            steps = -1 if event.num == 4 else 1
        else:
            steps = -int(event.delta / 120) or (-1 if event.delta > 0 else 1)
        self.shop_canvas.yview_scroll(steps, "units")

    def requirement_text(self, item_id): #Human-readable "Requires: ..." line for an item, or None
        item = self.tree.items[item_id]
        if not item.requires:
            return None
        parts = []
        for rtype, spec in item.requires.items():
            if rtype == "owned":
                for oid, n in spec.items():
                    oname = self.tree.items[oid].name
                    parts.append(oname if n <= 1 else f"{n}x {oname}")
            elif rtype == "stats":
                for stat, n in spec.items():
                    parts.append(f"{n} {stat.replace('_', ' ').title()}")
        return "Requires: " + ", ".join(parts)

    def build_shop_rows(self): #Builds every shop row once; later ticks only update these same widgets
        tk.Label(self.shop_list_frame, text="Producers", font=("Arial", 13, "bold"), bg=COLOR_BG, fg=COLOR_ACCENT).pack(anchor="w", padx=10, pady=(5, 0))

        for pid, item in self.tree.items.items():
            if item.kind != "producer":
                continue

            item_frame = tk.LabelFrame(self.shop_list_frame, padx=10, pady=5, bg=COLOR_PANEL)
            item_frame.pack(fill="x", padx=10, pady=4)

            name_label = tk.Label(item_frame, text=item.name, font=("Arial", 12, "bold"), bg=COLOR_PANEL, fg=COLOR_TITLE)
            name_label.pack(anchor="w")
            tk.Label(
                item_frame, text=item.description, font=("Arial", 10), wraplength=320, justify="left", bg=COLOR_PANEL, fg=COLOR_TITLE,
            ).pack(anchor="w")

            requirements_label = None
            req_text = self.requirement_text(pid)
            if req_text:
                requirements_label = tk.Label(item_frame, text=req_text, font=("Arial", 9, "italic"), bg=COLOR_PANEL, fg=COLOR_REQ)
                requirements_label.pack(anchor="w")

            bottom = tk.Frame(item_frame, bg=COLOR_PANEL)
            bottom.pack(fill="x", pady=(4, 0))
            status_label = tk.Label(bottom, text="", font=("Arial", 10, "bold"), bg=COLOR_PANEL)
            status_label.pack(side="left")
            buy_button = tk.Button(
                bottom, text="Buy", command=lambda iid=pid: self.buy_item(iid),
                bg=COLOR_BUY, fg="white", activebackground=COLOR_BUY, relief="flat", padx=8,
            )
            buy_button.pack(side="right")

            #Tier upgrades (Mk II, Mk III, ...) stack inside this same card instead of being
            #separate shop entries -- buying more of the producer naturally leads to the next one
            tier_row = tk.Frame(item_frame, bg=COLOR_PANEL)
            tier_row.pack(fill="x", pady=(6, 0))
            tier_status_label = tk.Label(tier_row, text="", font=("Arial", 9, "italic"), bg=COLOR_PANEL, wraplength=240, justify="left")
            tier_status_label.pack(side="left")
            tier_buy_button = tk.Button(
                tier_row, text="Upgrade", command=lambda pid=pid: self.buy_next_tier(pid),
                bg=COLOR_UPGRADE, fg="white", activebackground=COLOR_UPGRADE, relief="flat", padx=8,
            )
            tier_buy_button.pack(side="right")

            self.shop_producer_rows[pid] = {
                "name_label": name_label, "status_label": status_label, "buy_button": buy_button,
                "requirements_label": requirements_label,
                "tier_status_label": tier_status_label, "tier_buy_button": tier_buy_button,
            }

        tk.Label(self.shop_list_frame, text="Upgrades", font=("Arial", 13, "bold"), bg=COLOR_BG, fg=COLOR_UPGRADE).pack(anchor="w", padx=10, pady=(10, 0))

        manual_upgrades = [
            (iid, item) for iid, item in self.tree.items.items()
            if item.kind == "upgrade" and not any("producer" in eff for eff in item.effects)
        ]
        manual_upgrades.sort(key=lambda pair: pair[1].base_cost)

        for iid, item in manual_upgrades:
            item_frame = tk.LabelFrame(self.shop_list_frame, padx=10, pady=5, bg=COLOR_PANEL)
            item_frame.pack(fill="x", padx=10, pady=4)

            name_label = tk.Label(item_frame, text=item.name, font=("Arial", 12, "bold"), bg=COLOR_PANEL, fg=COLOR_TITLE)
            name_label.pack(anchor="w")
            tk.Label(
                item_frame, text=item.description, font=("Arial", 10), wraplength=320, justify="left", bg=COLOR_PANEL, fg=COLOR_TITLE,
            ).pack(anchor="w")

            requirements_label = None
            req_text = self.requirement_text(iid)
            if req_text:
                requirements_label = tk.Label(item_frame, text=req_text, font=("Arial", 9, "italic"), bg=COLOR_PANEL, fg=COLOR_REQ)
                requirements_label.pack(anchor="w")

            bottom = tk.Frame(item_frame, bg=COLOR_PANEL)
            bottom.pack(fill="x", pady=(4, 0))
            status_label = tk.Label(bottom, text="", font=("Arial", 10, "bold"), bg=COLOR_PANEL)
            status_label.pack(side="left")
            buy_button = tk.Button(
                bottom, text="Buy", command=lambda iid=iid: self.buy_item(iid),
                bg=COLOR_BUY, fg="white", activebackground=COLOR_BUY, relief="flat", padx=8,
            )
            buy_button.pack(side="right")

            self.shop_upgrade_rows[iid] = {
                "name_label": name_label, "status_label": status_label, "buy_button": buy_button,
                "requirements_label": requirements_label,
            }

        self.refresh_shop_values()

    def next_tier_upgrade(self, pid): #Lowest not-yet-owned tier upgrade for this producer, or None
        for iid in self.tier_upgrades_by_producer.get(pid, []):
            if self.tree.owned[iid] == 0:
                return iid
        return None

    def refresh_shop_values(self): #Updates text/button state in place -- no widgets destroyed, so no flicker
        for pid, widgets in self.shop_producer_rows.items():
            item = self.tree.items[pid]
            owned = self.tree.owned[pid]
            can_buy, reason = self.tree.check_purchase(pid, self)
            unlocked = self.tree.is_unlocked(pid, self)

            widgets["name_label"].config(text=item.name)
            if owned:
                status, color = f"Owned | ${self.producer_income(pid):,.2f}/s", COLOR_OWNED
            elif unlocked:
                income = item.produces["income_per_second"] * self.passive_multiplier
                status, color = f"${self.tree.cost(pid):,.0f} | +${income:,.2f}/s", COLOR_COST
            else:
                status, color = f"Locked - {reason}", COLOR_LOCKED
            widgets["status_label"].config(text=status, fg=color)
            widgets["buy_button"].config(state="normal" if can_buy else "disabled")
            if widgets["requirements_label"] is not None:
                widgets["requirements_label"].config(fg=COLOR_REQ if unlocked else COLOR_LOCKED)

            tier_id = self.next_tier_upgrade(pid)
            if tier_id is None:
                widgets["tier_status_label"].config(text="All tier upgrades purchased", fg=COLOR_OWNED)
                widgets["tier_buy_button"].config(state="disabled")
            else:
                tier_item = self.tree.items[tier_id]
                tier_can_buy, _ = self.tree.check_purchase(tier_id, self)
                tier_unlocked = self.tree.is_unlocked(tier_id, self)
                added = self.tier_added_income(pid, tier_id)
                if tier_unlocked:
                    text = f"Next: {tier_item.name} (+${added:,.2f}/s) - ${self.tree.cost(tier_id):,.0f}"
                    color = COLOR_COST
                else:
                    text = f"Next: {tier_item.name} (+${added:,.2f}/s) - {self.requirement_text(tier_id)}"
                    color = COLOR_LOCKED
                widgets["tier_status_label"].config(text=text, fg=color)
                widgets["tier_buy_button"].config(state="normal" if tier_can_buy else "disabled")

        for iid, widgets in self.shop_upgrade_rows.items():
            item = self.tree.items[iid]
            owned = self.tree.owned[iid]
            maxed = self.tree.is_maxed(iid)
            unlocked = self.tree.is_unlocked(iid, self)
            can_buy, _ = self.tree.check_purchase(iid, self)

            title = item.name + ("  (purchased)" if owned else "")
            widgets["name_label"].config(text=title)

            if maxed:
                status, color = "Purchased", COLOR_OWNED
            elif not unlocked:
                status, color = f"Locked - {self.requirement_text(iid)}", COLOR_LOCKED
            else:
                status, color = f"Cost: ${self.tree.cost(iid):,.0f}", COLOR_COST
            widgets["status_label"].config(text=status, fg=color)
            widgets["buy_button"].config(state="normal" if can_buy else "disabled")
            if widgets["requirements_label"] is not None:
                widgets["requirements_label"].config(fg=COLOR_REQ if unlocked else COLOR_LOCKED)

    def refresh_home_producers(self): #Shows a producer on the Home page as soon as you own at least one
        any_owned = False
        for pid, row in self.home_producer_rows.items():
            owned = self.tree.owned[pid]
            if owned > 0:
                any_owned = True
                if not row["packed"]:
                    row["frame"].pack(fill="x", pady=1, anchor="w")
                    row["packed"] = True
                row["name_label"].config(text=self.tree.items[pid].name)
                row["income_label"].config(text=f"${self.producer_income(pid):,.2f}/s")
            elif row["packed"]:
                row["frame"].pack_forget()
                row["packed"] = False

        if any_owned:
            self.no_producers_label.pack_forget()
        else:
            self.no_producers_label.pack(anchor="w")

    def producer_income(self, pid): #Current income/sec from this producer, tier upgrades included
        item = self.tree.items[pid]
        owned = self.tree.owned[pid]
        mult = 1.0
        for iid in self.tier_upgrades_by_producer.get(pid, []):
            n = self.tree.owned[iid]
            if n:
                for eff in self.tree.items[iid].effects:
                    if eff.get("producer") == pid:
                        mult *= eff["value"] ** n
        return item.produces.get("income_per_second", 0) * owned * mult * self.passive_multiplier

    def tier_added_income(self, pid, tier_id): #How much $/s buying this tier would add, from current output
        mult = next(eff["value"] for eff in self.tree.items[tier_id].effects if eff.get("producer") == pid)
        return self.producer_income(pid) * (mult - 1)

    def buy_item(self, item_id): #Spends funds through the upgrade tree and refreshes the shop display
        ok, msg = self.tree.purchase(item_id, self)
        self.message_label.config(text=msg)
        self.refresh_shop_values()
        self.refresh_home_producers()

    def buy_next_tier(self, pid): #Buys the next tier upgrade stacked inside a producer's shop card
        tier_id = self.next_tier_upgrade(pid)
        if tier_id is not None:
            self.buy_item(tier_id)

    def advance_producer_bars(self, dt): #Fills each owned producer's bar; wraps to 0 once full each cycle
        for item_id, state in self.producer_bars.items():
            if self.tree.owned[item_id] <= 0:
                state["progress"] = 0.0
                state["bar"]["value"] = 0
                continue

            state["progress"] = (state["progress"] + (dt / PRODUCER_CYCLE_SECONDS) * 100) % 100
            state["bar"]["value"] = state["progress"]

    def generate_question(self):
        # Shuffle once per set so players see every operation without long random streaks.
        if not getattr(self, "question_types", []):
            self.question_types = ["+", "-", "×", "÷"]
            random.shuffle(self.question_types)
        operator = self.question_types.pop()
        a, b = random.randint(2, 12), random.randint(2, 12)
        if operator == "+":
            self.correct_answer = a + b
        elif operator == "-":
            a, b = max(a, b), min(a, b)
            self.correct_answer = a - b
        elif operator == "×":
            self.correct_answer = a * b
        else:
            self.correct_answer = a
            a *= b  # Multiplying first guarantees an exact integer quotient.
        self.question_label.config(text=f"What is {a} {operator} {b}?")

    def submit_answer(self): #Answer submission and validation
        if self.campaign.lost:
            return
        raw = self.answer_entry.get()
        if raw.strip().lower() == "cheats":
            self.answer_entry.delete(0, tk.END)
            self.show_page("cheats")
            return

        try:
            answer = int(raw)
        except ValueError:
            self.message_label.config(text="Enter a whole number.")
            return

        if answer == self.correct_answer: #adds funds and reputation if correct, subtracts reputation if incorrect
            self.funds += self.answer_value
            self.reputation += 1
            research = ""
            if self.has_laptop:
                self.campaign.research += 2
                research = " and +2 RP"
            self.message_label.config(text=f"Correct! +${self.answer_value:,.2f}, +1 reputation{research}.")
        else:
            loss = min(self.reputation, HOMEWORK_PENALTY)
            self.reputation -= loss
            self.message_label.config(text=f"The answer was {self.correct_answer}. -{loss} reputation.")

        self.answer_entry.delete(0, tk.END)
        self.generate_question()

    @property
    def prestige_multiplier(self):
        return 1 + self.rebirths * REBIRTH_BONUS

    @property
    def homework_multiplier(self):
        return self.prestige_multiplier * self.campaign.homework_multiplier

    @property
    def passive_multiplier(self):
        return self.prestige_multiplier * self.campaign.passive_multiplier

    @property
    def has_laptop(self):
        return bool(self.tree.owned["secondhand_laptop"])

    def rebirth(self):
        if self.rebirth_tab.can_rebirth():
            self.reset_run(prestige=True)

    def reset_run(self, prestige=False):
        # Rebirth and restart only become visible once the new run is durable.
        if not prestige and not self.campaign.lost:
            return
        funds, reputation, owned, campaign = self.funds, self.reputation, self.tree.save_state(), self.campaign
        self.rebirths += int(prestige)
        self.funds = self.reputation = 0
        self.campaign = Campaign()
        self.tree.restore_state(None)
        self.tree.apply_stats(self)
        if not self.perform_save():
            self.rebirths -= int(prestige)
            self.funds, self.reputation = funds, reputation
            self.campaign = campaign
            self.tree.restore_state(owned)
            self.tree.apply_stats(self)
            return
        self.last_tick = time.monotonic()
        self.quiz_tab.show_state("idle")
        self.advance_producer_bars(0)
        self.refresh_home_producers()
        self.answer_entry.delete(0, tk.END)
        self.generate_question()
        self.message_label.config(text=f"New run started. Homework and passive income ×{self.prestige_multiplier:g}.")
        self.show_page("home")

    def finish_campaign(self):
        if not self.campaign.can_finish():
            return
        self.campaign.ending = "singularity"
        if not self.perform_save():
            self.campaign.ending = ""
        self.campaign_tabs.update_research()

    def build_cheat_page(self, parent): #Reached by typing "cheats" into the homework answer box
        tk.Button(
            parent, text="< Back to Homework", font=("Arial", 12), command=lambda: self.show_page("home"),
            bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", padx=8,
        ).pack(anchor="w", pady=(0, 5))

        cheat_box = tk.LabelFrame(parent, text="Cheats", padx=15, pady=15, bg=COLOR_PANEL, fg=COLOR_CHEAT, font=("Arial", 12, "bold"))
        cheat_box.pack(fill="both", expand=True)

        tk.Label(cheat_box, text="Add funds:", font=("Arial", 12), bg=COLOR_PANEL, fg=COLOR_TITLE).pack(anchor="w")

        amounts_row = tk.Frame(cheat_box, bg=COLOR_PANEL)
        amounts_row.pack(anchor="w", pady=(5, 0))

        for amount in (100, 1000, 10000, 100000, 1000000):
            tk.Button(
                amounts_row, text=f"+${amount:,}", font=("Arial", 11), command=lambda a=amount: self.cheat_add_funds(a),
                bg=COLOR_CHEAT, fg="white", activebackground=COLOR_CHEAT, relief="flat", padx=6,
            ).pack(side="left", padx=4, pady=4)

        custom_row = tk.Frame(cheat_box, bg=COLOR_PANEL)
        custom_row.pack(anchor="w", pady=(15, 0))

        tk.Label(custom_row, text="Custom amount:", font=("Arial", 11), bg=COLOR_PANEL, fg=COLOR_TITLE).pack(side="left")
        self.cheat_entry = tk.Entry(custom_row, font=("Arial", 11), width=12)
        self.cheat_entry.pack(side="left", padx=5)
        tk.Button(
            custom_row, text="Add", command=self.cheat_add_custom,
            bg=COLOR_CHEAT, fg="white", activebackground=COLOR_CHEAT, relief="flat", padx=8,
        ).pack(side="left")

        self.cheat_message_label = tk.Label(cheat_box, text="", font=("Arial", 11), bg=COLOR_PANEL, fg=COLOR_TITLE)
        self.cheat_message_label.pack(anchor="w", pady=(15, 0))

    def cheat_add_funds(self, amount): #Quick-add buttons
        self.funds += amount
        self.cheat_message_label.config(text=f"Cheat used: +${amount:,} funds.")

    def cheat_add_custom(self): #Free-form amount from the entry box
        try:
            amount = float(self.cheat_entry.get())
        except ValueError:
            self.cheat_message_label.config(text="Enter a number.")
            return
        if not math.isfinite(amount) or amount <= 0 or amount + self.funds > 1e100:
            self.cheat_message_label.config(text="Enter a positive, finite amount within the funds limit.")
            return
        self.funds += amount
        self.cheat_message_label.config(text=f"Cheat used: +${amount:,.2f} funds.")
        self.cheat_entry.delete(0, tk.END)

    def show_page(self, name): #Swaps the visible page between the menu and the game pages
        if self.playing and self.campaign.lost:
            name = "business"
        self.current_page = name
        for frame in self.pages.values():
            frame.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        #The stats bar and save button only make sense once a game is actually in progress
        if name == "menu":
            self.stats.pack_forget()
            self.save_bar.pack_forget()
        else:
            self.stats.pack(pady=5, before=self.content)
            self.save_bar.pack(fill="x", padx=10, pady=(8, 0), before=self.title_label)
        if name == "shop":
            self.refresh_shop_values()
        elif name == "business":
            self.campaign_tabs.update_business()
        elif name == "research":
            self.campaign_tabs.update_research()
        # In-progress quizzes remain available while the player visits other pages.
        if name != "quiz":
            self.quiz_tab.on_leave()
        if name != "games":
            self.games_tab.on_leave()
        if name == "home":
            self.answer_entry.focus_set()

    def update_game(self): #Runs 10x/second so funds visibly count up and producer bars animate smoothly
        if not self.playing:
            self.root.after(FRAME_MS, self.update_game)
            return

        now = time.monotonic()
        dt = min(1.0, now - self.last_tick)
        self.last_tick = now
        self.advance_online(dt)

        self.funds_label.config(text=f"Funds: ${self.funds:,.2f}")
        display_income = 0 if self.campaign.lost else self.income_per_second
        self.income_label.config(text=f"Income: ${display_income:,.2f}/s")
        self.rep_label.config(text=f"Reputation: {self.reputation}")
        self.reward_label.config(text=f"Correct answer earns ${self.answer_value:,.2f} and +1 reputation")

        self.refresh_home_producers()
        if self.current_page == "home":
            self.update_home_goal()
        elif self.current_page == "business":
            self.campaign_tabs.update_business()
        elif self.current_page == "research":
            self.campaign_tabs.update_research()
        elif self.current_page == "shop":
            self.refresh_shop_values()
        elif self.current_page == "games":
            self.games_tab.update()
        elif self.current_page == "rebirth":
            self.rebirth_tab.update()
        elif self.current_page == "cosmetics":
            self.cosmetics_tab.update()
        self.update_last_saved_label()
        self.quiz_tab.update()

        self.ticks_since_save += 1
        if self.ticks_since_save >= AUTOSAVE_FRAMES:
            self.ticks_since_save = 0
            self.perform_save()

        self.root.after(FRAME_MS, self.update_game)

    def advance_online(self, dt):
        was_lost = self.campaign.lost
        dt = self.campaign.advance(dt, self.has_laptop)
        self.tree.tick(self, seconds=dt)
        self.advance_producer_bars(dt)
        if self.campaign.lost and not was_lost:
            self.show_page("business")
            self.perform_save()

    def update_home_goal(self):
        state = self.campaign
        if state.ending == "singularity":
            goal = "Singularity achieved. Continue building or start a Rebirth."
        elif state.debt_cleared:
            goal = "Loan paid. Research Advanced Models and build 300 compute."
        else:
            goal = f"Loan: ${state.debt:,.2f} due in {clock(state.debt_time)}. Pay in Business."
        self.home_goal.config(text=goal, fg=COLOR_LOCKED if not state.debt_cleared and state.debt_time <= 90 else COLOR_REQ)
        self.home_nav["business"].config(text="Business • Event" if state.event else "Business")

if __name__ == "__main__":
    root = tk.Tk()
    game = HomeworkGame(root)
    root.mainloop()
