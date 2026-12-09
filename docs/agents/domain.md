# Domain Docs

## Layout

This is a single-context repo:

- `CONTEXT.md` at the repo root holds the domain glossary.
- `docs/adr/` holds architectural decision records.

## Before exploring

Read root `CONTEXT.md`, then ADRs in `docs/adr/` relevant to the area being explored.

If those files do not exist, proceed silently. `/domain-modeling`, reached through `/grill-with-docs` and `/improve-codebase-architecture`, creates them as terms and decisions are resolved.

## Use the glossary's vocabulary

When naming domain concepts in issues, proposals, hypotheses, or tests, use the terms defined in `CONTEXT.md`.

If a concept is missing, check whether existing project vocabulary covers it. Note genuine gaps for `/domain-modeling`.

## Flag ADR conflicts

Surface any proposal that contradicts an existing ADR, citing the decision and explaining why it should be reconsidered.
