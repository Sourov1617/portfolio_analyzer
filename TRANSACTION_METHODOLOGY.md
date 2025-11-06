# Portfolio Risk Prediction System
## Transaction-Based LSTM Risk Analysis

> **Analyze investor transactions to predict portfolio risk levels using LSTM neural networks**

---

## 🎯 Overview

This system implements a complete **transaction-based portfolio risk prediction** pipeline following modern machine learning best practices:

1. **Data Collection**: Import investor transaction history
2. **Feature Engineering**: Extract 43+ behavioral and financial features
3. **LSTM Modeling**: Sequence-based risk prediction
4. **Risk Classification**: Low/Medium/High risk levels
5. **Actionable Insights**: Feature importance and recommendations

---

## 📊 Methodology

### 1. Data Collection

**Transaction Data Structure:**
```csv
investor_id, date, stock_symbol, action, quantity, price, portfolio_value
A101, 2023-05-02, AAPL, BUY, 10, 170, 50000
A101, 2023-05-05, TSLA, SELL, 5, 210, 49000
```

**Database Tables:**
- `transaction_records` - Detailed buy/sell history
- `investor_features` - Engineered features over time windows
- `risk_predictions` - LSTM model predictions
- `investor_profiles` - Investor risk profiles

### 2. Feature Engineering (43 Features)

#### **Trading Behavior** (9 features)
- Trading frequency (trades per month)
- Average trade size, Total trades
- Buy count, Sell count, Buy/Sell ratio
- Trade size statistics (median, max, std)

#### **Portfolio Composition** (4 features)
- Portfolio diversification (number of stocks)
- Concentration index (Herfindahl index)
- Sector diversification
- Top holding percentage

#### **Holding Behavior** (5 features)
- Average holding period (days)
- Median, Max, Min holding period
- Holding period standard deviation

#### **Performance Metrics** (7 features)
- Turnover ratio
- Gain/Loss ratio, Win rate
- Realized gains/losses
- Average gain, Average loss
- Total return

#### **Risk Exposure** (9 features)
- Portfolio volatility
- Sharpe ratio, Sortino ratio
- Maximum drawdown
- VaR (95%, 99%), CVaR
- Beta, Alpha

#### **Market Timing** (5 features)
- Buys during high/low volatility
- Sells during high/low volatility
- Market timing score

#### **Behavioral Indicators** (4 features)
- Overtrading score
- Panic selling score
- FOMO buying score

### 3. Risk Labeling

**Classification Approach:**
```python
Risk Score = f(volatility, sharpe_ratio, max_drawdown)

if risk_score >= 5:
    risk_label = 'High'
elif risk_score >= 3:
    risk_label = 'Medium'
else:
    risk_label = 'Low'
```

**Thresholds:**
- **Volatility**: Low < 0.15 < Medium < 0.30 < High
- **Sharpe Ratio**: High > 1.0 > Medium > 0.5 > Low
- **Max Drawdown**: Low < 0.10 < Medium < 0.20 < High

### 4. LSTM Model Architecture

```
Input: (batch_size, sequence_length, 43)
  ↓
Bidirectional LSTM (128 hidden units, 2 layers)
  ↓
Attention Mechanism
  ↓
Batch Normalization
  ↓
├─ Classification Head → Risk Label (Low/Medium/High)
└─ Regression Head → Risk Score (0-100)
```

**Key Features:**
- Bidirectional LSTM for capturing temporal patterns
- Attention mechanism to focus on critical time periods
- Multi-task learning (classification + regression)
- Dropout (0.3) and gradient clipping for regularization

### 5. Training Pipeline

**Data Split:**
- **Train**: 70% (earliest transactions)
- **Validation**: 15% (middle period)
- **Test**: 15% (latest transactions)

**Training Configuration:**
```python
- Sequence Length: 10 time windows
- Batch Size: 32
- Learning Rate: 0.001 with ReduceLROnPlateau
- Optimizer: Adam
- Loss: CrossEntropy + MSE (weighted combination)
- Early Stopping: Patience = 15 epochs
- Max Epochs: 100
```

**Metrics:**
- **Classification**: Accuracy, Precision, Recall, F1-score (per class)
- **Regression**: RMSE, MAE, R², MAPE
- **Financial**: Sharpe ratio improvement, Max drawdown reduction

### 6. Model Evaluation

