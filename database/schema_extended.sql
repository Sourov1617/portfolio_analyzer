-- ========================================
-- TRANSACTION-BASED RISK ANALYSIS SCHEMA
-- Extension to the base schema
-- ========================================

-- Drop existing tables if they exist
DROP TABLE IF EXISTS backtesting_results CASCADE;
DROP TABLE IF EXISTS model_training_history CASCADE;
DROP TABLE IF EXISTS risk_predictions CASCADE;
DROP TABLE IF EXISTS investor_features CASCADE;
DROP TABLE IF EXISTS transaction_records CASCADE;
DROP TABLE IF EXISTS investor_profiles CASCADE;

-- Investor Profiles (extended user info)
CREATE TABLE investor_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE UNIQUE,
    investor_type VARCHAR(50), -- 'conservative', 'moderate', 'aggressive', 'day_trader'
    years_experience INTEGER,
    average_portfolio_value DECIMAL(15, 2),
    preferred_sectors TEXT[], -- Array of sectors
    risk_score DECIMAL(5, 2), -- Current calculated risk score (0-100)
    risk_label VARCHAR(20), -- 'Low', 'Medium', 'High'
    last_analysis_date TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Transaction Records (detailed buy/sell history with market context)
CREATE TABLE transaction_records (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    portfolio_id INTEGER REFERENCES portfolios(id) ON DELETE CASCADE,
    transaction_date TIMESTAMP NOT NULL,
    stock_symbol VARCHAR(10) NOT NULL,
    stock_name VARCHAR(255),
    action VARCHAR(10) NOT NULL CHECK (action IN ('BUY', 'SELL')),
    quantity DECIMAL(15, 4) NOT NULL,
    price DECIMAL(15, 2) NOT NULL,
    transaction_value DECIMAL(15, 2) NOT NULL,
    fees DECIMAL(10, 2) DEFAULT 0,
    portfolio_value_at_time DECIMAL(15, 2),
    market_volatility DECIMAL(10, 6), -- Market volatility at transaction time
    sector VARCHAR(100),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_transaction_records_user ON transaction_records(user_id);
CREATE INDEX idx_transaction_records_portfolio ON transaction_records(portfolio_id);
CREATE INDEX idx_transaction_records_date ON transaction_records(transaction_date);
CREATE INDEX idx_transaction_records_symbol ON transaction_records(stock_symbol);

-- Engineered Features (from transaction analysis)
-- Each record represents features computed over a time window
CREATE TABLE investor_features (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    analysis_period_start DATE NOT NULL,
    analysis_period_end DATE NOT NULL,
    
    -- Trading Behavior Features
    trading_frequency DECIMAL(10, 2), -- Trades per month
    avg_trade_size DECIMAL(15, 2),
    total_trades INTEGER,
    buy_count INTEGER,
    sell_count INTEGER,
    buy_sell_ratio DECIMAL(10, 4), -- Buys / Sells
    
    -- Portfolio Composition Features
    portfolio_diversification INTEGER, -- Number of distinct assets
    concentration_index DECIMAL(10, 6), -- Herfindahl index (0-1, higher = more concentrated)
    sector_diversification INTEGER,
    top_holding_percentage DECIMAL(10, 4),
    
    -- Holding Behavior Features
    avg_holding_period DECIMAL(10, 2), -- Days
    median_holding_period DECIMAL(10, 2),
    max_holding_period DECIMAL(10, 2),
    min_holding_period DECIMAL(10, 2),
    
    -- Performance Features
    turnover_ratio DECIMAL(10, 4), -- Trading volume / Portfolio value
    gain_loss_ratio DECIMAL(10, 4), -- Profitable trades / Loss trades
    win_rate DECIMAL(10, 4), -- % of profitable trades
    realized_gain_loss DECIMAL(15, 2),
    unrealized_gain_loss DECIMAL(15, 2),
    total_return DECIMAL(10, 4),
    
    -- Risk Exposure Features
    volatility_exposure DECIMAL(10, 6), -- Weighted avg volatility of holdings
    max_drawdown DECIMAL(10, 4),
    sharpe_ratio DECIMAL(10, 4),
    sortino_ratio DECIMAL(10, 4),
    beta DECIMAL(10, 4),
    alpha DECIMAL(10, 4),
    
    -- Market Timing Features
    buys_during_high_volatility INTEGER,
    sells_during_high_volatility INTEGER,
    buys_during_low_volatility INTEGER,
    sells_during_low_volatility INTEGER,
    market_timing_score DECIMAL(10, 4), -- -1 to 1 (higher = better timing)
    
    -- Risk Metrics (target variables for ML)
    portfolio_volatility DECIMAL(10, 6), -- Standard deviation of returns
    var_95 DECIMAL(10, 4), -- Value at Risk 95%
    var_99 DECIMAL(10, 4), -- Value at Risk 99%
    cvar_95 DECIMAL(10, 4), -- Conditional VaR (Expected Shortfall)
    
    -- Behavioral Indicators
    overtrading_score DECIMAL(10, 4), -- 0-1, higher = more overtrading
    panic_selling_score DECIMAL(10, 4), -- 0-1, sells during crashes
    fomo_buying_score DECIMAL(10, 4), -- 0-1, buys during rallies
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, analysis_period_start, analysis_period_end)
);

