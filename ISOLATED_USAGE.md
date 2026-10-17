# Independent runtime usage

Use this checkout's root as the working directory. Never use a sibling project or its historical copy as a runtime, cache, dataset or checkpoint dependency.

For an existing environment, keep its installed sitecustomize.py enabled. Do not reinstall the environment to update documentation or initialize Git. For a new checkout, use .isolation/portable/create_environment.ps1; it refuses an existing .venv. Package versions are in requirements.lock.txt. Reusable policy and setup details are in .isolation/portable/README.md.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp .runtime/test-tmp-fresh-name
.\.venv\Scripts\python.exe -B .isolation/portable/check_lock.py
.\.runtime\uv\uv.exe --offline pip check --python .venv/Scripts/python.exe
```

Use a new, nonexistent name for every output directory, log and pytest basetemp. Historical verifiers use fixed names and are not idempotent. Do not replay them against existing outputs. Runtime checks that deliberately invoke the training guard must stop before training starts.

The startup guard routes temporary files, configuration and caches into .runtime. It permits legitimate system queries and exact Windows NUL access, confines Python writes to the checkout, protects configured preserved files and rejects links. Private local policies and migration records stay ignored. The guard is not an OS sandbox; native libraries, PowerShell and Node.js require the same independent-root discipline.

Use explicit local model/data/output paths. Never resume from historical args.yaml, data.resolved.yaml or checkpoint metadata. A fresh clone does not contain local assets. Obtain weights and dataset exports explicitly as documented in README.md; ordinary runtime Python stays offline.

Generated galleries require local dataset imports and are not part of the repository. Human review remains mandatory. No dataset download, training, deletion or changes to another project are implied by repository initialization.