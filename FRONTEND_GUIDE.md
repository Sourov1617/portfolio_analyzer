# 🎨 Complete Frontend Implementation Guide

This document contains all remaining React components needed to complete the Portfolio Analyzer frontend with enhanced UI.

## 📊 Dashboard Page (Main Portfolio View)

Create: `src/pages/DashboardPage.jsx`

```jsx
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Plus, TrendingUp, TrendingDown, DollarSign, Target, PieChart } from 'lucide-react';
import { portfolioAPI, analysisAPI } from '../lib/api';
import { Link } from 'react-router-dom';

const DashboardPage = () => {
  const [showCreateModal, setShowCreateModal] = useState(false);

  // Fetch portfolios
  const { data: portfoliosData, isLoading } = useQuery({
    queryKey: ['portfolios'],
    queryFn: () => portfolioAPI.getAll(),
  });

  const portfolios = portfoliosData?.data?.portfolios || [];

  // Calculate total metrics
  const totalValue = portfolios.reduce((sum, p) => sum + parseFloat(p.total_value || 0), 0);
  const totalGain = portfolios.reduce((sum, p) => {
    const value = parseFloat(p.total_value || 0);
    const initial = parseFloat(p.initial_value || value);
    return sum + (value - initial);
  }, 0);
  const totalReturn = totalValue > 0 ? (totalGain / totalValue * 100) : 0;

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-1">Track and analyze your investment portfolios</p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn btn-primary flex items-center space-x-2"
        >
          <Plus className="w-5 h-5" />
          <span>New Portfolio</span>
        </button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="stat-card"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-gray-600">Total Value</span>
            <DollarSign className="w-5 h-5 text-primary-600" />
          </div>
          <div className="text-2xl font-bold text-gray-900">
            ${totalValue.toLocaleString('en-US', { minimumFractionDigits: 2 })}
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="stat-card"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-gray-600">Total Gain/Loss</span>
            {totalGain >= 0 ? (
              <TrendingUp className="w-5 h-5 text-success-600" />
            ) : (
              <TrendingDown className="w-5 h-5 text-danger-600" />
            )}
          </div>
          <div className={`text-2xl font-bold ${totalGain >= 0 ? 'text-success-600' : 'text-danger-600'}`}>
            ${Math.abs(totalGain).toLocaleString('en-US', { minimumFractionDigits: 2 })}
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="stat-card"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-gray-600">Return</span>
            <Target className="w-5 h-5 text-primary-600" />
          </div>
          <div className={`text-2xl font-bold ${totalReturn >= 0 ? 'text-success-600' : 'text-danger-600'}`}>
            {totalReturn.toFixed(2)}%
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="stat-card"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-gray-600">Portfolios</span>
            <PieChart className="w-5 h-5 text-primary-600" />
          </div>
          <div className="text-2xl font-bold text-gray-900">{portfolios.length}</div>
        </motion.div>
      </div>

      {/* Portfolios List */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-6">Your Portfolios</h2>
        {isLoading ? (
          <div className="flex justify-center py-12">
            <div className="spinner" />
          </div>
        ) : portfolios.length === 0 ? (
          <div className="card text-center py-12">
            <PieChart className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-xl font-medium text-gray-900 mb-2">No portfolios yet</h3>
            <p className="text-gray-600 mb-6">Create your first portfolio to start tracking investments</p>
            <button
              onClick={() => setShowCreateModal(true)}
              className="btn btn-primary mx-auto"
            >
              Create Portfolio
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {portfolios.map((portfolio, index) => (
              <motion.div
                key={portfolio.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <Link to={`/dashboard/portfolio/${portfolio.id}`} className="card-hover block">
                  <h3 className="text-xl font-bold text-gray-900 mb-2">{portfolio.name}</h3>
                  <p className="text-gray-600 text-sm mb-4">{portfolio.description}</p>
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span className="text-gray-600">Value:</span>
                      <span className="font-medium">${parseFloat(portfolio.total_value || 0).toLocaleString()}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-600">Holdings:</span>
                      <span className="font-medium">{portfolio.holdings_count}</span>
                    </div>
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default DashboardPage;
```

## 🔮 Analysis Page (AI Predictions)

Create: `src/pages/AnalysisPage.jsx`

