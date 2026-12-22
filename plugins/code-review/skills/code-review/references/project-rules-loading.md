# Loading the project's rules

Step 4a runs this procedure and writes one file, `{work_dir}/rules.md`. Every agent that judges
conventions reads that file, and Step 6 checks findings against it.

The project usually documents its standards already. A review goes wrong when it stops at the first
file and never reaches them.

## 1. Collect the instruction files

For each changed file, look for `CLAUDE.md` and `AGENTS.md` in its directory **and in every parent
directory up to the repository root**. Also collect `.claude/rules/**/*.md`. If such a file has a
`paths` filter, keep it only when a changed file matches.

List the candidates in one call:

```bash
git ls-tree -r --name-only {source_ref} | grep -E '(^|/)(CLAUDE|AGENTS)\.md$|^\.claude/rules/.*\.md$'
```

Read each one with `git show {source_ref}:<path>`, never from the working copy: on a stacked PR the
working copy can hold different rules. In local mode, read the working tree.

## 2. Follow the imports

A line such as `@docs/standards.md` imports another file. Resolve the path from the directory of the
file that contains it, and follow imports inside imported files, up to 5 levels. Read each file once.
Ignore an `@` inside a code span or code block, and an `@name` that is not a file.

Follow a plain link or path too when the text makes the target mandatory ("follow the rules in …").

## 3. Find the enforcing configs

List every tool config that turns a rule into a check: architecture tests, static analysis, linters,
dependency boundaries. Take them from the paths the rules name and from the CI workflows. Include a
project-wide config when it covers a changed file, even if no rule names it.

For each one, record its path, the paths it covers, and its **baseline** or ignore list, if it has one.
Do not copy these files into `rules.md`: they can be thousands of lines long. Agents open them on demand.

## 4. Write the file

```markdown
# Project rules

## Rule files
### <path> (applies to: <directory>)
<content, verbatim, inside a `~~~~` fence so its own headings do not mix with these>

## Enforcing configs
- <path>: checks <what>, covers <paths>, baseline: <path or none>

## Not loaded
- <path>: <reason>
```

- An imported file applies to the directory of the file that imports it.
- Copy the rules **verbatim**. A summary loses the exception that decides a finding.
- When two rules conflict, the one nearest to the changed file wins.
- List every import that did not resolve under `Not loaded`, and report it as an obstacle, which
  Step 6 collects for the preview. A missing rule file that nobody reports looks the same as a
  project without rules.
- With no rule files and no configs, write "No project rules found".
