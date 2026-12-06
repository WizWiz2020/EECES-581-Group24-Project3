# Homework Game

EECS 581 Group 24's incremental management game. Answer homework to earn money and build an automated tutoring business.

## Run locally

Install Python 3.10 or newer with Tkinter. The standard Windows and macOS installers include it. Some Linux distributions package it separately as `python3-tk`. The game uses the Python standard library.

From the repository root, run:

```sh
python homework_game/homework_empire_tkinter.py
```

Click **Play** to start or resume. **Delete Save** is available from the start menu and asks for confirmation.

## Play

- **Homework** rotates through addition, subtraction, multiplication and exact division. Press Enter or **Submit Answer**. Correct answers earn cash and 1 reputation. Wrong answers cost up to 2 reputation.
- **Upgrade Shop** sells seven passive producers, five tiers per producer, and five standalone upgrades. Start with $15 Flashcards and use the shop's prices, output rates and requirements to plan the next purchase.
- **Pop Quiz** unlocks after five minutes. Answer five multiple-choice questions. A passing score of 3/5 or better grants 3 reputation per correct answer. A failed quiz costs up to 15 reputation.
- **Games** offers Number Sprint and Memory Notes. Each round has five challenges and 30 seconds. Correct choices pay $8 each when the round ends. Both games share a 60-second cooldown from the start of a round. Leaving the Games page cancels the active round and its payout.
- **Cosmetics** offers a toggleable red bouncy ball and two purchasable header styles. Equip any owned style for free.
- **Business** starts with a $180 loan and 12 minutes of active play to repay it. Clearing the loan is the first victory and lets you continue. Missing the deadline ends the run and opens a restart option. Business also offers random decisions that affect funds, reputation or research.
- **Research** opens up with the Secondhand Laptop. Earn 1 research point (RP) per active second and 2 RP per correct question. Spend RP on six nodes, including Automation, Advanced Models and Research Lab.
- **Computing** has two simulated providers. Cluster Design unlocks a $35,000 permanent cluster producing 5 compute/s. Cloud Systems unlocks a $9,000 rental producing 3 compute/s for two active minutes. They can run together. To achieve Singularity, repay the loan, research Advanced Models, reach 300 compute, then click **Complete Singularity** in Research.
- **Rebirth** first requires $250,000, 25 reputation and a Hired Tutor. It resets the current campaign, inventory, balances and research after confirmation. Cosmetics and cooldowns carry over. Each Rebirth adds a permanent 25 percentage points to homework and passive income. Each successive Rebirth raises the funds requirement by $250,000.

## Saves and development

Progress is written to `homework_game/save.json` manually, about every 10 seconds, on Rebirth, and when exiting. Existing Tkinter saves retain funds, reputation, upgrade IDs, quiz cooldown and cosmetics, with default values for the new campaign fields. On return, a timestamped save with passive income pays up to 15 minutes at the restored income rate. This cash award starts after five seconds away and is saved before it appears. Debt time, research, compute, rentals and Business events advance only during active play. Closing the game discards unfinished quizzes and mini-game rounds.

The upgrade catalog and balance settings are in `homework_game/upgrades.json`. For development, the existing `cheats` shortcut in the homework answer box opens the funds test panel.

Run the Tkinter regression suite on a desktop session:

```sh
python -m unittest discover -s tests -v
```

For assessment, see the [Sprint Release report](Architecture/Sprint%20Release%20Requirements.md), [updated Requirements Stack](Architecture/Requirements%20Stack.xlsx), [Final Sprint Requirements Artifacts](Architecture/Final%20Sprint%20Requirements%20Artifacts.md) and [team contributions](Architecture/Team%20Contributions.md).
