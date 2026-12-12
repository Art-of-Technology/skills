---
name: aot-plan-to-issues
description: Cut an approved plan or design note into small Collab issues that several developer seats can build at the same time, check the cut, and file it. Use this whenever work is about to become Collab issues for seats - "make issues for the seats", "file the epic", "hand this to the lead", "break this plan down", "why are the seats waiting on each other" - in any project whose Collab project uses seats, and also before editing a seat's instructions. It carries the flow Cem picked (context lock, waves, the Work card, done when merged, one release issue per epic), the five issue templates, a read-only pre-flight script, and the seat texts that go with them. Not for writing the design itself (grill and mock first), and not for a single small issue.
---

# From a plan to issues that seats build side by side

A seat starts every issue with no memory and a new working copy. So what keeps two seats out of each other's way cannot live in anyone's head: it has to be written on the issues. On 20 November 2026 it was not (an epic in one project): the lead guessed which stories shared files, one stopped a minute after it started, a merged story stayed "in review" for a deploy, and no seat worked on the epic for six hours.

This flow removes those waits. Cem picked each part of it in a mockup on 20-21 November 2026; do not re-ask what is listed under "Decided".

## Decided

| Part | What it means | Why |
| --- | --- | --- |
| Three lines | Every epic says who is waiting (a person or system by name, never the builder), what they will do with it on the first day, and the smallest version that serves them. The waiting person gives the Go, not the one who runs the seats. | Decided on 22 November 2026: data-flow's Events platform reached about 54,000 added lines in two days with no user. With seats, writing is free, so the only brake left is who is waiting. |
| One slice at a time | An epic is the smallest version. The next slice is cut only after this one is switched on in production and has been used once. | Events 2 to 5 were built on a first slice that was never live. |
| Two developer seats | At most two developer seats work in one repository at the same time. | Five developer seats in one repository kept breaking each other's pull requests: one had to merge `main` four times in two hours. |
| Context lock | Every issue names one context: an area of the code with its paths. The lead hands out at most one open issue per context. | The lead compares one line per issue instead of guessing files from prose. |
| Waves | Issues are sorted into waves. Everything in a wave can be built at once; nothing in a wave shares a context or a file. | Parallel work is decided when the plan is cut, not discovered by a seat. |
| First waves | What unblocks the rest goes first: a trial, the schema and contract, a task that splits a shared file. An issue is always in a later wave than everything it needs, so "Starts now" is wave 0. | A file two stories need, or a hand-over that does not fit, shows up on paper. |
| Work card | A short `## Work card` section on every story and task. Lead, developer, reviewer and security all read it first. | One place for context, needs, tests and who does it. |
| Done when merged | A story is done when its pull request is merged. What must be deployed goes on one release issue per epic. | Collab wakes the lead and the waiting issues only on "done". |
| Migrations | A seat writes a migration as its own small task, with a security review. A person merges and applies it. | The person's part becomes minutes, not a whole story. |
| Size | One issue is one context, one pull request, 5 points or less. | One seat finishes it in one run. |
| No sub-tasks | The steps of a story are the tests on its card. A sub-task is never a blocker. | A lead never hands a sub-task out, so a block on one is never cleared. |
| Waiting for a person | Always ends `blocked`, never `in_review`. | Only `blocked` reaches the lead and the waiting list. |
| Who plans | The session cuts the plan and runs the pre-flight; the person answers `file ok`. The lead never plans. | |
| Written to the standard | Stories use the standard forms: the user story (As a / I want / so that), INVEST (Independent, Negotiable, Valuable, Estimable, Small, Testable) checked before filing, and acceptance criteria written Given / When / Then. The developer seat's text is the Definition of Done. The card adds only two lines a fresh seat needs: where to start and how to check. | Cem, 9 December 2026, "is there an accepted industry standard ... i dont want to overcomplicate": seats on smaller models (Qwen) follow a testable criterion and a pattern to copy far better than prose. |
| Tests before a smaller model builds | When the project's developer seats run on a model server, a story's tests are a task of their own in an earlier wave, for a seat on Opus or Fable. The story needs it and makes those tests pass. Such a story is 3 points or less. | Cem, 9 December 2026: the tests become the specification the smaller model works to. |

