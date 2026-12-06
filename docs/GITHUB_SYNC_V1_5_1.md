# V1.5.1 synchronization and verification

The Detector repository pins Annotator `57d32c8e1d2e6cdf7174ba0973365fcdd3270a9b`.
The Annotator source includes folder/ZIP import, polygon resize, isolated
session recovery and draft autosave. The Detector source includes the
controlled import adapter and its tests, and MobileSAM accepts images from
controlled local imports. Both repositories use private `main` branches.

## Verification

| Suite | Passed |
|---|---:|
| Python | 124 |
| C# Core, including two local read-only data integrations | 79 |
| Avalonia V1.1, V1.2, V1.3, V1.4 and V1.5 | 28 / 30 / 36 / 46 / 51 |
| Avalonia V1.5.1 autosave | 36 |
| Frozen MobileSAM pilot UI | 65 |
| C# → Python → MobileSAM bridge, one existing sample | 1 |

The 496 checks count distinct cases, including Farzad ZIP import on an isolated
fixture. The Python suite has three deliberate duplicate-ZIP fixture warnings.
The first V1.5.1 rerun reproduced a window-closure failure. The closing event now
posts the final close to the dispatcher after a successful save. The regression
passed with the committed code. The Windows startup and close smoke test used
the actual extracted EXE and its default standalone workspace. The six UI suites
in the EXE use routed Avalonia events. Physical user acceptance on a teammate's
machine and on representative road imagery remains pending.

The ten-record pilot manifest validates with 3 polygons and 10 detection
prompts. The three original archives and both approved model files match their
registered SHA256 values. Full-dataset MobileSAM inference and YOLO training
were outside this delivery.

## Package and publication boundaries

The Windows x64 team ZIP contains the full app directory, a file manifest,
build metadata and third-party notices. Its SHA256 is
`0fa16a8c3c3f26482afd0ea6ffd235b193e971b429c6b2b43f9379736065cd61`.
See [Annotator V1.5.1 releases](https://github.com/furkanisanci/lukkotumbo-annotator/releases/tag/v1.5.1)
and the [portable release guide](../tools/annotator-desktop/docs/PORTABLE_RELEASE.md).

Source publication includes reviewed text source, configuration, tests and docs.
Datasets and archives, annotation revisions and workspace settings, logs,
build/caches, machine-specific reports and unapproved binaries remain local.
The original legacy report generator stays local with the reports and runtime
evidence it references. Previously approved model assets and indexed portable
review metadata follow [repository policy](REPOSITORY_POLICY.md).
