# Reusable isolation tools

These files contain no local usernames, absolute checkout paths, or references to
other projects. Historical migration scripts, snapshots, installed guards and local
policy files remain private and are not part of the repository.

Run `./.isolation/portable/create_environment.ps1` from a **new clone** on Windows.
It refuses an existing `.venv`. The installer uses a project-local interpreter,
cache and temp directory, copy-based package installation, pinned dependencies,
and an offline startup guard. It downloads Python/packages, not datasets/models.
It does not change the guard in an existing environment.

The startup guard permits legitimate system reads, confines Python writes to the
project, protects files listed in local `.isolation/preserved-files.json`, rejects
filesystem links, and permits only exact Windows NUL names for open events.
Optional `.isolation/protected-roots.json` is a private JSON list of additional
absolute locations whose reads and writes must be denied. Never commit this file.

This is not an operating-system sandbox. Native libraries, Node.js and PowerShell
can perform I/O not covered by Python audit hooks. Keep all commands in this
independent root and pass explicit model/data/output paths. Do not reuse a sibling
project, its interpreter, checkpoints, configuration, caches or dataset paths.

Installer syntax and guard policy are checked locally. A second clean dependency
installation has not been executed as part of repository initialization.
