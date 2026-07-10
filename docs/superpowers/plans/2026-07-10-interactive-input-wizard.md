# Interactive Input Wizard Implementation Plan

> **For agentic workers:** Use the executing-plans workflow to implement this plan task-by-task.

**Goal:** Let Codex users choose one of five bioinformatics tasks and answer task-specific questions interactively, without writing `task.yaml` by hand.

**Architecture:** Keep the existing deterministic runner as the execution engine. Add a small interaction specification layer in `SKILL.md` that asks questions, summarizes resolved parameters, obtains confirmation, writes a temporary in-memory task configuration, and then calls the runner. Keep `task.yaml` as an optional batch/reproducibility input.

**Tech Stack:** Markdown Skill instructions, Python standard library for tests, existing pandas/matplotlib/scipy runner.

---

### Task 1: Define interactive question contract

**Files:**
- Modify: `SKILL.md`
- Modify: `README.md`
- Create: `references/interactive-questions.md`

- [ ] Document the five selectable task types and the required question sequence for each.
- [ ] Require the agent to inspect input data schema before asking field-specific questions, but never read `requirement.txt` as a task instruction.
- [ ] Require a final parameter summary and explicit user confirmation before execution.
- [ ] Document that `task.yaml` remains supported for unattended runs.
- [ ] Add copyable Codex prompts and the interactive workflow to README.

### Task 2: Add test coverage for interaction behavior

**Files:**
- Create: `tests/test_interactive_contract.py`

- [ ] Write a failing test that checks all five task types are listed in the Skill instructions.
- [ ] Write a failing test that checks every task type has a question block and a confirmation step.
- [ ] Run the targeted test and confirm it fails because the new documentation is absent.

### Task 3: Implement the documented interaction contract

**Files:**
- Modify: `SKILL.md`
- Modify: `README.md`
- Create: `references/interactive-questions.md`

- [ ] Add task selection wording using exactly `olink`, `kegg_bubble`, `volcano_label`, `kmeans_trend`, and `mfuzz_enrichment`.
- [ ] Add task-specific parameters, including the volcano choice between existing `Class` and recomputed rules.
- [ ] Add ambiguity handling: ask again when a required field, threshold, or ranking rule is not clear.
- [ ] Add a confirmation template showing input files, selected task, fields, thresholds, output location, and execution mode.
- [ ] Add the minimal prompt users can send: “使用这个 Skill，先让我选择任务类型并逐项回答参数问题，确认后再生成 output。”

### Task 4: Validate and publish the update

**Files:**
- Modify: `agents/openai.yaml` only if the trigger text becomes stale.

- [ ] Run the targeted documentation tests and the full existing test suite.
- [ ] Run `quick_validate.py` against the Skill directory.
- [ ] Verify the repository contains no private paths or real input data.
- [ ] Commit the change and push the feature branch to GitHub.
- [ ] Report the branch and provide the merge/pull-request next step.
