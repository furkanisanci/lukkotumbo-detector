# Collaboration Workflow

Both GitHub repositories are PRIVATE. Each developer needs access to main and annotator separately; the second username has not been supplied and no invitation was sent.

```powershell
git clone --recurse-submodules https://github.com/furkanisanci/lukkotumbo-detector.git
cd lukkotumbo-detector
git submodule update --init --recursive
# Optional if installed; this version has zero LFS objects:
git lfs pull
.\.isolation\portable\create_environment.ps1
.\scripts\verify_models.ps1
.\tools\annotator-desktop\run.ps1 -BuildOnly
.\tools\annotator-desktop\run.ps1 -Tests
.\tools\annotator-desktop\run.ps1 -UiTests
```

Get datasets manually and follow DATASET_SETUP.md. Clone supplies code, approved model/checkpoints and small portable review JSON, not dataset images/ZIPs. Synthetic Core/UI tests work without datasets. Actual annotation/SAM and integration tests require main's manually prepared workspace. The portable environment installer refuses an existing .venv and does not change drivers or reinstall a working environment. .NET SDK 10 is a separate prerequisite.

## Feature branches / PRs

Main is stable. Check root/remote/status before work, fetch, then create your own feature/<topic> branch. Python/data-preparation/docs changes go to main; C# editor/workflow changes go to annotator. Open a PR for review. Commit an explicit allowlist after test/security checks. No force push, reset --hard, clean or history rewrite.

The submodule normally has detached HEAD. For editor work, create a branch INSIDE that repository before committing; push its branch and merge its PR first. After annotator main is updated, update the pin from a main-project feature branch with a clean submodule:

```powershell
git -C tools/annotator-desktop status --short
git -C tools/annotator-desktop fetch origin
git -C tools/annotator-desktop switch main
# If local main does not exist, use switch --track origin/main instead.
git -C tools/annotator-desktop pull --ff-only origin main
git add tools/annotator-desktop
git diff --cached --submodule=log
```

Commit/review the main project's SHA update. Do not stage a second copy of C# sources. On another computer, pull main and run submodule update --init --recursive to obtain the exact reviewed pin. Do not blindly pull inside a detached/dirty submodule. If remote diverges, stop and resolve with fetch/PR; never force overwrite another developer.

## Annotation / model conflicts

Assign different source identities and similarity families to developers. Current numeric revision names may collide across machines. Preserve BOTH versions/commits, compare geometry and human/technical provenance, and create a new advancing resolution revision after explicit human review. Never automatic JSON merge or silent last-write-wins. Draft is not approval; quarantine cannot be cleared by merging.

Dataset images/ZIPs stay outside Git; transfer unchanged sources separately with checksums. Model binaries are normal Git in this revision and cannot be meaningfully merged. Any future LFS use requires separate quota review; spending authorization is zero. Approved weights have exact path/hash checks. No dataset, credentials, cache or private machine report is included just to resolve a merge.

Setup/build commands are root-relative; manifests use main-workspace-relative paths. Annotator source, caches and output do not depend on an old checkout or another user's Windows profile. Its docs/MAIN_PROJECT_INTEGRATION.md defines the local SAM job contract.
