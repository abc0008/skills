# Personal Skills

This repository contains Codex skill packages.

## Skills

- `dash-financial-apps`: Plotly Dash financial dashboards, charts, tables, and Databricks-backed apps.
- `databricks-azure-api`: Azure Databricks REST API integration for Next.js/Node.js apps — Statement Execution, Genie, Lakebase, warehouses, queries/alerts, and Unity Catalog files.
- `databricks-bank-statement-auditor`: Databricks Genie-oriented internal bank financial statement footing, cross-table tie-out, organization rollup, FTP, and ledger-supported audit workflow for parsed PDF/Excel packages.
- `databricks-pdf-genie-report`: Databricks PDF ingestion, document intelligence, Genie/Agent Bricks, and governed report generation.
- `databricks-bank-financial-analysis`: Monthly internal bank financial analysis using PDF financials and IBM Planning Analytics Finance ERP Genie.
- `variance-analysis`: Internal bank FP&A variance analysis on an FTP-adjusted basis: NII rate/volume/mix, fees and expense by GL rollup and entity (LOB or Region/Market/Branch), period, budget and forecast comparisons, and segment benchmarks (mock data until replaced).
- `deck-ia-storytelling`: Score and improve slide decks with an IA + Storytelling with Data rubric (assertion titles, clutter, color, narrative flow).
- `cfin-nextjs-fdas-app-routes`: Next.js App Router shells for ACEAnalytics marketing pages, product routes, and the CFIN workspace in `cfin_new/nextjs-fdas`.
- `databricks-genie-space-ci-cd`: Genie metric-drift defense — L1 PR colocation gates, L2 structural drift audits, L2b behavioral benchmarks, and repo-driven deploy for Databricks Genie spaces on Azure DevOps.
- `no-ai-slop`: Edits a draft to remove AI writing patterns while keeping the writer's voice, or lists the patterns without rewriting. Modified copy of [petergyang/no-ai-slop](https://github.com/petergyang/no-ai-slop) (MIT), with added checks for figurative verbs such as "carries" and "holds" and for unclear references.
- `motion-design`: Editorial (Vox-style) motion graphics in HTML — animated explainer icons built from Lucide icons and data animations that pull the eye to the key number; pairs with `doc-to-infographic` and exports GIFs for PowerPoint.
- `fde-agent-delivery`: Forward-deployed-engineer playbook for taking an AI agent from idea to production: use-case triage, the Agent Requirement Document, acceptance criteria, evals and hillclimbing, shadow mode, go-live sign-off, rollout and maintenance. Includes dynamic workflow templates, week-one infrastructure requests, and HTML explainers under `docs/`.

- `reactflow-app-builder`: React Flow editors with custom nodes/edges, persistence, undo/redo, reference docs, helper scripts, and a starter app.
- `gated-loop`: Drives a coding goal to a proven finish: early questions, one up-front permission approval, measured build loops with keep-or-revert, verification gates and an independent review. Includes Claude Code hooks, four subagents and four dynamic workflows.
- `gated-loop-jonbot`: Converts an engineering spec into finished work without changing what was asked. Freezes the ask and spec, traces every line, has a program do the math and unit conversions, loops through verification gates and two independent reviews, and writes `verifyANDexplain.html`. Works in Grok Build (formerly Cursor), Codex and Claude Code. **[Download the skill](https://github.com/abc0008/skills/raw/main/downloads/gated-loop-jonbot.skill)**, or see [setup](skills/gated-loop-jonbot/references/setup.md). A `.skill` file is a zip, so for tools that do not open it, rename it to `.zip` and unpack it into their skills folder.

## Hand-off files

One Markdown file to give another coding agent, which installs the workflow it describes.

- [`PROVE_IT.md`](handoffs/PROVE_IT.md): verification-gated spec work for Grok Build (formerly Cursor), Codex and similar agents. Builds a spec one milestone at a time, with checks, two independent reviewers and a proof at each step.

## Layout

Each skill lives under `skills/<skill-name>/` and includes a `SKILL.md` entrypoint.
