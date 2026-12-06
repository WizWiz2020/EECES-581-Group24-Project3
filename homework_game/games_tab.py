"""Two short study breaks with a shared reward cooldown.

Programmers: Han Zheng (release integration, with Codex assistance).
Revision: 2026-12-05, replaced the Games placeholder with Number Sprint and Memory Notes.
Preconditions: build the tab before starting a round.
Postconditions: a completed round awards cash once and starts no extra timers.
Errors: late answers end the round and leaving cancels it.
"""

import random
import time
import tkinter as tk

from theme import COLOR_ACCENT, COLOR_BACK, COLOR_PANEL, COLOR_REQ, COLOR_TITLE

ROUNDS = 5
ROUND_SECONDS = 30
REWARD_COOLDOWN = 60


class GamesTab:
    def __init__(self, game):
        self.game = game
        self.next_time = 0
        self.mode = None

    def build(self, parent):
        tk.Button(parent, text="< Back to Homework", command=lambda: self.game.show_page("home"),
                  bg=COLOR_BACK, fg="white").pack(anchor="w", pady=(0, 5))
        box = tk.LabelFrame(parent, text="Study Break", padx=18, pady=16,
                            bg=COLOR_PANEL, fg=COLOR_ACCENT, font=("Arial", 12, "bold"))
        box.pack(fill="both", expand=True)
        tk.Label(box, text="Five challenges in 30 seconds. Each correct choice earns $8.",
                 bg=COLOR_PANEL, fg=COLOR_TITLE).pack(anchor="w")
        self.status = tk.Label(box, bg=COLOR_PANEL, fg=COLOR_REQ)
        self.status.pack(anchor="w", pady=(4, 12))
        self.start_buttons = []
        for mode, instruction in (("Number Sprint", "Pick the exact sum."),
                                  ("Memory Notes", "Recall a short number sequence.")):
            row = tk.Frame(box, bg=COLOR_PANEL)
            row.pack(fill="x", pady=4)
            button = tk.Button(row, text=mode, width=16, command=lambda name=mode: self.start(name))
            button.pack(side="left")
            self.start_buttons.append(button)
            tk.Label(row, text=instruction, bg=COLOR_PANEL, fg=COLOR_TITLE).pack(side="left", padx=10)
        self.prompt = tk.Label(box, text="Choose a game to begin.", bg=COLOR_PANEL,
                               fg=COLOR_TITLE, font=("Arial", 14, "bold"), justify="left")
        self.prompt.pack(anchor="w", pady=(24, 10))
        answers = tk.Frame(box, bg=COLOR_PANEL)
        answers.pack(anchor="w")
        self.answer_buttons = []
        for index in range(3):
            button = tk.Button(answers, width=10, state="disabled", command=lambda i=index: self.answer(i))
            button.pack(side="left", padx=(0, 8))
            self.answer_buttons.append(button)

    def start(self, mode):
        if self.mode or time.time() < self.next_time:
            return
        self.mode = mode
        self.score = self.answered = 0
        self.deadline = time.monotonic() + ROUND_SECONDS
        # Reserve the cooldown when starting so leaving or reopening cannot reroll for free.
        self.next_time = time.time() + REWARD_COOLDOWN
        self.new_question()
        self.update()

    def new_question(self):
        heading = f"{self.mode} | {self.answered + 1}/{ROUNDS}"
        if self.mode == "Number Sprint":
            a, b = random.randint(4, 35), random.randint(4, 35)
            self.correct = a + b
            self.choices = [self.correct, self.correct - 2, self.correct + 3]
            self.show_choices(f"{heading}\n{a} + {b} = ?")
            self.reveal_until = None
            return

        a, b, c = map(str, random.sample(range(1, 10), 3))
        self.correct = f"{a} {b} {c}"
        self.choices = [self.correct, f"{b} {a} {c}", f"{a} {c} {b}"]
        self.prompt.config(text=f"{heading}\nRemember: {self.correct}")
        self.reveal_until = time.monotonic() + 1.25
        for button in self.answer_buttons:
            button.config(text="", state="disabled")

    def show_choices(self, prompt):
        random.shuffle(self.choices)
        self.prompt.config(text=prompt)
        for button, value in zip(self.answer_buttons, self.choices):
            button.config(text=str(value), state="normal")

    def answer(self, index):
        if not self.mode or self.reveal_until is not None:
            return
        if time.monotonic() >= self.deadline:
            self.finish()
            return
        self.score += int(self.choices[index] == self.correct)
        self.answered += 1
        if self.answered == ROUNDS:
            self.finish()
        else:
            self.new_question()

    def finish(self):
        reward = self.score * 8
        self.game.funds += reward
        self.end(f"Score {self.score}/{ROUNDS} | Earned ${reward}")

    def end(self, message):
        self.mode = None
        self.prompt.config(text=message)
        for button in self.answer_buttons:
            button.config(text="", state="disabled")
        self.update()

    def on_leave(self):
        if self.mode:
            self.end("Round canceled.")

    def update(self):
        if self.mode:
            now = time.monotonic()
            remaining = self.deadline - now
            if remaining <= 0:
                self.finish()
                return
            if self.reveal_until is not None and now >= self.reveal_until:
                self.reveal_until = None
                self.show_choices(f"{self.mode} | {self.answered + 1}/{ROUNDS}\nPick the sequence you saw.")
            status = f"Time remaining: {int(remaining + .999)}s"
        else:
            remaining = self.next_time - time.time()
            status = f"Next round in {int(remaining + .999)}s" if remaining > 0 else "Ready to play"
        self.status.config(text=status)
        for button in self.start_buttons:
            button.config(state="disabled" if remaining > 0 else "normal")