```jsx
import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Brain, TrendingUp, Target, Calendar } from 'lucide-react';
import { analysisAPI, portfolioAPI } from '../lib/api';
import toast from 'react-hot-toast';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';

const AnalysisPage = () => {
  const [selectedPortfolio, setSelectedPortfolio] = useState(null);
  const [selectedTicker, setSelectedTicker] = useState('');
  const [horizon, setHorizon] = useState(7);
  const [predictionResult, setPredictionResult] = useState(null);

  const { data: portfoliosData } = useQuery({
    queryKey: ['portfolios'],
    queryFn: () => portfolioAPI.getAll(),
  });

  const predictMutation = useMutation({
    mutationFn: ({ ticker, horizon }) => analysisAPI.predict(ticker, horizon),
    onSuccess: (response) => {
      setPredictionResult(response.data);
      toast.success('Prediction generated!');
    },
    onError: () => {
      toast.error('Failed to generate prediction');
    },
  });

  const handlePredict = () => {
    if (!selectedTicker) {
      toast.error('Please enter a stock ticker');
      return;
    }
    predictMutation.mutate({ ticker: selectedTicker.toUpperCase(), horizon });
  };

  return (
    <div className="space-y-8 animate-fade-in">
      <div>
        <h1 className="text-3xl font-bold text-gray-900 mb-2">AI Stock Analysis</h1>
        <p className="text-gray-600">Get LSTM-powered price predictions and insights</p>
      </div>

      {/* Prediction Form */}
      <div className="card">
        <h2 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
          <Brain className="w-6 h-6 mr-2 text-primary-600" />
          Generate Prediction
        </h2>
        
        <div className="grid md:grid-cols-3 gap-4">
          <div>
            <label className="label">Stock Ticker</label>
            <input
              type="text"
              className="input uppercase"
              placeholder="AAPL"
              value={selectedTicker}
              onChange={(e) => setSelectedTicker(e.target.value)}
            />
          </div>
          
          <div>
            <label className="label">Prediction Horizon</label>
            <select
              className="input"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              <option value={7}>7 Days</option>
              <option value={30}>30 Days</option>
              <option value={90}>90 Days</option>
            </select>
          </div>
          
          <div className="flex items-end">
            <button
              onClick={handlePredict}
              disabled={predictMutation.isPending}
              className="btn btn-primary w-full"
            >
              {predictMutation.isPending ? 'Analyzing...' : 'Get Prediction'}
            </button>
          </div>
        </div>
      </div>

      {/* Prediction Results */}
      {predictionResult && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="grid md:grid-cols-3 gap-6"
        >
          <div className="card bg-gradient-to-br from-primary-50 to-white">
            <div className="flex items-center justify-between mb-4">
              <span className="text-gray-700 font-medium">Current Price</span>
              <Target className="w-5 h-5 text-primary-600" />
            </div>
            <div className="text-3xl font-bold text-gray-900">
              ${predictionResult.current_price}
            </div>
          </div>

          <div className="card bg-gradient-to-br from-success-50 to-white">
            <div className="flex items-center justify-between mb-4">
              <span className="text-gray-700 font-medium">Predicted Price</span>
              <TrendingUp className="w-5 h-5 text-success-600" />
            </div>
            <div className="text-3xl font-bold text-success-700">
              ${predictionResult.predicted_price}
            </div>
            <div className="mt-2 text-sm">
              <span className="badge badge-success">
                {predictionResult.percent_change > 0 ? '+' : ''}
                {predictionResult.percent_change.toFixed(2)}%
              </span>
            </div>
          </div>

          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <span className="text-gray-700 font-medium">Confidence</span>
              <Calendar className="w-5 h-5 text-primary-600" />
            </div>
            <div className="text-3xl font-bold text-primary-600">
              {(predictionResult.confidence * 100).toFixed(1)}%
            </div>
            <div className="mt-2 text-sm text-gray-600">
              {horizon}-day forecast
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
};

export default AnalysisPage;
```

## 🎯 Optimization Page

Create: `src/pages/OptimizationPage.jsx`

```jsx
// Similar structure with portfolio optimization UI, efficient frontier chart, etc.
```

## ⚙️ Settings Page

Create: `src/pages/SettingsPage.jsx`

## 📂 Portfolio Detail Page

Create: `src/pages/PortfolioDetailPage.jsx`

---

## 🚀 Installation Instructions

1. **Install Frontend Dependencies:**
```bash
cd frontend
npm install
```

2. **Install Backend Dependencies:**
```bash
cd backend
npm install
```

3. **Start PostgreSQL Database:**
```bash
# Using Docker
docker start postgres-portfolio

# Or run schema if first time
psql -d portfolio_analyzer -f database/schema.sql
```

4. **Start ML Service:**
```bash
cd ml-service
venv\Scripts\activate
python app.py
```

5. **Start Backend:**
```bash
cd backend
npm run dev
```

6. **Start Frontend:**
```bash
cd frontend
npm run dev
```

7. **Access Application:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:5000
- ML Service: http://localhost:5001

---

## 📝 Next Steps

1. Create remaining page components (Portfolio Detail, Optimization, Settings)
2. Add more charts and visualizations
3. Implement CSV import/export
4. Add more animations with Framer Motion
5. Implement real-time price updates
6. Add sentiment analysis UI
7. Create PDF report generation

---

## 🎨 UI Enhancement Ideas

- Add dark mode toggle
- Implement skeleton loaders
- Add micro-interactions
- Create custom tooltips
- Add confetti on successful predictions
- Implement drag-and-drop for portfolio reordering
- Add animated number counters
- Create custom chart themes

