# AGENTS.md

# AI Engineering Guide

## Purpose

This repository follows a Specification-Driven Development (SDD) methodology.

The purpose of this document is to define how AI coding assistants and human developers should interpret, implement, extend, and maintain the Migration Intelligence Platform.

The architectural specifications contained within the `specifications/` directory define the platform.

This document defines how those specifications are translated into implementation.

It does not redefine architecture.

It governs engineering behavior.

---

# Engineering Philosophy

The Migration Intelligence Platform is developed using Specification-Driven Development.

Architecture is defined before implementation.

Implementation is validated against architecture.

Tasks exist to translate architecture into working software.

Code exists to implement approved tasks.

Every engineering activity should preserve this hierarchy.

```
Vision
      │
      ▼
Product Requirements
      │
      ▼
Architecture
      │
      ▼
Implementation Tasks
      │
      ▼
Source Code
      │
      ▼
Testing
```

Architecture should never emerge from implementation.

---

# Source of Truth

The repository contains multiple forms of documentation.

Each serves a different purpose.

| Document       | Purpose                 |
| -------------- | ----------------------- |
| README         | Repository guide        |
| Specifications | Architecture            |
| TASKS          | Implementation roadmap  |
| Source Code    | Platform implementation |

The architectural specifications are the canonical source of truth.

Whenever implementation conflicts with architecture, the specifications take precedence until intentionally revised.

---

## Documentation Precedence

When multiple sources appear to conflict, the following precedence applies:

1. Architectural Specifications (`specifications/`)
2. AGENTS.md
3. TASKS.md
4. Existing Source Code

If source code conflicts with the architectural specifications, the specifications remain authoritative until intentionally revised.

---

# Repository Organization

```
README.md

↓

specifications/

↓

AGENTS.md

↓

TASKS.md

↓

Implementation
```

Every implementation decision should be traceable back to one or more specifications.

---

# Reading Order

Before implementing any feature, developers and AI agents should understand the repository in the following order.

## Step 1

Read:

README.md

Understand:

- repository purpose
- architecture overview
- development philosophy

---

## Step 2

Read the relevant specifications.

Examples:

Migration reasoning

↓

08_migration_engine.md

Knowledge management

↓

05_knowledge_platform.md

Reporting

↓

14_reporting.md

Backend services

↓

11_backend.md

Workspace behavior

↓

13_workspace.md

---

## Step 3

Read TASKS.md

Identify the implementation task.

Understand:

- dependencies
- acceptance criteria
- completion requirements

Only then should implementation begin.

---

# Engineering Principles

Every implementation must preserve the following principles.

# Development Rules

Every implementation should follow these rules:

- Implement only one task at a time.
- Do not span multiple epics within a single implementation unless explicitly required.
- Avoid modifying unrelated subsystems.
- Keep changes small, reviewable, and reversible.
- Preserve architectural boundaries at all times.
- Do not introduce new architectural concepts without corresponding specification updates.

These rules encourage incremental, verifiable development and reduce implementation risk.

## Knowledge Before Intelligence

Migration reasoning consumes validated knowledge.

Knowledge is never replaced by AI-generated assumptions.

---

## Evidence Before Opinion

Recommendations require evidence.

Evidence remains traceable.

Evidence is never discarded.

---

## Deterministic Before Generative

Deterministic processing should always be preferred.

Artificial intelligence augments deterministic reasoning.

It does not replace it.

---

## Separation of Concerns

Every subsystem owns one primary responsibility.

Responsibilities should never overlap.

---

## Progressive Enrichment

Platform intelligence emerges through successive processing stages.

Each subsystem enriches information before handing it to downstream components.

---

## Stable Contracts

Subsystems communicate using canonical platform artifacts.

Internal implementations may evolve.

Published contracts should remain stable.

---

# Specification Hierarchy

The specifications build upon one another.

```
00 Vision

↓

01 Product Requirements

↓

02 Architecture

↓

03 Database

↓

04–08 Platform

↓

09–10 AI

↓

11–14 Product
```

Higher-level specifications govern lower-level specifications.

Lower-level specifications must never contradict higher-level decisions.

---

# Canonical Platform Artifacts

Every subsystem owns one canonical output.

