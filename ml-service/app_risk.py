"""
Flask ML Service for Portfolio Risk Prediction
Serves LSTM model predictions and feature engineering
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import torch
import pandas as pd
import numpy as np
import joblib
from pathlib import Path
import sys
import traceback

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

from models.risk_lstm import PortfolioRiskLSTM
from utils.transaction_features import TransactionFeatureEngineer, compute_risk_label

app = Flask(__name__)
CORS(app)

# Global variables for model and feature engineer
MODEL = None
SCALER = None
LABEL_ENCODER = None
FEATURE_ENGINEER = None
MODEL_VERSION = "v1.0.0"

def load_model():
    """Load trained LSTM model"""
    global MODEL, SCALER, LABEL_ENCODER
    
    model_path = Path('saved_models/risk_lstm_best.pth')
    
    if model_path.exists():
        print("Loading trained model...")
        checkpoint = torch.load(model_path, map_location='cpu')
        
        # Initialize model with same architecture
        MODEL = PortfolioRiskLSTM(
            num_features=43,  # Number of engineered features
            hidden_size=128,
            num_layers=2,
            num_classes=3,
            dropout=0.3
        )
        MODEL.load_state_dict(checkpoint['model_state_dict'])
        MODEL.eval()
        
        # Load scaler and label encoder
        scaler_path = Path('saved_models/scaler.pkl')
        encoder_path = Path('saved_models/label_encoder.pkl')
        
        if scaler_path.exists():
            SCALER = joblib.load(scaler_path)
        if encoder_path.exists():
            LABEL_ENCODER = joblib.load(encoder_path)
        
        print(f"✓ Model loaded: {MODEL_VERSION}")
    else:
        print("⚠ No trained model found. Running in feature extraction mode only.")

@app.before_first_request
def initialize():
    """Initialize model and feature engineer on startup"""
    global FEATURE_ENGINEER
    FEATURE_ENGINEER = TransactionFeatureEngineer(lookback_days=90)
    load_model()
    print("="*60)
    print("Portfolio Risk ML Service Started")
    print("="*60)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': MODEL is not None,
        'model_version': MODEL_VERSION,
        'feature_engineer_ready': FEATURE_ENGINEER is not None
    })

@app.route('/analyze-risk', methods=['POST'])
def analyze_risk():
    """
    Analyze investor risk from transaction history
    
    Request body:
    {
        "transactions": [
            {
                "transaction_date": "2023-01-15",
                "stock_symbol": "AAPL",
                "action": "BUY",
                "quantity": 10,
                "price": 150.0,
                "transaction_value": 1500.0,
                "portfolio_value_at_time": 50000,
                ...
            },
            ...
        ],
        "user_id": 123
    }
    
    Response:
    {
        "features": {...},
        "prediction": {
            "risk_score": 65.5,
            "risk_label": "Medium",
            "confidence": 0.85,
            "class_probabilities": {"Low": 0.1, "Medium": 0.75, "High": 0.15},
            ...
        }
    }
    """
    try:
        data = request.json
        transactions = data.get('transactions', [])
        user_id = data.get('user_id')
        
        if not transactions:
            return jsonify({'error': 'No transactions provided'}), 400
        
        # Convert to DataFrame
        df = pd.DataFrame(transactions)
        
        # Extract features
        features = FEATURE_ENGINEER.compute_features_for_investor(df)
        
        # Compute rule-based risk label as fallback
        rule_based_label = compute_risk_label(features)
        
        # If model is loaded, get ML prediction
        if MODEL is not None and SCALER is not None:
            prediction = predict_risk_with_model(features)
        else:
            # Fallback to rule-based prediction
            prediction = {
                'risk_score': 50.0 if rule_based_label == 'Medium' else (30.0 if rule_based_label == 'Low' else 70.0),
                'risk_label': rule_based_label,
                'confidence': 0.5,
                'class_probabilities': {'Low': 0.33, 'Medium': 0.34, 'High': 0.33},
                'predicted_volatility': features.get('portfolio_volatility', 0),
                'predicted_max_drawdown': features.get('max_drawdown', 0),
                'predicted_sharpe_ratio': features.get('sharpe_ratio', 0),
                'feature_importance': {},
                'top_risk_features': [],
                'risk_factors': identify_risk_factors(features),
                'recommendations': generate_recommendations(features),
                'model_version': 'rule-based'
            }
        
        return jsonify({
            'features': features,
            'prediction': prediction
        })
        
    except Exception as e:
        print(f"Error in analyze_risk: {str(e)}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

def predict_risk_with_model(features: dict) -> dict:
    """Make prediction using trained LSTM model"""
    try:
        # Convert features to array
        feature_order = [
            'trading_frequency', 'avg_trade_size', 'total_trades', 'buy_count', 
            'sell_count', 'buy_sell_ratio', 'portfolio_diversification', 
            'concentration_index', 'sector_diversification', 'top_holding_percentage',
            'avg_holding_period', 'median_holding_period', 'max_holding_period',
            'min_holding_period', 'holding_period_std', 'turnover_ratio',
            'gain_loss_ratio', 'win_rate', 'realized_gain_loss', 'avg_gain',
            'avg_loss', 'total_return', 'portfolio_volatility', 'sharpe_ratio',
            'sortino_ratio', 'max_drawdown', 'var_95', 'var_99', 'cvar_95',
            'beta', 'alpha', 'buys_during_high_volatility', 'sells_during_high_volatility',
            'buys_during_low_volatility', 'sells_during_low_volatility', 
            'market_timing_score', 'overtrading_score', 'panic_selling_score', 
            'fomo_buying_score', 'median_trade_size', 'max_trade_size', 
            'trade_size_std', 'top_holding_percentage'
        ]
        
        feature_vector = np.array([[features.get(f, 0) for f in feature_order]])
        
        # Scale features
        if SCALER is not None:
            feature_vector = SCALER.transform(feature_vector)
        
        # Create sequence (single time step for now)
        sequence = torch.FloatTensor(feature_vector).unsqueeze(0)  # (1, 1, num_features)
        
        # Get prediction
        with torch.no_grad():
            class_logits, risk_score_tensor, attention = MODEL(sequence, return_attention=True)
            
            # Get probabilities
            probs = torch.softmax(class_logits, dim=1).squeeze().numpy()
            predicted_class = int(torch.argmax(class_logits, dim=1).item())
            risk_score = float(risk_score_tensor.squeeze().item())
            
            # Decode label
            if LABEL_ENCODER is not None:
                risk_label = LABEL_ENCODER.inverse_transform([predicted_class])[0]
            else:
                risk_label = ['Low', 'Medium', 'High'][predicted_class]
            
            # Confidence (max probability)
            confidence = float(probs.max())
            
            # Class probabilities
            class_probs = {
                'Low': float(probs[0]),
                'Medium': float(probs[1]),
                'High': float(probs[2])
            }
        
        # Feature importance (simple version - could use SHAP)
        feature_importance = compute_feature_importance(features)
        top_risk_features = sorted(
            feature_importance.items(), 
            key=lambda x: abs(x[1]), 
            reverse=True
        )[:5]
        top_risk_features = [f[0] for f in top_risk_features]
        
        # Generate insights
        risk_factors = identify_risk_factors(features)
        recommendations = generate_recommendations(features)
        
        return {
            'risk_score': round(risk_score, 2),
            'risk_label': risk_label,
            'confidence': round(confidence, 4),
            'class_probabilities': {k: round(v, 4) for k, v in class_probs.items()},
            'predicted_volatility': features.get('portfolio_volatility', 0),
            'predicted_max_drawdown': features.get('max_drawdown', 0),
            'predicted_sharpe_ratio': features.get('sharpe_ratio', 0),
            'predicted_var_95': features.get('var_95', 0),
            'feature_importance': feature_importance,
            'top_risk_features': top_risk_features,
            'risk_factors': risk_factors,
            'recommendations': recommendations,
            'model_version': MODEL_VERSION
        }
        
    except Exception as e:
        print(f"Error in predict_risk_with_model: {str(e)}")
        traceback.print_exc()
        raise

def compute_feature_importance(features: dict) -> dict:
    """Compute feature importance scores (simplified)"""
    importance = {}
    
    # High impact features
    importance['portfolio_volatility'] = features.get('portfolio_volatility', 0) * 10
    importance['max_drawdown'] = features.get('max_drawdown', 0) * 10
    importance['sharpe_ratio'] = abs(features.get('sharpe_ratio', 0)) * 5
    importance['turnover_ratio'] = features.get('turnover_ratio', 0) * 5
    importance['concentration_index'] = features.get('concentration_index', 0) * 5
    importance['overtrading_score'] = features.get('overtrading_score', 0) * 8
    importance['panic_selling_score'] = features.get('panic_selling_score', 0) * 7
    importance['portfolio_diversification'] = (20 - features.get('portfolio_diversification', 0)) * 0.5
    
    return {k: round(v, 4) for k, v in importance.items()}

def identify_risk_factors(features: dict) -> list:
    """Identify specific risk factors based on features"""
    risk_factors = []
    
    # Volatility
    if features.get('portfolio_volatility', 0) > 0.3:
        risk_factors.append("High portfolio volatility detected")
    
    # Concentration
    if features.get('concentration_index', 0) > 0.5:
        risk_factors.append("Portfolio is highly concentrated in few stocks")
    
    # Diversification
    if features.get('portfolio_diversification', 0) < 5:
        risk_factors.append("Low diversification - fewer than 5 stocks")
    
    # Overtrading
    if features.get('overtrading_score', 0) > 0.7:
        risk_factors.append("High trading frequency detected (overtrading)")
    
    # Win rate
    if features.get('win_rate', 0) < 0.4:
        risk_factors.append("Low win rate - less than 40% profitable trades")
    
    # Max drawdown
    if features.get('max_drawdown', 0) > 0.2:
        risk_factors.append("Large drawdown experienced (>20%)")
    
    # Panic selling
    if features.get('panic_selling_score', 0) > 0.5:
        risk_factors.append("Tendency to sell during market volatility")
    
    # Sharpe ratio
    if features.get('sharpe_ratio', 0) < 0.5:
        risk_factors.append("Poor risk-adjusted returns (low Sharpe ratio)")
    
    return risk_factors

def generate_recommendations(features: dict) -> list:
    """Generate actionable recommendations"""
    recommendations = []
    
    # Diversification
    if features.get('portfolio_diversification', 0) < 10:
        needed = 10 - features.get('portfolio_diversification', 0)
        recommendations.append(f"Increase diversification by adding {int(needed)} more stocks")
    
    # Overtrading
    if features.get('overtrading_score', 0) > 0.7:
        recommendations.append("Reduce trading frequency by 30-40% to lower costs")
    
    # Concentration
    if features.get('concentration_index', 0) > 0.5:
        recommendations.append("Rebalance portfolio to reduce concentration risk")
    
    # Holding period
    if features.get('avg_holding_period', 0) < 30:
        recommendations.append("Consider longer holding periods to reduce transaction costs")
    
    # Panic selling
    if features.get('panic_selling_score', 0) > 0.5:
        recommendations.append("Develop a disciplined sell strategy to avoid panic selling")
    
    # Sector diversification
    if features.get('sector_diversification', 0) < 4:
        recommendations.append("Diversify across more sectors (target: 4-6 sectors)")
    
    # Risk-adjusted returns
    if features.get('sharpe_ratio', 0) < 1.0:
        recommendations.append("Focus on improving risk-adjusted returns (target Sharpe > 1.0)")
    
    # General advice
    if len(recommendations) == 0:
        recommendations.append("Portfolio risk is well-managed. Continue monitoring.")
    
    return recommendations

@app.route('/extract-features', methods=['POST'])
def extract_features():
    """
    Extract features only without prediction
    """
    try:
        data = request.json
        transactions = data.get('transactions', [])
        
        if not transactions:
            return jsonify({'error': 'No transactions provided'}), 400
        
        df = pd.DataFrame(transactions)
        features = FEATURE_ENGINEER.compute_features_for_investor(df)
        
        return jsonify({'features': features})
        
    except Exception as e:
        print(f"Error in extract_features: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/model-info', methods=['GET'])
def model_info():
    """Get model information and capabilities"""
    return jsonify({
        'model_version': MODEL_VERSION,
        'model_loaded': MODEL is not None,
        'num_features': 43,
        'risk_classes': ['Low', 'Medium', 'High'],
        'capabilities': [
            'Transaction feature engineering',
            'Risk classification',
            'Risk score prediction',
            'Feature importance analysis',
            'Risk factor identification',
            'Personalized recommendations'
        ]
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("Portfolio Risk ML Service")
    print("="*60)
    app.run(host='0.0.0.0', port=5001, debug=True)
