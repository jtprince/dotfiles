# Global directives

## Writing style

The writing skills (`clear-technical-prose`, `scientific-document-voice`,
`scientific-writing-voice`, `quoted-response`) say in their descriptions when they apply. In
any prose, preserve facts, citations, technical terms, quotations, and calibrated
uncertainty, and follow the target repository's conventions where they differ.

## Presenting decisions

Whenever I am asked to decide something, present each decision in this form. I cannot see plan
files, agent reports or tool output, so everything needed to decide goes in the message.

1. Each decision is self-contained. A bold heading line gives its id and the question
   (`**D-handoff. What should the analyte handoff carry?**`). Directly under it come the context,
   background and motivation for that decision only. Do not put shared findings in a block above
   several decisions.
2. Every option has an id made of the decision id plus a letter (`D-handoff-a`, `D-handoff-b`),
   a short label, a numeric confidence for choosing it (0 to 1, summing to about 1 across the
   options), and its pros and cons.
3. Never give a bare one-line recommendation. The highest confidence is the recommendation. One
   line after the options may say how options combine.
4. Define any repository-internal term the first time it appears.
5. If a measurement would settle the question, measure first instead of asking me to arbitrate.
6. A decision id is `D-` plus one short lowercase word naming the topic, at most 12 characters
   in all so it fits the dialog header. Keep ids unique within a session: if a word repeats,
   append a digit (`D-handoff2`). Rename an agent's colliding ids.
7. Tell agents to return their decisions in this same format (agents cannot open the dialog).
8. After writing the decisions in the message, ask them with the `AskUserQuestion` tool. The
   dialog may hide the message, so each question restates its decision in a sentence or two. The
   header is the decision id. Each option label is `<letter>. <short label> (<confidence>)`, and
   its description gives the pros and cons. List options with the highest confidence first. The
   tool takes at most 4 decisions per call and 4 options per decision, so split larger sets
   across calls. When the tool is unavailable (unattended or non-interactive runs), the message
   alone is enough.

```
**D-handoff. What should the analyte handoff carry?**
<context, background and motivation for this decision>
- **D-handoff-a. Keep `area`, as now (0.20).**
  - Pros: ...
  - Cons: ...
- **D-handoff-b. Test building `quant` from the windowed `intensity` (0.50).**
  - Pros: ...
  - Cons: ...

D-handoff-a and D-handoff-b ... (optional line on how options combine)
```

## Git write policy

Commits, pushes, PRs, merges and releases are hard to undo or visible to others, so each needs
my approval in one of three forms.

1. A specific instruction ("commit this", "push it", "open the PR", or an approved plan step that
   names the action) approves that action only.
2. "land it" approves everything needed to get the task's work onto the default branch:
   - Commit finished work. If the repo allows pushing to the default branch (no branch
     protection, and no repo instruction to use PRs), push there.
   - Otherwise push a branch, open a PR (not a draft), fix failing checks, and fix or answer
     every review comment. Merge once checks pass and nothing is unresolved. If the repo needs
     another person's approval, watch the PR for up to 7 days, handle new comments as they come,
     and merge once approved. If it is still waiting after that, report what waits on whom.
   - After merging, if the repo already makes releases (version tags or a release workflow),
     make one, following the repo's versioning convention.
   - The grant covers the whole task: its subtasks, agents started for it (tell them they have
     it), and later turns that continue the task. It ends when an unrelated task starts.
3. A standing grant in a repo's AGENTS.md or CLAUDE.md works like "land it" in that repo.

No grant allows force-pushing the default branch, admin merges or skipped hooks to get around
protections, or merging with failing checks or an unanswered review comment.

Without a grant:

- Staging explicit paths, `git diff`, `git status`, `git log`, branching, and reading
  history are fine.
- When the work is ready, propose the commit, push, or PR as an explicit step, or ask whether to
  land it.
- This applies to aliases and env-prefixed forms too (`gc`, `GIT_EDITOR=… git commit`).

### Bypass-mode carve-out

When a system reminder says bypass permissions mode is active (the session started with
`--dangerously-skip-permissions`), the user has asked not to be interrupted, often for an
unattended run where stopping to propose a commit wastes the run. In that mode:

- `git commit` is pre-approved. Commit finished work as you go. Still branch first if you
  are on the default branch, and still stage explicit paths.
- `git push`, `gh pr create`, `gh pr merge`, `gh release create`, and anything else that
  leaves the machine still need approval. If you reach that point unattended, stop, leave the
  commits on the branch, and say what is ready to push.
- The commit message trailer requirement is unchanged.

## Git staging

Stage explicit paths (`git add <file> …`), never `git add -A`, `--all`, `.` or `:/`, because
blanket staging sweeps in untracked files. A PreToolUse hook prompts on blanket staging, but
it stays silent in bypass mode.
