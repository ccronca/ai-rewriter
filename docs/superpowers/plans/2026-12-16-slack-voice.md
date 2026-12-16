# Slack Voice and Generic Agents Doc — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every rewrite follow the personal Slack voice from the user's writing rules, delete the unused `claude-prompt` mode, and replace the Claude-specific dev doc `claude.md` with a generic `AGENTS.md`.

**Architecture:** All tone behavior lives in prompt strings in `src/prompts.py`: a shared `_voice` block (mechanical rules) is concatenated into every mode prompt, and the Slack modes add a `_slack` persona block. Mode validation stays a list in `src/security.py`, hoisted to a module constant and pinned to `mode_prompts` by a new sync test. The doc change is `git mv claude.md AGENTS.md` plus reference updates in the README.

**Tech Stack:** Python 3.14, FastAPI, pydantic, pytest, uv.

**Spec:** Approved design from the 2026-12-16 session. Voice rules copied from `/home/ccota/dotfiles/opencode/AGENTS.md` ("Writing Voice and Personality"). Decisions: delete `claude-prompt` (nothing in the repo calls it; the hotkey always sends `default`); rename `claude.md` to `AGENTS.md` (generic agents standard); leave `.claude/settings.local.json` alone (local Claude Code MCP config); do NOT carry over the "keep numbers out unless asked" rule, because a rewriter must preserve the original message's facts.

## Global Constraints