CREATE INDEX idx_investor_features_user ON investor_features(user_id);
CREATE INDEX idx_investor_features_period ON investor_features(analysis_period_end);

-- Risk Predictions (LSTM model outputs)
CREATE TABLE risk_predictions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    feature_record_id INTEGER REFERENCES investor_features(id) ON DELETE CASCADE,
    prediction_date TIMESTAMP NOT NULL,
    model_version VARCHAR(50),
    
    -- Prediction Outputs
    predicted_risk_score DECIMAL(5, 2), -- 0-100
    predicted_risk_label VARCHAR(20), -- 'Low', 'Medium', 'High'
    confidence_score DECIMAL(5, 4), -- 0-1
    class_probabilities JSONB, -- {"Low": 0.1, "Medium": 0.3, "High": 0.6}
    
    -- Risk Breakdown (future predictions)
    predicted_volatility DECIMAL(10, 6),
    predicted_max_drawdown DECIMAL(10, 4),
    predicted_sharpe_ratio DECIMAL(10, 4),
    predicted_var_95 DECIMAL(10, 4),
    
    -- Feature Importance (SHAP values or similar)
    feature_importance JSONB, -- {"trading_frequency": 0.25, "turnover_ratio": 0.20, ...}
    top_risk_features TEXT[], -- Top 5 features contributing to risk
    
    -- Recommendations
    risk_factors TEXT[], -- ["High trading frequency", "Poor diversification"]
    recommendations TEXT[], -- ["Reduce trading frequency by 30%", "Add 3-5 more stocks"]
    
    -- Validation (filled after actual period completes)
    actual_risk_score DECIMAL(5, 2),
    actual_risk_label VARCHAR(20),
    prediction_error DECIMAL(10, 4),
    is_correct_classification BOOLEAN,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_risk_predictions_user ON risk_predictions(user_id);
CREATE INDEX idx_risk_predictions_date ON risk_predictions(prediction_date);
CREATE INDEX idx_risk_predictions_label ON risk_predictions(predicted_risk_label);
CREATE INDEX idx_risk_predictions_feature ON risk_predictions(feature_record_id);

