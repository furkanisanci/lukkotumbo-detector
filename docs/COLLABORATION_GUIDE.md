# Collaboration guide

The owner grants each teammate access to both private GitHub repositories
separately. Accept both invitations and authenticate Git over HTTPS or SSH
before cloning. This handoff requires no shared credentials.

```powershell
git clone --recurse-submodules https://github.com/furkanisanci/lukkotumbo-detector.git
cd lukkotumbo-detector
git submodule status
.\tools\annotator-desktop\run.ps1 -BuildOnly
.\tools\annotator-desktop\run.ps1 -Demo
```

Source builds use Windows and the .NET 10 SDK. First restore needs NuGet access.
**Demo** creates a generated dataset for practice. For real annotation, use the
[portable release](../tools/annotator-desktop/docs/PORTABLE_RELEASE.md) or run the
built DLL against your own local workspace:

```powershell
$workspace = Join-Path (Get-Location) 'datasets/team-local/my-workspace'
dotnet .\tools\annotator-desktop\.runtime\bin\Annotator.dll --workspace $workspace
```

Each teammate uses a separate writable workspace and one assigned batch per
dataset version. Use a short assigned contributor ID for exports and review.
Place separately supplied folders/ZIPs in the workspace's `datasets/raw/`.
Follow [dataset setup](DATASET_SETUP.md) and the [team annotation guide](TEAM_ANNOTATION_GUIDE.md).
The portable Windows x64 release includes the full app folder and needs no SDK
or Python for manual work. MobileSAM needs the prepared Detector Python/runtime
and verified weights.

## Code changes and submodule updates

Use a feature branch and a pull request in the repository that owns the code.
Main owns Python, data preparation and team docs. The submodule owns C# and
Avalonia. Start by checking status and fetching. When upstream has diverged,
preserve local work and resolve it through review. Use fast-forwards and
explicit staging. Force pushes, hard resets and destructive cleanup are excluded.

The submodule usually has detached HEAD after clone. For development, create a
branch inside it. Merge the Annotator change first, verify its published
commit, then update the parent gitlink on a Detector branch:

```powershell
git -C tools/annotator-desktop status --short
git -C tools/annotator-desktop fetch origin main
git -C tools/annotator-desktop switch --detach origin/main
git add -- tools/annotator-desktop
git diff --cached --submodule=log
```

On receiving the reviewed Detector update run
`git submodule update --init --recursive` from a clean checkout. Preserve
existing local changes before switching the pin. Raw sources, team annotations
and runtime files travel through the agreed private file-transfer channel.
The two approved base model blobs and indexed historical review snapshots are
covered by [repository policy](REPOSITORY_POLICY.md).
