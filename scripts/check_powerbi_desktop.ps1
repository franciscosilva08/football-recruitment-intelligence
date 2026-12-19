param([Parameter(Mandatory=$true)][int]$DesktopProcessId,
      [string]$ExportDirectory = 'data/processed/wyscout-spain-2017-18')
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $desktop = Get-Process -Id $DesktopProcessId
    if ($desktop.ProcessName -ne 'PBIDesktop') { throw 'Select the PID of the open Power BI Desktop project.' }
    $engine = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object ParentProcessId -eq $DesktopProcessId
    if (@($engine).Count -ne 1) { throw 'Could not identify the local semantic model engine.' }
    $port = (Get-NetTCPConnection -OwningProcess $engine.ProcessId -State Listen | Select-Object -First 1).LocalPort
    $assembly = Join-Path (Split-Path $desktop.Path) 'Microsoft.PowerBI.AdomdClient.dll'
    try { Add-Type -Path $assembly -ErrorAction Stop } catch {
        # Some unrelated client types cannot load in Windows PowerShell; verify the query type exists.
        if (-not ('Microsoft.AnalysisServices.AdomdClient.AdomdConnection' -as [type])) { throw }
    }
    $connection = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
    $connection.Open()
    function Invoke-ModelQuery([string]$Dax) {
        $command = $connection.CreateCommand()
        $command.CommandText = $Dax
        $reader = $command.ExecuteReader()
        try {
            while ($reader.Read()) {
                $row = [ordered]@{}
                for ($i=0; $i -lt $reader.FieldCount; $i++) {
                    $value = $reader.GetValue($i)
                    $row[$reader.GetName($i).Trim('[',']')] = if ($value -is [DBNull]) { $null } else { $value }
                }
                [pscustomobject]$row
            }
        } finally { $reader.Close(); $command.Dispose() }
    }
    try {
        $manifest = Get-Content (Join-Path $ExportDirectory 'analysis_manifest.json') -Raw | ConvertFrom-Json
        $mapping = [ordered]@{Profiles='player_season_stats'; MatchStats='player_match_stats'; Players='players'; Clubs='teams'; Matches='matches'; Comparisons='comparisons'; Contributions='contributions'; AnalysisRun='analysis_run'; Sensitivity='sensitivity_summary'; RankChanges='sensitivity_ranks'; Quality='quality'; ExposureIssues='exposure_issues'}
        foreach ($table in $mapping.Keys) {
            $expected = @(Import-Csv (Join-Path $ExportDirectory ($mapping[$table]+'.csv'))).Count
            $row = Invoke-ModelQuery "EVALUATE ROW(`"Rows`", COUNTROWS('$table'))"
            if ([int]$row.Rows -ne $expected) { throw "Row mismatch for $table ($($row.Rows) vs $expected). Refresh the correct project." }
            Write-Output "$table : $expected rows"
        }
        $totals = Invoke-ModelQuery 'EVALUATE ROW("Cohort",[Reference cohort],"Candidates",[Visible candidates],"Run",SELECTEDVALUE(AnalysisRun[Run id]),"Minutes",[Nominal minutes],"Appearance minutes",[Valid appearance minutes],"Matches",[Source matches],"Events",[Source events],"Valid team matches",[Valid team matches],"Quarantined",[Quarantined team matches])'
        if ($totals.Cohort -ne $manifest.cohort_size -or $totals.Candidates -ne $manifest.candidate_count -or $totals.Run -ne $manifest.run_id -or $totals.Minutes -ne $totals.'Appearance minutes') { throw 'Run or exposure totals do not reconcile' }
        $totals | Format-List
        $visibleIds = @(Invoke-ModelQuery 'SELECT [ID],[Name],[IsHidden] FROM $SYSTEM.TMSCHEMA_TABLES' | Where-Object { -not $_.IsHidden } | ForEach-Object {$_.ID})
        $relationships = @(Invoke-ModelQuery 'SELECT [Name],[FromTableID],[ToTableID],[IsActive],[CrossFilteringBehavior],[FromCardinality],[ToCardinality] FROM $SYSTEM.TMSCHEMA_RELATIONSHIPS')
        $businessRelationships = @($relationships | Where-Object { $_.FromTableID -in $visibleIds -and $_.ToTableID -in $visibleIds })
        if ($businessRelationships.Count -ne 7 -or @($businessRelationships | Where-Object { -not $_.IsActive -or $_.CrossFilteringBehavior -ne 1 -or $_.FromCardinality -ne 2 -or $_.ToCardinality -ne 1 }).Count -ne 0) { throw 'Unexpected business relationship cardinality or filter direction.' }
        Write-Output "Seven active many-to-one, single-direction business relationships; $($relationships.Count - 7) hidden Desktop auto-date relationships."
        $focus = Invoke-ModelQuery 'EVALUATE ROW("Player",[Focus player],"Similarity",[Focus similarity],"Age",[Focus age],"Minutes",[Focus minutes],"Club",[Focus club],"Position",[Focus position])'
        $focus | Format-List
        Invoke-ModelQuery 'EVALUATE SUMMARIZECOLUMNS(Contributions[Feature label], "Candidate percentile",[Candidate percentile],"Reference percentile",[Reference percentile],"Gap",[Percentile difference],"Candidate value",[Candidate value],"Reference value",[Reference value],"Contribution",[Feature contribution],"Weight",[Feature weight])' | Format-Table -AutoSize
        Invoke-ModelQuery 'EVALUATE ROW("Pass accuracy",[Pass accuracy],"Progression",[Progression /90],"Chance creation",[Chance creation /90],"Goals",[Pooled goals /90],"Assists",[Pooled assists /90],"Shots",[Pooled shots /90])' | Format-List
        Write-Output 'Desktop semantic model verification passed.'
    } finally { $connection.Close(); $connection.Dispose() }
} finally { Pop-Location }
