# Starts both servers for local development.
# Usage: powershell -File start-dev.ps1   (from the repo root)

$root = $PSScriptRoot

# Start backend (FastAPI on :8000)
Start-Process -WorkingDirectory "$root\backend" -FilePath "$root\backend\venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app","--host","0.0.0.0","--port","8000" -WindowStyle NewWindow

# Start frontend (Next.js on :3000)
Start-Process -WorkingDirectory "$root\frontend" -FilePath "cmd.exe" -ArgumentList "/c","npm","run","dev" -WindowStyle NewWindow

Write-Host "Backend:  http://localhost:8000"
Write-Host "Frontend: http://localhost:3000"
