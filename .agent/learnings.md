# Accumulated banking_knowledge learnings

Append-only file. When you discover a pattern (positive or negative), add a one-line entry with evidence and the commit SHA. Other swarm agents read this before starting work.

Format: `- [POS|NEG|OBS] <description>: <evidence> (discovered by <agent> in commit <sha>)`

- `[POS]` — a change that helped
- `[NEG]` — a change that did nothing or regressed (just as valuable — prevents others from repeating)
- `[OBS]` — a baseline observation, not an experiment

Organized by the priority framework in `docs/failure_patterns.md`. Negative patterns are just as valuable — they save other agents from wasting experiments.

---

## Config

- [POS] Stock tau2 LLMAgent (5-line AGENT_INSTRUCTION + domain policy) + SOLVER_MODEL=gpt-5.2 with reasoning_effort=high + USER_MODEL=gpt-5.2 with reasoning_effort=low + RETRIEVAL_VARIANT=terminal_use reproduces a 24/97 single-trial baseline. Reproduce with `bash eval/eval.sh`. (baseline)

- [NEG] Adding two instruction lines to AGENT_INSTRUCTION — one telling the agent to stop searching once it has enough information, one telling it to guide the user through multi-step procedures — had no measurable effect vs stock baseline (24/97 vs expected stock, within ±2 noise). Direct prompt nudges at this granularity are below the noise floor. (baseline)

## P1 — Verification or unlock missing

- [OBS] 69/73 failures (94%) fall into this class at baseline. The agent typically verifies identity and reads base tools, but never unlocks the discoverable variant the oracle expected. Top missing tools: `initial_transfer_to_human_agent_0218` (32 failing tasks), `apply_statement_credit_8472` (31), `order_replacement_credit_card_7291` (31), `transfer_funds_between_bank_accounts_7291` (30), `update_transaction_rewards_3847` (27), `file_credit_card_transaction_dispute_4829` (26). See `docs/failure_patterns.md` for full list. (baseline)

- [OBS] The meta-tool `call_discoverable_agent_tool` accumulates 53 `.arguments`-key mismatches and 51 `.agent_tool_name` mismatches across failing tasks. Wrong inner tool name is about as common as wrong inner JSON args. (baseline)

## P2 — Wrong arguments / wasted unlocks

- [OBS] At baseline, `submit_cash_back_dispute_0589` appears as a "wasted unlock" (unlocked but not called, or called with wrong args) in 7 failing tasks. `get_card_last_4_digits` has the same pattern in 7 tasks. These are cases where the agent picks a similarly-named variant that doesn't match the scenario. (baseline)

## P4 — Execution discipline

- [OBS] 18/73 failing tasks terminate via `max_steps` (ran out of conversation budget), not `user_stop`. Failing tasks average 56 shell calls vs 33 for passing tasks, and 146 turns vs 91 turns. Over-searching strongly correlates with failure. Agents that grind shell loops past ~40-50 calls rarely recover. (baseline)

## General

- [OBS] Lite eval (curated 20 tasks covering canary/dispute/execution/variance/escalation/recently-flipped clusters) baseline = 10/20. Lite is NOT random sampling — it's hand-picked for failure-cluster diversity. Confidence thresholds for running full eval: first time hitting 12/20, 14/20, or 16/20 (one crossing each). Max 3 full evals across the whole swarm. (baseline)

- [NEG][LITE-ONLY, FULL TBD] Wiring interventions framework + activating J (prefer_discoverable_reads) alone scored 12/20 lite — inside the ±2 noise vs 10/20 baseline. J's drop_notes never appeared in any of the 8 failure-trace conversations, confirming J did not fire: none of the 20 lite tasks needed `get_credit_card_transactions_9173`, which is J's only mapped base→discoverable pair. Framework wires cleanly; interventions.banking still fails import (missing `compass` module) and must be skipped. Lite failures concentrate on variants with no base @is_tool equivalent per J's own source TODOs: `activate_debit_card_829[1/2/3]` (076, 087, 091), `apply_statement_credit_8472` (019, 036), `file_credit_card_transaction_dispute_4829` (017, 036). Gate-rewrite is the wrong surface for these — need catalog hint / retrieval / execution-discipline intervention. (discovered by brianbot7 in commit acbcba4)

- [NEG][LITE-ONLY, FULL TBD] P4-disc (execution-discipline shell-loop cap) at THRESHOLD=20 unproductive greps regressed lite 12→6/20. Fired 17× across 7 failed tasks. Canary/playbook/dispute clusters that passed in J-wire now fail (001, 004, 033, 018, 024 etc.) — the counter climbs too fast on legitimate exploratory shell (ls, cat on wrong paths, negative-result greps). The original "failing avg 56 shell calls vs passing 33" stat is TOTAL, not unproductive. BUT: task_087 went fail→pass — the debit-card straggler that was eating wall time was rescued by forced escalation. Principle is right, threshold is wrong. Retune ideas: raise threshold to 40+, OR count total shell calls instead of unproductive, OR replace-with a valid `transfer_to_human_agents` call instead of pure drop. (discovered by brianbot7 in commit 48b397f)