-- Model Training History
CREATE TABLE model_training_history (
    id SERIAL PRIMARY KEY,
    model_version VARCHAR(50) NOT NULL UNIQUE,
    model_type VARCHAR(50), -- 'LSTM', 'GRU', 'Transformer'
    training_date TIMESTAMP NOT NULL,
    
    -- Training Configuration
    train_samples INTEGER,
    validation_samples INTEGER,
    test_samples INTEGER,
    sequence_length INTEGER, -- Number of time periods in sequence
    num_features INTEGER, -- Number of input features
    num_epochs INTEGER,
    batch_size INTEGER,
    learning_rate DECIMAL(10, 8),
    dropout_rate DECIMAL(5, 4),
    hidden_size INTEGER,
    num_layers INTEGER,
    
    -- Performance Metrics - Classification
    train_accuracy DECIMAL(10, 6),
    val_accuracy DECIMAL(10, 6),
    test_accuracy DECIMAL(10, 6),
    train_loss DECIMAL(10, 6),
    val_loss DECIMAL(10, 6),
    test_loss DECIMAL(10, 6),
    
    -- Classification Metrics (per class)
    precision_low DECIMAL(10, 6),
    precision_medium DECIMAL(10, 6),
    precision_high DECIMAL(10, 6),
    recall_low DECIMAL(10, 6),
    recall_medium DECIMAL(10, 6),
    recall_high DECIMAL(10, 6),
    f1_score_low DECIMAL(10, 6),
    f1_score_medium DECIMAL(10, 6),
    f1_score_high DECIMAL(10, 6),
    f1_score_macro DECIMAL(10, 6),
    f1_score_weighted DECIMAL(10, 6),
    
    -- Regression Metrics (if predicting continuous risk score)
    rmse DECIMAL(10, 6),
    mae DECIMAL(10, 6),
    r_squared DECIMAL(10, 6),
    mape DECIMAL(10, 6), -- Mean Absolute Percentage Error
    
    -- Confusion Matrix (as JSON)
    confusion_matrix JSONB,
    
    -- Model Path
    model_file_path TEXT,
    scaler_file_path TEXT,
    label_encoder_path TEXT,
    
    -- Training Details (JSON)
    hyperparameters JSONB,
    training_history JSONB, -- Loss/accuracy per epoch
    
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_model_training_version ON model_training_history(model_version);
CREATE INDEX idx_model_training_date ON model_training_history(training_date DESC);

-- Backtesting Results
CREATE TABLE backtesting_results (
    id SERIAL PRIMARY KEY,
    model_version VARCHAR(50) REFERENCES model_training_history(model_version),
    backtest_date TIMESTAMP NOT NULL,
    backtest_period_start DATE,
    backtest_period_end DATE,
    
    -- Strategy Configuration
    strategy_name VARCHAR(100),
    rebalancing_frequency VARCHAR(20), -- 'weekly', 'monthly', 'quarterly'
    
    -- Overall Performance
    total_portfolios_tested INTEGER,
    portfolios_improved INTEGER,
    improvement_rate DECIMAL(10, 4), -- % of portfolios improved
    avg_risk_reduction DECIMAL(10, 4), -- % reduction in risk score
    avg_return_improvement DECIMAL(10, 4), -- % improvement in returns
    
    -- Risk-Adjusted Performance
    baseline_sharpe DECIMAL(10, 4),
    model_sharpe DECIMAL(10, 4),
    sharpe_improvement DECIMAL(10, 4),
    
    baseline_max_drawdown DECIMAL(10, 4),
    model_max_drawdown DECIMAL(10, 4),
    drawdown_reduction DECIMAL(10, 4),
    
    baseline_volatility DECIMAL(10, 6),
    model_volatility DECIMAL(10, 6),
    volatility_reduction DECIMAL(10, 4),
    
    -- Returns
    baseline_total_return DECIMAL(10, 4),
    model_total_return DECIMAL(10, 4),
    return_difference DECIMAL(10, 4),
    
    -- Detailed Results (JSON array of portfolio results)
    portfolio_results JSONB,
    
    -- Statistical Significance
    t_statistic DECIMAL(10, 4),
    p_value DECIMAL(10, 6),
    is_significant BOOLEAN,
    
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_backtesting_model ON backtesting_results(model_version);
CREATE INDEX idx_backtesting_date ON backtesting_results(backtest_date DESC);

-- Triggers for updated_at
CREATE TRIGGER update_investor_profiles_updated_at
    BEFORE UPDATE ON investor_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_investor_features_updated_at
    BEFORE UPDATE ON investor_features
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Sample data for testing
-- Insert investor profile for demo user
INSERT INTO investor_profiles (user_id, investor_type, years_experience, risk_score, risk_label)
SELECT id, 'moderate', 3, 50.0, 'Medium'
FROM users 
WHERE email = 'demo@example.com'
ON CONFLICT (user_id) DO NOTHING;

COMMENT ON TABLE investor_profiles IS 'Extended user profiles with risk assessment data';
COMMENT ON TABLE transaction_records IS 'Detailed transaction history with market context for ML analysis';
COMMENT ON TABLE investor_features IS 'Engineered features computed from transaction patterns over time windows';
COMMENT ON TABLE risk_predictions IS 'LSTM model predictions of portfolio risk levels';
COMMENT ON TABLE model_training_history IS 'Record of all model training runs with performance metrics';
COMMENT ON TABLE backtesting_results IS 'Results from backtesting risk prediction strategies';
