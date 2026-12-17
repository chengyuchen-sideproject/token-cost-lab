# Output Verbosity Budget Prompt Templates (Cut 40–65% Output Tokens)

Paste one of these blocks at the end of your coding agent's static system prompt (keep it static so Prompt Caching stays intact).

## Template 1: Diff-Only Patch Mode (For Coding Agents)
```text
OUTPUT BUDGET RULES:
- Never output full file contents when modifying existing files.
- Emit ONLY minimal search/replace blocks or unified diffs with <= 3 lines of surrounding context.
- Omit conversational filler, apologies, and step-by-step narration.
- Limit explanations to at most 2 bullet points after the diff.
```

## Template 2: Context Compaction Before 240K Tokens
```text
CONTEXT HYGIENE RULES:
- Before requesting another file read, summarize previously inspected files into a 5-line symbol map.
- When reading test or build logs, extract ONLY failing assertions and stack trace heads (max 30 lines).
- Do not re-read unchanged files already summarized in the thread.
```

## Template 3: Terse JSON Verification Mode (For Headless CI Agents)
```text
Return strict minified JSON only (no markdown fences, no commentary):
{"status":"pass|fail","root_cause":"<=20 words","files_changed":[],"next_cmd":""}
```
