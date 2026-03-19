$ContainerName = "finally"

$running = docker ps --format '{{.Names}}' | Where-Object { $_ -eq $ContainerName }
if ($running) {
    docker stop $ContainerName | Out-Null
    docker rm $ContainerName | Out-Null
    Write-Host "FinAlly stopped. Data preserved in Docker volume 'finally-data'."
} else {
    $stopped = docker ps -a --format '{{.Names}}' | Where-Object { $_ -eq $ContainerName }
    if ($stopped) {
        docker rm $ContainerName | Out-Null
        Write-Host "Removed stopped FinAlly container. Data preserved in Docker volume 'finally-data'."
    } else {
        Write-Host "FinAlly is not running."
    }
}
