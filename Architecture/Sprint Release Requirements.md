# Sprint Release Report

Homework Game · EECS 581 · Group 24 · Fall 2026

**Final software delivery: 19 of 19 original requirements, 59 story points.** The final sprint adds 11 requirements worth 35 points. The spreadsheet preserves the original estimates and priorities, orders the original requirement IDs numerically, and assigns each complete story to its first verified delivery checkpoint.

| Submission item | Material |
| --- | --- |
| Sprint 3 release source | [Sprint 3 checkpoint `f9d1a03`](https://github.com/WizWiz2020/EECES-581-Group24-Project3/tree/f9d1a036d13f33ae66efbadda375e33f9e85f82f) |
| Final software under review | [Completion branch](https://github.com/WizWiz2020/EECES-581-Group24-Project3/tree/sprint-release-completion) and [start and test instructions](../README.md) |
| Updated Requirements Stack | [Requirements Stack.xlsx](Requirements%20Stack.xlsx) |
| Next Sprint Requirements Artifacts for the Sprint 3 submission | [Final Sprint Requirements Artifacts](Final%20Sprint%20Requirements%20Artifacts.md) |
| Team contributions | [Contribution record](Team%20Contributions.md) |

Canvas requests the repository's default branch URL for the grading freeze. The review branch holds the complete release pending team approval. See the [Sprint Releases rubric](https://canvas.ku.edu/courses/201692/assignments/1454719) and the [Final Sprint Release software rubric](https://canvas.ku.edu/courses/201692/assignments/1454717).

## Release checkpoints and point delivery

| Sprint | Course deadline (Central Time) | Planned SP recorded | Delivered SP | Verified evidence |
| --- | --- | ---: | ---: | --- |
| 1 | Nov 8, 2026 | Unrecorded | 0 | [Oct 25 Godot prototype](https://github.com/WizWiz2020/EECES-581-Group24-Project3/tree/cc7f69a9eb130e87a5ef233929678ef744b37408) established the screen and partial homework loop. The snapshot has a zero initial answer payout and no passive progression. |
| 2 | Nov 22, 2026 | Unrecorded | 4 | [Nov 17 Tkinter checkpoint](https://github.com/WizWiz2020/EECES-581-Group24-Project3/tree/ea0ad99bfac09ce9edbfc17268b593fb987cb124) shows a working funds and reputation loop for manual homework. |
| 3 | Dec 6, 2026 | Unrecorded | 20 | [Dec 5 release checkpoint](https://github.com/WizWiz2020/EECES-581-Group24-Project3/tree/f9d1a036d13f33ae66efbadda375e33f9e85f82f) provides modular screens, scheduled updates, passive progression, reputation requirements, save/load and Rebirth. |
| 4 (Final) | Dec 13, 2026 | 35 | 35 | [Final Sprint Requirements Artifacts](Final%20Sprint%20Requirements%20Artifacts.md) and [Final source](https://github.com/WizWiz2020/EECES-581-Group24-Project3/tree/sprint-release-completion) cover the remaining 11 stories. |
| **Project** | | **Partial record** | **59** | All 19 original stories across the verified checkpoints. |

The [archived original Requirements Stack](Requirements%20Stack%20%281%29.xlsx) left Sprint No. blank. The checkpoint table records what can be verified from repository history. Sprint 4's planned column reflects the scope stated in this release's Final Sprint Requirements Artifacts. The project uses the estimates from the original stack and the team's [Agile Reference Stories spreadsheet](Agile%20Reference%20Stories%20Spreadsheet%20%281%29.xlsx). GTA cohort point averages and relative quality rankings are available to the grader.

## Requirement to evidence matrix

| ID | Sprint | SP | Delivered behavior | Verification in `tests/test_game.py` |
| --- | ---: | ---: | --- | --- |
| 1 | 3 | 8 | Modular Tkinter pages, scoped controls, compact quiz and research layouts, and a scrollable catalog | `test_all_producers_tiers_and_upgrades`, `test_quiz_grading_navigation_and_layout`, `test_research_effects_provider_pricing_and_compute_expiry` |
| 2 | 3 | 1 | Active elapsed-time updates for cash, debt, research, compute, events and displayed timers | `test_debt_payoff_default_restart_and_saved_outcome`, `test_research_effects_provider_pricing_and_compute_expiry` |
| 3 | 2 | 1 | Manual integer answers earn cash. Four operations now rotate. | `test_menu_questions_and_cheats` |
| 4 | 3 | 3 | Seven producers, 35 tiers and five standalone upgrades with costs, prerequisites and live output | `test_all_producers_tiers_and_upgrades` |
| 5.1 | 2 | 3 | Homework, quizzes and events change a persisted, nonnegative reputation balance | `test_menu_questions_and_cheats`, `test_quiz_grading_navigation_and_layout`, `test_seeded_events_choice_limits_and_migration` |
| 5.2 | 3 | 2 | Reputation unlocks clients, upgrades and Rebirth. Poor performance can delay access. | `test_all_producers_tiers_and_upgrades`, `test_quiz_grading_navigation_and_layout` |
| 6.1 | 4 | 1 | Visible $180 loan with partial or full payments and a persisted active-play deadline | `test_debt_payoff_default_restart_and_saved_outcome` |
| 6.2 | 4 | 1 | Loan default ends the run, stops accrual and offers a confirmed restart | `test_debt_payoff_default_restart_and_saved_outcome` |
| 6.3 | 4 | 1 | Loan payoff milestone continues the same run and persists | `test_debt_payoff_default_restart_and_saved_outcome` |
| 7.1 | 4 | 3 | RP accumulates through the laptop, correct answers and an event choice | `test_research_effects_provider_pricing_and_compute_expiry`, `test_seeded_events_choice_limits_and_migration` |
| 7.2 | 4 | 8 | Six prerequisite-linked research nodes with prices, ownership and visible effects | `test_research_effects_provider_pricing_and_compute_expiry` |
| 7.3 | 4 | 5 | Research upgrades improve production, compute throughput and passive RP | `test_research_effects_provider_pricing_and_compute_expiry` |
| 8.1 | 4 | 3 | Cluster Design unlocks a purchasable simulated local cluster | `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud` |
| 8.2 | 4 | 2 | Cloud Systems unlocks renewable simulated compute, usable alone or with a cluster | `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud` |
| 8.3 | 4 | 1 | Debt-free run with Advanced Models and 300 compute unlocks a persistent Singularity win | `test_fresh_runs_reach_singularity_through_local_and_cloud` |
| 9 | 4 | 8 | Random, persisted Business events with eligibility, costs and competing outcomes | `test_seeded_events_choice_limits_and_migration` |
| 10 | 3 | 5 | Compatible autosave, manual save, exit save, failure recovery and tolerant loading | `test_corrupt_save_autosave_and_delete`, `test_legacy_save_cosmetics_and_persistence`, `test_offline_cap_clock_skew_duplicate_claim_and_write_failure` |
| 11 | 4 | 2 | System-clock cash award capped at 15 minutes, with one atomic claim | `test_offline_cap_clock_skew_duplicate_claim_and_write_failure` |
| 12 | 3 | 1 | Confirmed Rebirth resets the run and persists an accumulating permanent bonus | `test_rebirth_confirmation_failure_retry_and_reload` |

## Demonstration and regression results

Run `python homework_game/homework_empire_tkinter.py` and click **Play**. Earn $15 through homework, buy Flashcards, then use the Business and Research pages to follow the campaign. At the Research page, the choice between a permanent local installation and renewable cloud access gives two ways to reach the same win condition.

Run `python -m unittest discover -s tests -v` to reproduce the Windows Tkinter check. The suite passed 12 tests. It played fresh runs through both computing routes at an accelerated clock, checked the shop and timer-based activities, and verified multiple endings, backward-compatible saves, the offline cap and atomic write failures. Eight game modules and the shared palette include programmer, revision, precondition, postcondition and error prologues, with block comments for the game loop, save handling and campaign state.

The [original architecture](Initial%20Architecture%20Document.pdf) describes presentation, logic, model and persistence. This release keeps the Tkinter shell and team upgrade catalog, adds campaign logic independent of Tkinter, and routes campaign data through the existing local JSON save. Both compute providers run locally as game mechanics.