```python
# Classification Metrics
Precision (Low/Medium/High)
Recall (Low/Medium/High)
F1-Score (macro, weighted)
Confusion Matrix

# Regression Metrics
RMSE: Root Mean Squared Error
MAE: Mean Absolute Error
R²: Coefficient of Determination
MAPE: Mean Absolute Percentage Error
```

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Frontend (React)                     │
│  - Transaction Upload UI (CSV import)                   │
│  - Risk Dashboard (charts, predictions)                 │
│  - Feature Visualization                                │
└─────────────────────────────────────────────────────────┘
                          ↓ HTTPS
┌─────────────────────────────────────────────────────────┐
│                Backend (Node.js + Express)               │
│  /api/transactions  - Upload & manage transactions      │
│  /api/risk/analyze  - Trigger risk analysis             │
│  /api/risk/predictions - Get prediction history         │
│  /api/risk/dashboard - Comprehensive dashboard          │
└─────────────────────────────────────────────────────────┘
                          ↓ HTTP
┌─────────────────────────────────────────────────────────┐
│               ML Service (Python + Flask)                │
│  /analyze-risk      - Extract features + predict        │
│  /extract-features  - Feature engineering only          │
│  /model-info        - Model capabilities                │
└─────────────────────────────────────────────────────────┘
                          ↓ SQL
┌─────────────────────────────────────────────────────────┐
│                   Database (PostgreSQL)                  │
│  - transaction_records                                   │
│  - investor_features                                     │
│  - risk_predictions                                      │
│  - model_training_history                                │
│  - backtesting_results                                   │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Database Setup

```bash
# Create extended schema
cd database
psql -d portfolio_analyzer -f schema.sql
psql -d portfolio_analyzer -f schema_extended.sql
```

### 2. ML Service Setup

```bash
cd ml-service
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install flask flask-cors pandas numpy scikit-learn joblib matplotlib seaborn tqdm
```

### 3. Backend Setup

```bash
cd backend
npm install
# Edit .env file with database credentials
npm run dev
```

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

---

## 📈 Usage Flow

### Step 1: Upload Transactions

```javascript
POST /api/transactions/bulk
{
  "portfolio_id": 1,
  "transactions": [
    {
      "transaction_date": "2023-01-15",
      "stock_symbol": "AAPL",
      "action": "BUY",
      "quantity": 10,
      "price": 150.0
    },
    ...
  ]
}
```

### Step 2: Analyze Risk

```javascript
POST /api/risk/analyze
{
  "portfolio_id": 1,
  "start_date": "2023-01-01",
  "end_date": "2023-12-31"
}

Response:
{
  "features": {
    "trading_frequency": 5.2,
    "portfolio_diversification": 8,
    "turnover_ratio": 0.45,
    "sharpe_ratio": 1.2,
    ...
  },
  "prediction": {
    "risk_score": 45.3,
    "risk_label": "Medium",
    "confidence": 0.87,
    "class_probabilities": {
      "Low": 0.25,
      "Medium": 0.67,
      "High": 0.08
    },
    "risk_factors": [
      "High trading frequency detected",
      "Portfolio concentration above 50%"
    ],
    "recommendations": [
      "Reduce trading frequency by 30%",
      "Add 2-3 more stocks for diversification"
    ]
  }
}
```

### Step 3: View Dashboard

```javascript
GET /api/risk/dashboard

Response:
{
  "current_prediction": {...},
  "current_features": {...},
  "profile": {...},
  "risk_trend": [...],  // Historical predictions
  "transaction_summary": {...}
}
```

---

## 🧠 Training Your Own Model

### Prepare Training Data

```python
from utils.transaction_features import TransactionFeatureEngineer

engineer = TransactionFeatureEngineer(lookback_days=90)

# Load transactions from database
transactions_df = pd.read_sql(
    "SELECT * FROM transaction_records WHERE user_id = %s",
    connection, params=[user_id]
)

# Extract features over time windows
features_df = engineer.create_time_series_features(
    transactions_df,
    window_days=30,
    step_days=7
)

# Compute risk labels
features_df['risk_label'] = features_df.apply(
    lambda row: compute_risk_label(row.to_dict()),
    axis=1
)
```

### Train LSTM Model

