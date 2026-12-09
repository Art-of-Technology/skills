# The five templates

Collab refuses a Milestone, Epic, Story, Task or Bug whose description lacks a required section, so those sections stay exactly as the workspace template has them (`collab templates get STORY --workspace ID` prints the current ones). What this flow adds is marked **new**. Each section is a `##` heading with text under it.

## Milestone

Fields: due date, points, labels.

| Section | | What goes in it |
| --- | --- | --- |
| Goal | Collab | What reaching this milestone means. |
| Deliverables | Collab | The epics, one line each, with the contexts they mostly live in. |
| Exit criteria | Collab | What must be true to call it reached. Each line can be checked. |
| Target date | Collab | The date, and what it depends on. |
| Dependencies and risks | Collab, optional | What this waits on and what could go wrong. |
| Contexts | **new** | The contexts this milestone touches: name, paths, who may change it. The full map is `CONTEXT-MAP.md` in the repository. |
| For a person | **new** | Everything only a person does: what, when in the order, minutes, reply word. |

## Epic

Fields: points, labels. Assigned to the lead seat last.

| Section | | What goes in it |
| --- | --- | --- |
| Goal | Collab | The outcome, not the work. |
| Background | Collab | The problem and who has it. Names the design note, which is on main. |
| Who is waiting | Collab | The person or system that needs this, by name. Not a team, not "users", and not the person building it. If nobody is waiting, stop: the epic should not start. A person answers this, never the session that cuts the plan. |
| First day | Collab | What that person will do with it on the first day it is live, in one sentence. |
| Smallest version | Collab | The smallest version that serves that person. This epic is that version; everything beyond it waits until this one is in use. |
| Scope | Collab | What is included. |
| Non-goals | Collab | What is deliberately left out. |
| Success measures | Collab | How we will know it worked. |
| Deliverables | Collab | A table of waves: wave, issue, context, needs, who. Then one line `Starts now: ...`, copied from the table, never written as a separate sentence. |
| Dependencies and risks | Collab, optional | What this waits on and what could go wrong. |
| Contracts | **new** | One line per hand-over between two contexts: what crosses, where it is written, the test that pins it. |
| Shared files | **new** | Every file two issues change, with the answer: a seam task, or the order. |
| Release | **new** | The release issue's key, who deploys, and that merged issues are done. |

## Story

Fields: points (5 or less), labels.

| Section | | What goes in it |
| --- | --- | --- |
| Work card | **new**, first | See SKILL.md. |
| User story | Collab | As a ..., I want ..., so that ... |
| Actors | Collab | Who or what takes part. |
| Preconditions | Collab | What must be true before it starts. Each one is also a block on the issue. |
| Main flow | Collab | Numbered steps of the normal path. |
| Alternate flows | Collab, optional | Variations and failures, by step. |
| Acceptance criteria | Collab | Numbered, each written Given / When / Then with concrete values; each edge case is its own criterion. Each one is proven by a test the card names. |
| Out of scope | Collab, optional | What this story deliberately leaves out. |

## Task

Fields: points, labels. A task's card also says its kind: trial, contract, schema, seam, release or machine.

| Section | | What goes in it |
| --- | --- | --- |
| Work card | **new**, first | See SKILL.md, plus `Kind:`. |
| What | Collab | The change or action. |
| Why | Collab | The reason, or the issue it serves. |
| Done when | Collab | How to tell it is finished. |
| Notes | Collab, optional | Anything else worth knowing. |

The kinds, and who does them:

| Kind | What it is | Who |
| --- | --- | --- |
| trial | A small real run that everything else rests on. | A person when it needs their machine or sign-in, else a seat. A seat's trial that needs one thing from a person says `Person-only: no` and `A person's step: ...`. |
| contract | Types, route stubs and the contract tests of a hand-over, merged before either side is built. | A seat. |
| schema | The migration by itself, with the types that go with it. Security review required. | A seat writes it; a person merges and applies it. The card says `Person-only: no` and `A person merges: ...`. |
| seam | Splits a file two issues need, with no change in behaviour. | A seat. |
| release | `Release: <epic title>`. Merged issues add one line each; a person deploys once. Holds the "check after deploy" list and the line `Used by <who is waiting>: not yet`, which that person changes to `yes`. The next slice waits for it. | A person. |
| machine | Machines, clusters, secrets, accounts. | A person. |

## Sub-task

Collab has no template for it, and this flow does not file sub-tasks: the steps of a story are the tests on its card. If one is filed anyway, three rules hold: it is never handed out by itself, it is never the blocker of another issue (block on the parent), and the parent's pull request finishes it.
