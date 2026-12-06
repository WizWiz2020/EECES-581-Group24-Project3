"""Pop Quiz tab for homework_empire_tkinter.py.

Programmers: Sione Daniels (Tkinter baseline), Han Zheng (release integration, with Codex assistance).
Revision: 2026-12-05, published the original tab, then tightened its layout and timer handling.
Preconditions: build the page and navigation button before running the game tick.
Postconditions: an attempt changes reputation once and saves the next availability time.
Errors: an invalid saved timer is replaced with the default countdown.

A new quiz becomes available every QUIZ_INTERVAL_SECONDS. Each quiz is 5
multiplication/division multiple-choice questions. 60%+ awards reputation
(3 per correct answer); below 60% is a fail that costs QUIZ_FAIL_PENALTY.

QuizTab owns all of its own widgets and state. The main game just calls:
    quiz_tab.build(quiz_frame)             -- once, in build_ui()
    quiz_tab.build_nav_button(nav_row)      -- once, for the Home page's tab icon
    quiz_tab.update()                       -- every tick, while playing
    quiz_tab.on_leave()                     -- when navigating away from the quiz page
    quiz_tab.get_save_data() / load_save_data(data)  -- for the save file
"""

import random
import time
import tkinter as tk

from theme import COLOR_BACK, COLOR_LOCKED, COLOR_OWNED, COLOR_PANEL, COLOR_QUIZ, COLOR_QUIZ_READY, COLOR_TITLE

QUIZ_INTERVAL_SECONDS = 300          # a new quiz becomes available every 5 minutes
QUIZ_QUESTION_COUNT = 5
QUIZ_REPUTATION_PER_CORRECT = 3      # 5/5 = 15 reputation, 4/5 = 12, ... matches the requested scale
QUIZ_FAIL_PENALTY = 15               # below 60% counts as a fail instead of partial credit


