# 🚀 Quick Setup Guide - AI Portfolio Analyzer

Follow these steps to get the application running on your machine.

## ✅ Prerequisites Check

Before starting, ensure you have:
- [ ] **Python 3.8+** installed (`python --version`)
- [ ] **Node.js 18+** installed (`node --version`)
- [ ] **PostgreSQL 15+** running
- [ ] **S&P 500 Dataset** at correct location

---

## 📦 Step-by-Step Installation

### Step 1: Database Setup (5 minutes)

**Option A: Using Docker (Easiest)**
```bash
docker run --name postgres-portfolio ^
  -e POSTGRES_PASSWORD=portfolio123 ^
  -e POSTGRES_DB=portfolio_analyzer ^
  -p 5432:5432 ^
  -d postgres:15
```

**Option B: Existing PostgreSQL**
```bash
# Create database
createdb portfolio_analyzer

# Run schema
cd "C:\Users\KIIT\Desktop\New folder (2)\portfolio-analyzer\database"
psql -d portfolio_analyzer -f schema.sql
```

✅ **Verify:** Database should have 8 tables (users, portfolios, holdings, etc.)

---

### Step 2: ML Service Setup (10 minutes)

```bash
cd "C:\Users\KIIT\Desktop\New folder (2)\portfolio-analyzer\ml-service"

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install PyTorch and dependencies
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# Create .env file
copy .env.example .env
```

**Edit `.env` file:**
```env
FLASK_ENV=development
FLASK_PORT=5001
DATABASE_URL=postgresql://postgres:portfolio123@localhost:5432/portfolio_analyzer
```

✅ **Verify:** Run `python -c "import torch; print(torch.__version__)"` → Should show PyTorch version

---

### Step 3: Train LSTM Model (30-60 minutes)

**Important:** Ensure S&P 500 dataset is at:
```
C:\Users\KIIT\Desktop\New folder (2)\S&P stock data set\individual_stocks_5yr\individual_stocks_5yr\
```

The folder should contain CSV files like:
- `AAPL_data.csv`
- `GOOGL_data.csv`
- `MSFT_data.csv`
- etc.

```bash
# Still in ml-service directory
cd training
python quick_train.py
```

**What happens during training:**
1. Loads 500+ stock CSV files
2. Adds 10 technical indicators to each stock
3. Creates 60-day sequences
4. Splits 80% training / 20% testing
5. Trains 3-layer LSTM with attention
6. Saves best model to `saved_models/lstm_7day.pth`

**Expected output:**
```
Epoch [  1/100] | Train Loss: 0.052341 | Val Loss: 0.048123 | Val RMSE: 0.219371 | Val MAPE: 3.45%
Epoch [  2/100] | Train Loss: 0.045211 | Val Loss: 0.043567 | Val RMSE: 0.208721 | Val MAPE: 3.12%
...
✓ Model saved! (Val Loss improved to 0.023456)
✓ Training Complete!
```

✅ **Verify:** Check that `ml-service/saved_models/lstm_7day.pth` exists (~40 MB file)

---

### Step 4: Start ML Service (1 minute)

```bash
# From ml-service directory
cd ..
python app.py
```

**Expected output:**
```
✓ Loaded 7-day prediction model
✓ Loaded data scaler
Starting Flask server on http://localhost:5001
```

**Test it:**
```bash
# Open new terminal
curl http://localhost:5001/health
```

Should return:
```json
{
  "status": "healthy",
  "models_loaded": ["7day"],
  "scaler_loaded": true
}
```

✅ **Keep this terminal running!**

---

### Step 5: Backend Setup (5 minutes)

**Open NEW terminal:**

```bash
cd "C:\Users\KIIT\Desktop\New folder (2)\portfolio-analyzer\backend"

# Install dependencies
npm install

# Create .env file
copy .env.example .env
```

**Edit `backend\.env`:**
```env
PORT=5000
DATABASE_URL=postgresql://postgres:portfolio123@localhost:5432/portfolio_analyzer
JWT_SECRET=super_secret_key_change_in_production
ML_SERVICE_URL=http://localhost:5001
NODE_ENV=development
```

**Start backend:**
```bash
npm run dev
```

**Expected output:**
```
Server running on port 5000
✓ Database connected
```

**Test it:**
```bash
# Open new terminal
curl http://localhost:5000/api/health
```

✅ **Keep this terminal running!**

---

### Step 6: Frontend Setup (5 minutes)

