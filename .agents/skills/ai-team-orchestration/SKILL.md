---
name: ai-team-orchestration
description: 'Bootstrap and run a lightweight multi-agent development team. Use when starting or adopting a project, planning work, coordinating implementation and optional QA, brainstorming with distinct perspectives, or preserving context across sessions.'
---

# AI Team Orchestration

Use three stable agents:

| Agent | Purpose |
|---|---|
| `@ai-team-producer` | Clarify scope, plan proportionately, coordinate, and merge |
| `@ai-team-dev` | Implement, test, self-review, and prepare the pull request |
| `@ai-team-qa` | Independently test behavior when dedicated QA is useful |

Nova, Sage, and Milo are perspectives inside the Dev agent, not mandatory project layers.

## Default Workflow

**Plan -> Implement -> Test -> optional review or QA -> Merge -> update project state**

Keep the workflow proportional:

- Skip formal planning for small, obvious changes.
- Use a short plan for multi-step or cross-cutting work.
- Add independent review or QA when risk, uncertainty, or repository policy justifies it.
- Let branch protection, required checks, permissions, and merge queues enforce repository merge policy.

## Start or Adopt a Project

1. Read the repository rules and durable context ([AGENTS.md](../../../AGENTS.md), [CONTEXT.md](../../memory/CONTEXT.md), [DEAD_ENDS.md](../../memory/DEAD_ENDS.md)).
2. Discover the actual stack, architecture, commands, deployment model, and risks via [project-context-analysis](../project-context-analysis/SKILL.md).
3. Record durable cross-session scope facts in the relevant `.agents/memory/domains/<scope>/CONTEXT.md` and active task state in the authoritative `.agents/memory/TASK.md` using [context-templates.md](../project-context-analysis/references/context-templates.md).
4. Use a separate branch or worktree when parallel sessions could conflict, following the repository's own Git policy.

## Execute

### Producer

- Define the outcome, constraints, acceptance criteria, and explicit exclusions in `TASK.md`.
- Choose review and QA based on risk rather than ceremony.
- Keep durable project state concise and current.

### Dev

- Follow repository conventions and implement the smallest complete solution.
- Run relevant checks (`project/tests`, `benchmark/tests`, linter) and inspect the final diff.
- Update `TASK.md` / `WORKLOG.md` with verified command output and limitations.

### QA

- Use only when dedicated behavioral verification adds value.
- Test the requested change and important regressions.
- Report reproducible findings and verify fixes; record recurring traps in [DEAD_ENDS.md](../../memory/DEAD_ENDS.md).

## Brainstorms

For product or architecture decisions that benefit from competing perspectives, compare options explicitly (criteria, trade-offs, invariants, and verification plan) before committing to one design. For ordinary implementation choices, let Dev decide using repository conventions.

## Context Recovery

Before ending a long or interrupted session, follow [session-handoff](../session-handoff/SKILL.md):

1. Verify disk/Git reality and run relevant tests.
2. Update authoritative [TASK.md](../../memory/TASK.md), append to `WORKLOG.md`, promote durable state to `CONTEXT.md`, and log rejected paths in [DEAD_ENDS.md](../../memory/DEAD_ENDS.md).
3. Run `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` and leave a cold-start prompt such as:

```text
Read AGENTS.md, .agents/memory/CONTEXT.md, .agents/memory/DEAD_ENDS.md, and the relevant scoped CONTEXT.md / TASK.md.
Verify git status and baseline tests, then continue from Exact next actions.
```

## Tool and Model Inheritance

The bundled agents intentionally omit `tools` and `model` frontmatter:

- available built-in, MCP, and extension tools remain usable;
- developers keep control of model selection;
- role boundaries are defined by instructions and normal trust, permission, authentication, and approval controls.

If the environment exposes too many tools, deselect irrelevant tools or MCP servers, or use VS Code virtual-tool management. Do not add a machine-specific plugin allowlist.

## Principles

- Prefer working software and clear handoffs over process artifacts.
- Follow repository policy instead of embedding universal Git commands.
- Preserve unknown work and ask before destructive or privileged actions.
- Keep bugs, dead-ends, and important decisions in durable project files (`CONTEXT.md`, `DEAD_ENDS.md`, `WORKLOG.md`), not only chat.
