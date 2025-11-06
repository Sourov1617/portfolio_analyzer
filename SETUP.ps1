# 🎉 Portfolio Analyzer - Complete Setup Script

# WINDOWS SETUP SCRIPT - Run in PowerShell or CMD

Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "AI-Powered Portfolio Analyzer - Complete Setup" -ForegroundColor Green
Write-Host "=" * 80 -ForegroundColor Cyan

$ROOT_DIR = "C:\Users\KIIT\Desktop\New folder (2)\portfolio-analyzer"

# Function to check if command exists
function Test-Command($command) {
    $null = Get-Command $command -ErrorAction SilentlyContinue
    return $?
}

# Check prerequisites
Write-Host "`n[1/7] Checking Prerequisites..." -ForegroundColor Yellow

if (-not (Test-Command "node")) {
    Write-Host "❌ Node.js not found. Please install Node.js 18+" -ForegroundColor Red
    exit 1
}

if (-not (Test-Command "python")) {
    Write-Host "❌ Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

Write-Host "✓ Prerequisites check passed" -ForegroundColor Green

# Setup Python Environment
Write-Host "`n[2/7] Setting up Python Environment..." -ForegroundColor Yellow
Set-Location "$ROOT_DIR\ml-service"

if (-not (Test-Path "venv")) {
    python -m venv venv
}

.\venv\Scripts\Activate.ps1

Write-Host "Installing Python dependencies..." -ForegroundColor Cyan
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

Write-Host "✓ Python environment ready" -ForegroundColor Green

# Setup Backend
Write-Host "`n[3/7] Setting up Backend..." -ForegroundColor Yellow
Set-Location "$ROOT_DIR\backend"

Write-Host "Installing Node.js dependencies..." -ForegroundColor Cyan
npm install

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "⚠ Please edit backend\.env with your database credentials" -ForegroundColor Yellow
}

Write-Host "✓ Backend setup complete" -ForegroundColor Green

# Setup Frontend
Write-Host "`n[4/7] Setting up Frontend..." -ForegroundColor Yellow
Set-Location "$ROOT_DIR\frontend"

Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
npm install

Write-Host "✓ Frontend setup complete" -ForegroundColor Green

# Database check
Write-Host "`n[5/7] Checking Database..." -ForegroundColor Yellow
Write-Host "Please ensure PostgreSQL is running and database 'portfolio_analyzer' exists" -ForegroundColor Cyan
Write-Host "Run: psql -d portfolio_analyzer -f database\schema.sql" -ForegroundColor Cyan
Read-Host "Press Enter when database is ready"

# Train Model (Optional)
Write-Host "`n[6/7] Model Training (Optional)" -ForegroundColor Yellow
$trainModel = Read-Host "Do you want to train the LSTM model now? (y/n)"

if ($trainModel -eq "y") {
    Set-Location "$ROOT_DIR\ml-service\training"
    Write-Host "Starting model training... This will take 30-60 minutes" -ForegroundColor Cyan
    python quick_train.py
}

# Summary
Write-Host "`n[7/7] Setup Complete!" -ForegroundColor Green
Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "`n📝 Next Steps:" -ForegroundColor Yellow
Write-Host "`n1. Start ML Service:" -ForegroundColor White
Write-Host "   cd ml-service" -ForegroundColor Gray
Write-Host "   venv\Scripts\activate" -ForegroundColor Gray
Write-Host "   python app.py" -ForegroundColor Gray

Write-Host "`n2. Start Backend (New Terminal):" -ForegroundColor White
Write-Host "   cd backend" -ForegroundColor Gray
Write-Host "   npm run dev" -ForegroundColor Gray

Write-Host "`n3. Start Frontend (New Terminal):" -ForegroundColor White
Write-Host "   cd frontend" -ForegroundColor Gray
Write-Host "   npm run dev" -ForegroundColor Gray

Write-Host "`n4. Access Application:" -ForegroundColor White
Write-Host "   Frontend: http://localhost:5173" -ForegroundColor Cyan
Write-Host "   Backend:  http://localhost:5000" -ForegroundColor Cyan
Write-Host "   ML API:   http://localhost:5001" -ForegroundColor Cyan

Write-Host "`n5. Demo Account:" -ForegroundColor White
Write-Host "   Email:    demo@example.com" -ForegroundColor Cyan
Write-Host "   Password: password123" -ForegroundColor Cyan

Write-Host "`n=" * 80 -ForegroundColor Cyan
Write-Host "🚀 Happy Analyzing!" -ForegroundColor Green
Write-Host "=" * 80 -ForegroundColor Cyan
