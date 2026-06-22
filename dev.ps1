param(
  [switch]$Analyze
)

$BackendDir = Join-Path $PSScriptRoot "backend"
$FrontendDir = Join-Path $PSScriptRoot "frontend"
$PythonExe = Join-Path $BackendDir ".venv\Scripts\python.exe"

Write-Host "=== StrumChord Dev Server ===" -ForegroundColor Cyan

# Start backend
Write-Host "Starting backend..." -ForegroundColor Green
$backend = Start-Process -NoNewWindow -FilePath $PythonExe -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload" -WorkingDirectory $BackendDir -PassThru

Start-Sleep 2

# Start frontend
Write-Host "Starting frontend..." -ForegroundColor Green
$frontend = Start-Process -NoNewWindow -FilePath "pnpm" -ArgumentList "--dir", $FrontendDir, "run", "dev" -PassThru

Write-Host ""
Write-Host "Servers running:" -ForegroundColor Cyan
Write-Host "  Frontend: http://localhost:3000" -ForegroundColor Yellow
Write-Host "  Backend:  http://localhost:8000" -ForegroundColor Yellow
Write-Host "  API docs: http://localhost:8000/docs" -ForegroundColor Yellow

if ($Analyze) {
  Write-Host ""
  Write-Host "Waiting for servers to be ready..." -ForegroundColor Yellow
  Start-Sleep 5

  # Test health
  $health = curl.exe -s http://localhost:8000/api/health
  Write-Host "Health check: $health" -ForegroundColor Cyan

  # Analyze
  Write-Host "Analyzing https://www.youtube.com/watch?v=4-43lLKaqBQ..." -ForegroundColor Green
  curl.exe -s -X POST http://localhost:8000/api/analyze `
    -H "Content-Type: application/json" `
    -d '{"url": "https://www.youtube.com/watch?v=4-43lLKaqBQ"}'
}

Write-Host ""
Write-Host "Press Ctrl+C to stop all servers." -ForegroundColor Magenta

# Wait for user to press Ctrl+C
try {
  Wait-Event -Timeout 99999
}
finally {
  Write-Host "`nStopping servers..." -ForegroundColor Red
  if ($backend -and !$backend.HasExited) { $backend.Kill() }
  if ($frontend -and !$frontend.HasExited) { $frontend.Kill() }
  Write-Host "Done." -ForegroundColor Cyan
}
