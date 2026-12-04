# Lab: Local Repository Secret-Hygiene Review

## Objective

Practice a repeatable, read-only review for common secret-like patterns before a
change is committed. The exercise uses a local disposable sample directory and
does not contact remote systems.

## Scope and safety

- Use a repository or sample directory you own or are authorized to review.
- Do not create, paste, or commit real credentials for this exercise.
- Use clearly fake placeholders only.
- The scanner reports file, line, and rule identifiers; it deliberately does
  not print matched values.
- The scanner is heuristic. A clean result is not proof that no secrets exist.

## Prerequisites

- Python 3.10 or newer
- A local clone of this repository

## Procedure

From the repository root, run the unit tests:

```bash
python3 -m unittest discover -s tools/tests -v
```

Scan the repository working tree:

```bash
python3 tools/repo_hygiene.py .
```

A non-zero exit status means one or more potential matches need manual review.
Do not automatically delete or rewrite files based on a match.

For a safe positive test, create a temporary sample outside the repository:

```bash
sample_dir="$(mktemp -d)"
printf '%s\n' 'API_TOKEN=placeholder_value_not_a_real_credential' > "$sample_dir/sample.env"
python3 tools/repo_hygiene.py "$sample_dir"
rm -rf "$sample_dir"
```

The expected result is a finding for the sample file, with the value redacted.
The sample is temporary and must never contain a real credential.

## Review and response

For each finding:

1. Open the referenced file locally without copying the value into reports or chat.
2. Decide whether it is a real credential, a test fixture, or a false positive.
3. If a real credential was exposed, revoke or rotate it through its provider.
4. Remove it from the current working tree and address repository history exposure
   using the organization's approved incident process.
5. Re-run the scanner and review the diff before committing.

## Limitations

The utility checks a small set of common patterns in supported text files. It
does not inspect Git history, ignored-file rules, binary formats, archives,
remote repositories, or every credential format. It skips common generated
directories and files larger than 1 MiB. Use dedicated secret-scanning controls
as an additional layer.

## Cleanup

Remove the temporary sample directory. No system configuration or production
data should be changed during this lab.
