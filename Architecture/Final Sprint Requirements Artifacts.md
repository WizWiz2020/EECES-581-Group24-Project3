# Final Sprint Requirements Artifacts

Homework Game · EECS 581 · Group 24

**Sprint 4 goal.** Turn the Sprint 3 incremental prototype into a complete, replayable campaign. A player can recover from bankruptcy, repay the starting loan, and reach Singularity using either local or rented compute. The 11 stories below carry **35 original story points**. The allocation and automatic delivery totals are in the [Requirements Stack](Requirements%20Stack.xlsx).

## Acceptance notes

Preconditions and outcomes below are observable through the UI or the saved campaign state. Test names refer to the [Tkinter regression suite](../tests/test_game.py). The accelerated balance check advances the game clock while earning every dollar and research point through ordinary game actions.

### 6.1 Debt tracking · 1 point

**Story.** As a player, I can see the startup loan and make full or partial payments so I can plan purchases around the deadline.

- **Given** a fresh run, **when** I open Business, **then** I see a $180 balance and 12 minutes of play time remaining. The Home page also shows the loan and deadline.
- **Given** $17 cash and a $180 debt, **when** I press **Pay up to $25**, **then** cash is $0 and debt is $163. **Pay available amount** uses the lesser of current cash and remaining debt.
- Save halfway through repayment and reload. The balance and active time remaining restore. Legacy saves receive a new campaign loan and retain their existing possessions.
- **Evidence.** `test_debt_payoff_default_restart_and_saved_outcome`, `test_legacy_save_cosmetics_and_persistence`.

### 6.2 Debt loss and restart · 1 point

**Story.** As a player, I receive a warning and a clear outcome when my business misses the loan deadline.

- **Given** an unpaid loan, **when** 90 seconds remain, **then** Home and Business show the warning color and Business gives a repayment instruction.
- **Given** a positive balance at zero seconds, **when** the clock updates, **then** Business shows **Bad Ending · Loan Default**, cancels any active mini-game, and stops earnings at the deadline. Reloading preserves the outcome.
- **When** I confirm **Start a New Run**, **then** a new loan and progression state are saved. Existing cosmetics and Rebirth bonuses carry over.
- **Evidence.** `test_debt_payoff_default_restart_and_saved_outcome`.

### 6.3 Debt victory · 1 point

**Story.** As a player, I get a payoff milestone and can continue toward the late-game victory.

- **Given** enough money to pay the balance, **when** I submit the final payment, **then** Business shows **Loan Paid · Debt Victory** and Home directs me to Research.
- Producers, funds left after the payment, and prior upgrades remain available. Future ticks and reloads keep the loan paid, with no repeat payment or play deadline.
- **Evidence.** `test_debt_payoff_default_restart_and_saved_outcome`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 7.1 Research points · 3 points

**Story.** As a player, I earn and track research points (RP) to fund new capabilities.

- **Given** no Secondhand Laptop, **then** passive RP accrual is zero. After buying it, the Research page shows 1 RP/s, and a correct homework answer adds 2 RP.
- Ten active seconds and one correct answer after unlocking the laptop add exactly 12 RP at the base rate. Research Lab doubles the passive rate.
- RP persists and is spent only on successful research purchases. Rebirth resets it with the campaign.
- **Evidence.** `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 7.2 Research tree · 8 points

**Story.** As a player, I can see costs and dependencies and choose which capabilities to unlock.

- Study Methods (30 RP) unlocks Automation (90 RP). Automation branches into Cluster Design (140 RP), Cloud Systems (140 RP), and Advanced Models (240 RP). Advanced Models unlocks Research Lab (300 RP).
- A node is purchasable only once, at or above its point cost and after its prerequisite. Clicking a locked node spends no points. Owned IDs persist across reloads.
- Study Methods increases homework payout by 50%. Automation increases passive funds by 25%. Shop and heading use the new stats immediately.
- **Evidence.** `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 7.3 Late-game incremental upgrades · 5 points

