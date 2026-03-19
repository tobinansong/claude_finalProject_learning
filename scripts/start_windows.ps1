$ErrorActionPreference = "Stop"

$ImageName = "finally"
$ContainerName = "finally"
$VolumeName = "finally-data"
$Port = 8000

# Check if container is already running
$running = docker ps --format '{{.Names}}' | Where-Object { $_ -eq $ContainerName }
if ($running) {
    Write-Host "FinAlly is already running at http://localhost:$Port"
    exit 0
}

# Remove stopped container with same name if it exists
$stopped = docker ps -a --format '{{.Names}}' | Where-Object { $_ -eq $ContainerName }
if ($stopped) {
    docker rm $ContainerName | Out-Null
}

# Build image if it doesn't exist or if -Build flag is passed
$needsBuild = $false
if ($args -contains "--build" -or $args -contains "-Build") {
    $needsBuild = $true
} else {
    docker image inspect $ImageName 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        $needsBuild = $true
    }
}

if ($needsBuild) {
    Write-Host "Building FinAlly Docker image..."
    $projectRoot = Split-Path -Parent $PSScriptRoot
    docker build -t $ImageName $projectRoot
}

# Find .env file
$projectRoot = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $projectRoot ".env"

$envFlag = @()
if (Test-Path $envFile) {
    $envFlag = @("--env-file", $envFile)
}

# Run the container
docker run -d `
    --name $ContainerName `
    -v "${VolumeName}:/app/db" `
    -p "${Port}:8000" `
    @envFlag `
    $ImageName

Write-Host "FinAlly is running at http://localhost:$Port"