- Every prompt still: B2-level English, fix grammar, keep original meaning, end with "Return only the rewritten message, no explanations, no lists."
- Voice rules embedded in prompts (from the user's AGENTS.md):
  - Tone: casual and direct, not stiff or corporate. `formal` is the exception: polite and professional register, still not corporate.
  - Short sentences, one idea per sentence, no run-ons.
  - Simple everyday words, B1/B2 level. No idioms, jargon, fancy synonyms.
  - No filler ("it is worth noting that", "in order to").
  - Banned words: leverage, utilize, facilitate, comprehensive, robust, streamline, granular, holistic.
  - No dashes as punctuation (em dash, en dash, spaced hyphen): use a comma, a period, a colon or parentheses. Hyphens inside words are fine.
  - Slack persona (`default`, `short`, `friendly` only): first person, contractions, like talking to a colleague, no report labels ("What we saw:", "Context:"), no bold headers, no "Three questions:" scaffolding, straight to the point, only what the reader needs.
  - Every prompt must say: keep all facts, names, numbers and links from the original message (a rewriter must not drop content).
- Modes after this change: `default`, `formal`, `short`, `friendly`.
- Commit subjects: Conventional Commits.
- All work happens in the worktree `.worktrees/slack-voice` (branch `slack-voice`). Never commit on `main`.

## Review Focus

Five failure modes no automated test exercises; each is pinned by prompt copy or a step.

1. The rewriter drops facts, names, numbers or links while trimming: every prompt carries "Keep all facts, names, numbers and links from the original message." (Task 2 copy).
2. LLM habit re-adds em dashes or banned words: the banned list and the no-dash rule sit in `_voice`, which every mode includes (Task 2 copy). Manual check after deploy: rewrite a draft containing "utilize — and leverage" and confirm the output is clean.
3. Mode drift between `src/security.py` and `src/prompts.py` (an allowed mode missing from prompts means silent fallback to default; a prompt mode missing from the allowed list means unreachable): sync test `test_allowed_modes_match_prompts` (Task 1).
4. Leftover `claude.md` references after the rename: grep step (Task 3). Historical plan docs under `docs/superpowers/plans/` are excluded.
5. `formal` drifts corporate while sounding "professional": `formal` keeps the full `_voice` block (no filler, banned words, no dashes); only the register line differs (Task 2 copy).

---

### Task 1: Delete the claude-prompt mode, add drift guard

**Files:**
- Modify: `src/security.py` (validator, lines 39-46)
- Modify: `src/prompts.py:6` (delete the `claude-prompt` entry)
- Modify: `tests/test_security.py` (`TestModeValidation`, lines 93-103)

**Interfaces:**
- Produces: module constant `ALLOWED_MODES: list[str]` in `src/security.py` with value `["default", "formal", "short", "friendly"]`; `mode_prompts` keys exactly that set; `RewriteRequest(mode="claude-prompt")` raises `ValidationError`.

- [ ] **Step 1: Update tests**

In `tests/test_security.py`:
- `test_allows_valid_modes`: change the mode list to `["default", "formal", "short", "friendly"]`.
- Add to `TestModeValidation`:

```python
    def test_allowed_modes_match_prompts(self):
        """security.py and prompts.py mode lists must not drift."""
        assert set(ALLOWED_MODES) == set(mode_prompts)
```

- Add imports: `from src.prompts import mode_prompts`, and extend the existing `src.security` import with `ALLOWED_MODES`.

- [ ] **Step 2: Run tests, verify failure**

Run: `uv run pytest tests/test_security.py -q`
Expected: FAIL with ImportError (cannot import name `ALLOWED_MODES`).

- [ ] **Step 3: Implement**

- `src/security.py`: hoist the validator's local `allowed_modes` to module level as `ALLOWED_MODES = ["default", "formal", "short", "friendly"]` (dropping `claude-prompt`); the validator uses the constant.
- `src/prompts.py`: delete the `"claude-prompt"` entry.

- [ ] **Step 4: Run tests, verify pass**

Run: `uv run pytest -q`
Expected: 29 passed, 5 skipped.

- [ ] **Step 5: Commit**

```bash
git add src/security.py src/prompts.py tests/test_security.py
git commit -m "chore: remove unused claude-prompt mode"
```

### Task 2: Rewrite all mode prompts with the Slack voice

**Files:**
- Modify: `src/prompts.py` (full rewrite: two shared blocks plus the dict)

**Interfaces:**
- Consumes: nothing new.
- Produces: `mode_prompts` with keys `default`, `formal`, `short`, `friendly`, built from module strings `_voice`, `_slack`, `_tail`. `src/main.py` consumes `mode_prompts` unchanged.

The spec fixes the copy. Final content of `src/prompts.py`:

```python
# Voice rules from the user's writing voice (AGENTS.md): apply to every mode.
_voice = (
    "Short sentences, one idea per sentence, no run-ons. "
    "Simple everyday words, B1/B2 level. No idioms, jargon or fancy synonyms. "
    "No filler like 'it is worth noting that' or 'in order to'. "
    "Never use the words: leverage, utilize, facilitate, comprehensive, robust, "
    "streamline, granular, holistic. "
    "No em dashes, en dashes or hyphens used as punctuation: use a comma, a period, "
    "a colon or parentheses instead. Hyphens inside words are fine. "
    "Keep all facts, names, numbers and links from the original message."
)

# Slack persona from the same rules: sound like a colleague, not a report.
_slack = (
    "Casual and direct, not stiff or corporate. "
    "Write the way a person talks to colleagues: first person, contractions, "
    "short natural sentences. "
    "No report labels like 'What we saw:' or 'Context:', no bold headers, "
    "no scaffolding like 'Three questions:'. "
    "Go straight to the point and keep only what the reader needs."
)

_tail = "Return only the rewritten message, no explanations, no lists."

mode_prompts = {
    "default": (
        "Rewrite the following Slack message in clear, natural B2-level English. "
        "Fix grammar and improve clarity while keeping the original meaning. "
        f"{_slack} {_voice} {_tail}"
    ),
    "formal": (
        "Rewrite the following message in clear, polite, professional B2-level English, "
        "suitable for management or official communication. Not stiff or corporate. "
        f"{_voice} {_tail}"
    ),
    "short": (
        "Rewrite this message in as few words as possible using B2-level English, "
        "keeping it professional and clear. Remove unnecessary words while preserving "
        "the core meaning. "
        f"{_slack} {_voice} {_tail}"
    ),
    "friendly": (
        "Rewrite this message in a casual, friendly B2-level English tone for team "
        "communication on Slack. Sound natural, like a colleague. "
        f"{_slack} {_voice} {_tail}"
    ),
}
```

- [ ] **Step 1: Replace the contents of `src/prompts.py` with the code above**

- [ ] **Step 2: Run tests**

Run: `uv run pytest -q`
Expected: 29 passed, 5 skipped.

- [ ] **Step 3: Sanity-check the built prompts**

Run: `uv run python -c "from src.prompts import mode_prompts; [print(m, ':', p[:120]) for m, p in mode_prompts.items()]"`
Expected: four modes print; each contains "B2-level"; none contains "Claude".

- [ ] **Step 4: Commit**

```bash
git add src/prompts.py
git commit -m "feat: apply the personal Slack voice to all rewrite prompts"
```

### Task 3: Replace claude.md with generic AGENTS.md

**Files:**
- Rename: `claude.md` → `AGENTS.md` (use `git mv`)
- Modify: `README.md:236`, `README.md:242`
- Modify: `AGENTS.md` (modes section, prompt guidelines, project structure)

**Interfaces:**
- Produces: repo doc named `AGENTS.md`; no live `claude.md` references outside `docs/superpowers/plans/` history.

- [ ] **Step 1: Rename**

```bash
git mv claude.md AGENTS.md
```

- [ ] **Step 2: Update README references**

- Line 236: ``See `claude.md` for available modes and customization options.`` → ``See `AGENTS.md` for available modes and customization options.``
- Line 242: ``For development guidelines, API documentation, and customization options, see `claude.md`.`` → same sentence with `AGENTS.md`.

- [ ] **Step 3: Update AGENTS.md content**

- "Rewrite Modes" section: describe the four modes with their new voice (`default`/`short`/`friendly`: full Slack voice, first person, contractions; `formal`: polite and professional, not corporate). Add one line: voice rules come from the user's writing voice in `dotfiles/opencode/AGENTS.md`, and prompts must keep all facts, names, numbers and links.
- "Prompt Engineering Guidelines" section: add the voice constraints (short sentences, B1/B2 words, no filler, banned words list, no dashes as punctuation).
- "Project Structure" section: it lists `scripts/rewrite.py` (legacy) and `scripts/list_models.py`, which do not exist. Correct it to `run.sh` and `rewrite_hotkey.sh` only.

- [ ] **Step 4: Verify no stale references**

Run: `grep -rin "claude\.md" README.md AGENTS.md src tests scripts`
Expected: no matches.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "docs: replace claude.md with generic AGENTS.md"
```

---

Post-merge, outside this plan: restart the systemd user service (`systemctl --user restart ai-rewriter.service`) so the running service picks up the new prompts, then smoke-test by rewriting a draft containing "utilize — and leverage".
