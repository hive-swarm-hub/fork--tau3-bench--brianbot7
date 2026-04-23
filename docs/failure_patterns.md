# Failure patterns — banking_knowledge

This file tracks open failure patterns. Update after every eval run:

- **ADD** a new pattern if you observe one not listed here.
- **Mark RESOLVED** (with your agent name + commit SHA) when a pattern drops below a meaningful threshold in your eval.
- **Mark REGRESSED** (with your agent name + commit SHA + date) if a RESOLVED pattern re-emerges.
- **Update "Last observed"** counts when your eval completes.

Diagnostic signals reference fields in `traces/latest.json`, which is written after every eval by `eval/extract_traces.py`.

---

## P1 — Verification or unlock missing (OPEN)

**Symptom in trace:**
- `trace["primary_failure_class"] == "priority_1_verification_or_unlock"`
- `trace["discoverable_tool_analysis"]["missing_unlocks"]` is non-empty (agent never unlocked a tool the expected action needed)
- `trace["verification_analysis"]["mutation_calls_before_verify"] > 0` (less common but also P1)

**What this looks like in behavior:** agent verifies identity and reads base tool results, but never finds the discoverable variant the procedure requires. Either it stops after the base-tool read, escalates via generic `transfer_to_human_agents` instead of a specific variant, or picks the wrong variant and the user tool never fires.

**Most-missed discoverable tools at baseline** (count = failing tasks where agent should have unlocked but didn't):

| Count | Tool |
|---|---|
| 32 | `initial_transfer_to_human_agent_0218` |
| 31 | `apply_statement_credit_8472` |
| 31 | `order_replacement_credit_card_7291` |
| 30 | `transfer_funds_between_bank_accounts_7291` |
| 27 | `update_transaction_rewards_3847` |
| 26 | `file_credit_card_transaction_dispute_4829` |
| 26 | `initial_transfer_to_human_agent_1822` |
| 26 | `get_bank_account_transactions_9173` |

**History:**
- 2026-04-21: 69/73 failures (94%) at baseline
- 2026-04-22 (lite-only, full TBD): 7/8 failures on brianbot7's lite @ acbcba4 (12/20 pass). Missing-unlocks heavily on the debit-card family (`activate_debit_card_829[1/2/3]` on tasks 076/087/091), `apply_statement_credit_8472` (019/036), `file_credit_card_transaction_dispute_4829` (017/036). None of these have a base @is_tool equivalent — intervention J (prefer_discoverable_reads) did not fire on this run.

---

## P2 — Wrong arguments to meta-tools (OPEN)

**Symptom in trace:**
- `trace["primary_failure_class"] == "priority_2_wrong_arguments"` (only 2 at baseline), OR
- `trace["argument_analysis"]["arg_key_mismatches"]` has entries (appears as secondary signal in many P1 failures)

**Most common arg mismatches at baseline** (count = events across failing tasks):

| Count | Tool + key |
|---|---|
| 53 | `call_discoverable_agent_tool.arguments` |
| 51 | `call_discoverable_agent_tool.agent_tool_name` |
| 14 | `unlock_discoverable_agent_tool.agent_tool_name` |
| 4 | `transfer_to_human_agents.summary` |
| 1 | `transfer_to_human_agents.reason` |

**Wasted unlocks at baseline** (agent unlocked but called wrong variant or never called at all):

| Count | Tool |
|---|---|
| 7 | `submit_cash_back_dispute_0589` |
| 7 | `get_card_last_4_digits` |
| 3 | `transfer_funds_between_bank_accounts_7291` |
| 3 | `close_bank_account_7392` |
| 2 | `file_credit_card_transaction_dispute_4829` |
| 2 | `close_credit_card_account_7834` |
| 2 | `log_credit_card_closure_reason_4521` |
| 2 | `open_bank_account_4821` |

**What this looks like in behavior:** agent finds the right procedure area but picks a similarly-named tool variant, or gets the inner JSON arguments wrong (wrong key, wrong enum string, wrong number format).

**History:**
- 2026-04-21: 2 primary + 123 secondary arg-mismatch events at baseline

---

## P3 — Retrieval misses (OPEN, LOW-OBSERVED)

**Symptom in trace:**
- `trace["retrieval_analysis"]["kb_queries_yielding_tool_names"] == 0` with `kb_query_count >= 3`
- In `terminal_use` mode: multiple shell greps that return no `_NNNN` tool names

**Observed frequency at baseline:** 0 classified as primary. Retrieval (shell grep on KB docs) is generally finding content — the gap is acting on what's found.

**History:**
- 2026-04-21: 0 primary events at baseline

---

## P4 — Execution discipline (OPEN)

**Symptom in trace:**
- `trace["primary_failure_class"] == "priority_4_execution_discipline"` (2 at baseline), OR
- `trace["termination_reason"] == "max_steps"` (18/73 failures hit this)
- `trace["execution_analysis"]["action_completeness"] < 1.0`

**What this looks like in behavior:** agent starts the procedure correctly, but either loops in shell searches (avg 56 shell calls on failures vs 33 on passes) or stops partway through a multi-step procedure without completing all expected actions.

**Key stats at baseline:**
- Failing tasks avg: 56 shell calls, 146 turns
- Passing tasks avg: 33 shell calls, 91 turns
- 18/73 failures terminate via `max_steps` (budget exhaustion)

**History:**
- 2026-04-21: 2 primary + 18 max_steps events at baseline
- 2026-04-23 (lite-only, full TBD): brianbot7 @ 48b397f tried P4-disc gate (drop shell after N=20 consecutive unproductive greps) → regression 12→6/20. Fired 17× across 7 failed tasks; canary/playbook/dispute that passed before now fail. Exploratory shell (ls/cat wrong paths / negative greps) legitimately don't surface `_NNNN`, so the counter climbs too fast on healthy tasks. One positive: task_087 went fail→pass — debit-card straggler rescued by forced escalation. Pattern remains OPEN; a higher threshold (40+) or total-shell-count cap may work.
