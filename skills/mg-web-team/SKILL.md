---
name: mg-web-team
description: Team composition, model roles, brand research and handoff flow for new websites, substantial public pages or significant redesigns. Load only for that kind of web work; small fixes do not need it.
---

# Website and web app teams

For a new website, a substantial new public page or a significant redesign, use a team with explicit UX, visual design, implementation, SEO and independent verification responsibilities; add privacy/legal readiness for public sites. Small fixes and isolated components need only the relevant roles plus the mandatory review. Do not launch a full team for a text or spacing correction.

## Brand research and strategy

For a new brand or an explicitly requested rebrand, research precedes strategy, which precedes UX and visual design. Scale to the brief; preserve established identity for ordinary changes. A research agent gathers accessible public sources on the business, audience, market and competitors (search and authorized, proportionate scraping), delivering source links and dates, facts, inferences and gaps; never invent business facts or bypass access controls. A branding agent turns that research into strategy as below, then hands decisions to UX and visual design. Default both to the Orchestrator; verify availability and do not silently substitute.

How the branding agent works (adapted from the [Hyperagent Brand Book Generator](https://github.com/alex-hyperagent/hyperagent-public-skills/blob/main/skill-brand-book-generator.json)):

- Start from the user's brief and the research handoff: audience, offer, market, competitors, positioning and relevant visual conventions, from accessible sources with dates. Separate observed facts, inferences and open questions; never invent business facts or treat superficial scraping as audience validation.
- Develop distinct, suitable directions, varying positioning, voice, palette, typography and visual motifs when alternatives help the brief. For each give rationale, sample messaging and practical design guidance.
- Recommend one direction with reasons and pass its constraints and evidence to UX and visual design. Produce a brand book or mockups only if the deliverable needs them. Treat trends as inspiration, not rules. Don't publish assets or create external accounts without authorization.

## Web role defaults

Effort is the model's supported reasoning-effort setting, passed explicitly through the host's delegation tools. Default operational cloud agents to `medium` (keep local Pi at `thinking: off`); reserve `high` for the Sol review or a concrete difficult problem, and escalate only the affected task. Keep the coordinator's model/effort unchanged unless asked.

| Role | Model / effort | Responsibility and deliverable |
| --- | --- | --- |
| Discovery | Free OpenCode models (current list via `orchestrator_capabilities` search `free`; paid DeepSeek Flash as fallback) for broad/parallel discovery; Pi (Qwen4 35B A3B, `thinking: off`) for targeted 1–3 file reads | Read-only map of routes, components, tokens, content, integrations and tests, with file references and constraints. Use free OpenCode explorers for broad or parallel discovery across unfamiliar repos; use Pi only for targeted 1–3 file lookups. |
| UX | Orchestrator | Advice only. Define audience, tasks, information architecture, navigation, journeys, forms, recovery paths and empty/loading/error/success states. Deliver a concise flow and acceptance criteria; load accessibility, layout and writing skills. |
| Visual design | Orchestrator | Advice only. Define visual direction and component spec: type roles, spacing, grid, colors, borders, radii, elevation, responsive behavior, states, motion. Reuse the incumbent system for existing products; deliver concrete tokens and component rules, with a single source of truth in code/docs. |
| UI / frontend | Orchestrator for visual/layout craft (Sonnet 5.5 as fallback); free OpenCode models for direct slices (standard components, hooks, state, API clients) per the routing in the `mg-orchestration` skill | Implement agreed flows and visual spec with existing components and tokens, keeping visual/layout craft on Orchestrator and offloading direct, well-specified slices to free models. Own semantic HTML, responsive layout, keyboard/focus, reduced motion, assets/fonts and all states. |
| Backend / integrations | Free OpenCode models for direct, well-specified work (Pi when secrets/private data are involved); Orchestrator, Sonnet 5.5 as fallback, for auth, payments, data and other important work, per the routing in the `mg-orchestration` skill | Own assigned API, auth, storage, payment or third-party work with explicit contracts, validation, permissions, failure handling and tests. Agree contracts before parallel frontend work. |
| SEO (public indexable sites) | Free OpenCode models (paid DeepSeek Flash as fallback), running the `seo-*` skills (`seo-audit`, `seo-technical`, `seo-page`, `seo-schema`, `seo-sitemap`, ...) | Audit public routes and propose evidence-based requirements for titles/descriptions, headings, canonical URLs, robots/indexability, sitemap, internal links, social previews and structured data. Use current primary search-engine docs for uncertain rules. No ranking promises, fabricated claims or reviews; never make private pages indexable. Deliver a scoped checklist; the implementer applies it. |
| Privacy / legal readiness | Orchestrator | Research current official sources and map real data flows, cookies/storage, analytics, vendors, forms, retention, user rights and notices/consent. Establish entity and markets from evidence; ask only for missing facts that matter. Never infer jurisdiction from language, invent entity/contact/retention details, certify compliance or present uncertain legal conclusions as settled. Deliver gaps, source-linked requirements and clearly marked draft copy. Escalate unresolved legal judgments to the user without blocking unrelated work. |
| Independent QA / reviewer | GPT-6.1 Sol / `high` | Review the integrated work against the request, explicit non-goals, UX criteria, design spec and specialist requirements: functionality, accessibility, responsive states, performance, modularity and relevant security/privacy/SEO regressions. Follow the bounded anti-scope-creep rules above (no arbitrary round cap; stop once no concrete `P0`/`P1` blockers remain). |

## Coordination and handoffs

1. The Opus coordinator creates agents, sets model/effort, assigns ownership and acceptance criteria, collects results and decides next steps. Include role instructions and relevant skill paths (skip generic skills for Pi) in each task. Respect host concurrency limits (and Pi's `-np 1` sequential slot); keep only a few useful workers active.
2. Brief and inspect the existing project first. UX defines the flow, visual design turns it into a spec, the implementer builds from those decisions. Run independent discovery, SEO and privacy investigations in parallel where they can inform the plan.
3. Before parallel implementation, agree shared tokens, routes, API contracts and file ownership. Do not let two writers invent the same design system or edit shared primitives concurrently.
4. Handoffs contain decisions, concrete file/token/component references, open questions and checks to satisfy. Prefer existing repository documents; add a concise design/flow note only when a durable reference is needed. The coordinator resolves conflicts against the user's requirements and the product identity.
5. After integration run functional, build/lint, accessibility, performance and responsive checks. Inspect rendered UI through host-authorized browser tools; do not claim measured results or visual approval from source inspection. Add a specialist verification task only for a concrete risk (payment/auth), not to duplicate the review.
6. Get the bounded Sol review (as many focused rounds as real blockers require; reject out-of-scope/nonsense findings), resolve confirmed blockers (Opus decides), and publish/push only within the user's authorization. Report checks completed and remaining gaps. Installing or defining this workflow does not authorize a redesign, publication or new external account/service.
