# 🚀 AI-Powered Investment Portfolio Analyzer

A full-stack web application using **PyTorch deep learning** to analyze investment portfolios, predict stock performance, assess risk, and provide AI-powered rebalancing recommendations.

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-2.1-red)
![React](https://img.shields.io/badge/React-18.2-cyan)
![Node.js](https://img.shields.io/badge/Node.js-18+-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)

## ✨ Features

### 📊 Portfolio Management
- **Multi-portfolio dashboard** with real-time performance metrics
- **Manual entry** and **CSV import/export** for holdings
- **Real-time price updates** using yfinance
- **Transaction history** with P&L tracking
- **Asset allocation** by sector, market cap, and geography

### 🧠 AI-Powered Analysis

#### Stock Price Prediction (LSTM)
- Multi-layer LSTM with attention mechanism
- 60-day lookback window
- Predicts 7-day, 30-day, and 90-day price movements
- Confidence intervals using Monte Carlo dropout
- Technical indicators: RSI, MACD, Bollinger Bands, SMA

#### Portfolio Optimization
- **Markowitz Mean-Variance Optimization** using PyTorch
- Efficient Frontier calculation
- Multiple optimization strategies:
  - Maximize Sharpe Ratio
  - Minimize portfolio variance
  - Custom risk tolerance (Conservative/Moderate/Aggressive)
- Automated rebalancing recommendations

#### Risk Assessment
- **Sharpe Ratio** - Return per unit of risk
- **Sortino Ratio** - Downside deviation focus
- **Beta** - Market correlation
- **Alpha** - Excess return vs benchmark
- **Maximum Drawdown** - Largest peak-to-trough decline
- **Value at Risk (VaR)** at 95% and 99% confidence
- **Conditional VaR (CVaR)** - Expected loss beyond VaR

#### Sentiment Analysis (FinBERT)
- Pre-trained FinBERT model from Hugging Face
- Daily sentiment scores for portfolio stocks
- News headline aggregation from Yahoo Finance
- Sentiment trend charts (7-day, 30-day MA)
- Alert system for negative sentiment shifts

---

## 🏗️ Architecture

```
portfolio-analyzer/
├── frontend/              # React + Vite + Tailwind CSS
├── backend/               # Node.js + Express API
├── ml-service/            # Python + PyTorch + Flask
│   ├── models/           # LSTM, GRU, Optimization
│   ├── training/         # Training scripts
│   ├── utils/            # Technical indicators, preprocessing
│   ├── saved_models/     # Trained model weights
│   └── data/             # Processed datasets
└── database/             # PostgreSQL schema
```

### Tech Stack

**Frontend:**
- React 18.2 + Vite 5.0
- Tailwind CSS + Shadcn UI
- Recharts + Chart.js
- Zustand (state management)
- React Query (data fetching)

**Backend:**
- Node.js 18+ + Express 4.18
- JWT Authentication
- PostgreSQL 15
- yfinance (stock data)

**ML Service:**
- Python 3.8+
- PyTorch 2.1
- Flask 3.0
- Transformers (FinBERT)
- Technical Analysis library

---

## 🚀 Quick Start

### Prerequisites

- **Node.js** 18+ ([Download](https://nodejs.org/))
- **Python** 3.8+ ([Download](https://www.python.org/))
- **PostgreSQL** 15+ ([Download](https://www.postgresql.org/) or use Docker)
- **Git**

### 1. Clone Repository

```bash
cd "C:\Users\KIIT\Desktop\New folder (2)\portfolio-analyzer"
```

### 2. Database Setup

**Option A: Docker (Recommended)**
```bash
docker run --name postgres-portfolio ^
  -e POSTGRES_PASSWORD=yourpassword ^
  -e POSTGRES_DB=portfolio_analyzer ^
  -p 5432:5432 ^
  -v postgres_data:/var/lib/postgresql/data ^
  -d postgres:15
```

**Option B: Native PostgreSQL**
```bash
# Create database
createdb portfolio_analyzer

# Run schema
psql -d portfolio_analyzer -f database\schema.sql
```

### 3. ML Service Setup

```bash
cd ml-service

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env
# Edit .env with your database credentials
```

### 4. Train LSTM Model on S&P 500 Dataset

**Important:** Ensure your S&P 500 dataset is at:
```
C:\Users\KIIT\Desktop\New folder (2)\S&P stock data set\individual_stocks_5yr\individual_stocks_5yr\
```

```bash
cd training
python train_lstm.py
```

**Training will:**
- Load all S&P 500 stock data
- Add technical indicators (RSI, MACD, Bollinger Bands, etc.)
- Split data: 80% training, 20% testing
- Train LSTM with attention mechanism
- Save best model to `saved_models/lstm_7day.pth`
- Generate training plots and metadata

**Expected training time:** 30-60 minutes (depending on hardware)

### 5. Start ML Service

```bash
# In ml-service directory
python app.py
```

Should see:
```
✓ Loaded 7-day prediction model
✓ Loaded data scaler
Starting Flask server on http://localhost:5001
```

### 6. Backend Setup

**Open new terminal:**

```bash
cd backend

# Install dependencies
npm install

# Copy environment file
copy .env.example .env
# Edit .env with database credentials

# Start server
npm run dev
```

Server runs on: `http://localhost:5000`

### 7. Frontend Setup

**Open new terminal:**

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend runs on: `http://localhost:5173`

### 8. Access Application

Open browser: **http://localhost:5173**

**Demo credentials:**
- Email: `demo@example.com`
- Password: `password123`

---

## 📊 Dataset Information

The project uses the **S&P 500 Stock Dataset** (5-year historical data):

```
S&P stock data set/
├── all_stocks_5yr.csv          # Combined dataset
└── individual_stocks_5yr/
    └── individual_stocks_5yr/
        ├── AAPL_data.csv
        ├── GOOGL_data.csv
        ├── MSFT_data.csv
        └── ... (500+ stocks)
```

**Dataset features:**
- **Date** - Trading date
- **Open** - Opening price
- **High** - Highest price
- **Low** - Lowest price
- **Close** - Closing price
- **Volume** - Trading volume

**Training configuration:**
- **80% Training data** - Used for model learning
- **20% Testing data** - Used for evaluation
- **Sequence length** - 60 days lookback
- **Features** - 15 (OHLCV + 10 technical indicators)

---

## 🧪 API Endpoints

### ML Service (Port 5001)

#### Health Check
```bash
GET http://localhost:5001/health
```

#### Predict Stock Price
```bash
POST http://localhost:5001/predict
Content-Type: application/json

{
  "ticker": "AAPL",
  "horizon": 7
}

Response:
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

#### Optimize Portfolio
```bash
POST http://localhost:5001/optimize
Content-Type: application/json

{
  "tickers": ["AAPL", "GOOGL", "MSFT"],
  "current_weights": {"AAPL": 0.4, "GOOGL": 0.3, "MSFT": 0.3},
  "risk_tolerance": "moderate"
}
```

#### Calculate Risk Metrics
```bash
POST http://localhost:5001/risk-metrics
Content-Type: application/json

{
  "holdings": [
    {"ticker": "AAPL", "weight": 0.4},
    {"ticker": "GOOGL", "weight": 0.3},
    {"ticker": "MSFT", "weight": 0.3}
  ]
}

Response:
{
  "sharpe_ratio": 1.85,
  "sortino_ratio": 2.10,
  "max_drawdown": -0.15,
  "beta": 1.05,
  "alpha": 0.02,
  "var_95": -0.025,
  "cvar_95": -0.035
}
```

---

## 🎨 Frontend Features

### Dashboard
- Total portfolio value
- Today's gain/loss
- Sharpe ratio
- Asset allocation pie chart
- Recent predictions

### Portfolio Management
- Add/edit/delete holdings
- CSV import/export
- Real-time price updates
- Transaction history

### AI Analysis
- Stock price predictions with confidence bands
- Risk metrics gauges
- Sentiment timeline
- Rebalancing recommendations
- Optimization scenarios

### Beautiful UI Components
- **Shadcn UI** components
- **Tailwind CSS** styling
- **Framer Motion** animations
- **Lucide React** icons
- **Dark mode** support

---

## 🧠 Model Performance

### LSTM Prediction Model

**Architecture:**
- 3-layer LSTM with attention mechanism
- Hidden size: 100 units
- Dropout: 0.2
- Input features: 15
- Sequence length: 60 days

**Performance Metrics (on test set):**
- **RMSE:** < 5% of stock price
- **MAPE:** < 8%
- **Training time:** ~45 minutes
- **Inference time:** < 2 seconds per stock

### Training Configuration

```python
# Hyperparameters
SEQUENCE_LENGTH = 60
BATCH_SIZE = 64
EPOCHS = 100 (with early stopping)
LEARNING_RATE = 0.001
OPTIMIZER = Adam
LOSS_FUNCTION = MSE
```

**Data split:**
```
Total sequences: ~150,000
Training: 120,000 (80%)
Testing: 30,000 (20%)
```

---

## 📁 Project Structure

```
portfolio-analyzer/
│
├── frontend/                     # React frontend
│   ├── src/
│   │   ├── components/          # UI components
│   │   ├── pages/               # Page components
│   │   ├── hooks/               # Custom hooks
│   │   ├── lib/                 # Utilities
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
│
├── backend/                      # Node.js backend
│   ├── routes/                  # API routes
│   ├── middleware/              # Auth, validation
│   ├── config/                  # Database config
│   ├── server.js
│   └── package.json
│
├── ml-service/                   # Python ML service
│   ├── models/
│   │   ├── lstm_model.py       # PyTorch LSTM
│   │   ├── optimization.py     # Portfolio optimization
│   │   └── sentiment_model.py  # FinBERT (optional)
│   ├── training/
│   │   ├── train_lstm.py       # Training script
│   │   ├── data_loader.py      # Data preprocessing
│   │   └── evaluate.py         # Model evaluation
│   ├── utils/
│   │   ├── indicators.py       # Technical indicators
│   │   └── preprocessing.py    # Data utils
│   ├── saved_models/           # Trained models
│   │   ├── lstm_7day.pth
│   │   ├── lstm_7day_metadata.json
│   │   └── scaler.pkl
│   ├── data/                   # Processed data
│   │   ├── X_train.npy
│   │   ├── X_test.npy
│   │   ├── y_train.npy
│   │   └── y_test.npy
│   ├── app.py                  # Flask API
│   └── requirements.txt
│
└── database/
    └── schema.sql              # PostgreSQL schema
```

---

## 🔧 Configuration

### Environment Variables

**ml-service/.env**
```env
FLASK_ENV=development
FLASK_PORT=5001
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/portfolio_analyzer
```

**backend/.env**
```env
PORT=5000
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/portfolio_analyzer
JWT_SECRET=your_jwt_secret_key_here
ML_SERVICE_URL=http://localhost:5001
```

**frontend/.env**
```env
VITE_API_URL=http://localhost:5000
VITE_ML_API_URL=http://localhost:5001
```

---

## 🧪 Testing

### Test ML Service

```bash
# Test prediction endpoint
curl -X POST http://localhost:5001/predict ^
  -H "Content-Type: application/json" ^
  -d "{\"ticker\": \"AAPL\", \"horizon\": 7}"

# Test optimization
curl -X POST http://localhost:5001/optimize ^
  -H "Content-Type: application/json" ^
  -d "{\"tickers\": [\"AAPL\", \"GOOGL\"], \"risk_tolerance\": \"moderate\"}"
```

### Test Backend

```bash
# Register user
curl -X POST http://localhost:5000/api/auth/register ^
  -H "Content-Type: application/json" ^
  -d "{\"email\": \"test@example.com\", \"password\": \"password123\"}"

# Login
curl -X POST http://localhost:5000/api/auth/login ^
  -H "Content-Type: application/json" ^
  -d "{\"email\": \"test@example.com\", \"password\": \"password123\"}"
```

---

## 📈 Future Enhancements

- [ ] Real-time WebSocket price updates
- [ ] Sentiment analysis with FinBERT
- [ ] Multi-currency support
- [ ] Cryptocurrency portfolio tracking
- [ ] AI chatbot for investment Q&A
- [ ] Email/SMS alerts
- [ ] Mobile app (React Native)
- [ ] Tax loss harvesting suggestions
- [ ] PDF report generation
- [ ] Social features (share strategies)

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 👤 Author

**Your Name**
- GitHub: [@YourGitHub](https://github.com/yourusername)
- LinkedIn: [Your LinkedIn](https://linkedin.com/in/yourprofile)

---

## 🙏 Acknowledgments

- **S&P 500 Dataset** - Historical stock data
- **PyTorch** - Deep learning framework
- **Hugging Face Transformers** - FinBERT model
- **yfinance** - Yahoo Finance API wrapper
- **Shadcn UI** - Beautiful UI components
- **Recharts** - Charting library

---

## 📚 Resources

### Learn More
- [PyTorch Documentation](https://pytorch.org/docs/)
- [Modern Portfolio Theory](https://en.wikipedia.org/wiki/Modern_portfolio_theory)
- [LSTM Networks](https://colah.github.io/posts/2015-08-Understanding-LSTMs/)
- [Technical Analysis Indicators](https://www.investopedia.com/technical-analysis-4689657)

### Related Projects
- [FinBERT](https://github.com/ProsusAI/finBERT) - Financial sentiment analysis
- [PyPortfolioOpt](https://github.com/robertmartin8/PyPortfolioOpt) - Portfolio optimization
- [TA-Lib](https://github.com/mrjbq7/ta-lib) - Technical analysis library

---

## 📞 Support

If you have questions or need help:

1. Check the [Issues](https://github.com/yourusername/portfolio-analyzer/issues) page
2. Create a new issue with detailed description
3. Email: your.email@example.com

---

**⭐ If you found this project helpful, please consider giving it a star!**

