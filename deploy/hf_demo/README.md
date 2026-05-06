---
title: Aurion BIM Public Demo
emoji: 🏗️
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
license: other
---

# Aurion BIM Public Validation Demo

Aurion BIM is a BIM platform by Cleber Antonio Dias / EngCleber for modular design validation and construction workflows.

This Hugging Face Space is a reduced public demo for human validation. It is not the full proprietary product, and it does not include private engines, sensitive rules, production APIs, credentials, tokens, or the complete source code.

## Available Modules

- Vesta: 2D wall creation demo.
- Lares: furniture insertion demo.
- Naiade: pool insertion demo.

## Suggested Flow

1. Open Vesta and create a wall in the 2D workspace.
2. Open Lares and insert a furniture item.
3. Open Naiade and create a pool.
4. Use the feedback button to report friction, clarity, and trust signals.

## Limitations

- Public validation demo only.
- Does not represent the full proprietary Aurion BIM system.
- Private engines and sensitive authorial rules are not included.
- Mock data is used for public interaction.

## Authorship And Rights

Aurion BIM is authored by Cleber Antonio Dias / EngCleber. The full legal and authorial repository is maintained outside this public Space:

https://gitlab.com/engcleber10/aurion-bim-legal

Copying, reselling, redistributing, reverse engineering, or presenting this demo as a separate product is not authorized.

## Feedback

Click "Enviar feedback" inside the demo. The form asks:

1. Did you understand what to do in less than 5 seconds?
2. Where did you get stuck?
3. Which module felt most useful?
4. Would you use it in a real project?
5. What was missing for you to trust the product?

If an external feedback endpoint is configured with `AURION_FEEDBACK_ENDPOINT`, submissions can be forwarded by the Space owner. Otherwise, the demo keeps only an ephemeral in-memory copy for the running container.
