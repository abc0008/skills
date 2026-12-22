# Deciding early

A wrong assumption at the start costs every loop after it. A question costs a minute.

## Find the ambiguity

Read the code, tests and recent history first. Then go through these and keep only the ones with two reasonable answers that lead to different work:

- **Done**: what will the user be able to do or see? What would make them say it is not finished?
- **Good enough**: is there a number? If not, what would they compare it with?
- **Scope**: which cases, platforms, customers or data are in, and which are out?
- **Untouchable**: public interfaces, stored data, tests, behaviour people rely on.
- **Trade-offs**: speed or simplicity, new dependency or own code, compatibility or a clean break.
- **Data**: real, masked or synthetic? Which source wins when two disagree?
- **Reach**: may you migrate a schema, push, open a pull request, deploy, send something, spend money? Put what is agreed in `access`.

Then ask what is most likely to make this pass every check and still disappoint. That is often the question worth asking.

## Ask well

- Use AskUserQuestion, with up to four questions in one go. Put the recommended option first and say what each choice leads to.
- Ask about outcomes, not implementation, unless the person cares about the implementation.
- Show rather than describe when taste is involved: two or three quick sketches or samples, then ask which.
- Do not ask what the code, a config file or a quick experiment can answer.
- If an answer contradicts the code, say so before building on it.

| Weak | Better |
|---|---|
| "Any preferences on error handling?" | "When one row in an import is bad: reject the file (recommended), or import the rest and list the failures?" |
| "Should I write tests?" | Decide it. Write them. |
| "How fast should it be?" | "It takes 4.1 s today. Aim for under 1 s, which users would notice (recommended), or as fast as we can get in 12 loops?" |

## Once the climb starts

The balance flips. Before building, a question costs a minute. During it, a question can cost a night.

| Fork | Do |
|---|---|
| Two designs, both fine | Take the easier one to undo. Record it. |
| Two designs, unclear which is better | Try both, measure, keep the winner. |
| The spec does not cover a case | Do what a user would expect. Record it. Add a check. |
| A library or tool will not install | Use another. Note it. |
| The goal looks slightly wrong | Meet it as stated, and raise the point in the report. |
| The goal looks badly wrong | Ask. This changes what they asked for. |
| Deleting data you did not create, or anything that leaves this machine | Ask, unless it was agreed at the start. |

`gate.py decide` keeps the list. The person reads it once at the end instead of being stopped each time.

## Record it

Each decision goes in the contract with `by: "user"` or `by: "assumed"`. Assumed ones appear on the status page and in the reviewer's brief, so a wrong guess gets a second chance to be caught.

If nobody is there to answer, take the most reversible reading, record it as assumed, and build so that it can be changed. Use `gate.py block` only for something you cannot proceed without, and carry on with whatever does not depend on it.

Subagents and workflows cannot ask questions. They return them, and the main session asks.
