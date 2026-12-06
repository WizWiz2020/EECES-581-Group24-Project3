"""Cosmetics tab for homework_empire_tkinter.py.

Programmers: Sione Daniels (Tkinter baseline), Han Zheng (release integration, with Codex assistance).
Revision: 2026-12-05, published the ball shop and later added header styles and save migration.
Preconditions: build the page before applying a saved cosmetic.
Postconditions: owned cosmetics restore independently of the campaign.
Errors: unsupported window transparency falls back to a solid background.

Players can buy header styles and a red bouncy ball. BouncyBall owns its
floating window, physics, and drag handling.

CosmeticsTab owns all of its own widgets and state. The main game just calls:
    cosmetics_tab.build(cosmetics_frame)   -- once, in build_ui()
    cosmetics_tab.update()                  -- every tick, while playing
    cosmetics_tab.get_save_data() / load_save_data(data)  -- for the save file
    cosmetics_tab.apply_loaded_state()      -- after loading, to sync the UI/ball
"""

import time
import tkinter as tk

from theme import COLOR_BACK, COLOR_BG, COLOR_LOCKED, COLOR_OWNED, COLOR_PANEL, COLOR_TITLE, COLOR_UPGRADE

BALL_COST = 100
BALL_SIZE = 28
BALL_FRAME_MS = 30
BALL_GRAVITY = 900.0          # px/s^2
BALL_BOUNCE_DAMPING = 0.75
BALL_COLOR = "#dc2626"
BALL_TRANSPARENT_KEY = "#ff00fe"   # an unlikely color, used as the "see-through" key


class BouncyBall:
    """A little red ball that floats over the whole game window, bounces under
    gravity, and can be clicked and dragged to toss it. Lives in its own small
    borderless Toplevel (not a Canvas placed over the game) so Windows'
    -transparentcolor can make everything except the circle itself invisible."""

    def __init__(self, root):
        self.root = root
        self.widget = None      # the borderless Toplevel the ball lives in, or None when despawned
        self.canvas = None
        self.after_id = None
        self.dragging = False
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self._drag_last = (0, 0, 0.0)

    @property
    def is_spawned(self):
        return self.widget is not None

    def spawn(self): #Creates the floating window and starts the physics loop; no-op if already spawned
        if self.widget is not None:
            return

        self.widget = tk.Toplevel(self.root)
        self.widget.overrideredirect(True)
        self.widget.attributes("-topmost", True)
        try:
            #Windows-only: makes this exact color see-through, so only the red circle shows --
            #without this, a plain square canvas would show its background color in the corners
            #around the circle, making it look like a circle stamped on a little square tile.
            self.widget.wm_attributes("-transparentcolor", BALL_TRANSPARENT_KEY)
            canvas_bg = BALL_TRANSPARENT_KEY
        except tk.TclError:
            canvas_bg = self.root["bg"]   # fallback on platforms without -transparentcolor support

        self.canvas = tk.Canvas(self.widget, width=BALL_SIZE, height=BALL_SIZE, bg=canvas_bg, highlightthickness=0)
        self.canvas.create_oval(0, 0, BALL_SIZE, BALL_SIZE, fill=BALL_COLOR, outline="")
        self.canvas.pack()

        self.x, self.y = 100.0, 100.0
        self.vx, self.vy = 150.0, -250.0
        self.dragging = False
        self._move_window()

        self.canvas.bind("<ButtonPress-1>", self._grab)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self._animate()

    def despawn(self): #Stops the physics loop and destroys the window; safe to call even if not spawned
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if self.widget is not None:
            self.widget.destroy()
            self.widget = None
            self.canvas = None

    def _move_window(self): #x/y are relative to the main window; convert to screen coords
        screen_x = self.root.winfo_rootx() + int(self.x)
        screen_y = self.root.winfo_rooty() + int(self.y)
        self.widget.geometry(f"+{screen_x}+{screen_y}")

    def _grab(self, event): #Mouse down on the ball: stop its physics and start tracking the cursor
        self.dragging = True
        self.vx = self.vy = 0.0
        self._drag_last = (event.x_root, event.y_root, time.time())

    def _drag(self, event): #Mouse moves while held down: follow the cursor and record velocity for the toss
        last_x, last_y, last_t = self._drag_last
        now = time.time()
        dt = max(1e-3, now - last_t)
        #Velocity is estimated from how far the cursor moved since the last drag event, so letting
        #go mid-swing gives the ball a "throw" instead of just dropping it where the cursor is
        self.vx = (event.x_root - last_x) / dt
        self.vy = (event.y_root - last_y) / dt
        self.x = event.x_root - self.root.winfo_rootx() - BALL_SIZE / 2
        self.y = event.y_root - self.root.winfo_rooty() - BALL_SIZE / 2
        self._move_window()
        self._drag_last = (event.x_root, event.y_root, now)

    def _release(self, event): #Mouse released: physics takes back over, using the last drag velocity
        self.dragging = False

    def _animate(self): #Simple gravity + bounce physics, runs independently of the main game tick
        if self.widget is None:
            return

        if not self.dragging:
            dt = BALL_FRAME_MS / 1000
            self.vy += BALL_GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt

            max_x = max(0, self.root.winfo_width() - BALL_SIZE)
            max_y = max(0, self.root.winfo_height() - BALL_SIZE)

            if self.x < 0:
                self.x, self.vx = 0.0, -self.vx * BALL_BOUNCE_DAMPING
            elif self.x > max_x:
                self.x, self.vx = float(max_x), -self.vx * BALL_BOUNCE_DAMPING

            if self.y < 0:
                self.y, self.vy = 0.0, -self.vy * BALL_BOUNCE_DAMPING
            elif self.y > max_y:
                self.y, self.vy = float(max_y), -self.vy * BALL_BOUNCE_DAMPING
                if abs(self.vy) < 40:   # let small bounces settle instead of jittering forever
                    self.vy = 0.0

            self._move_window()

        self.after_id = self.root.after(BALL_FRAME_MS, self._animate)


