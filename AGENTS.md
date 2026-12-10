<!-- laaw:begin -->
## Workflow

This project uses LAAW. Before doing any task work, read
`.laaw/workflow/workflow.md` and follow it. For planning, implementation, and
context propagation, use the `plan-task`, `implement-task`, and
`propagate-context` skills.

## Tool Usage Transparency

Before executing a tool call, briefly explain:

- **Reason:** Why the tool is necessary.
- **Action:** What the tool will do.
- **Expected outcome:** What information or result you expect, if predictable.

After executing a tool call, briefly explain:

- **Result:** What the tool returned and what it means.
- **Evaluation:** Whether the result matched expectations.
- **Issues:** Any errors, unexpected behavior, or limitations.

### Guidelines

- Keep explanations concise and factual. Prefer 1–3 sentences.
- Do not narrate obvious or trivial operations.
- For multiple related tool calls, a single explanation may cover the entire batch.
- Do not invent expected outcomes when they are uncertain.
- If a tool fails or returns unexpected results, explain the issue before deciding how to proceed.
- Use tool results to determine the next action rather than blindly following the original plan.
- Avoid repeating information already communicated.

### Bash command readability

- One command per line, so each step is legible in an approval prompt.
- Chain with the operator at the END of the line, next command on the following line. No backslash needed.
- Never start a line with `&&`, `||`, or `|` — that is a syntax error, not just bad style.
- Use `\` only to split one command's own arguments across lines.
- Never pack unrelated commands onto one line with `;`.

Good:

```
laaw task status 26-12-10-1905 planning &&
laaw doctor
```

Not — one unreadable line, and not with the operator leading:

```
laaw task status 26-12-10-1905 planning && laaw doctor

laaw task status 26-12-10-1905 planning
&& laaw doctor
```

<!-- laaw:end -->