```python
from training.train_risk_model import RiskModelTrainer
from models.risk_lstm import PortfolioRiskLSTM

# Prepare sequences
sequences, labels, scores, feature_names = prepare_sequences_from_features(
    features_df,
    sequence_length=10
)

# Split data (70/15/15)
train_seq, train_labels, train_scores, \
val_seq, val_labels, val_scores, \
test_seq, test_labels, test_scores = train_test_split_sequential(
    sequences, labels, scores,
    train_ratio=0.7, val_ratio=0.15
)

# Create datasets
train_dataset = PortfolioRiskDataset(train_seq, train_labels, train_scores)
val_dataset = PortfolioRiskDataset(val_seq, val_labels, val_scores)

train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=32, shuffle=False)

# Initialize model
model = PortfolioRiskLSTM(
    num_features=43,
    hidden_size=128,
    num_layers=2,
    num_classes=3,
    dropout=0.3
)

# Train
trainer = RiskModelTrainer(model, device='cuda', save_dir='./saved_models')
history = trainer.train(
    train_loader, val_loader,
    num_epochs=100,
    learning_rate=0.001,
    patience=15,
    model_name='risk_lstm'
)

# Plot results
trainer.plot_training_history('training_curves.png')
```

---

## 📊 Feature Importance Example

```python
Feature Importance (Top 10):
1. portfolio_volatility       0.285
2. max_drawdown               0.234
3. turnover_ratio             0.156
4. overtrading_score          0.142
5. concentration_index        0.098
6. panic_selling_score        0.067
7. sharpe_ratio              0.054
8. portfolio_diversification  0.048
9. win_rate                   0.042
10. avg_holding_period        0.038
```

---

## 🎯 Expected Performance

**Target Metrics:**
- **Classification Accuracy**: > 75%
- **F1-Score (Macro)**: > 0.70
- **RMSE (Risk Score)**: < 10 points
- **Sharpe Ratio Improvement**: +15-20% after following recommendations
- **Max Drawdown Reduction**: 10-15% improvement

---

## 📁 Project Structure

```
portfolio-analyzer/
├── database/
│   ├── schema.sql              # Base schema
│   └── schema_extended.sql     # Transaction analysis tables
│
├── ml-service/
│   ├── app_risk.py             # Flask ML API
│   ├── models/
│   │   └── risk_lstm.py        # LSTM model architecture
│   ├── utils/
│   │   └── transaction_features.py  # Feature engineering
│   ├── training/
│   │   └── train_risk_model.py      # Training pipeline
│   └── saved_models/           # Trained models
│
├── backend/
│   ├── routes/
│   │   ├── transactions.js     # Transaction management
│   │   └── risk.js             # Risk analysis endpoints
│   └── server.js
│
└── frontend/
    └── src/
        ├── pages/
        │   ├── TransactionUpload.jsx
        │   └── RiskDashboard.jsx
        └── components/
            ├── RiskChart.jsx
            └── FeatureImportanceChart.jsx
```

---

## 🔧 Environment Variables

**Backend (.env):**
```env
DATABASE_URL=postgresql://user:pass@localhost:5432/portfolio_analyzer
JWT_SECRET=your-secret-key
ML_SERVICE_URL=http://localhost:5001
NODE_ENV=development
PORT=5000
```

**ML Service:**
```python
MODEL_VERSION=v1.0.0
DEVICE=cuda  # or 'cpu'
BATCH_SIZE=32
SEQUENCE_LENGTH=10
```

---

## 📚 Key Technologies

- **Backend**: Node.js, Express, PostgreSQL
- **ML**: Python, PyTorch, Flask, Pandas, NumPy
- **Frontend**: React, Recharts, Tailwind CSS
- **Features**: scikit-learn, Technical Analysis
- **Training**: LSTM, Attention, Multi-task Learning

---

## 🎓 References

1. **Modern Portfolio Theory** - Markowitz (1952)
2. **LSTM Networks** - Hochreiter & Schmidhuber (1997)
3. **Attention Mechanisms** - Bahdanau et al. (2014)
4. **Risk Metrics** - Sharpe, Sortino, VaR, CVaR

---

## 📞 Support

For questions about the methodology or implementation:

1. Check `training/train_risk_model.py` for training pipeline
2. See `utils/transaction_features.py` for feature definitions
3. Review `models/risk_lstm.py` for architecture details

---

**Built with ❤️ using PyTorch, React, and PostgreSQL**