class CosmeticsTab:
    THEMES = {
        "classic": ("Classic", 0, COLOR_TITLE, COLOR_BG),
        "blueprint": ("Blueprint", 100, "#1e3a8a", "#dbeafe"),
        "library": ("Library", 350, "#713f12", "#fef3c7"),
    }

    def __init__(self, game):
        self.game = game   # HomeworkGame -- used for .root and .funds
        self.ball_purchased = False
        self.ball_enabled = False
        self.ball = BouncyBall(game.root)
        self.owned_themes = {"classic"}
        self.active_theme = "classic"

    def build(self, parent):
        tk.Button(
            parent, text="< Back to Homework", font=("Arial", 12), command=lambda: self.game.show_page("home"),
            bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", padx=8,
        ).pack(anchor="w", pady=(0, 5))

        box = tk.LabelFrame(parent, text="Cosmetics", padx=15, pady=15, bg=COLOR_PANEL, fg=COLOR_UPGRADE, font=("Arial", 12, "bold"))
        box.pack(fill="both", expand=True)

        self.item_frame = tk.LabelFrame(box, padx=10, pady=10, bg=COLOR_PANEL)
        self.item_frame.pack(fill="x")
        tk.Label(self.item_frame, text="Red Bouncy Ball", font=("Arial", 12, "bold"), bg=COLOR_PANEL, fg=COLOR_TITLE).pack(anchor="w")
        tk.Label(
            self.item_frame, text="A little ball bounces around your screen. Click and drag to toss it.",
            font=("Arial", 10), wraplength=320, justify="left", bg=COLOR_PANEL, fg=COLOR_TITLE,
        ).pack(anchor="w")

        self.status_label = tk.Label(self.item_frame, text="", font=("Arial", 10, "bold"), bg=COLOR_PANEL)
        self.status_label.pack(anchor="w", pady=(6, 0))

        self.buy_button = tk.Button(
            self.item_frame, text=f"Buy (${BALL_COST})", font=("Arial", 10, "bold"), command=self.buy_ball,
            bg=COLOR_UPGRADE, fg="white", activebackground=COLOR_UPGRADE, relief="flat", padx=8,
        )

        self.toggle_var = tk.BooleanVar(value=self.ball_enabled)
        self.toggle_check = tk.Checkbutton(
            self.item_frame, text="Enabled", variable=self.toggle_var, command=self.toggle_ball,
            font=("Arial", 10, "bold"), bg=COLOR_PANEL, activebackground=COLOR_PANEL, selectcolor=COLOR_PANEL,
        )

        themes_box = tk.LabelFrame(box, text="Header Styles", padx=10, pady=6, bg=COLOR_PANEL)
        themes_box.pack(fill="x", pady=(12, 0))
        self.theme_buttons = {}
        for key, (label, price, fg, bg) in self.THEMES.items():
            row = tk.Frame(themes_box, bg=COLOR_PANEL)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, width=13, anchor="w", fg=fg, bg=bg, padx=8).pack(side="left")
            button = tk.Button(row, width=12, command=lambda style=key: self.select_theme(style))
            button.pack(side="right")
            self.theme_buttons[key] = button
        self.refresh()

    def refresh(self): #Called at build time and every tick, so the Buy button tracks current funds
        for key, button in self.theme_buttons.items():
            price = self.THEMES[key][1]
            if key == self.active_theme:
                button.config(text="Equipped", state="disabled")
            elif key in self.owned_themes:
                button.config(text="Equip", state="normal")
            else:
                button.config(text=f"Buy (${price})", state="normal" if self.game.funds >= price else "disabled")
        if self.ball_purchased:
            self.buy_button.pack_forget()
            self.status_label.config(text="Purchased", fg=COLOR_OWNED)
            self.toggle_check.pack(anchor="w", pady=(6, 0))
        else:
            self.toggle_check.pack_forget()
            can_afford = self.game.funds >= BALL_COST
            self.status_label.config(text=f"Cost: ${BALL_COST}", fg=COLOR_TITLE if can_afford else COLOR_LOCKED)
            self.buy_button.pack(anchor="w", pady=(4, 0))
            self.buy_button.config(state="normal" if can_afford else "disabled")

    def buy_ball(self): #One-time purchase: spends the funds, then the toggle checkbox takes over
        if self.ball_purchased or self.game.funds < BALL_COST:
            return
        self.game.funds -= BALL_COST
        self.ball_purchased = True
        self.refresh()

    def update(self): #Called every tick while playing
        self.refresh()

    def toggle_ball(self):
        self.ball_enabled = self.toggle_var.get()
        if self.ball_enabled:
            self.ball.spawn()
        else:
            self.ball.despawn()

    def select_theme(self, key):
        if key not in self.owned_themes:
            price = self.THEMES[key][1]
            if self.game.funds < price:
                return
            self.game.funds -= price
            self.owned_themes.add(key)
        self.active_theme = key
        self.apply_theme()
        self.refresh()

    def apply_theme(self):
        _, _, fg, bg = self.THEMES[self.active_theme]
        self.game.title_label.config(fg=fg, bg=bg)

    # ---------------- persistence ----------------
    # The ball's live position/velocity never needs saving -- only whether it's been bought and
    # whether it's currently toggled on, since apply_loaded_state() just respawns it fresh below.
    def get_save_data(self):
        return {"purchased": self.ball_purchased, "enabled": self.ball_enabled,
                "owned_themes": sorted(self.owned_themes), "active_theme": self.active_theme}

    def load_save_data(self, data): #data is whatever get_save_data() returned, or None on a fresh game
        data = data if isinstance(data, dict) else {}
        self.ball_purchased = data.get("purchased") is True
        self.ball_enabled = self.ball_purchased and data.get("enabled") is True
        themes = data.get("owned_themes")
        self.owned_themes = {"classic"}
        if isinstance(themes, list):
            self.owned_themes.update(key for key in self.THEMES if key in themes)
        active = data.get("active_theme")
        self.active_theme = active if isinstance(active, str) and active in self.owned_themes else "classic"

    def apply_loaded_state(self): #Called after load_save_data(), once the page widgets exist
        self.toggle_var.set(self.ball_enabled)
        self.apply_theme()
        self.refresh()
        if self.ball_enabled and self.ball_purchased:
            self.ball.spawn()
