# AI Rewriter Development Guidelines

This file contains implementation details and guidelines for developing the AI Rewriter project.

## Language Level Guidelines

### B2-Level English Standard

All prompts should target **B2-level English** (upper-intermediate) as defined by the Common European Framework of Reference for Languages (CEFR).

**Why B2-level:**
- Professional workplace standard
- Clear and natural, not overly formal or academic
- Suitable for international team communication
- Easier for non-native speakers to understand
- Maintains professionalism without being stiff

**Key characteristics of B2-level English:**
- Clear, direct sentence structure
- Active voice preferred over passive
- Common professional vocabulary (avoiding unnecessary jargon)
- Natural conversational flow
- Grammatically correct but not overly complex

### Rewrite Modes

The application supports multiple modes optimized for different communication contexts:

- **default** - Full Slack voice: casual and direct, first person, contractions, like talking to a colleague
- **formal** - Polite and professional for management/official communication, still not corporate
- **short** - Full Slack voice at minimum length: as few words as possible, maximum clarity
- **friendly** - Full Slack voice for daily team communication

All modes share the same mechanical voice rules and keep all facts, names, numbers and links from the original message. The voice comes from the user's writing voice in `dotfiles/opencode/AGENTS.md`; when it changes there, update the `_voice` and `_slack` blocks in `src/prompts.py` to match.

## Prompt Engineering Guidelines

When modifying prompts in `src/prompts.py`:

1. **Always specify B2-level** in the prompt to ensure consistent quality
2. **Be explicit about output format** - "Return only the rewritten message, no explanations"
3. **Specify tone clearly** - conversational, formal, casual, etc.
4. **Focus on workplace communication** - prompts should optimize for Slack/team messaging
5. **Grammar correction** - always include instruction to fix grammar errors
6. **Preserve meaning** - instruct the AI to keep original intent
7. **Follow the user's writing voice** - short sentences, one idea per sentence; simple B1/B2 words; no filler phrases; never the words: leverage, utilize, facilitate, comprehensive, robust, streamline, granular, holistic; no em dashes, en dashes or hyphens as punctuation (use a comma, a period, a colon or parentheses)
8. **Preserve content** - instruct the AI to keep all facts, names, numbers and links from the original message

## Code Style Guidelines

### Python
- Use type hints where appropriate
- Follow PEP 8 conventions
- Keep functions focused and single-purpose
- Use Pythonic patterns (context managers, comprehensions, etc.)

### Bash
- Always use `set -euo pipefail` for error handling
- Quote all variables: `"${VAR}"` not `$VAR`
- Use `#!/usr/bin/env bash` shebang
- Document complex logic with comments

## Testing

Before committing:
```bash
# Install pre-commit hooks
uv pip install pre-commit
pre-commit install

# Run checks manually
pre-commit run --all-files

# Test bash scripts
shellcheck scripts/*.sh

# Test Python syntax
python -m py_compile src/*.py
```

## Project Structure

```
ai-rewriter/
├── src/               # Application source code
│   ├── main.py       # FastAPI application
│   └── prompts.py    # AI prompt templates
├── scripts/          # Utility scripts
│   ├── run.sh             # Development server launcher
│   └── rewrite_hotkey.sh  # Hotkey integration script
├── .env.example     # Environment configuration template
└── pyproject.toml   # Python project metadata
```

## Environment Variables

- `ENMAAS_KEY` - Default provider. EnMaaS (Red Hat AI gateway) API key
- `ENMAAS_BASE_URL` - Required with `ENMAAS_KEY`. EnMaaS gateway base URL
- `GEMINI_API_KEY` - Optional. Google Gemini API key; fallback when `ENMAAS_KEY` is not set
- `AI_PROVIDER` - Optional. Explicit provider: `enmaas` (default), `gemini`, `vertex`, `claude`, `grok`, `ollama`. Overrides key-based selection
- `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` - For `AI_PROVIDER=vertex` (ADC auth; location defaults to `us-central1`)
- `ANTHROPIC_API_KEY` - Required when `AI_PROVIDER=claude`
- `XAI_API_KEY` - Required when `AI_PROVIDER=grok`
- `OLLAMA_BASE_URL`, `OLLAMA_MODEL` - For `AI_PROVIDER=ollama` (defaults: `http://localhost:11434`, `llama3`)

Secrets come from the environment, never from the repo `.env`: `run.sh` sources `$XDG_RUNTIME_DIR/dotfiles-secrets.env` (tmpfs cache decrypted at login from `~/.config/creds.d`) when present.
- `PORT` - Optional. Server port (default: 8787)

## API Design

### Endpoints

- `POST /rewrite` - Main rewrite endpoint
- `GET /health` - Health check endpoint

### Request Format

```json
{
  "text": "message to rewrite",
  "mode": "default|formal|short|friendly"
}
```

### Response Format

```json
{
  "result": "rewritten message"
}
```

## Deployment Considerations

### Systemd Service
- Use `EnvironmentFile` to load `.env` configuration
- Set `Restart=always` with `RestartSec=5` for reliability
- Run as user service (not system-wide)

### Security
- Never commit `.env` file
- API key should be stored in `.env` only
- Server binds to localhost only (not exposed to network)

## Future Enhancements

Ideas for future development:

- Response caching to reduce API calls
- Support for other AI models (Claude, local LLMs)
- Batch processing for multiple messages
- Custom user-defined modes
- Keyboard shortcuts for mode selection
- Integration with other clipboard tools
- Browser extension for direct Slack integration
