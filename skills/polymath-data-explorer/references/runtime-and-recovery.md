# Runtime, scratch and recovery

Locate the actual skill resources using the host's resource listing and runtime directory. Retry relevant exact filenames/directory resolution before concluding unavailable; do not search unrelated enterprise storage or treat a shallow shell search as exhaustive. Use real enabled Python execution; runpy/argv is an alternative to a shell, not a callable external agent.

Probe packages with explore_data.py --probe. CSV/numeric statistics do not require pandas or NumPy. xlsx needs openpyxl; charts need matplotlib. These dependencies cannot be installed by the skill. Do not invent success if unavailable. Keep the unaffected support and disclose which checks did not run.

Own the request scratch directory. Put request/evidence/plot specs there. Do not write into the skill package or overwrite user uploads. Outputs use same-directory no-clobber publication (Windows rename or POSIX hard link); failure leaves existing output untouched. A rendering sidecar failure may leave a PNG for inspection but is not a complete published chart result. Never purge shared folders or repair evidence hashes to force a stale result through.

CLI exit 0 = scoped computation/probe/render completed; exit 2 = rejected or failed, with JSON stderr. Classify exact error (discovery, dependency, input/parse, filesystem, computation, resource or rendering), retry only a justified recoverable operation, and report the actual scope. Generic fatal host failures are failures, not valid empty reports. Do not copy/paste a sample result as actual telemetry.

Package limits are engineering boundaries; an oversized dataset can be narrowed explicitly, not silently sampled. Full-data evidence must not be replaced by a snapshot masquerading as full coverage. The source's bytes, sheet, request and parameters bind evidence and plot. Changed source/revised filter means rerun.

Inspect rendered output when accessible and record actual review separately. A missing Thai glyph/font requires an available-font choice or an explicit rendering limitation. No screenshot/visual check is implied by a successful matplotlib return.

EDA can use temporary files and relevant analytical figures. This does not authorize report/Word production, external publication, new connector access or persistent monitoring. Keep private rows and identifiers out of public queries and avoid raw-row dumps. Current explicit user requests decide further work.
