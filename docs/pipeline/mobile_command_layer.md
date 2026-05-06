# Mobile Command Layer

Android or any phone is only a command layer for Aurion BIM.

It must not:

- compile the product;
- render BIM scenes;
- run heavy AI;
- carry giant context;
- become the source of truth.

It should:

- open GitHub, Colab, and Hugging Face links;
- use GitHub Markdown files as memory;
- start one ChatGPT conversation per task;
- keep prompts small and versioned;
- point Codex and LLMs to `contexts/aurion_master_context.md`;
- use `contexts/mobile_quick_context.md` for daily orientation.

Operational rule:

GitHub is the source of truth. Colab executes. Hugging Face showcases. Mobile commands.
