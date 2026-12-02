$ErrorActionPreference = "Stop"

$expectedFiles = @(
    "app.py",
    "generate_sample_data.py",
    "verify_upload_pipeline.py",
    "test_cleaning.py",
    "test_analytics.py",
    "requirements.txt",
    "README.md",
    "data/.gitkeep",
    "data/sample_sales.csv",
    "reports/.gitkeep",
    "reports/project_report.md",
    "modules/__init__.py",
    "modules/data_cleaning.py",
    "modules/analysis.py",
    "modules/visualizations.py",
    "modules/insights.py"
)

Write-Host "Checking project directory..." -ForegroundColor Cyan
$cwd = (Get-Location).Path
if ((Split-Path -Leaf $cwd) -ne "sales-analytics-dashboard" -and (Test-Path "sales-analytics-dashboard")) {
    Set-Location "sales-analytics-dashboard"
    $cwd = (Get-Location).Path
}
Write-Host "Working directory: $cwd"

$missing = @()
foreach ($relPath in $expectedFiles) {
    $fullPath = Join-Path $cwd $relPath
    if (-not (Test-Path -LiteralPath $fullPath)) {
        $missing += $relPath
    }
}

if ($missing.Count -gt 0) {
    Write-Host "`nMissing files:" -ForegroundColor Red
    $missing | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
    throw "Project file check failed. Create the missing files above before running tests."
}

Write-Host "All $($expectedFiles.Count) required project files found." -ForegroundColor Green

Write-Host "`nGenerating sample dataset..." -ForegroundColor Cyan
python generate_sample_data.py

Write-Host "`nRunning data cleaning tests..." -ForegroundColor Cyan
python test_cleaning.py

Write-Host "`nRunning analytics, visualization, and insight tests..." -ForegroundColor Cyan
python test_analytics.py

Write-Host "`nRunning upload pipeline verification..." -ForegroundColor Cyan
python verify_upload_pipeline.py

Write-Host "`nAll checks and tests passed successfully!" -ForegroundColor Green