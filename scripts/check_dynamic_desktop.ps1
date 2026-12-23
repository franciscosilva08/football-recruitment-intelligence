param([Parameter(Mandatory=$true)][int]$DesktopProcessId,
      [Parameter(Mandatory=$true)][string]$Cases,
      [Parameter(Mandatory=$true)][string]$Results)
$ErrorActionPreference = 'Stop'
$desktop = Get-Process -Id $DesktopProcessId
if ($desktop.ProcessName -ne 'PBIDesktop') { throw 'Select the PID of Power BI Desktop.' }
$engine = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object ParentProcessId -eq $DesktopProcessId
if (@($engine).Count -ne 1) { throw 'Local semantic model engine unavailable' }
$port = (Get-NetTCPConnection -OwningProcess $engine.ProcessId -State Listen | Select-Object -First 1).LocalPort
try { Add-Type -Path (Join-Path (Split-Path $desktop.Path) 'Microsoft.PowerBI.AdomdClient.dll') -ErrorAction Stop } catch {
    if (-not ('Microsoft.AnalysisServices.AdomdClient.AdomdConnection' -as [type])) { throw }
}
$connection = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$connection.Open()
function Invoke-Query([string]$Dax) {
    $command = $connection.CreateCommand()
    $command.CommandText = $Dax
    $reader = $command.ExecuteReader()
    try {
        while ($reader.Read()) {
            $row = [ordered]@{}
            for ($i=0; $i -lt $reader.FieldCount; $i++) {
                $value = $reader.GetValue($i)
                $row[$reader.GetName($i)] = if ($value -is [DBNull]) { $null } else { $value }
            }
            [pscustomobject]$row
        }
    } finally { $reader.Close(); $command.Dispose() }
}
try {
    $totals = Invoke-Query 'EVALUATE ROW("Pairs",COUNTROWS(PairScores),"Profiles",COUNTROWS(Profiles))'
    if ($totals.'[Pairs]' -le 0) { throw 'Refresh the semantic model before running acceptance.' }
    $errors = @(Invoke-Query 'SELECT [Name],[State],[ErrorMessage] FROM $SYSTEM.TMSCHEMA_MEASURES' | Where-Object {$_.ErrorMessage})
    if ($errors.Count) { $errors | Format-Table; throw 'Semantic model has invalid measures.' }
    $out = @()
    foreach ($case in (Get-Content -LiteralPath $Cases -Raw -Encoding UTF8 | ConvertFrom-Json)) {
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $summary = Invoke-Query $case.summary
        $summaryMs = $timer.Elapsed.TotalMilliseconds
        $timer.Restart()
        $ranking = @(Invoke-Query $case.ranking)
        $rankMs = $timer.Elapsed.TotalMilliseconds
        if ($summary.'[Cohort]' -ne $case.expected_cohort -or $summary.'[Eligible]' -ne $case.eligible -or $summary.'[Best]' -ne $case.best) { throw "Summary mismatch: $($case.name) $($summary | ConvertTo-Json -Compress)" }
        if ($summary.'[Peer]' -ne $case.expected_peer -or $summary.'[Clubs]' -ne $case.expected_clubs) { throw "Reference/peer or club context mismatch: $($case.name)" }
        if ($null -eq $case.expected_peer_score) {
            if ($null -ne $summary.'[Score]') { throw "Invalid peer returned a score: $($case.name)" }
        } elseif ([math]::Abs($summary.'[Score]' - $case.expected_peer_score) -gt 1e-8) { throw "Peer score mismatch: $($case.name)" }
        if ($ranking.Count -ne @($case.expected).Count) { throw "Ranking count mismatch: $($case.name) $($ranking.Count)" }
        for ($i=0; $i -lt $ranking.Count; $i++) {
            $actual = $ranking[$i]; $expected = $case.expected[$i]
            if ($actual.'Profiles[Spell ID]' -ne $expected.candidate_spell_id -or $actual.'[Rank]' -ne $expected.rank -or [math]::Abs($actual.'[Score]' - $expected.similarity) -gt 1e-8) { throw "Rank/score mismatch: $($case.name) $($actual | ConvertTo-Json -Compress)" }
        }
        $timer.Restart()
        $details = @(Invoke-Query $case.details)
        $detailsMs = $timer.Elapsed.TotalMilliseconds
        if ($details.Count -ne @($case.expected_details).Count) { throw "Feature row count mismatch: $($case.name)" }
        foreach ($expected in $case.expected_details) {
            $actual = $details | Where-Object { $_.'Features[Feature]' -eq $expected.feature }
            if (-not $actual -or [math]::Abs($actual.'[Weight]' - $expected.weight) -gt 1e-8 -or [math]::Abs($actual.'[Ref]' - $expected.ref) -gt 1e-8 -or [math]::Abs($actual.'[Peer]' - $expected.peer) -gt 1e-8 -or [math]::Abs($actual.'[Distance]' - $expected.distance) -gt 1e-8) { throw "Feature contribution mismatch: $($case.name) $($expected.feature)" }
        }
        if ($null -ne $case.expected_peer_score) {
            $sum = ($details | ForEach-Object { $_.'[Distance]' } | Measure-Object -Sum).Sum
            if ([math]::Abs($sum - [math]::Pow(100-$summary.'[Score]',2)) -gt 1e-8) { throw "Contribution mismatch: $($case.name)" }
        }
        $timer.Restart()
        $alternatives = @(Invoke-Query $case.alternatives)
        $alternativeMs = $timer.Elapsed.TotalMilliseconds
        if ($alternatives.Count -ne @($case.expected_alternatives).Count) { throw "Alternative count mismatch: $($case.name)" }
        foreach ($expected in $case.expected_alternatives) {
            $actual = $alternatives | Where-Object { $_.'Alternatives[Strategy]' -eq $expected.strategy }
            if (-not $actual -or [math]::Abs($actual.'[Similarity]' - $expected.similarity) -gt 1e-8 -or $actual.'[Rank]' -ne $expected.rank) { throw "Alternative mismatch: $($case.name) $($expected.strategy)" }
        }
        $ages = @(Invoke-Query $case.ages)
        $expectedAges = @($case.expected_ages.PSObject.Properties)
        if ($ages.Count -ne $expectedAges.Count) { throw "Age distribution count mismatch: $($case.name)" }
        foreach ($expected in $expectedAges) {
            $actual = $ages | Where-Object { $_.'Profiles[Age]' -eq [int]$expected.Name }
            if (-not $actual -or $actual.'[Count]' -ne $expected.Value) { throw "Age distribution mismatch: $($case.name)" }
        }
        $out += [pscustomobject]@{Name=$case.name; Summary=$summary; Ranking=$ranking; Details=$details; Alternatives=$alternatives; Ages=$ages; SummaryMs=$summaryMs; RankingMs=$rankMs; DetailsMs=$detailsMs; AlternativesMs=$alternativeMs}
        Write-Output "PASS $($case.name) | $($case.eligible) eligible | ranking $([math]::Round($rankMs,1)) ms"
    }
    $out | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $Results -Encoding UTF8
    Write-Output 'Dynamic Desktop query acceptance passed.'
} finally { $connection.Close(); $connection.Dispose() }
