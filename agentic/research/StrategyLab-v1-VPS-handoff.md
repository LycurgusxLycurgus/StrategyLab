# StrategyLab 1.0 handoff for an existing VPS bot

Use this message in the thread that already owns the bot study. The shared project is [LycurgusxLycurgus/StrategyLab](https://github.com/LycurgusxLycurgus/StrategyLab). The Phase 1–3 architecture was merged in [PR #8](https://github.com/LycurgusxLycurgus/StrategyLab/pull/8) at `c8654e19c26f8e78ef04156e4716c4c791a12002`. This identifies the research procedure. It says nothing about which bot build is running.

## Start here

Continue the existing StrategyLab optimization from the last verified checkpoint. Work offline using exported files and historical data. Preserve the running bot, VPS services, terminal, orders, account, local changes and existing evidence. This handoff authorizes no connection to a trading platform, deployment, restart, credential collection or trading. Git publication applies only to authorized project changes and never deploys a bot.

1. Locate the actual research checkout. Run the following read-only checks there. Keep private paths and remote credentials out of shared reports.

   ```powershell
   git rev-parse --show-toplevel
   git status -sb
   git remote get-url origin
   git remote get-url --push origin
   git rev-parse HEAD
   git merge-base --is-ancestor c8654e19c26f8e78ef04156e4716c4c791a12002 HEAD
   $LASTEXITCODE
   ```

   Exit code 0 confirms ancestry. Code 1 means the merge is outside the current history. Other errors can indicate missing history. Verify the actual files too. If missing, use a separate clean research clone of the shared repository. Never update the operational bot folder in place.

2. Read `AGENTS.md`, the [Git workflow](../../README.md#git-workflow-for-contributors-and-agents), [architecture](../architecture.md), the current checklist in `agentic/analysis.md` if present, and the applicable Bridgecode specialists. Under `agents/translation and generation/`, read `agents/codex_phase_operator.md`, `agents/meta_phases.md` and the applicable prompt in `whitebox/`. Apply the signal and incentive checks in the shared review even when separate Signal or Default specialist files are absent.

3. Reconstruct the bot's own record from the previous thread and artifacts. Identify the bot version and included source files, effective settings, broker and symbol contract, point and tick units, timezone, fill model, fees, spread, slippage, account constraints, risk and objective. Record missing evidence. Preserve the accepted parent ID, code and data hashes, completed trials, remaining budget, windows already inspected, protected windows and exact search authorization. Do not import another study's settings or results.

## Choose the next action from evidence

- **Phase 1** (`01_research.md)). If the hypothesis needs work, identify the failed assumption. Investigate an input-specific measurement (NI), challenge it with an independent construction (C), and use outside sources or structural repairs where justified. Keep faithful translation separate from authorized changes. A complete research batch requires at least three distinct supported proposals. Research alone does not authorize testing.
- **Phase 2** (`02_approach_trials.md)). For an authorized batch compare the existing parent, challengers and simple controls chronologically under matched execution and risk. Freeze the objective, budget, admissibility rules and stopping conditions before scoring. Count failures and abstentions. A single bot mandate uses absolute criteria. The historical 60–80% exercise is not a universal quota.
- **Phase 3** (`03_base_strategy.md)). Reproduce the accepted bot baseline, including signal, order, fill, sizing and cost behavior. Repair implementation errors before tuning. Return changed behavior to comparison. Review fragile passes and narrow misses of predeclared soft preferences independently. Mandatory requirements always apply.
- **Phase 4** (`04_optimization.md`). If the immutable Phase 3 base and current bounded authorization are already verified, resume the remaining search directly. Reproduce the parent first. Stay within authorized finite domains, use development folds, and check stability, nearby settings, concentration, adverse costs and drawdown. Preserve all reserved windows. If the bot has a specialized optimizer, use its actual replay and authorization contract. Do not substitute a generic bar strategy.
- **Phase 5** (`05_mutation_optimization.md`), only within its own approval. Freeze one finalist before opening the final holdout once. Never retune on that result. Phase 6 and deployment are outside this handoff.

## Return to the user

First state the verified phase, immutable parent, missing proof, available authorization and next permissible action. For each authorized cycle report the proposed change, falsifier, parent-relative net result, risk, trade count, stress, cost of research, excluded cases and remaining evidence. Record the decision and why the next test could change it. Preserve unresolved questions for the next thread. If evidence or authorization is missing, identify precisely what is needed and continue any independent checks.

The [Hesse 05 study](Hesse-05-README.md) confirmed 6 of 24 mandates under its stopping rule. None met the corrected statistical threshold. It supplies a review procedure, not a profitable configuration for this bot.
