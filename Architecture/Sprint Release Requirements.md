# Sprint Release Requirements

Homework Game · EECS 581 · Group 24 · December 5, 2026

## Release basis

This update uses all 19 rows of [Requirements Stack (1).xlsx](Requirements%20Stack%20%281%29.xlsx), the [initial architecture](Initial%20Architecture%20Document.pdf), the Tkinter baseline at [`c9ff484`](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/c9ff484cf7f03cd9d4ad708c5b14e92261eae467), and the implementation and regression checks on `sprint-release-completion`. Points and priority below are transcribed from the original stack. Its Sprint No. column is blank, so the historical record below uses commits and their timestamps.

## Updated requirements stack

| ID | Requirement | Points | Priority | Release status and evidence |
| --- | --- | ---: | ---: | --- |
| 1 | Modular game screen/UI | 8 | 1 | Implemented. Existing Tkinter shell and shop retained, with separate quiz, Games, Cosmetics and Rebirth modules. The shop resizes and scrolls, and the quiz layout fits the supported minimum window. |
| 2 | Realtime clock tracker/subsystem updater | 1 | 1 | Implemented. Tk timer uses elapsed monotonic time for passive income and producer bars. Quiz and Games show live countdowns. |
| 3 | Manual (slow) progression method | 1 | 2 | Implemented. Enter a whole number for one of four arithmetic operations to earn cash and reputation. |
| 4 | Incremental upgrades for passive progression | 3 | 2 | Implemented. Seven producers, 35 producer tiers, five standalone upgrades, and prerequisite and affordability checks. |
| 5.1 | Reputation system | 3 | 3 | Implemented. Homework and Pop Quiz change reputation. Reputation is saved and restored. |
| 5.2 | Consequences for high/low reputation | 2 | 3 | Implemented. Tutor, Tutoring Center, Homework AI, certain upgrades and Rebirth require reputation. Wrong answers can delay access by lowering reputation. |
| 6.1 | Debt tracking | 1 | 3 | Open. Proposed next sprint. |
| 6.2 | Debt-based loss condition (bad ending) | 1 | 3 | Open. Proposed next sprint after debt tracking. |
| 6.3 | Debt victory (fakeout ending) | 1 | 3 | Open. Proposed next sprint after debt tracking. |
| 7.1 | Research points system | 3 | 4 | Open. Proposed next sprint after the debt stories. |
| 7.2 | Research tree | 8 | 4 | Open. Depends on research points. |
| 8.1 | AI cluster research and purchase options | 3 | 5 | Open. The existing Homework AI producer belongs to the passive shop. Cluster research and separate purchases remain future work. |
| 8.2 | Cloud computing AI cluster alternative/add-on | 2 | 5 | Open. Depends on the research and cluster paths. |
| 7.3 | Researchable late-game incremental upgrades | 5 | 5 | Open. Depends on the research tree. |
| 8.3 | Singularity victory (good ending) | 1 | 5 | Open. Depends on the chosen late-game victory goal. |
| 9 | Random events | 8 | 6 | Open. Pop Quiz is periodic and its questions are randomized. Random event triggers and outcomes remain future work. |
| 10 | Save/load games | 5 | 6 | Implemented for active release systems. Existing Tkinter saves load, new fields persist, failed writes preserve the prior save, and malformed input falls back safely. Future debt and research fields belong to their feature stories. |
| 11 | Limited offline progression (system clock) | 2 | 6 | Open. Quiz and Games timers can elapse while closed. Offline cash accrual is proposed for the next sprint. |
| 12 | Prestige system | 1 | 6 | Implemented as Rebirth. The confirmed reset preserves cosmetics and cooldowns, persists the Rebirth count, and applies a permanent stacking bonus. |

## Additional release work

These items came from the group's remaining-work list. The requirement IDs above remain those of the original stack.

| Group item | Acceptance evidence |
| --- | --- |
| Mini-games | Number Sprint grades exact sums. Memory Notes hides a sequence before the choices appear. Rounds enforce a timer and shared cooldown, pay once, and can be canceled by leaving. |
| Rebirth | First unlock at $250,000, 25 reputation and Hired Tutor ownership. Cancel preserves progress. A failed save restores the run. A confirmed reset immediately persists the new run with a +25% bonus. |
| More Cosmetics | Blueprint and Library headers can be bought and equipped. The existing ball still spawns, toggles and carries over from a legacy save. |
| More manual question types | Every group of four prompts includes addition, nonnegative subtraction, multiplication and exact division. Invalid input leaves the question and reputation unchanged. |
| UI polish | Homework displays its current reward, shop rows display output alongside pricing, and all five quiz questions and the submit button fit at the minimum window size. |
| Balance | Flashcards still cost three correct answers and earn $0.20/s. Study Buddy costs $80. Tier prices target about two minutes of added output before global bonuses. Rebirth's escalating cash target and the reduced manual reputation penalty keep early progress viable. These are release tuning choices. |

## Recorded project history

| Commit date | Evidence from GitHub |
| --- | --- |
| Oct 25, 2026 | Sione Daniels added the [initial architecture PDF](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/dc35a54f0f502ba11259551d5015e8222c0f8bd4) and the [two spreadsheets](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/64b9ffc6fdbb9d3b84c65889042cdb4a6324df1d). Caleb Harmsen uploaded the [Godot prototype](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/cc7f69a9eb130e87a5ef233929678ef744b37408). |
| Nov 17, 2026 | Caleb Harmsen added a [Python/Tkinter version](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/ba50ec454bac06fdb1abd7630c86c87d76e79b0a), followed by [Sione Daniels's update](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/ea0ad99bfac09ce9edbfc17268b593fb987cb124). |
| Dec 5, 2026 | Sione Daniels uploaded the [Tkinter files in `homework_game/`](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/81c6544fdf099996fa5fbbad68a4eb590d3ebd9b), including the upgrade tree, quiz and ball. Four later commits removed the remaining Godot files, ending at [the release baseline](https://github.com/WizWiz2020/EECES-581-Group24-Project3/commit/c9ff484cf7f03cd9d4ad708c5b14e92261eae467). |

## Verification

The regression suite runs against real Tk widgets and isolated JSON saves. It covers the menu and cheat panel, all four homework operations, every producer and upgrade, quiz pass/fail and navigation, both games, old saves, cosmetics, save deletion and autosave, and successful and failed Rebirth. Run `python -m unittest discover -s tests -v` from the repository root.
