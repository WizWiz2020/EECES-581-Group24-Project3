"""Regression checks for Homework Game.

Programmer: Han Zheng (release verification, with Codex assistance).
Revision: 2026-12-05, added live Tk and campaign acceptance checks.
Preconditions: Python with Tkinter and a desktop display.
Postconditions: assertions cover release rules using isolated saves.
Errors: assertions report behavior that differs from the release requirements.
"""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import tkinter as tk
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "homework_game"))
import homework_empire_tkinter as game
from cosmetics_tab import BALL_COST
from games_tab import ROUNDS
from campaign import CLOUD_COST, CLOUD_SECONDS, COMPUTE_GOAL, DEBT_TIME, LOCAL_COST, OFFLINE_CAP, RESEARCH


class GameTests(unittest.TestCase):
    def setUp(self):
        sandbox = TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.save_file = Path(sandbox.name) / "save.json"
        save_path = patch.object(game, "SAVE_FILE", self.save_file)
        save_path.start()
        self.addCleanup(save_path.stop)
        self.root = tk.Tk()
        self.callback_errors = []
        self.root.report_callback_exception = lambda *args: self.callback_errors.append(args[1])
        self.app = game.HomeworkGame(self.root)
        self.root.geometry("640x620")
        self.root.update()

    def tearDown(self):
        self.app.cosmetics_tab.ball.despawn()
        for callback in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            self.root.after_cancel(callback)
        self.root.destroy()
        self.assertEqual(self.callback_errors, [])

    def type_answer(self, value):
        self.app.answer_entry.delete(0, tk.END)
        self.app.answer_entry.insert(0, str(value))
        self.app.submit_answer()

    def test_menu_questions_and_cheats(self):
        self.assertEqual(self.app.current_page, "menu")
        self.app.manual_save()
        self.assertFalse(self.save_file.exists())
        self.app.start_play()
        operators = set()
        operations = {"+": int.__add__, "-": int.__sub__, "×": int.__mul__, "÷": int.__floordiv__}
        for _ in range(4):
            _, _, a, operator, b = self.app.question_label.cget("text").split()
            a, b = int(a), int(b.rstrip("?"))
            operators.add(operator)
            if operator == "÷":
                self.assertEqual(a % b, 0)
            self.type_answer(operations[operator](a, b))
        self.assertEqual(operators, operations.keys())
        self.assertEqual((self.app.funds, self.app.reputation), (20, 4))
        self.type_answer("1.1")
        self.assertIn("whole number", self.app.message_label.cget("text"))
        for _ in range(3):
            self.type_answer(-1)
        self.assertEqual(self.app.reputation, 0)
        self.type_answer(" cheats ")
        self.assertEqual(self.app.current_page, "cheats")
        for inval in ("nan", "inf", "-50"):
            self.app.cheat_entry.delete(0, tk.END)
            self.app.cheat_entry.insert(0, inval)
            self.app.cheat_add_custom()
        self.assertEqual(self.app.funds, 20)
        self.app.cheat_entry.delete(0, tk.END)
        self.app.cheat_entry.insert(0, "10.50")
        self.app.cheat_add_custom()
        self.app.cheat_add_funds(100)
        self.assertEqual(self.app.funds, 130.5)

    def test_all_producers_tiers_and_upgrades(self):
        self.app.start_play()
        self.app.show_page("shop")
        tree = self.app.tree
        self.assertFalse(tree.check_purchase("flashcards", self.app)[0])
        self.app.funds = 1e9
        self.assertFalse(tree.check_purchase("study_buddy", self.app)[0])
        self.assertFalse(tree.check_purchase("flashcards_tier2", self.app)[0])
        price = tree.cost("flashcards")
        self.app.refresh_shop_values()
        self.app.shop_producer_rows["flashcards"]["buy_button"].invoke()
        self.assertEqual(self.app.funds, 1e9 - price)
        self.assertFalse(tree.check_purchase("flashcards", self.app)[0])
        for pid in self.app.shop_producer_rows:
            if pid == "hired_tutor":
                self.assertFalse(tree.check_purchase(pid, self.app)[0])
                self.app.reputation = 50
                self.app.refresh_shop_values()
            if pid != "flashcards":
                self.app.shop_producer_rows[pid]["buy_button"].invoke()
            for tier in self.app.tier_upgrades_by_producer[pid]:
                self.assertEqual(self.app.next_tier_upgrade(pid), tier)
                self.app.shop_producer_rows[pid]["tier_buy_button"].invoke()
            self.assertIsNone(self.app.next_tier_upgrade(pid))

        personal = sum(self.app.producer_income(pid) for pid in self.app.home_producer_rows)
        self.assertAlmostEqual(self.app.income_per_second, personal)
        for iid, widgets in self.app.shop_upgrade_rows.items():
            widgets["buy_button"].invoke()
            self.assertEqual(tree.owned[iid], 1)
        self.assertAlmostEqual(self.app.income_per_second, personal * 1.10)
        self.assertAlmostEqual(self.app.answer_value, 120 + .05 * self.app.income_per_second)
        before = self.app.funds
        self.app.tree.tick(self.app, seconds=2)
        self.assertAlmostEqual(self.app.funds - before, 2 * self.app.income_per_second, places=4)
        self.app.show_page("home")
        self.root.update()
        self.assertTrue(all(row["frame"].winfo_ismapped() for row in self.app.home_producer_rows.values()))

    def test_quiz_grading_navigation_and_layout(self):
        self.app.start_play()
        self.app.show_page("quiz")
        quiz = self.app.quiz_tab
        quiz.start_quiz()
        self.assertEqual(quiz.state, "idle")
        quiz.next_time = 0
        quiz.update()
        quiz.start_button.invoke()
        self.app.show_page("home")
        self.app.show_page("quiz")
        self.assertEqual(quiz.state, "in_progress")
        self.root.update()
        submit = quiz.progress_frame.winfo_children()[-1]
        self.assertLessEqual(submit.winfo_rooty() + submit.winfo_height(),
                             self.root.winfo_rooty() + self.root.winfo_height())
        quiz.selected[:3] = [question["correct"] for question in quiz.questions[:3]]
        submit.invoke()
        self.assertEqual(self.app.reputation, 9)
        quiz.submit_quiz()
        self.assertEqual(self.app.reputation, 9)
        self.app.show_page("home")
        self.app.show_page("quiz")
        quiz.next_time = 0
        quiz.start_quiz()
        quiz.submit_quiz()
        self.assertEqual(self.app.reputation, 0)

    def test_games_reward_timeout_cooldown_and_cancel(self):
        self.app.start_play()
        self.app.show_page("games")
        tab = self.app.games_tab
        tab.start_buttons[0].invoke()
        for _ in range(ROUNDS):
            tab.answer_buttons[tab.choices.index(tab.correct)].invoke()
        self.assertEqual(self.app.funds, 40)
        tab.start("Memory Notes")
        self.assertIsNone(tab.mode)
        tab.next_time = 0
        tab.start("Memory Notes")
        self.assertEqual(tab.answer_buttons[0]["state"], "disabled")
        tab.reveal_until = 0
        tab.update()
        tab.answer_buttons[tab.choices.index(tab.correct)].invoke()
        tab.deadline = 0
        tab.update()
        self.assertEqual(self.app.funds, 48)
        self.assertIsNone(tab.mode)
        tab.next_time = 0
        tab.start("Number Sprint")
        self.app.show_page("home")
        self.assertIsNone(tab.mode)
        self.assertEqual(self.app.funds, 48)

    def test_legacy_save_cosmetics_and_persistence(self):
        original_timer = time.time() + 30
        self.save_file.write_text(json.dumps({
            "funds": 1000, "reputation": 30,
            "tree": {"owned": {"flashcards": 1, "flashcards_tier1": 1}},
            "quiz": {"next_time": original_timer},
            "cosmetics": {"purchased": True, "enabled": True},
        }), encoding="utf-8")
        self.app.start_play()
        cosmetics = self.app.cosmetics_tab
        self.assertTrue(cosmetics.ball.is_spawned)
        self.assertEqual(self.app.quiz_tab.next_time, original_timer)
        self.assertEqual(self.app.rebirths, 0)
        self.assertAlmostEqual(self.app.income_per_second, .4)
        self.app.show_page("cosmetics")
        cosmetics.toggle_check.invoke()
        self.assertFalse(cosmetics.ball.is_spawned)
        cosmetics.theme_buttons["blueprint"].invoke()
        cosmetics.theme_buttons["library"].invoke()
        self.assertEqual(self.app.funds, 550)
        cosmetics.theme_buttons["blueprint"].invoke()
        self.assertEqual(self.app.funds, 550)
        self.assertEqual(self.app.title_label["bg"], cosmetics.THEMES["blueprint"][3])
        self.app.games_tab.next_time = time.time() + 40
        self.app.manual_save()
        self.assertTrue(self.app.load_game())
        self.assertEqual(cosmetics.active_theme, "blueprint")
        self.assertEqual(cosmetics.owned_themes, {"classic", "blueprint", "library"})
        self.assertGreater(self.app.games_tab.next_time, time.time())
        self.assertTrue(cosmetics.ball_purchased)
        self.assertFalse(cosmetics.ball_enabled)

    def test_rebirth_confirmation_failure_retry_and_reload(self):
        self.app.start_play()
        self.app.show_page("cosmetics")
        self.app.funds = BALL_COST
        self.app.cosmetics_tab.update()
        self.app.cosmetics_tab.buy_button.invoke()
        self.app.funds = 300000
        self.app.reputation = 25
        self.app.tree.restore_state({"owned": {"flashcards": 1, "hired_tutor": 1}})
        self.app.tree.apply_stats(self.app)
        self.app.show_page("rebirth")
        rebirth = self.app.rebirth_tab
        rebirth.update()
        with patch.object(game.messagebox, "askyesno", return_value=False):
            rebirth.button.invoke()
        self.assertEqual(self.app.funds, 300000)
        self.app.perform_save()
        before = self.save_file.read_bytes()
        with patch.object(Path, "replace", side_effect=OSError("unwritable save")):
            self.app.rebirth()
        self.assertEqual(self.app.rebirths, 0)
        self.assertEqual(self.app.funds, 300000)
        self.assertEqual(self.save_file.read_bytes(), before)
        self.assertEqual(list(self.save_file.parent.glob(".save-*.tmp")), [])
        with patch.object(game.messagebox, "askyesno", return_value=True):
            rebirth.button.invoke()
        self.assertEqual(self.app.current_page, "home")
        self.assertEqual((self.app.funds, self.app.reputation, self.app.rebirths), (0, 0, 1))
        self.assertFalse(any(self.app.tree.owned.values()))
        self.assertTrue(self.app.cosmetics_tab.ball_purchased)
        self.assertTrue(self.app.load_game())
        self.assertEqual(self.app.answer_value, 6.25)
        self.assertEqual(rebirth.cost, 500000)
        self.app.funds = 15
        self.app.buy_item("flashcards")
        self.assertAlmostEqual(self.app.income_per_second, .25)

    def test_corrupt_save_autosave_and_delete(self):
        for invalid in ("{Oops", "[]"):
            self.save_file.write_text(invalid, encoding="utf-8")
            self.assertFalse(self.app.load_game())
        self.save_file.write_text('{"funds":NaN,"reputation":-4,"tree":4,"quiz":[],"cosmetics":true}',
                                  encoding="utf-8")
        self.app.start_play()
        self.assertEqual((self.app.funds, self.app.reputation), (0, 0))
        self.app.ticks_since_save = game.AUTOSAVE_FRAMES - 1
        self.app.update_game()
        self.assertEqual(json.loads(self.save_file.read_text())["funds"], 0)
        with patch.object(game.messagebox, "askyesno", side_effect=(False, True)):
            self.app.confirm_delete_save()
            self.assertTrue(self.save_file.exists())
            self.app.confirm_delete_save()
            self.assertFalse(self.save_file.exists())

    def test_debt_payoff_default_restart_and_saved_outcome(self):
        app = self.app
        app.start_play()
        app.show_page("business")
        app.campaign.debt_time = 90
        app.campaign_tabs.update_business()
        self.assertIn("before the deadline", app.campaign_tabs.debt_message["text"])
        app.campaign.debt_time = DEBT_TIME
        app.funds = 17
        app.campaign_tabs.update_business()
        app.campaign_tabs.pay25.invoke()
        self.assertEqual((app.funds, app.campaign.debt), (0, 163))
        app.funds = 200
        app.campaign_tabs.update_business()
        app.campaign_tabs.pay_all.invoke()
        self.assertEqual((app.funds, app.campaign.debt), (37, 0))
        self.assertIn("Debt Victory", app.campaign_tabs.debt_status["text"])
        app.advance_online(DEBT_TIME + 2)
        self.assertFalse(app.campaign.lost)
        self.assertTrue(app.load_game())
        self.assertTrue(app.campaign.debt_cleared)

        app.campaign = game.Campaign(debt_time=2)
        app.buy_item("flashcards")
        before = app.funds
        app.show_page("games")
        app.games_tab.start("Number Sprint")
        app.advance_online(100)
        self.assertEqual(app.current_page, "business")
        self.assertIsNone(app.games_tab.mode)
        self.assertAlmostEqual(app.funds, before + .4)
        app.advance_online(3600)
        self.assertAlmostEqual(app.funds, before + .4)
        self.assertTrue(app.load_game())
        self.assertTrue(app.campaign.lost)
        app.show_page("home")
        self.assertEqual(app.current_page, "business")
        with patch.object(game.messagebox, "askyesno", return_value=True):
            app.campaign_tabs.restart.invoke()
        self.assertEqual(app.current_page, "home")
        self.assertEqual((app.funds, app.campaign.debt, app.campaign.debt_time), (0, 180, DEBT_TIME))
        self.assertFalse(app.tree.owned["flashcards"])

    def test_research_effects_provider_pricing_and_compute_expiry(self):
        app = self.app
        app.start_play()
        app.show_page("research")
        tab = app.campaign_tabs
        self.root.update()
        self.assertTrue(tab.finish.winfo_ismapped())
        self.assertLessEqual(tab.finish.winfo_rooty() + tab.finish.winfo_height(),
                             self.root.winfo_rooty() + self.root.winfo_height())
        state = app.campaign
        app.advance_online(8)
        self.assertEqual(state.research, 0)
        self.assertFalse(state.unlock("automation"))
        app.funds = LOCAL_COST + CLOUD_COST
        for producer in ("flashcards", "study_buddy", "secondhand_laptop"):
            app.buy_item(producer)
        app.advance_online(10)
        self.type_answer(app.correct_answer)
        self.assertEqual(state.research, 12)
        state.research = sum(node[1] for node in RESEARCH.values())
        app.campaign_tabs.update_research()
        self.assertEqual(tab.node_buttons["hardware"]["state"], "disabled")
        base_income = app.income_per_second
        for key, button in tab.node_buttons.items():
            button.invoke()
            self.assertIn(key, state.nodes)
        self.assertEqual(state.research, 0)
        self.assertAlmostEqual(app.income_per_second, base_income * 1.25)
        self.assertEqual(app.answer_value, 7.5)
        self.assertEqual(state.research_rate(True), 2)
        app.funds = LOCAL_COST + CLOUD_COST
        tab.update_research()
        tab.cloud.invoke()
        self.assertEqual((app.funds, state.cloud_time), (LOCAL_COST, CLOUD_SECONDS))
        self.assertFalse(state.can_buy_compute("cloud", app.funds))
        state.cloud_time = 2
        app.advance_online(10)
        self.assertEqual((state.cloud_time, state.compute, state.research), (0, 9, 20))
        tab.local.invoke()
        self.assertTrue(state.local_cluster)
        self.assertFalse(state.can_buy_compute("local", LOCAL_COST))
        app.funds = CLOUD_COST
        self.assertEqual(state.buy_compute("cloud", app.funds), CLOUD_COST)
        app.advance_online(2)
        self.assertEqual(state.compute, 33)
        app.perform_save()
        app.load_game()
        state = app.campaign
        self.assertEqual((state.local_cluster, state.cloud_time, state.compute), (True, 118, 33))
        app.advance_online(100)
        self.assertEqual(state.compute, COMPUTE_GOAL)
        self.assertFalse(state.can_finish())

    def test_seeded_events_choice_limits_and_migration(self):
        app = self.app
        app.start_play()
        app.show_page("business")
        app.campaign.event_time = 0
        with patch("campaign.random.choice", return_value="outage") as choose:
            app.advance_online(1)
        self.assertNotIn("workshop", choose.call_args.args[0])
        app.campaign_tabs.update_business()
        self.assertEqual(app.campaign_tabs.event_buttons[0]["state"], "disabled")
        app.campaign_tabs.resolve(0)
        self.assertEqual(app.campaign.event, "outage")
        app.advance_online(125)
        self.assertEqual(app.campaign.event, "outage")
        app.campaign_tabs.event_buttons[1].invoke()
        self.assertEqual((app.reputation, app.campaign.event), (0, ""))
        for key in ("fair", "workshop"):
            app.campaign.event = key
            app.perform_save()
            self.assertTrue(app.load_game())
            self.assertEqual(app.campaign.event, key)
            app.campaign_tabs.update_business()
            app.campaign_tabs.event_buttons[0].invoke()
            self.assertEqual(app.campaign.event, "")
        self.assertEqual((app.funds, app.campaign.research), (35, 15))
        app.campaign_tabs.resolve(0)
        self.assertEqual(app.funds, 35)

    def test_offline_cap_clock_skew_duplicate_claim_and_write_failure(self):
        app = self.app
        now = time.time()
        snapshot = {"funds": 10, "tree": {"owned": {"flashcards": 1}}, "saved_at": now - 7200,
                    "campaign": {"debt": 100, "debt_time": 50, "research": 22, "event_time": 15}}
        self.save_file.write_text(json.dumps(snapshot), encoding="utf-8")
        original = self.save_file.read_bytes()
        with patch.object(Path, "replace", side_effect=OSError("save denied")):
            self.assertTrue(app.load_game())
        self.assertEqual((app.funds, app.offline_earnings), (10, 0))
        self.assertEqual(self.save_file.read_bytes(), original)
        with patch.object(game.time, "time", return_value=now):
            self.assertTrue(app.load_game())
            self.assertEqual(app.offline_earnings, OFFLINE_CAP * .2)
            self.assertEqual(app.funds, 190)
            self.assertEqual((app.campaign.debt_time, app.campaign.research, app.campaign.event_time), (50, 22, 15))
            app.load_game()
        self.assertEqual((app.funds, app.offline_earnings), (190, 0))
        snapshot["saved_at"] = now + 3600
        self.save_file.write_text(json.dumps(snapshot), encoding="utf-8")
        app.load_game()
        self.assertEqual((app.funds, app.offline_earnings), (10, 0))

    def test_fresh_runs_reach_singularity_through_local_and_cloud(self):
        app = self.app
        app.start_play()
        for source, research in (("cloud", "cloud"), ("local", "hardware")):
            with self.subTest(source=source):
                app.funds = app.reputation = 0
                app.campaign = game.Campaign()
                app.tree.restore_state(None)
                app.tree.apply_stats(app)
                state = app.campaign
                # Earn all funds and RP through the normal game actions. Advance only the clock.
                purchases = ("flashcards", "sharper_pencil", "study_buddy", "highlighters",
                             "secondhand_laptop", "flashcards_tier1", "flashcards_tier2",
                             "speed_reading", "hired_tutor")
                for elapsed in range(4, 601, 4):
                    self.type_answer(app.correct_answer)
                    if not state.debt_cleared and app.funds >= state.debt and app.tree.owned["sharper_pencil"]:
                        app.campaign_tabs.repay(state.debt)
                    for key in purchases:
                        if app.tree.check_purchase(key, app)[0]:
                            app.buy_item(key)
                            break
                    for key in ("methods", "automation", research, "models"):
                        if state.can_research(key):
                            app.campaign_tabs.unlock(key)
                    if state.compute < COMPUTE_GOAL and state.can_buy_compute(source, app.funds):
                        app.campaign_tabs.buy_compute(source)
                    if state.event:
                        app.campaign_tabs.resolve(1)
                    app.advance_online(4)
                    if state.can_finish():
                        break
                self.assertTrue(state.can_finish(), (source, elapsed, app.funds, state.to_dict()))
                app.show_page("research")
                with patch.object(Path, "replace", side_effect=OSError("save denied")):
                    app.campaign_tabs.finish.invoke()
                self.assertTrue(state.can_finish())
                app.campaign_tabs.finish.invoke()
                self.assertEqual(state.ending, "singularity")
                self.assertTrue(app.load_game())
                self.assertEqual(app.campaign.ending, "singularity")
