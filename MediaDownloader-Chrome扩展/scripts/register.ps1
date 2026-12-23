$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$exe=Join-Path $root 'native\reddit-media-host.exe'
if(!(Test-Path -LiteralPath $exe)){throw 'Missing native/reddit-media-host.exe'}
$id=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'extension-id.txt') -Raw).Trim()
$cfg=Join-Path $root 'native\chrome-host.json'
$json=@{name='local.media_downloader.reddit';description='Reddit media download';path=$exe;type='stdio';allowed_origins=@("chrome-extension://$id/")}|ConvertTo-Json
[IO.File]::WriteAllText($cfg,$json,[Text.UTF8Encoding]::new($false))
$key='HKCU:\Software\Google\Chrome\NativeMessagingHosts\local.media_downloader.reddit'
New-Item $key -Force | Out-Null
Set-Item $key -Value $cfg
Write-Host "Chrome host registered. Load unpacked extension from: $root\chrome"
