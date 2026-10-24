# Workspace support

`maintenance/package_benchmark.py` builds a reproducibility package without
local tools, runs, archived/deleted cases, machine configuration or caches.
`maintenance/verify_workspace.py` verifies this migration's immutable input
hashes, including project algorithm, ELF, ground truth, references, evidence,
LaTeX source/template and DOCX inputs. It distinguishes intentional adapter
changes from preserved files.

`legacy/reorganize_workspace.py` is the prior completed one-time migration;
do not run it against the new structure. `legacy-tools/Run-Audit.ps1` audits a
separate old Java repository supplied via `-LegacyRoot`; its outputs now use
`benchmark/runs/`. This external audit was not rerun as part of the Python
benchmark migration; Java probe sources were preserved.

`ownership-migration.json` records the 14 source/destination mappings and hashes
captured before the current migration. Large dependencies stay in `.local/`,
historical archives in root `archive/`, historical runs in root `runs/`, and
historical reports/packages in root `output/`.
