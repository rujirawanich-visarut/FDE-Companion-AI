# Data and evidence contract 1.0.0

The supplied JSON is configuration, not arbitrary code. Unknown fields/operators reject. No expression evaluation, joins, automatic cleanup or implicit sampling.

## Request

Required: `schema_version: "1.0.0"`, `operation: "profile"` or `"analyze"`, `file` (actual accessible path).

Optional fields:

| Field | Meaning |
|---|---|
| sheet | Exact xlsx sheet name; required when more than one sheet exists |
| encoding | CSV/TSV only: utf-8-sig (default), utf-8, cp874 or cp1252 |
| delimiter | One character; default comma for csv or tab for tsv |
| types | Column ID → number/string. Inference retains leading zeros and ID/code-like labels as strings |
| missing_tokens | Exact strings; default only empty string. No invisible broad NA mapping |
| columns | Unique column IDs to summarize; default all. Full shape/type overview remains available |
| filters | Array of `{column,op,value}`; AND clauses; eq/ne/lt/le/gt/ge/in/is_missing. Values must match column types. Missing values match only explicit is_missing |
| pairs | Explicit `{x,y,method}` records, method pearson/spearman; no all-pairs default |
| group_by | Column IDs for subgroup summaries, retaining missing grouping keys |
| time | `{column,values,group_by,window,format}`; values = numeric IDs; window = observation count; format = iso8601 default or explicit strptime format |
| units | Column ID → known supplied unit. No unit inference from magnitude |
| specs | Numeric ID → `{lsl,usl,unit,provenance}`; finite increasing bounds, known matching unit, supplied provenance. Observed counts only |
| limits | Lower positive limits from the engineering budgets; unsupported/bigger limits reject |

Column IDs c1, c2, etc. refer to positions and preserve raw labels even if duplicate or blank. Explicit numeric coercion counts invalid/nonfinite values as excluded numeric observations without deleting source rows. A string NA remains a category unless declared missing. Numbers use a strict dot-decimal syntax; locale commas need explicit preparation or a different data source, not guessed conversion. No auto-date detection.

profile and analyze accept the same scoped fields: profile supplies the initial overview and analyze supports a narrower follow-up. Metric behavior is identical; the operation is recorded for reproducibility.

CSV/TSV is processed with a standard-library kernel and strict row widths. xlsx uses openpyxl read-only cached values, never recalculates formulas, retains empty caches as missing, never executes macros. xls/encrypted files are unsupported. Multi-sheet ambiguity returns sheet names. All sheets/rows are not automatically combined.

## Statistics and evidence

Numeric summaries use finite observations, sample standard deviation (ddof=1), median and linear quantiles at position `(n-1)*q`. Single observations have null sample std. Empty numeric columns return null metrics with undefined status/reason. Pearson/Spearman use pairwise complete rows with n/exclusions; ties use average ranks. Constant/fewer-than-two pairs return null with a reason. No significance/p-values, uncertainty intervals or causal estimates are implemented.

The evidence includes schema/engine version, source filename/hash/sheet, request hash, content-derived run ID, full/used/filter-excluded counts, raw-label mapping, per-column missing/type exclusions, exact methods, units, categorical remainders and warnings. All results apply to this supplied scope. Summaries and pairs have finding IDs; source/request binding applies to all sections including groups/time/spec counts. Hashes identify bytes, not trustworthy authorship. No JSON NaN/Infinity is allowed.

`evidence_sha256` hashes the canonical evidence before that field is added. Plotting recomputes the entire evidence, including the binding; source/request/sheet/filter changes or edited evidence reject. A checksum is not semantic verification or tamper-proof authentication.

Time requests parse ISO or explicit format, reject invalid and mixed naive/aware timestamps, sort within explicit entity groups and retain duplicate timestamps. Missing numeric observations remain gaps; rolling means use available observations inside the stated row window. There is no pooled entity inference or stationarity/seasonality certification. Group/source indices preserve tie order. Interval range and irregularity expose observed spacing, not an inferred schedule guarantee.

## Engineering budgets

Defaults: source 20,000,000 bytes; 100,000 rows; 100 columns; 200 explicitly requested pairs; 50 reported categories per string column (with remainder); 100 groups; 5,000 time points; 20,000 numerical plot points; 8,000,000 serialized evidence bytes. Expanded xlsx archive ≤4× source-byte budget. Bar plots require ≤30 categories. These are conservative implementation budgets, not benchmark/statistical guarantees. Limits may only be lowered. Narrow an oversized request explicitly; no hidden sampling or partial full-data-success claim.

CSV byte/shape checks precede expensive computations. Runtime memory/time depend on dimensions and selected operations; stop on host resource limits and keep the source. Category truncation limits report output only; all counts are computed. No cleaned-data export is implemented in v1.0.0; formula-like cells therefore remain inert strings.

## Plot request

Required `kind`: histogram/box/bar/scatter/line. Use x (histogram/box/bar/scatter), y (scatter/line), optional title, bins (histogram 1–100), font (installed family) and group_index (line; required if multiple time groups). A line requires time analysis and y in its declared values. Existing PNG/sidecar names reject; output is never silently replaced. Sidecar binds source, evidence, plot spec/hash and image hash. Its visual-review status remains not_performed until a separate human/agent actually inspects the image.
