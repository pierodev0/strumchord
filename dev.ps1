param(
  [switch]$Analyze
)

$RootDir = $PSScriptRoot

if (-not $Analyze) {
  Write-Host "=== StrumChord Dev Server ===" -ForegroundColor Cyan
  Write-Host "Starting both servers via concurrently..." -ForegroundColor Green
  Write-Host ""
  Write-Host "  Frontend: http://localhost:3000" -ForegroundColor Yellow
  Write-Host "  Backend:  http://localhost:8000" -ForegroundColor Yellow
  Write-Host "  API docs: http://localhost:8000/docs" -ForegroundColor Yellow
  Write-Host ""
  Write-Host "Press Ctrl+C to stop all servers." -ForegroundColor Magenta

  & "pnpm" --dir $RootDir run dev
  exit
}

# --- Analyze mode ---
Write-Host "=== StrumChord Dev Server (Analyze Mode) ===" -ForegroundColor Cyan
$backend = Start-Process -NoNewWindow -FilePath (Join-Path $RootDir "backend\.venv\Scripts\python.exe") `
  -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload" `
  -WorkingDirectory (Join-Path $RootDir "backend") -PassThru

$frontend = Start-Process -NoNewWindow -FilePath "pnpm" `
  -ArgumentList "--dir", (Join-Path $RootDir "frontend"), "run", "dev" -PassThru

Write-Host "Waiting for servers to be ready..." -ForegroundColor Yellow
Start-Sleep 5

$health = curl.exe -s http://localhost:8000/api/health
Write-Host "Health check: $health" -ForegroundColor Cyan

Write-Host "Analyzing https://www.youtube.com/watch?v=4-43lLKaqBQ..." -ForegroundColor Green
curl.exe -s -X POST http://localhost:8000/api/analyze `
  -H "Content-Type: application/json" `
  -d '{"url": "https://www.youtube.com/watch?v=4-43lLKaqBQ"}'

Write-Host ""
Write-Host "Press Ctrl+C to stop all servers." -ForegroundColor Magenta
try { Wait-Event -Timeout 99999 }
finally {
  if ($backend -and !$backend.HasExited) { $backend.Kill() }
  if ($frontend -and !$frontend.HasExited) { $frontend.Kill() }
}
