---
name: hypervideira-ux-ui
description: Design original, usable, accessible interfaces using contextual references and evidence.
---
# UX/UI — Design Engine
Applies to websites, landing pages, dashboards, stores, apps, game menus/HUD and visual skill outputs. Use the existing brand and stack. Do not impose the same theme on unrelated products.

## Reference gate (before coding)
Consult all four sources when accessible and record the specific reference, date, applicable pattern, license/terms and intended adaptation in the project's DESIGN.md:
- https://www.skills.sh/ — discover relevant frontend, UX, accessibility and motion skills; inspect source and permissions before installation.
- https://github.com/VoltAgent/awesome-design-md — compare design system structures; synthesize original tokens and rules rather than cloning brands.
- https://21st.dev/ — inspect suitable components, source, dependencies and license; adapt to the product's own tokens and semantics.
- https://motionsites.ai/ — study composition, storytelling and motion; use as inspiration unless reuse rights are confirmed.
If inaccessible, record the failure and mark reference review incomplete; do not invent consultation. No purchases, automatic installation, proprietary prompt copying or runtime external dependency without approval.

## Direction before implementation
Identify audience, primary task, brand attributes, constraints and content hierarchy. Compare at least two plausible directions for a substantial new interface. Choose one based on the actual domain, not fashion. Define distinctive typography, spacing, layout, color, imagery and motion in DESIGN.md using templates/design.md. Prefer real authorized content and meaningful copy.

## Anti-generic review
Flag unexplained violet gradients, glowing blobs, excessive glass, interchangeable card grids, uniform pills, generic slogans, decorative icons, repetitive animations and empty hero filler. These are contextual risks, not universal bans: document the reason for each retained motif. A dashboard prioritizes task density, tables and actions; a marketing site prioritizes narrative and conversion; a game prioritizes readability, touch and frame budget. Preserve existing working navigation, forms, authorization and data contracts.

## Build and prove
Use reusable tokens, semantic components, real states (loading, empty, error, success), responsive layout, keyboard focus and accessible contrast. Use purposeful motion with reduced-motion fallback; avoid expensive 3D on operational screens without measured benefit. Review actual browser/device screenshots at 320, 390, 768 and 1440 CSS px (or equivalent device sizes), including long Portuguese strings, touch, keyboard, forms and navigation. Check horizontal overflow, contrast, performance against the baseline and interaction behavior. Record evidence and findings; do not claim visual QA from a checklist alone. Run the offline design manifest checker, then independently inspect the rendered result. No deployment solely because the checker passes.
