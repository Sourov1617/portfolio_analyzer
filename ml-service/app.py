"""
Flask API for ML Service
Serves stock predictions, portfolio optimization, and risk analysis
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import torch
import numpy as np
import pandas as pd
import yfinance as yf
import joblib
import os
import sys
from datetime import datetime, timedelta

# Add models directory to path
sys.path.append(os.path.dirname(__file__))

from models.lstm_model import StockLSTM
from models.optimization import optimize_portfolio
from utils.indicators import calculate_features_for_prediction

app = Flask(__name__)
CORS(app)

# Global variables for loaded models
loaded_models = {}
scaler = None

def load_models():
    """Load trained LSTM models on startup"""
    global loaded_models, scaler
    
    models_dir = os.path.join(os.path.dirname(__file__), 'saved_models')
    
    try:
        # Load 7-day prediction model
        model_7day = StockLSTM(input_size=15, hidden_size=100, num_layers=3, dropout=0.2)
        model_path_7 = os.path.join(models_dir, 'lstm_7day.pth')
        
        if os.path.exists(model_path_7):
            model_7day.load_state_dict(torch.load(model_path_7, map_location='cpu'))
            model_7day.eval()
            loaded_models['7day'] = model_7day
            print("✓ Loaded 7-day prediction model")
        else:
            print(f"⚠ 7-day model not found at {model_path_7}")
        
        # Load 30-day model if exists
        model_path_30 = os.path.join(models_dir, 'lstm_30day.pth')
        if os.path.exists(model_path_30):
            model_30day = StockLSTM(input_size=15, hidden_size=100, num_layers=3, dropout=0.2)
            model_30day.load_state_dict(torch.load(model_path_30, map_location='cpu'))
            model_30day.eval()
            loaded_models['30day'] = model_30day
            print("✓ Loaded 30-day prediction model")
        
        # Load scaler
        scaler_path = os.path.join(os.path.dirname(__file__), 'data', 'scaler.pkl')
        if os.path.exists(scaler_path):
            scaler = joblib.load(scaler_path)
            print("✓ Loaded data scaler")
        else:
            print(f"⚠ Scaler not found at {scaler_path}")
            
    except Exception as e:
        print(f"✗ Error loading models: {str(e)}")

# Load models on startup
load_models()

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'models_loaded': list(loaded_models.keys()),
        'scaler_loaded': scaler is not None,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/predict', methods=['POST'])
def predict_stock():
    """
    Predict stock price
    
    Request body:
    {
        "ticker": "AAPL",
        "horizon": 7  // 7, 30, or 90 days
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
    """
    try:
        data = request.json
        ticker = data.get('ticker', '').upper()
        horizon = data.get('horizon', 7)
        
        if not ticker:
            return jsonify({'error': 'Ticker is required'}), 400
        
        # Select appropriate model
        model_key = f'{horizon}day'
        if model_key not in loaded_models:
            # Default to 7-day model
            model_key = '7day'
            if model_key not in loaded_models:
                return jsonify({'error': 'No trained models available'}), 503
        
        model = loaded_models[model_key]
        
        # Download recent stock data
        print(f"Downloading data for {ticker}...")
        stock_data = yf.download(ticker, period='1y', interval='1d', progress=False)
        
        if stock_data.empty:
            return jsonify({'error': f'No data found for ticker {ticker}'}), 404
        
        # Prepare features
        df_features = calculate_features_for_prediction(stock_data)
        
        if len(df_features) < 60:
            return jsonify({'error': f'Insufficient data for {ticker}'}), 400
        
        # Scale data
        if scaler is None:
            return jsonify({'error': 'Scaler not loaded'}), 503
        
        scaled_data = scaler.transform(df_features)
        
        # Take last 60 days as input
        X = scaled_data[-60:]
        X_tensor = torch.FloatTensor(X).unsqueeze(0)  # Add batch dimension
        
        # Predict
        with torch.no_grad():
            prediction, attention_weights = model(X_tensor)
        
        predicted_scaled = prediction[0][0].item()
        
        # Inverse transform prediction
        # Create dummy array with all features
        dummy = np.zeros((1, df_features.shape[1]))
        dummy[0, 3] = predicted_scaled  # Close price is at index 3
        predicted_price = scaler.inverse_transform(dummy)[0, 3]
        
        # Get current price
        current_price = float(stock_data['Close'].iloc[-1])
        
        # Calculate metrics
        percent_change = ((predicted_price - current_price) / current_price) * 100
        trend = 'up' if predicted_price > current_price else 'down'
        
        # Confidence score (simplified - you can make this more sophisticated)
        confidence = min(0.95, max(0.60, 0.85 - abs(percent_change) / 100))
        
        result = {
            'ticker': ticker,
            'current_price': round(current_price, 2),
            'predicted_price': round(predicted_price, 2),
            'horizon_days': horizon,
            'confidence': round(confidence, 2),
            'trend': trend,
            'percent_change': round(percent_change, 2),
            'prediction_date': datetime.now().strftime('%Y-%m-%d'),
            'target_date': (datetime.now() + timedelta(days=horizon)).strftime('%Y-%m-%d')
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Failed to generate prediction'
        }), 500

@app.route('/optimize', methods=['POST'])
def optimize():
    """
    Optimize portfolio allocation
    
    Request body:
    {
        "tickers": ["AAPL", "GOOGL", "MSFT"],
        "current_weights": {"AAPL": 0.4, "GOOGL": 0.3, "MSFT": 0.3},
        "risk_tolerance": "moderate"
    }
    """
    try:
        data = request.json
        tickers = data.get('tickers', [])
        current_weights = data.get('current_weights', {})
        risk_tolerance = data.get('risk_tolerance', 'moderate')
        
        if not tickers:
            return jsonify({'error': 'Tickers list is required'}), 400
        
        # Run optimization
        result = optimize_portfolio(
            tickers=tickers,
            current_weights=current_weights,
            risk_tolerance=risk_tolerance
        )
        
        if 'error' in result:
            return jsonify(result), 500
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Failed to optimize portfolio'
        }), 500

@app.route('/risk-metrics', methods=['POST'])
def calculate_risk():
    """
    Calculate portfolio risk metrics
    
    Request body:
    {
        "holdings": [
            {"ticker": "AAPL", "weight": 0.4},
            {"ticker": "GOOGL", "weight": 0.3},
            {"ticker": "MSFT", "weight": 0.3}
        ]
    }
    """
    try:
        data = request.json
        holdings = data.get('holdings', [])
        
        if not holdings:
            return jsonify({'error': 'Holdings are required'}), 400
        
        # Extract tickers and weights
        tickers = [h['ticker'] for h in holdings]
        weights = np.array([h['weight'] for h in holdings])
        
        # Download data
        stock_data = yf.download(tickers, period='1y', interval='1d', progress=False)['Close']
        
        if isinstance(stock_data, pd.Series):
            stock_data = stock_data.to_frame()
        
        # Calculate returns
        returns = stock_data.pct_change().dropna()
        
        # Portfolio returns
        portfolio_returns = (returns * weights).sum(axis=1)
        
        # Risk metrics
        portfolio_volatility = portfolio_returns.std() * np.sqrt(252)
        portfolio_return = portfolio_returns.mean() * 252
        sharpe_ratio = (portfolio_return - 0.02) / portfolio_volatility
        
        # Downside deviation (Sortino ratio)
        downside_returns = portfolio_returns[portfolio_returns < 0]
        downside_deviation = downside_returns.std() * np.sqrt(252)
        sortino_ratio = (portfolio_return - 0.02) / downside_deviation if len(downside_returns) > 0 else 0
        
        # Maximum drawdown
        cumulative_returns = (1 + portfolio_returns).cumprod()
        running_max = cumulative_returns.expanding().max()
        drawdown = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Value at Risk (VaR) 95%
        var_95 = np.percentile(portfolio_returns, 5)
        
        # Conditional VaR (CVaR)
        cvar_95 = portfolio_returns[portfolio_returns <= var_95].mean()
        
        # Beta (vs S&P 500)
        spy_data = yf.download('SPY', period='1y', interval='1d', progress=False)['Close']
        spy_returns = spy_data.pct_change().dropna()
        
        # Align dates
        aligned_returns = pd.concat([portfolio_returns, spy_returns], axis=1, join='inner')
        covariance = aligned_returns.cov().iloc[0, 1]
        market_variance = aligned_returns.iloc[:, 1].var()
        beta = covariance / market_variance if market_variance > 0 else 1.0
        
        # Alpha
        risk_free_rate = 0.02
        expected_return = risk_free_rate + beta * (spy_returns.mean() * 252 - risk_free_rate)
        alpha = portfolio_return - expected_return
        
        result = {
            'annual_return': float(portfolio_return),
            'annual_volatility': float(portfolio_volatility),
            'sharpe_ratio': float(sharpe_ratio),
            'sortino_ratio': float(sortino_ratio),
            'max_drawdown': float(max_drawdown),
            'beta': float(beta),
            'alpha': float(alpha),
            'var_95': float(var_95),
            'cvar_95': float(cvar_95),
            'calculated_at': datetime.now().isoformat()
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Failed to calculate risk metrics'
        }), 500

@app.route('/batch-predict', methods=['POST'])
def batch_predict():
    """
    Predict prices for multiple stocks at once
    
    Request body:
    {
        "tickers": ["AAPL", "GOOGL", "MSFT"],
        "horizon": 7
    }
    """
    try:
        data = request.json
        tickers = data.get('tickers', [])
        horizon = data.get('horizon', 7)
        
        results = []
        
        for ticker in tickers:
            # Call predict endpoint for each ticker
            pred_result = predict_stock.__wrapped__(
                request=type('Request', (), {'json': {'ticker': ticker, 'horizon': horizon}})()
            )
            
            if isinstance(pred_result, tuple):
                results.append(pred_result[0].json)
            else:
                results.append(pred_result.json)
        
        return jsonify({'predictions': results})
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Failed to generate batch predictions'
        }), 500

if __name__ == '__main__':
    print("="*80)
    print("Portfolio Analyzer ML Service")
    print("="*80)
    print(f"Models loaded: {list(loaded_models.keys())}")
    print(f"Scaler loaded: {scaler is not None}")
    print("Starting Flask server on http://localhost:5001")
    print("="*80)
    
    app.run(host='0.0.0.0', port=5001, debug=True)
