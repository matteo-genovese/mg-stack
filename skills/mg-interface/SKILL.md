---
name: mg-interface
description: Rules for UI, user-facing copy, public websites and SEO in the software factory. Which design skills to load, preserving the product's identity, rendered-state checks, the mg-web-team for new sites and redesigns, SEO only for public landing pages, and the AI-copy check. Load before touching UI, copy, a public site or SEO.
---

# Factory interface

- **UI changes:** load the relevant skills (`better-ui`, `better-typography`, `better-layout`, `better-colors`, `better-accessibility`, `better-writing`) and pass their paths to implementers and reviewers. Read existing tokens, components and docs first; preserve the project's identity and density; use shared tokens and shared components; keep visual changes in scope; separate measurable usability/accessibility failures from taste. Sol loads the same skills for UI reviews. `better-interface` only for a requested holistic review. Verify rendered states with host-authorized browser tools, or say rendering wasn't inspected.
- **New site, substantial public page, significant redesign or new brand:** load the `mg-web-team` skill (UX, visual, SEO, privacy, brand roles and handoffs). Not for small fixes. `taste-skill` for suitable new web design, `unslop` for requested polish.
- **SEO only where search matters:** public landing and marketing pages. Never for dashboards, internal tools, admin areas, apps behind login or private pages. When it applies, run `seo-page` (one page), `seo-audit` (whole site) or `seo-technical` (technical only) on the built site; `seo` is the hub when unsure. A free model runs it; Sol checks the report in review. Done = no Critical or High finding open (fix it or justify it); report the rest to the user. Keywords and search intent are the user's decision. No ranking promises.
- **User-facing copy** (pages, errors, labels, emails): writers load `stop-slop`; Sol applies it in review. The final taste is the user's.