## The steps

1. **Start from the three lines, a Go, and a design note that is on the main branch.** The three lines are who is waiting, what they do with it on the first day, and the smallest version; the Go is the waiting person's. If a line is missing, the waiting person is the one who runs the seats, or there is no Go, stop and ask: do not write the lines yourself, and do not cut the plan to be ready. If there is no design note, stop: grill and mock first. Seats read the note from the repository, so it must be merged before the epic is assigned.
2. **Name the contexts.** List the areas of code the work touches: a name, the paths, who may change it (seats, or a person only), where its tests are. Keep them in `CONTEXT-MAP.md` at the root of the repository, and add only the contexts this epic touches. A file two contexts both need is a finding: give it to one of them, or plan a seam task that splits it.
3. **Write the contracts.** For each hand-over between two contexts, one line: what crosses (a route, a type, table columns), where it is written, and the test that pins it. Name the fields one by one; this is where a design gap shows before anyone builds.
4. **Cut into issues and waves.** Copy [the working example](assets/plan.pipeline.json). Use one context per issue. Put trials, contracts and shared file changes first. Separate migrations and split large issues. Include only the smallest useful version. Check each story against INVEST before filing.
5. **[Check the plan](#check-a-plan-from-the-command-line)** with `--pipeline`. Fix failures, resolve questions and complete the manual checks. Use the resulting `blocks` and `startsNow` when presenting and filing this exact plan. Recheck after any change.
6. **Show the person one page and wait for `file ok`.** The waves, who does what, and their own list: each thing only a person does, with the minutes and the reply word. If they asked for visuals, make it a Lavish page.
7. **File it** (see below).
8. **Afterwards**, the lead and the seats run on their texts. Those are in `references/seat-texts/`; each ends with a few project lines to fill in.

## Check a plan from the command line

From the skills repository root, try this synthetic example with Python 3. It needs no account or extra packages.

```sh
python3 skills/aot-plan-to-issues/scripts/preflight.py --pipeline skills/aot-plan-to-issues/assets/plan.pipeline.json --offline
```

Replace the example path with your plan. In an installed skill, use its own `scripts/preflight.py`. Pin the same skills revision for developers, seats and CI. The checker reads the plan as data and never executes the test commands on cards.

- Give every card a unique `id` and three explicit arrays. `needs` lists direct prerequisites. `produces` names the outputs other tasks use. `consumes` names the outputs this card requires from this plan. Use `[]` for none. Copy the names from the design and the Work cards. A missing declaration on both sides still needs human review.
- Each consumed name must have one producer reachable through the consumer's prerequisites. In the example, both stories need `T1` for `QuoteV1`. Deleting that dependency from either story fails the check.
- For human-only work (`personOnly: true` or kind `release` or `machine`), give `person` a responsible `who`, a reply `word` and a positive estimate in `minutes`. This records responsibility without assigning a Collab issue.
- List repository-relative write paths under `contexts`. Use a literal file or a folder such as `src/rates/**`. A card's optional `paths` can narrow its context. Shared writes require a direct or transitive prerequisite even across waves. A wave number alone cannot keep two agents apart.
- Omit `blocks` and `startsNow` to derive them from `needs`. If supplied, both must match. For external prerequisites use a Collab issue key, set `workspace` and omit `--offline` to permit read-only lookups. Offline checks stop on external dependencies.

The command writes one JSON object. Exit 0 and `ok: true` give sorted `blocks` pairs in prerequisite-first order and `startsNow` IDs. Exit 1 withholds both lists. Inspect `failures` and `asks`, then rerun. Always read `notes` for manual checks including approval and duplicate work. A pass grants no authority to file, assign or start work.

The original `preflight.py plan.json` command and [older template](assets/plan.example.json) remain available for existing plans. They do not check named handoffs across waves.

## The Work card

Put this section first in every story and task. Collab's own required sections follow it unchanged (`references/templates.md` has all five templates).

```
## Work card
- Context: <name>. May change: <paths>
- Wave: <n> of <epic key>
- Needs: <KEY> merged, because <what it uses from it> | nothing
- Consumes: <contract, as file and heading> | nothing
- Produces: <names and types later issues use> | nothing
- Shares a file with: none | <KEY>: <file>, order: <KEY> first
- Start here: <2-5 files or functions to read first>. Copy the pattern of <file › function> | nothing like it yet
- Tests, written first:
  - <test file> › "<test name>" (criterion <n>)
- Check with: <the exact commands that must pass, as the repository's CLAUDE.md or AGENTS.md names them>
- Security review: no | yes, because <reason>
- Person-only: no | <what>, by <who>, reply `<word>`
- A person merges: <what>, by <who>, reply `<word>`   (only on a card that says `Person-only: no`; see below)
- Size: <points>
```

**`Person-only` says who does the whole issue, not who does its last step.** The lead hands out only a card that says `Person-only: no`. Write the person's name there only when a person does all of it: a release, a machine, a secret. An issue a seat does and a person finishes (a migration a seat writes and a person merges and applies; a trial that ends with a person's pick or needs a token from them) says `Person-only: no`, and names the person's step on its own line, `A person merges: ...` or `A person's step: ...`, with the minutes and the reply word. The seat then finishes `blocked` asking for that step. On 21 November 2026 two cuts wrote the step on the `Person-only` line; the lead read five seat tasks as a person's and asked the owner to arrange them.

Write each acceptance criterion as Given <the state> / When <the action> / Then <the result you can see>, with concrete values, and each edge case (empty, missing, too many, not allowed) as a criterion of its own. Every acceptance criterion is proven by a test the card names. A criterion that needs production is not a criterion of the story: move it to the release issue's "check after deploy" list, or "done when merged" is not true.

## Filing

Read the `collab-agents` skill's part on templates first. Then, in this order:

1. Search for an unstarted issue on the same screen or file and extend it instead of filing a twin.
2. Create the milestone if this is a release, then the epic, then the children with the epic as parent. Required fields return a bare HTTP 400 when wrong: `dueDate` is a full date-time, `relationType` is upper case.
3. File every block from the blocker's side: `collab relations add <BLOCKER> --target-issue-id <id of the waiting issue> --relation-type BLOCKS`. A block filed as `BLOCKED_BY` works but `collab relations list` does not show it.
4. Create the release issue as a child of the epic: a Task titled `Release: <epic title>`, person-only.
5. Assign each person-only issue to that person.
6. Attach what the issues rest on: `collab issues attach <KEY> --file PATH` (5 MiB at most) returns a `markdown` line; put it in the description. Cem wants the screenshots of the approved mockup screens attached this way.
7. Assign the epic to the lead seat last. Work can start within seconds of that, so everything above must be in place. Never assign a child to a developer seat yourself.
8. Read back: every child has its card, every need has its block (`collab run context <KEY>` lists `blockers`), and "Starts now" in the epic matches.

## When something goes against the flow

- **No Go within a day.** Do not start the epic anyway, and do not start something else new. Take the next item that already has a Go, and leave the ask open.
- **Two issues need the same file and it cannot be split.** Put them in different waves and file the block with the file named in the card's "Shares a file with" line.
- **Work that is already filed without cards.** The seat texts treat an epic with no cards as before; do not rewrite old issues in bulk. Add cards when you next touch an epic.
- **A project with a release seat** keeps its own release steps; only "the story is done when merged" changes, and only with that project's owner.
- **Another project's seats.** The texts in `references/seat-texts/` are the same for every project. A seat's text is its owner's setting: offer it, do not save it for them.
