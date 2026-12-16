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
