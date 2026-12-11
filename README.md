# Test Case Migration Toolkit

A configurable Python script that migrates test cases from a legacy tool's CSV export into a structured import file for a new tool, **without silently losing or mangling anything**. It cleans messy text, maps priorities and types, rebuilds the folder structure, rejects unusable rows with a reason, and then independently verifies that every source row is accounted for.

> Everything here is synthetic. The sample export is invented (a fictional booking app), and the legacy and target tools are deliberately generic. The column names, mapping rules and output shape are configuration, not a claim about any particular vendor's real export or import format. To use this with real tools you would adapt `config/mapping.json` and the output writer to their documented formats.

## Why migrations go wrong

Legacy exports are messy: HTML fragments and entities in steps, priorities like "Highest" that the new tool does not have, folder paths typed three different ways, steps and expected results that do not line up, duplicate IDs, rows with no steps. The usual failures are quiet ones, such as a test that arrives with its expected results shifted by one step, or a row that simply vanishes. This toolkit is built around making those failures loud.

## What it does

```
legacy_export.csv ──> read ──> clean text ──> map fields ──> validate ──> migrated_test_cases.json
                                                   │                  └─> rejects.csv (with reasons)
                                                   └─> migration_report.md ──> verify (re-reads the written files)
```

| Step | Behaviour |
|---|---|
| Clean | Strips HTML tags and entities, non-breaking spaces and zero-width characters; keeps line breaks and accents |
| Steps | Splits numbered lists into steps; pairs expected results to steps; wrapped lines are joined to the right step |
| Mapping | Priority and type via a config table (case-insensitive); unmapped values get a default **and a warning** |
| Folders | `Booking > Seat selection`, `Booking/Seat selection` and `Booking \ Seat selection` become one folder; IDs are deterministic |
| Rejects | No ID, no title, no steps or a duplicate ID: the row is written to `rejects.csv` with its original data and the reason |
| Warnings | Row migrated but worth a look (truncated title, mismatched step/expected counts, unmapped values, duplicate names) |
| Verify | Re-reads the written files and checks that nothing was lost, duplicated or invented |

### Design choices

- **Never drop text.** If a test has more expected results than steps, the extras are merged into the last step and flagged, not discarded.
- **Reject, don't guess.** A row without an ID or steps is not migrated with invented values; it goes to `rejects.csv` so it can be fixed at the source and re-run.
- **Every decision is visible.** Defaults and fallbacks always produce a warning with a row number, so a reviewer sees what was assumed.
- **Verification is separate from migration.** `verify` reads the files on disk, recounts the source, recomputes step counts independently of the mapper's output, and checks IDs, folders and mapped values. Tests deliberately corrupt the output to prove it catches lost cases, lost steps, duplicates, bad folders and unmapped values.
- **Re-runnable.** The same input and config always give the same output, so a corrected source file can simply be migrated again.
- **Dry run.** `--dry-run` produces the full report without writing anything.

## Quick start

```bash
git clone https://github.com/Mrunmayee1/test-case-migration-toolkit.git
cd test-case-migration-toolkit
pip install -r requirements-dev.txt        # only needed for the tests; the tool uses the standard library

# See what would happen, write nothing
python -m testmigrate migrate --input sample_data/legacy_export.csv --dry-run

# Migrate, then verify automatically
python -m testmigrate migrate --input sample_data/legacy_export.csv --out out

# Re-verify the written files at any time
python -m testmigrate verify --input sample_data/legacy_export.csv --out out

# Fail the run (exit 1) if any row was rejected, useful in a pipeline
python -m testmigrate migrate --input sample_data/legacy_export.csv --strict
```

Exit codes: `0` success, `1` verification failed (or rejected rows with `--strict`), `2` the input or config could not be read.

## Sample result

The sample export has 22 rows with planted problems. The full output is in [`examples/`](examples/).

- **18 migrated** (42 steps, 8 folders), **4 rejected**: missing title, missing ID, no steps, duplicate ID
- **12 warnings** on 11 rows, for example `Highest` is not a known priority (defaulted to medium), a 138-character title truncated to 100, and one test whose 3 expected results were merged onto its 2 steps
- Verification: every source row accounted for, counts reconcile, step counts match

## Adapting it

Edit [`config/mapping.json`](config/mapping.json):

- `columns`: which CSV column holds each field
- `priority_map`, `type_map`: legacy value to target value
- `folder_separators`, `max_title_length`, `require_steps`, defaults

The output shape (`folders` plus `test_cases` with `external_key`, `steps`, `refs`, `custom`) lives in `testmigrate/pipeline.py` and `testmigrate/output.py`. The `external_key` keeps the legacy ID on every migrated test so results can be traced back.

## Tests

```bash
python -m pytest -q
```

39 tests cover text cleaning, step parsing and pairing, folder normalisation, every warning and rejection code, duplicate handling, determinism, Unicode, the verifier against tampered output, and the CLI (dry run, strict mode, exit codes). CI runs them on every push.

## Limitations

- Input is a single CSV. Attachments, linked requirements, execution history and rich formatting are not migrated.
- Steps and expected results are expected as numbered lists or one item per line. Other layouts need a different parser.
- The output is a generic JSON structure. Importing into a real tool needs an adapter for that tool's documented format, which this repository does not include.
- Verification proves the output matches the source under the configured rules. It cannot prove the mapping rules themselves are right for your tools, so run a small pilot batch and review the warnings first.

## License

MIT