**Open NEW terminal:**

```bash
cd "C:\Users\KIIT\Desktop\New folder (2)\portfolio-analyzer\frontend"

# Initialize Vite React project (if not done)
npm create vite@latest . -- --template react
npm install

# Install dependencies
npm install axios react-query zustand react-router-dom react-hook-form zod
npm install recharts react-chartjs-2 chart.js
npm install tailwindcss postcss autoprefixer -D
npm install lucide-react react-hot-toast

# Initialize Tailwind
npx tailwindcss init -p

# Create .env file
echo VITE_API_URL=http://localhost:5000 > .env
echo VITE_ML_API_URL=http://localhost:5001 >> .env

# Start development server
npm run dev
```

**Expected output:**
```
  VITE v5.0.0  ready in 500 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
```

✅ **Open browser:** http://localhost:5173

---

## 🎯 Quick Test

### Test Prediction API

```bash
curl -X POST http://localhost:5001/predict ^
  -H "Content-Type: application/json" ^
  -d "{\"ticker\": \"AAPL\", \"horizon\": 7}"
```

**Expected response:**
```json
{
  "ticker": "AAPL",
  "current_price": 175.50,
  "predicted_price": 180.25,
  "horizon_days": 7,
  "confidence": 0.85,
  "trend": "up",
  "percent_change": 2.71
}
```

### Test Portfolio Optimization

```bash
curl -X POST http://localhost:5001/optimize ^
  -H "Content-Type: application/json" ^
  -d "{\"tickers\": [\"AAPL\", \"GOOGL\", \"MSFT\"], \"risk_tolerance\": \"moderate\"}"
```

---

## 🐛 Troubleshooting

### Issue: "Port 5000 already in use"

**Solution:**
```bash
# Find process using port
netstat -ano | findstr :5000

# Kill process
taskkill /PID <process_id> /F
```

### Issue: "Module 'torch' not found"

**Solution:**
```bash
# Activate virtual environment
cd ml-service
venv\Scripts\activate

# Reinstall PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

### Issue: "PostgreSQL connection refused"

**Solution:**
```bash
# Check if PostgreSQL is running
docker ps  # If using Docker

# Or check Windows services
services.msc
# Look for "postgresql-x64-15"
```

### Issue: "Cannot find S&P dataset"

**Solution:**
- Ensure dataset is at: `C:\Users\KIIT\Desktop\New folder (2)\S&P stock data set\individual_stocks_5yr\individual_stocks_5yr\`
- Check that folder contains `.csv` files
- Run: `dir "C:\Users\KIIT\Desktop\New folder (2)\S&P stock data set\individual_stocks_5yr\individual_stocks_5yr\*.csv"`

### Issue: Training fails with "Insufficient data"

**Solution:**
- Verify CSV files have correct columns: `date, open, high, low, close, volume`
- Check that files contain at least 500 rows of data
- Try with a smaller subset first

---

## ✅ Final Checklist

After completing all steps, you should have:

- [ ] PostgreSQL running with `portfolio_analyzer` database
- [ ] ML Service running on `http://localhost:5001`
- [ ] Backend API running on `http://localhost:5000`
- [ ] Frontend running on `http://localhost:5173`
- [ ] Trained LSTM model at `ml-service/saved_models/lstm_7day.pth`
- [ ] Can make prediction requests successfully

---

## 🎉 You're Ready!

**Access the application:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:5000
- ML Service: http://localhost:5001
- API Docs: http://localhost:5000/api-docs (if implemented)

**Demo credentials:**
- Email: `demo@example.com`
- Password: `password123`

---

## 📝 Next Steps

1. **Explore the Dashboard** - Add some test portfolios
2. **Test Predictions** - Get AI predictions for your stocks
3. **Run Optimization** - See recommended allocations
4. **Check Risk Metrics** - Analyze portfolio risk
5. **Customize UI** - Enhance the frontend design

---

## 🆘 Need Help?

- Check `README.md` for detailed documentation
- Review training logs in `ml-service/saved_models/`
- Check browser console for frontend errors
- Review terminal output for backend/ML errors

**Common Commands:**

```bash
# Restart ML Service
cd ml-service
venv\Scripts\activate
python app.py

# Restart Backend
cd backend
npm run dev

# Restart Frontend
cd frontend
npm run dev

# Retrain Model
cd ml-service\training
python quick_train.py
```

---

**Happy Analyzing! 📊💹**
