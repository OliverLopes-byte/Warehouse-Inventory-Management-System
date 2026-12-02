$ErrorActionPreference = 'Stop'

$services = @(
    [pscustomobject]@{
        Name = 'Auth'
        Directory = 'auth-service'
        Port = 8001
        Arguments = @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8001')
        HealthPath = '/health'
    },
    [pscustomobject]@{
        Name = 'Catalog'
        Directory = 'catalog-service'
        Port = 8002
        Arguments = @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8002')
        HealthPath = '/health'
    },
    [pscustomobject]@{
        Name = 'Warehouse'
        Directory = 'warehouse-service'
        Port = 8003
        Arguments = @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8003')
        HealthPath = '/health'
    },
    [pscustomobject]@{
        Name = 'Reports'
        Directory = 'reports-service'
        Port = 8004
        Arguments = @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8004')
        HealthPath = '/health'
    },
    [pscustomobject]@{
        Name = 'API Gateway'
        Directory = 'api-gateway'
        Port = 8000
        Arguments = @('main.py')
        HealthPath = '/health'
    }
)

$pythonByDirectory = @{}

foreach ($service in $services) {
    $serviceDirectory = Join-Path $PSScriptRoot $service.Directory
    $python = Join-Path $serviceDirectory '.venv\Scripts\python.exe'
    $envFile = Join-Path $serviceDirectory '.env'

    if (-not (Test-Path $envFile)) {
        throw "Missing $envFile. Copy that service's .env.example to .env and configure it first."
    }
    if (-not (Test-Path $python)) {
        throw "Missing $python. Create the service virtual environment and install its requirements first."
    }

    $pythonByDirectory[$service.Directory] = $python

    $listener = Get-NetTCPConnection -State Listen -LocalPort $service.Port -ErrorAction SilentlyContinue
    if ($listener) {
        throw "Port $($service.Port) is already in use. Stop the process using it, then run this script again."
    }
}

function Wait-ForHealth {
    param(
        [string]$Name,
        [int]$Port,
        [string]$HealthPath,
        [System.Diagnostics.Process]$Process
    )

    $url = "http://127.0.0.1:$Port$HealthPath"
    for ($attempt = 1; $attempt -le 30; $attempt++) {
        $Process.Refresh()
        if ($Process.HasExited) {
            throw "$Name exited before becoming healthy. Check its service window for the error."
        }

        try {
            $null = Invoke-RestMethod -Uri $url -TimeoutSec 2
            Write-Host "$Name is healthy at $url"
            return
        } catch {
            Start-Sleep -Seconds 2
        }
    }

    throw "$Name did not become healthy at $url within 60 seconds. Check its service window and .env settings."
}

foreach ($service in $services) {
    $workingDirectory = Join-Path $PSScriptRoot $service.Directory
    $python = $pythonByDirectory[$service.Directory]

    Write-Host "Starting $($service.Name) on port $($service.Port)..."
    $process = Start-Process `
        -FilePath $python `
        -ArgumentList $service.Arguments `
        -WorkingDirectory $workingDirectory `
        -PassThru

    Wait-ForHealth `
        -Name $service.Name `
        -Port $service.Port `
        -HealthPath $service.HealthPath `
        -Process $process
}

Write-Host ''
Write-Host 'All services are running.'
Write-Host 'Open http://127.0.0.1:8000/docs'