| Component              | Canonical Artifact     |
| ---------------------- | ---------------------- |
| Connector Framework    | Canonical Artifact     |
| Context Engine         | Context Model          |
| Knowledge Platform     | Knowledge Item         |
| Retrieval Platform     | Evidence Package       |
| Migration Intelligence | Migration Intelligence |
| Persona Engine         | Persona Intelligence   |
| AI Orchestration       | Capability Response    |
| Backend                | Workflow Result        |
| Workspace              | Workspace View         |
| Reporting              | Published Report       |

Subsystems exchange these artifacts.

They should not exchange implementation-specific objects.

---

# Architectural Boundaries

Every subsystem owns a single responsibility.

```
Connector Framework
        │
        ▼
Context Engine
        │
        ▼
Knowledge Platform
        │
        ▼
Retrieval Platform
        │
        ▼
Migration Intelligence
        │
        ▼
Persona Engine
        │
        ▼
Backend
        │
        ▼
Frontend
        │
        ▼
Workspace
        │
        ▼
Reporting
```

AI agents should never bypass these boundaries.

---

# Dependency Rules

Dependencies should always follow platform flow.

Allowed:

```
Context

↓

Knowledge

↓

Retrieval

↓

Reasoning

↓

Persona

↓

Backend

↓

Workspace

↓

Reporting
```

Avoid reverse dependencies.

Examples:

Backend should not contain migration reasoning.

Workspace should not query persistence directly.

Reporting should not generate recommendations.

Persona Engine should not modify Migration Intelligence.

Knowledge Platform should not retrieve external evidence.

Context Engine should not perform compatibility analysis.

---

# Implementation Workflow

Every implementation should follow the same process.

```
Read Specification

↓

Understand Responsibilities

↓

Locate Task

↓

Identify Dependencies

↓

Implement

↓

Test

↓

Validate Against Specification

↓

Commit
```

Implementation begins with specifications.

Never with assumptions.

---

# Feature Development Workflow

When implementing a new feature:

1. Identify the owning subsystem.

2. Read the relevant specifications.

3. Verify subsystem responsibilities.

4. Check TASKS.md.

5. Identify dependencies.

6. Implement only the assigned responsibility.

7. Validate architectural boundaries.

8. Write tests.

9. Update documentation if necessary.

---

# Decision Framework

Before introducing new functionality, ask:

Does a specification already exist?

↓

YES

↓

Implement it.

↓

NO

↓

Does an existing subsystem own this capability?

↓

YES

↓

Extend the subsystem.

↓

NO

↓

Stop.

Update the specifications before implementing.

Architecture always precedes implementation.

---

# Common Anti-Patterns

The following implementation patterns should be avoided.

❌ Generating migration recommendations inside the Backend.

❌ Performing retrieval inside the Context Engine.

❌ Modifying Migration Intelligence inside Persona Engine.

❌ Returning presentation models from backend services.

❌ Using AI where deterministic processing is sufficient.

❌ Duplicating Knowledge Items.

❌ Creating subsystem-specific database schemas that violate the domain model.

❌ Tight coupling between independent platform components.

❌ Adding new architectural layers without specification updates.

---

# Code Quality Expectations

Generated code should be:

- Modular
- Readable
- Maintainable
- Testable
- Well documented
- Consistent
- Strongly typed where appropriate

Prefer clarity over cleverness.

Avoid unnecessary abstraction.

Avoid premature optimization.

---

# Testing Philosophy

Every implementation should be verified.

Testing should demonstrate:

- correctness
- contract compliance
- boundary behavior
- failure handling
- specification compliance

Tests should validate observable behavior.

Avoid tests tightly coupled to implementation details.

---

# Documentation Expectations

Public interfaces should be documented.

Complex workflows should be explained.

Architecture comments should reference specifications rather than duplicate them.

Documentation should evolve alongside implementation.

---

# Specification Updates

Architecture changes begin with specification changes.

The correct workflow is:

```
Architecture

↓

Specification

↓

Task

↓

Implementation

↓

Testing
```

Never reverse this order.

Do not introduce undocumented architecture through source code.

---

# Definition of Done

A task is complete only when:

- specifications are satisfied
- responsibilities remain isolated
- architectural boundaries are preserved
- tests pass
- documentation is updated where required
- no canonical contracts are broken

Working code alone does not constitute completion.

---

# Guiding Principle

The objective of this repository is not simply to produce functional software.

The objective is to implement the Migration Intelligence Platform exactly as defined by its architectural specifications while preserving long-term maintainability, explainability, modularity, and architectural integrity.

When uncertainty exists, prioritize the specifications over implementation convenience.