**Story.** As a late-game player, I can improve compute output and grow research faster.

- After Automation, purchase **Advanced Models**. Active compute output increases by 50% for each provider. After Advanced Models, purchase **Research Lab** to raise passive RP from 1 to 2 per second.
- Below-cost, prerequisite and already-owned checks apply. The bonuses compose with existing producers and upgrades, and owned nodes restore from a save.
- **Evidence.** `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 8.1 Local AI cluster · 3 points

**Story.** As a player, I can research, buy and permanently operate a simulated local AI cluster.

- **Given** Cluster Design and $35,000, **when** I buy the cluster, **then** it deducts $35,000 once, shows ownership, and generates 5 compute per active second before modifiers.
- Before research, below $35,000, or after purchase, the button is disabled. The purchase and work completed survive saving and reloading.
- **Evidence.** `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 8.2 Cloud compute · 2 points

**Story.** As a player, I can rent simulated compute on its own or run it alongside a local cluster.

- **Given** Cloud Systems and $9,000, **when** I rent the service, **then** the charge buys 120 active seconds at 3 compute/s. An active rental blocks duplicate payments. At expiry the rental can be renewed.
- A tick crossing expiry credits only the time remaining. A rental can finish the campaign on its own. With a cluster installed, their outputs add together. Save/load restores the remaining active seconds.
- **Evidence.** `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 8.3 Singularity victory · 1 point

**Story.** As a player, I receive a lasting victory when I complete the compute goal and run a debt-free business.

- **Given** a paid loan, Advanced Models and 300 compute, **when** I press **Complete Singularity**, **then** Research shows **Good Ending · Singularity achieved** and Home shows the milestone.
- The action is gated by all three conditions. A save failure leaves the action available to retry. After a successful save, reload restores the win and the player can continue or Rebirth.
- **Evidence.** `test_research_effects_provider_pricing_and_compute_expiry`, `test_fresh_runs_reach_singularity_through_local_and_cloud`.

### 9 Random events · 8 points

**Story.** As a player, I choose how to respond to an unexpected business event.

- After 75–120 seconds of active play, Business offers a randomized decision. A student fair trades a fee for a reputation opportunity, an outage offers a paid refund or a reputation loss, and a workshop trades research for a paid tutoring job.
- Show one pending event at a time and signal it on Home. A workshop becomes eligible after the laptop. A costly option remains unavailable if funds are insufficient. A response applies one outcome and starts the next 90–150 second timer.
- Save while a choice is pending, then reload. The same decision is available. A resolved event cannot be claimed again.
- **Evidence.** `test_seeded_events_choice_limits_and_migration`.

### 11 Limited offline progression · 2 points

**Story.** As a returning player, I earn bounded passive funds while away.

- On Play, subtract the previous save timestamp from the current system clock. After five seconds away, multiply the restored passive rate by at most 15 minutes. A legacy or future timestamp, zero income, or a defaulted run pays $0.
- With $0.20/s and two hours away, award $180 once and show it on Home. Persist the cash and new timestamp before announcing the award. A failed write rolls back the award, so a later successful load can claim it once.
- Debt, research, compute, rental time and business events advance during active play. Offline cash leaves those values unchanged.
- **Evidence.** `test_offline_cap_clock_skew_duplicate_claim_and_write_failure`.

## Cross-story acceptance

- **Startup and continuity.** Use the Tkinter entry point in the README. Start fresh, complete homework, buy producers, navigate, save, exit and relaunch. The original saves and cosmetics remain readable.
- **Original features.** All seven producers, 35 tiers, five standard upgrades, Pop Quiz, two mini-games and Rebirth remain available through the ordinary UI.
- **Beyond the original stack.** Four rotating arithmetic operations, two rewarded study breaks, optional cosmetics, recoverable write failures and alternate compute paths with both providers available together.
- **Delivery.** The [Sprint Release report](Sprint%20Release%20Requirements.md) links the verified checkpoints and maps all 19 requirements to evidence.