class QuizTab:
    def __init__(self, game):
        self.game = game   # HomeworkGame -- used for .reputation and .show_page()
        self.next_time = time.time() + QUIZ_INTERVAL_SECONDS
        self.state = "idle"   # "idle" (waiting/ready), "in_progress", or "results"
        self.questions = []
        self.selected = []

    def build(self, parent): #Builds the 3 sub-pages once; show_state() below switches between them
        tk.Button(
            parent, text="< Back to Homework", font=("Arial", 12), command=lambda: self.game.show_page("home"),
            bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", padx=8,
        ).pack(anchor="w", pady=(0, 5))

        self.box = tk.LabelFrame(parent, text="Pop Quiz", padx=15, pady=15, bg=COLOR_PANEL, fg=COLOR_QUIZ, font=("Arial", 12, "bold"))
        self.box.pack(fill="both", expand=True)

        #idle sub-page: waiting for the timer, or ready to start
        self.idle_frame = tk.Frame(self.box, bg=COLOR_PANEL)
        self.countdown_label = tk.Label(self.idle_frame, text="", font=("Arial", 14, "bold"), bg=COLOR_PANEL, fg=COLOR_TITLE)
        self.countdown_label.pack(pady=30)
        self.start_button = tk.Button(
            self.idle_frame, text="Start Quiz", font=("Arial", 12, "bold"), command=self.start_quiz,
            bg=COLOR_QUIZ, fg="white", activebackground=COLOR_QUIZ, relief="flat", padx=10, pady=6,
        )
        self.start_button.pack()

        #in-progress sub-page: 5 multiple-choice questions, rebuilt each time a quiz starts
        self.progress_frame = tk.Frame(self.box, bg=COLOR_PANEL)

        #results sub-page: score + reputation earned or lost
        self.results_frame = tk.Frame(self.box, bg=COLOR_PANEL)
        self.results_label = tk.Label(self.results_frame, text="", font=("Arial", 14, "bold"), bg=COLOR_PANEL, fg=COLOR_TITLE)
        self.results_label.pack(pady=30)
        tk.Button(
            self.results_frame, text="Done", font=("Arial", 11), command=lambda: self.show_state("idle"),
            bg=COLOR_BACK, fg="white", activebackground=COLOR_BACK, relief="flat", padx=10,
        ).pack()

        self.show_state("idle")

    def build_nav_button(self, parent): #The Home page's Quiz tab icon, with a live countdown
        self.nav_button = tk.Button(
            parent, text="Quiz", font=("Arial", 12, "bold"), command=lambda: self.game.show_page("quiz"),
            bg=COLOR_QUIZ, fg="white", activebackground=COLOR_QUIZ, relief="flat", padx=10, pady=4,
        )
        return self.nav_button

    def show_state(self, state): #Switches between the idle/in_progress/results sub-pages
        self.state = state
        self.idle_frame.pack_forget()
        self.progress_frame.pack_forget()
        self.results_frame.pack_forget()
        {"idle": self.idle_frame, "in_progress": self.progress_frame, "results": self.results_frame}[state].pack(fill="both", expand=True)

    def on_leave(self): #Called by the main game when navigating away from the quiz page
        if self.state == "results":
            self.show_state("idle")

    def remaining_seconds(self): #Seconds until the next quiz unlocks, clamped to 0 once it's ready
        return max(0.0, self.next_time - time.time())

    def update(self): #Called every tick while playing: live countdown on both the page and the tab icon
        remaining = self.remaining_seconds()
        if remaining <= 0:
            self.countdown_label.config(text="Quiz Ready!")
            self.start_button.config(state="normal")
            self.nav_button.config(text="Quiz Ready!", bg=COLOR_QUIZ_READY, activebackground=COLOR_QUIZ_READY)
        else:
            mins, secs = divmod(int(remaining), 60)
            self.countdown_label.config(text=f"Next quiz available in {mins:02d}:{secs:02d}")
            self.start_button.config(state="disabled")
            self.nav_button.config(text=f"Quiz ({mins:02d}:{secs:02d})", bg=COLOR_QUIZ, activebackground=COLOR_QUIZ)

    def generate_questions(self): #5 multiple-choice questions, multiplication or division
        questions = []
        for _ in range(QUIZ_QUESTION_COUNT):
            if random.choice([True, False]):
                a, b = random.randint(2, 12), random.randint(2, 12)
                correct = a * b
                text = f"{a} x {b} = ?"
            else:
                b = random.randint(2, 12)
                q = random.randint(2, 12)
                a = b * q
                correct = q
                text = f"{a} / {b} = ?"

            choices = {correct}
            while len(choices) < 4:
                candidate = correct + random.randint(-10, 10)
                if candidate > 0:
                    choices.add(candidate)
            choices = list(choices)
            random.shuffle(choices)
            questions.append({"text": text, "correct": correct, "choices": choices})
        return questions

    def start_quiz(self): #Builds a fresh set of questions and shows the in-progress sub-page
        if self.state != "idle" or self.remaining_seconds() > 0:
            return
        self.next_time = time.time() + QUIZ_INTERVAL_SECONDS
        self.questions = self.generate_questions()

        for widget in self.progress_frame.winfo_children():
            widget.destroy()

        #Plain buttons instead of Radiobuttons: a Radiobutton group with no value matching its
        #control variable renders every option in a half-selected "tristate" look on some themes,
        #which read as pre-selected. Buttons we style ourselves guarantee nothing looks chosen
        #until the player actually clicks one.
        self.selected = [None] * len(self.questions)
        for i, q in enumerate(self.questions):
            block = tk.Frame(self.progress_frame, bg=COLOR_PANEL)
            block.pack(fill="x", pady=8, anchor="w")
            tk.Label(block, text=f"{i + 1}. {q['text']}", width=17, anchor="w",
                     font=("Arial", 12, "bold"), bg=COLOR_PANEL, fg=COLOR_TITLE).pack(side="left")

            choices_row = tk.Frame(block, bg=COLOR_PANEL)
            choices_row.pack(side="left")
            option_buttons = []
            for choice in q["choices"]:
                btn = tk.Button(
                    choices_row, text=str(choice), font=("Arial", 11), bg=COLOR_PANEL, fg=COLOR_TITLE,
                    activebackground=COLOR_PANEL, relief="raised", width=4, pady=4,
                )
                btn.pack(side="left", padx=6)
                option_buttons.append((btn, choice))
            for btn, choice in option_buttons:
                btn.config(command=lambda qi=i, c=choice, opts=option_buttons: self.select_choice(qi, c, opts))

        tk.Button(
            self.progress_frame, text="Submit Quiz", font=("Arial", 12, "bold"), command=self.submit_quiz,
            bg=COLOR_QUIZ, fg="white", activebackground=COLOR_QUIZ, relief="flat", padx=10, pady=6,
        ).pack(pady=15)

        self.show_state("in_progress")

    def select_choice(self, q_index, choice, option_buttons): #Highlights the chosen option only
        self.selected[q_index] = choice
        for btn, value in option_buttons:
            if value == choice:
                btn.config(bg=COLOR_QUIZ, fg="white", relief="sunken")
            else:
                btn.config(bg=COLOR_PANEL, fg=COLOR_TITLE, relief="raised")

    def submit_quiz(self): #Grades the quiz: 60%+ awards reputation, below 60% is a fail that costs 15
        if self.state != "in_progress":
            return
        correct_count = sum(
            1 for choice, q in zip(self.selected, self.questions) if choice == q["correct"]
        )
        pct = correct_count / len(self.questions) * 100
        self.next_time = time.time() + QUIZ_INTERVAL_SECONDS

        if pct < 60:
            penalty = min(self.game.reputation, QUIZ_FAIL_PENALTY)
            self.game.reputation -= penalty
            self.results_label.config(
                text=f"You scored {correct_count}/{len(self.questions)} ({pct:.0f}%) - FAILED\n-{penalty} Reputation",
                fg=COLOR_LOCKED,
            )
        else:
            reward = correct_count * QUIZ_REPUTATION_PER_CORRECT
            self.game.reputation += reward
            self.results_label.config(
                text=f"You scored {correct_count}/{len(self.questions)} ({pct:.0f}%)\n+{reward} Reputation",
                fg=COLOR_OWNED,
            )
        self.show_state("results")

    # ---------------- persistence ----------------
    # Only the countdown needs to survive a save/reload -- the questions themselves are
    # regenerated fresh every time start_quiz() runs, so there's nothing else to store here.
    def get_save_data(self):
        return {"next_time": self.next_time}

    def load_save_data(self, data): #data is whatever get_save_data() returned, or None on a fresh game
        fallback = time.time() + QUIZ_INTERVAL_SECONDS
        saved = data.get("next_time") if isinstance(data, dict) else None
        self.next_time = min(saved, fallback) if type(saved) in (int, float) and 0 <= saved < float("inf") else fallback
