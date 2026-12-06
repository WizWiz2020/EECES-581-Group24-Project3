# Next Sprint Backlog

Homework Game · EECS 581 · Group 24

The proposed goal is to introduce a debt arc and make return visits worthwhile while preserving existing Tkinter saves. Estimates come from the original [Requirements Stack](Requirements%20Stack%20%281%29.xlsx). The [Agile Reference Stories spreadsheet](Agile%20Reference%20Stories%20Spreadsheet%20%281%29.xlsx) remains the team's estimation reference.

| Order | ID | Points | User story | Acceptance criteria |
| ---: | --- | ---: | --- | --- |
| 1 | 6.1 | 1 | As a player, I can see and repay business debt so I can manage my cash. | Show the current balance and when debt comes due. Repayments reduce cash and debt by the same amount and cannot make either negative. Balance and deadline survive save/load. An old save receives a fresh debt state without losing progress. |
| 2 | 6.2 | 1 | As a player, I can see what happens if my business misses its debt deadline. | Give the player a visible warning before the deadline. Crossing it with unpaid debt triggers the bad ending exactly once, stops income for the ended run, and presents a restart path. Reloading preserves the outcome. |
| 3 | 6.3 | 1 | As a player, I see a milestone when the debt is cleared and can keep growing my business. | Repaying the final dollar triggers the fakeout ending once. The player can continue with possessions intact. Reloading does not replay the milestone. |
| 4 | 7.1 | 3 | As a player, I earn and track research points as my business advances. | Publish the earning rule in the UI. The designated source grants points at the stated rate, progress appears immediately, and save/load preserves the balance. Show how Rebirth affects this run-based currency. |
| 5 | 11 | 2 | As a returning player, I earn bounded income for time away. | Save the last-played timestamp. On load, award the saved production rate times positive elapsed time up to a documented cap. Missing or future timestamps award zero. Display the payout and persist it before another reload can collect it again. |
| 6 | 10 | Included | As a returning player, my current save still works with the new features. | Extend the existing save/load story alongside debt, research and offline earnings. Run the existing regression suite and add migration and restart checks for the new fields. No additional points counted here. |

The five proposed requirements total **8 points** (1 + 1 + 1 + 3 + 2). The save/load acceptance work is included in those stories.

## Later backlog

Build the research tree (7.2) before cluster research and purchases (8.1), the cloud alternative (8.2), and researchable late-game upgrades (7.3). Define the singularity victory (8.3) after that late-game path exists. Scope random events (9) around explicit triggers and consequences with seeded cases for testing.

## Decisions to make at planning

- Choose debt amount, grace period and repayment pacing against a fresh run.
- Pick the offline award cap and how debt deadlines behave while the game is closed.
- Choose the research earning source before designing the future research tree.
