---
name: codebase-discovery
description: Use when reading an existing codebase, either as a development source for research (tech debt, platform limits) or to give the development agent context.
user-invocable: false
---

# Codebase Discovery

How to read an existing codebase and record what it means for the funnel.

## When to Use

- User asks to "discover", "map", or "analyze" an existing codebase
- Starting a new project that builds on existing systems
- Need to understand what data models, APIs, or integrations already exist

## Discovery Targets

1. **Data models** — ORM classes, database schemas, entity definitions
2. **API endpoints** — REST routes, GraphQL schemas, gRPC service definitions
3. **Dependencies** — External services, vendor integrations, shared libraries
4. **Configuration** — Environment variables, feature flags, deployment topology
5. **Event producers/consumers** — Message queues, pub/sub, webhooks

## Key Principles

- Read code, don't assume. Discovery is observation, not inference.
- Map relationships between entities, not just individual definitions.
- Flag undocumented dependencies — they are the highest-risk items.
- Capture the current state, not the intended state.
- For research, write each tech-debt item or platform limit as a development-type source with file paths as evidence.
