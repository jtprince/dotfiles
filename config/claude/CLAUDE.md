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
   (`**D27. What should the analyte handoff carry?**`). Directly under it come the context,
   background and motivation for that decision only. Do not put shared findings in a block above
   several decisions.
2. Every option has a lettered id (`D27a`, `D27b`), a short label, a numeric confidence for
   choosing it (0 to 1, summing to about 1 across the options), and its pros and cons.
3. Never give a bare one-line recommendation. The highest confidence is the recommendation. One
   line after the options may say how options combine.
4. Define any repository-internal term the first time it appears.
5. If a measurement would settle the question, measure first instead of asking me to arbitrate.
6. Keep each decision id unique within a session, and renumber an agent's colliding ids.
7. Tell agents to return their decisions in this same format.

```
**D27. What should the analyte handoff carry?**
<context, background and motivation for this decision>
- **D27a. Keep `area`, as now (0.20).**
  - Pros: ...
  - Cons: ...
- **D27b. Test building `quant` from the windowed `intensity` (0.50).**
  - Pros: ...
  - Cons: ...

D27a and D27b ... (optional line on how options combine)
```

## Git write policy

Do not run `git commit`, `git push`, or outward publishing (`gh pr create`, `gh pr merge`,
`gh release create`) unless the user has approved that specific action, for example in an
approved plan step that names it or a direct instruction ("commit this", "push it", "open the
PR"). General approval to work on a task is not approval to commit or push. The reason is that
these actions are hard to undo or visible to others.

- Staging explicit paths, `git diff`, `git status`, `git log`, branching, and reading
  history are fine without asking.
- When the work is ready, propose the commit, push, or PR as an explicit step and let the
  user decide.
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
