---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

we've got a GL to subledger recon the accounting ops team runs every morning. ~4,000 line items/day across loans and deposits. matching is on account + amount + date with a $0.50 tolerance, and anything unmatched gets researched by an analyst who pulls the source posting, figures out why (timing, mis-keyed GL, reversal) and writes a note for the controller. leadership wants "an agent for recon". is this a good agent use case? we have SOPs for the matching but the research part is mostly in people's heads.
