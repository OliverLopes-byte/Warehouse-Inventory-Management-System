[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$services = @(
    [pscustomobject]@{
        Name = 'Auth'
        Directory = 'auth-service'
        Database = 'warehouse_identity'
    },
    [pscustomobject]@{
        Name = 'Catalog'
        Directory = 'catalog-service'
        Database = 'warehouse_catalog'
    },
    [pscustomobject]@{
        Name = 'Warehouse'
        Directory = 'warehouse-service'
        Database = 'warehouse_operations'
    }
)

foreach ($port in @(8000, 8001, 8002, 8003, 8004)) {
    $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    if ($listener) {
        throw "Port $port has a listener. Stop all application services before clearing test data."
    }
}

$worker = Join-Path $PSScriptRoot 'clear_test_data.py'
foreach ($service in $services) {
    $serviceRoot = Join-Path $PSScriptRoot $service.Directory
    $python = Join-Path $serviceRoot '.venv\Scripts\python.exe'
    $envFile = Join-Path $serviceRoot '.env'
    if (-not (Test-Path -LiteralPath $python)) {
        throw "Missing $python. Create this service's virtual environment and install its requirements."
    }
    if (-not (Test-Path -LiteralPath $envFile)) {
        throw "Missing $envFile. Configure this service's local .env before continuing."
    }

    Write-Host "Checking $($service.Name) target (expected database: $($service.Database))..."
    & $python $worker $service.Directory check
    if ($LASTEXITCODE -ne 0) {
        throw "$($service.Name) preflight failed. No data has been cleared."
    }
}

if (-not $PSCmdlet.ShouldProcess(
    'warehouse_identity, warehouse_catalog, and warehouse_operations',
    'Clear test data while preserving the earliest Auth ADMIN'
)) {
    return
}

if (-not $Force) {
    Write-Host ''
    Write-Host 'This clears all Catalog and Warehouse application rows and all Auth users except the earliest ADMIN account.'
    Write-Host 'The admin password hash, schemas, Alembic metadata, and Warehouse ledger trigger are preserved.'
    $confirmation = Read-Host 'Type CLEAR TEST DATA to continue'
    if ($confirmation -cne 'CLEAR TEST DATA') {
        Write-Host 'Cancelled. No database rows were changed.'
        return
    }
}

foreach ($service in $services) {
    $serviceRoot = Join-Path $PSScriptRoot $service.Directory
    $python = Join-Path $serviceRoot '.venv\Scripts\python.exe'
    Write-Host "Clearing $($service.Name) application data..."
    & $python $worker $service.Directory reset
    if ($LASTEXITCODE -ne 0) {
        throw "$($service.Name) reset failed. Check the error before retrying; completed services may already be reset."
    }
}

Write-Host ''
Write-Host 'Test data reset complete. The setup admin account and password hash were retained.'
