param([Parameter(Mandatory=$true)][string]$ReportPath,
      [Parameter(Mandatory=$true)][string]$Results)
# This local Windows probe targets the Portuguese Desktop UI used for validation.
# Timing is measured from native selection to accessible feedback and stable visible canvas.
$ErrorActionPreference = 'Stop'
if (Get-Process PBIDesktop -ErrorAction SilentlyContinue) { throw 'Close Power BI Desktop before running the standalone UI probe.' }
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing,System.Windows.Forms
Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public class FRIUi { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n); [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y); }'
$desktopExe = 'C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe'
$timer = [Diagnostics.Stopwatch]::StartNew()
Start-Process -FilePath $desktopExe -ArgumentList ('"'+(Resolve-Path -LiteralPath $ReportPath).Path+'"')
$script:element = $null
$script:observations = @()
function Elements {
    $script:element.FindAll([Windows.Automation.TreeScope]::Descendants,[Windows.Automation.Condition]::TrueCondition) | Where-Object {-not $_.Current.IsOffscreen}
}
function CanvasHash($items) {
    $group = $items | Where-Object {$_.Current.Name -in @('Relatório do Power BI','Power BI report') -and $_.Current.ControlType -eq [Windows.Automation.ControlType]::Group} | Select-Object -First 1
    if (-not $group) { return $null }
    $r = $group.Current.BoundingRectangle
    $width = [int]$r.Width; $height = [int][Math]::Round($width*810/1440); $top = [int]$r.Bottom-$height
    if ($width -le 0 -or $height -le 0) { return $null }
    $bitmap = New-Object Drawing.Bitmap($width,$height)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $stream = New-Object IO.MemoryStream
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        $graphics.CopyFromScreen([int]$r.Left,$top,0,0,$bitmap.Size)
        $bitmap.Save($stream,[Drawing.Imaging.ImageFormat]::Png)
        return [Convert]::ToBase64String($hasher.ComputeHash($stream.ToArray()))
    } finally { $hasher.Dispose(); $stream.Dispose(); $graphics.Dispose(); $bitmap.Dispose() }
}
function Wait-Render($timer,[string]$operation,[string]$feedback,[string[]]$expected) {
    $feedbackTime = $null; $stableTime = $null; $previous = $null; $stable = 0
    $deadline = $timer.Elapsed.TotalSeconds + 20
    do {
        Start-Sleep -Milliseconds 180
        $items = @(Elements)
        $names = @($items | ForEach-Object {$_.Current.Name})
        if ($null -eq $feedbackTime -and @($names | Where-Object {$_ -match $feedback}).Count) { $feedbackTime = $timer.Elapsed.TotalMilliseconds }
        $ready = $null -ne $feedbackTime
        foreach ($pattern in $expected) { if (-not @($names | Where-Object {$_ -match $pattern}).Count) { $ready = $false } }
        if (@($names | Where-Object {$_ -match 'Erro visual|Ocorreu um erro|Erro ao obter dados|Visual error'}).Count) { $ready = $false }
        if ($ready) {
            $hash = CanvasHash $items
            if ($hash -and $hash -eq $previous) { $stable++ } else { $stable = 0 }
            $previous = $hash
            if ($stable -ge 2) { $stableTime = $timer.Elapsed.TotalMilliseconds }
        } else { $previous = $null; $stable = 0 }
    } while ($null -eq $stableTime -and $timer.Elapsed.TotalSeconds -lt $deadline)
    if ($null -eq $feedbackTime) { throw "Expected feedback not observed: $operation" }
    $entry = [pscustomobject]@{Operation=$operation; FeedbackMs=[math]::Round($feedbackTime,1); StableCanvasMs=if($null -ne $stableTime){[math]::Round($stableTime,1)}else{$null}; Expected=$expected; StableObserved=($null -ne $stableTime)}
    $script:observations += $entry; $entry
}
function Combo([string]$name,[int]$index) {
    @(Elements | Where-Object {$_.Current.ControlType -eq [Windows.Automation.ControlType]::ComboBox -and $_.Current.Name -eq $name} | Sort-Object {$_.Current.BoundingRectangle.Top},{$_.Current.BoundingRectangle.Left})[$index]
}
function Pick($combo,[string]$option,[string]$operation,[string]$feedback,[string[]]$expected,[string]$search='') {
    $combo.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
    Start-Sleep -Milliseconds 300
    $rect = $combo.Current.BoundingRectangle
    if ($search) {
        $edit = Elements | Where-Object {$_.Current.ControlType -eq [Windows.Automation.ControlType]::Edit -and $_.Current.Name -in @('Procurar','Search') -and $_.Current.BoundingRectangle.Left -ge $rect.Left -and $_.Current.BoundingRectangle.Left -lt ($rect.Left+80)} | Select-Object -First 1
        if (-not $edit) { throw "Search field unavailable for $operation" }
        $edit.SetFocus(); [Windows.Forms.SendKeys]::SendWait('^a'); [Windows.Forms.SendKeys]::SendWait($search); Start-Sleep -Milliseconds 600
    }
    $item = Elements | Where-Object {$_.Current.ControlType -eq [Windows.Automation.ControlType]::ListItem -and $_.Current.Name -like $option -and $_.Current.BoundingRectangle.Left -ge ($rect.Left-2) -and $_.Current.BoundingRectangle.Left -lt ($rect.Left+10)} | Select-Object -First 1
    if (-not $item) { throw "Selection unavailable: $option" }
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $item.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select()
    # The browser host may close the dropdown itself after a selection.
    try { $combo.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Collapse() } catch {}
    [FRIUi]::SetCursorPos(1850,90) | Out-Null
    Wait-Render $timer $operation $feedback $expected
}
# Reopen the already-imported standalone report, with the original import data absent.
$selected = $false
while ($timer.Elapsed.TotalSeconds -lt 55) {
    Start-Sleep -Milliseconds 450
    $desktop = Get-Process PBIDesktop -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($desktop -and $desktop.MainWindowHandle -ne 0 -and $desktop.MainWindowTitle -eq 'Recruitment') {
        $script:element = [Windows.Automation.AutomationElement]::FromHandle($desktop.MainWindowHandle)
        try {
            $items = @(Elements)
            if (-not $selected) {
                [FRIUi]::ShowWindow($desktop.MainWindowHandle,3) | Out-Null
                [FRIUi]::SetForegroundWindow($desktop.MainWindowHandle) | Out-Null
                [FRIUi]::SetCursorPos(1850,90) | Out-Null
                $reportTab = $items | Where-Object {$_.Current.Name -in @('Vista de relatório','Report view') -and $_.GetSupportedPatterns() -contains [Windows.Automation.SelectionItemPattern]::Pattern} | Select-Object -First 1
                if ($reportTab) {$reportTab.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select(); $selected = $true}
            }
            if ($items | Where-Object {$_.Current.Name -match '^Recruitment overview$'}) { break }
        } catch { }
    }
}
if (-not $script:element) { throw 'Report window not observed.' }
Wait-Render $timer 'Standalone opening' '^Eligible candidates 27\.' @('^Active reference Dani Parejo','^Selecione a Linha 1 .*69,61','^Shortlist similarity / 100$')
Pick (Combo 'Selector label' 0) '*Modri*' 'Reference change' '^Active reference .*Modri' @('^Eligible candidates 28\.', '^Selecione a Linha 1 .*71,33') 'Modri'
Pick (Combo 'Strategy' 0) 'Balanced' 'Strategy change' '^Active scenario .*Balanced' @('^Eligible candidates 28\.', '^Selecione a Linha 1 .*72,57')
Pick (Combo 'Minimum' 1) '20' 'Age filter' '^Active criteria 20-23' @('^Eligible candidates 27\.', '^Selecione a Linha 1 .*72,57')
Pick (Combo 'Minimum' 2) '1.000' 'Candidate minutes filter' '^Active criteria .*1000 min' @('^Eligible candidates 25\.', '^Selecione a Linha 1 .*72,57')
Pick (Combo 'Name' 0) 'Real Betis' 'Candidate club filter' '^Active clubs Real Betis' @('^Eligible candidates 2\.', '^Selecione a Linha 1 .*72,57') 'Real Betis'
$tab = Elements | Where-Object {$_.Current.ControlType -eq [Windows.Automation.ControlType]::TabItem -and $_.Current.Name -eq 'Player comparison'} | Select-Object -First 1
$timer = [Diagnostics.Stopwatch]::StartNew(); $tab.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select()
Wait-Render $timer 'Comparison page' '^Active peer .*Real Betis' @('^Active reference .*Modri','^Active clubs Real Betis','^Peer score 72,57','^Metric-level evidence$')
Pick (Combo 'Selector label' 1) 'A. Januzaj*' 'Explicit comparison change' '^Active peer A. Januzaj' @('^Peer score 49,45','^Peer eligibility Comparable','^Active clubs Real Betis','^Metric-level evidence$') 'Januzaj'
$script:observations | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $Results -Encoding UTF8
Write-Output 'Native UI feedback and stable-canvas observations recorded. Discard changed selections when closing the tested copy.'
