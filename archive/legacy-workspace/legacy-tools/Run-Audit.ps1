param(
    [Parameter(Mandatory=$true)][string]$LegacyRoot,
    [string]$MavenCache = (Join-Path $env:USERPROFILE '.m2/repository'),
    [string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
$LegacyRoot = [IO.Path]::GetFullPath($LegacyRoot)
$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
if (-not $OutputDirectory) {
    $runName = 'legacy-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,6)
    $OutputDirectory = Join-Path $repoRoot ('benchmark/runs/' + $runName)
}
$auditDirectory = [IO.Path]::GetFullPath($OutputDirectory)
if ($auditDirectory -eq $LegacyRoot -or $auditDirectory.StartsWith($LegacyRoot + '\')) { throw 'Output must not be inside the legacy source repository.' }
if (Test-Path -LiteralPath $auditDirectory) { throw "Output already exists: $auditDirectory" }
if (-not (Test-Path -LiteralPath (Join-Path $LegacyRoot 'src/main/java'))) { throw 'Legacy source repository is missing.' }
New-Item -ItemType Directory -Path $auditDirectory | Out-Null
foreach ($name in @('AuditProbe.java','SampleAudit.java','RunLegacyTests.java')) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination $auditDirectory
}
New-Item -ItemType Directory -Force (Join-Path $auditDirectory 'classes'), (Join-Path $auditDirectory 'test-classes'), (Join-Path $auditDirectory 'tmp') | Out-Null
Copy-Item -LiteralPath (Join-Path $LegacyRoot 'samples') -Destination $auditDirectory -Recurse -Force
Copy-Item -LiteralPath (Join-Path $LegacyRoot 'src/test/resources') -Destination $auditDirectory -Recurse -Force
$legacySources = @(Get-ChildItem -LiteralPath (Join-Path $LegacyRoot 'src/main/java') -Recurse -Filter '*.java' | Select-Object -ExpandProperty FullName)
$legacyTests = @(Get-ChildItem -LiteralPath (Join-Path $LegacyRoot 'src/test/java') -Recurse -Filter '*.java' | Select-Object -ExpandProperty FullName)
$legacyFx = @(Get-ChildItem -LiteralPath (Join-Path $MavenCache 'org/openjfx') -Recurse -Filter '*21.0.2-win.jar' | Select-Object -ExpandProperty FullName) -join ';'
$legacyTestJars = @(
    'org/junit/jupiter/junit-jupiter-api/5.10.2/junit-jupiter-api-5.10.2.jar',
    'org/junit/jupiter/junit-jupiter-engine/5.10.2/junit-jupiter-engine-5.10.2.jar',
    'org/junit/jupiter/junit-jupiter-params/5.10.2/junit-jupiter-params-5.10.2.jar',
    'org/junit/platform/junit-platform-commons/1.10.2/junit-platform-commons-1.10.2.jar',
    'org/junit/platform/junit-platform-engine/1.10.2/junit-platform-engine-1.10.2.jar',
    'org/junit/platform/junit-platform-launcher/1.10.2/junit-platform-launcher-1.10.2.jar',
    'org/opentest4j/opentest4j/1.3.0/opentest4j-1.3.0.jar',
    'org/apiguardian/apiguardian-api/1.1.2/apiguardian-api-1.1.2.jar'
) | ForEach-Object { Join-Path $MavenCache $_ }
foreach ($legacyJar in $legacyTestJars) { if (!(Test-Path -LiteralPath $legacyJar)) { throw "Missing cached dependency: $legacyJar" } }
$legacyCp = (Join-Path $auditDirectory 'classes') + ';' + ($legacyTestJars -join ';')
$legacyInputs = @($legacySources) + @($legacyTests) + @(Join-Path $LegacyRoot 'pom.xml') + @(Get-ChildItem -LiteralPath (Join-Path $LegacyRoot 'src/test/resources') -Recurse -File | Select-Object -ExpandProperty FullName)
$legacyInputs | ForEach-Object {
    $legacyHash = Get-FileHash -LiteralPath $_ -Algorithm SHA256
    [PSCustomObject]@{Path=$_.Substring($LegacyRoot.Length+1).Replace('\','/');SHA256=$legacyHash.Hash}
} | Export-Csv -LiteralPath (Join-Path $auditDirectory 'source_sha256.csv') -NoTypeInformation -Encoding UTF8
& git -C $LegacyRoot rev-parse HEAD | Set-Content -LiteralPath (Join-Path $auditDirectory 'git-head.txt') -Encoding UTF8
& git -C $LegacyRoot status --short | Set-Content -LiteralPath (Join-Path $auditDirectory 'git-status.txt') -Encoding UTF8
$legacyDiff = & git -C $LegacyRoot diff HEAD -- src pom.xml
if ($legacyDiff) { $legacyDiff | Set-Content -LiteralPath (Join-Path $auditDirectory 'source-vs-head.diff') -Encoding UTF8 }
else { 'No differences from HEAD in src/ and pom.xml.' | Set-Content -LiteralPath (Join-Path $auditDirectory 'source-vs-head.diff') -Encoding UTF8 }
$state = [ordered]@{status='RUNNING';legacy_root=$LegacyRoot;maven_cache=$MavenCache;output=$auditDirectory;javafx_version='21.0.2';junit_version='5.10.2';java_executable=(Get-Command java).Source;javac_version=(& javac --version)}
$state | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $auditDirectory 'run.json')
Push-Location $auditDirectory
try {
    & javac -encoding UTF-8 --release 21 -cp $legacyFx -d classes @legacySources AuditProbe.java SampleAudit.java 2>&1 | Tee-Object compile.log
    if ($LASTEXITCODE -ne 0) { throw 'Production compilation failed.' }
    & java -cp classes AuditProbe 2>&1 | Tee-Object probe.log
    if ($LASTEXITCODE -ne 0) { throw 'Counterexample failed.' }
    & java -cp classes SampleAudit 2>&1 | Tee-Object samples.log
    if ($LASTEXITCODE -ne 0) { throw 'Sample audit failed.' }
    & javac -encoding UTF-8 --release 21 -cp $legacyCp -d test-classes @legacyTests RunLegacyTests.java 2>&1 | Tee-Object tests-compile.log
    if ($LASTEXITCODE -ne 0) { throw 'Test compilation failed.' }
    & java ('-Djava.io.tmpdir=' + (Join-Path $auditDirectory 'tmp')) -cp ($legacyCp+';'+(Join-Path $auditDirectory 'test-classes')+';'+(Join-Path $auditDirectory 'resources')) RunLegacyTests 2>&1 | Tee-Object tests.log
    if ($LASTEXITCODE -ne 0) { throw 'JUnit tests failed.' }
    $state.status = 'PASS'
}
catch { $state.status = 'FAIL'; $state['error'] = $_.Exception.Message; throw }
finally {
    $state | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $auditDirectory 'run.json')
    Pop-Location
}
Write-Output "PASS. Output: $auditDirectory"
