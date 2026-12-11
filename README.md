# MISRA C:2012 Static-Analysis Pipeline Demo

A small C HTTP server used to demonstrate how **cppcheck**, its MISRA C:2012 addon, CMake, Python, and GitHub Actions can be combined into a repeatable static-analysis workflow.

This is an educational project. The source intentionally includes examples of coding-rule violations so the analyzer has findings to report. It is **not** a certified MISRA compliance tool, a safety case, or evidence that the sample server is suitable for production or safety-critical use.

## What the pipeline does

1. Configures and builds the C project with CMake.
2. Runs cppcheck with the MISRA C:2012 addon against the source directory.
3. Writes the analyzer's XML output and a readable MISRA summary.
4. Generates an HTML report from the XML.
5. Uploads the reports as a GitHub Actions artifact.
6. Fails the quality gate when MISRA findings are present or a pipeline stage fails.

The sample deliberately contains MISRA findings, so a red quality-gate result is expected until those examples are corrected or explicitly excluded for a documented reason.

## Workflow

```mermaid
flowchart TD
    A[Push, pull request, or manual run] --> B[Configure with CMake]
    B --> C[Compile C application]
    C --> D[cppcheck + MISRA C:2012 addon]
    D --> E[Write XML and text reports]
    E --> F[Generate HTML report]
    F --> G[Upload report artifact]
    G --> H{Any MISRA findings or stage failure?}
    H -->|Yes| I[Fail quality gate]
    H -->|No| J[Pass quality gate]
```

## Repository layout

```text
.
├── .github/workflows/misra_ci.yml
├── include/                  # Public headers
├── src/                      # Sample C HTTP server
├── scripts/
│   ├── run_misra_check.py     # Runs cppcheck and enforces the MISRA gate
│   ├── generate_report.py     # Builds the HTML report from cppcheck XML
│   └── local_test.sh          # Local build and analysis helper
├── CMakeLists.txt
└── README.md
```

Additional email-report experiments and command references are retained in the repository, but email delivery is not required for the CI quality gate.

## Prerequisites

- CMake 3.16 or newer
- GCC or Clang
- cppcheck with the MISRA addon available
- Python 3

On Ubuntu/Debian:

```bash
sudo apt-get update
sudo apt-get install --yes build-essential cmake cppcheck python3
```

Check that the analyzer is installed:

```bash
cppcheck --version
cppcheck --addon=misra --help
```

The MISRA addon is distributed with cppcheck packages in many distributions. If your package separates addon files, install the matching cppcheck addon package and ensure cppcheck can locate `misra.py` and its rule-text data.

## Run locally

Configure and build:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build --parallel
```

Run the MISRA analysis:

```bash
cmake --build build --target misra_check
```

The target writes:

| File | Contents |
|---|---|
| `build/cppcheck_output.xml` | Full cppcheck XML output |
| `build/misra_report.txt` | Readable summary of MISRA findings |

The target returns a non-zero exit status when MISRA findings are detected. This is intentional for the demonstration source.

Generate the HTML report:

```bash
python3 scripts/generate_report.py
```

The HTML report and JSON summary are written to `build/misra_report.html` and `build/report_summary.json`.

Alternatively, run the local helper:

```bash
bash scripts/local_test.sh
```

The helper preserves the reports and returns the MISRA quality-gate status.

## GitHub Actions

The workflow runs on:

- Pushes to `main` and `develop`
- Pull requests targeting `main`
- Manual dispatch

It installs the build and analysis tools, builds the project, runs the same CMake `misra_check` target used locally, generates the HTML report, and uploads the reports as the `misra-analysis-report` artifact.

The analysis step is allowed to complete far enough to upload its reports even when findings are present. A final quality-gate step then marks the workflow as failed. This keeps the CI result honest without losing diagnostic output.

## How findings are classified

The analysis helper identifies MISRA findings by their cppcheck diagnostic IDs (for example, IDs containing `misra-c2012`). It reports the file, line, severity, rule ID, and message for each finding. General cppcheck diagnostics remain available in the XML report.

A clean run means that this configured analyzer invocation did not report MISRA findings. It does **not** prove full MISRA compliance: tool coverage, configuration, compiler behavior, deviations, project-specific rules, and independent review still matter.

## Scope and limitations

- The sample intentionally includes unsafe code patterns to demonstrate detection. Do not execute the intentionally unsafe demonstration functions.
- The webserver uses POSIX APIs and is a host-side example, not portable embedded firmware.
- cppcheck is one static-analysis tool; it does not replace compiler diagnostics, testing, code review, requirements traceability, or a qualified compliance process.
- The repository's CMake build uses C99. A real embedded project should use its actual compiler, target options, headers, and configuration.
- MISRA rule interpretation and permitted deviations must be reviewed against the applicable MISRA publication and project policy.

## Next improvements

- Add a known-clean sample target and tests for the report parser.
- Pin and record the cppcheck version used in CI.
- Add a project-specific MISRA deviation/suppression review process.
- Run the analysis with the actual target compiler configuration for a real embedded codebase.
