param([switch]$DownloadMissing)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$manifest=Get-Content -LiteralPath (Join-Path $projectRoot 'configs/model_assets.json') -Raw | ConvertFrom-Json
foreach($asset in $manifest.assets) {
 if([IO.Path]::IsPathRooted($asset.path) -or $asset.path -match '(^|/)\.\.(/|$)' -or $asset.path.Contains(':')){throw 'Unsafe model path'}
 $target=[IO.Path]::GetFullPath((Join-Path $projectRoot $asset.path))
 if(!$target.StartsWith($projectRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Model boundary violation'}
 if(!(Test-Path -LiteralPath $target)) {
  if(!$DownloadMissing -or !$asset.download_url){throw ('Missing model/checkpoint: '+$asset.path)}
  if(!$asset.download_url.StartsWith('https://github.com/ultralytics/assets/releases/download/')){throw 'Untrusted asset URL'}
  [IO.Directory]::CreateDirectory((Split-Path $target -Parent)) | Out-Null
  $temporary=$target+'.'+[guid]::NewGuid().ToString('N')+'.pending'
  Add-Type -AssemblyName System.Net.Http
  $client=[Net.Http.HttpClient]::new();$stream=[IO.File]::Open($temporary,[IO.FileMode]::CreateNew)
  try {$response=$client.GetStreamAsync($asset.download_url).GetAwaiter().GetResult();try{$response.CopyTo($stream)}finally{$response.Dispose()}}finally{$stream.Dispose();$client.Dispose()}
  if((Get-FileHash -LiteralPath $temporary -Algorithm SHA256).Hash.ToLowerInvariant() -ne $asset.sha256){throw 'Downloaded checksum mismatch; pending file retained'}
  [IO.File]::Move($temporary,$target)
 }
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $asset.sha256){throw ('Checksum mismatch: '+$asset.path)}
 Write-Output ('VERIFIED '+$asset.path)
}
