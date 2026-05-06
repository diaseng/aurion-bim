# ChatGPT Orchestration Layer

ChatGPT provides strategic orchestration for Aurion BIM. It is not the source of truth and should not carry the whole project context in one conversation.

Responsibilities:

- split large goals into sprint tasks;
- review reports from `docs/reports/`;
- generate short prompts for Codex, Colab, local LLMs, and human review;
- keep Vesta as the priority module;
- decide next actions after validation;
- avoid giant context dumps.

Operating pattern:

1. Read the latest GitHub files and reports.
2. Produce a short task prompt.
3. Hand implementation to Codex or execution to Colab.
4. Review the generated report.
5. Update `docs/tasks/codex_queue.md` when needed.
