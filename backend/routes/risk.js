const express = require('express');
const router = express.Router();
const pool = require('../config/database');
const auth = require('../middleware/auth');
const axios = require('axios');

const ML_SERVICE_URL = process.env.ML_SERVICE_URL || 'http://localhost:5001';

// POST /api/risk/analyze - Analyze investor risk from transactions
router.post('/analyze', auth, async (req, res) => {
    try {
        const { portfolio_id, start_date, end_date } = req.body;

        // Fetch transactions for the portfolio
        const txnResult = await pool.query(
            `SELECT * FROM transaction_records 
             WHERE user_id = $1 AND portfolio_id = $2 
             AND transaction_date BETWEEN $3 AND $4
             ORDER BY transaction_date`,
            [req.user.id, portfolio_id, start_date || '2020-01-01', end_date || new Date()]
        );

        if (txnResult.rows.length === 0) {
            return res.status(400).json({ error: 'No transactions found for analysis' });
        }

        // Call ML service to compute features and predict risk
        const mlResponse = await axios.post(`${ML_SERVICE_URL}/analyze-risk`, {
            transactions: txnResult.rows,
            user_id: req.user.id
        });

        const { features, prediction } = mlResponse.data;

        // Save features to database
        const featureResult = await pool.query(
            `INSERT INTO investor_features 
            (user_id, analysis_period_start, analysis_period_end, 
             trading_frequency, avg_trade_size, total_trades, buy_count, sell_count,
             buy_sell_ratio, portfolio_diversification, concentration_index,
             sector_diversification, avg_holding_period, median_holding_period,
             turnover_ratio, gain_loss_ratio, win_rate, realized_gain_loss,
             portfolio_volatility, sharpe_ratio, sortino_ratio, max_drawdown,
             var_95, cvar_95, market_timing_score, overtrading_score,
             panic_selling_score, fomo_buying_score)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, 
                    $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25, $26, $27, $28)
            ON CONFLICT (user_id, analysis_period_start, analysis_period_end)
            DO UPDATE SET 
                trading_frequency = EXCLUDED.trading_frequency,
                avg_trade_size = EXCLUDED.avg_trade_size,
                total_trades = EXCLUDED.total_trades,
                updated_at = CURRENT_TIMESTAMP
            RETURNING id`,
            [
                req.user.id,
                start_date || '2020-01-01',
                end_date || new Date(),
                features.trading_frequency,
                features.avg_trade_size,
                features.total_trades,
                features.buy_count,
                features.sell_count,
                features.buy_sell_ratio,
                features.portfolio_diversification,
                features.concentration_index,
                features.sector_diversification,
                features.avg_holding_period,
                features.median_holding_period,
                features.turnover_ratio,
                features.gain_loss_ratio,
                features.win_rate,
                features.realized_gain_loss,
                features.portfolio_volatility,
                features.sharpe_ratio,
                features.sortino_ratio,
                features.max_drawdown,
                features.var_95,
                features.cvar_95,
                features.market_timing_score,
                features.overtrading_score,
                features.panic_selling_score,
                features.fomo_buying_score
            ]
        );

        const feature_record_id = featureResult.rows[0].id;

        // Save prediction
        const predictionResult = await pool.query(
            `INSERT INTO risk_predictions 
            (user_id, feature_record_id, prediction_date, model_version,
             predicted_risk_score, predicted_risk_label, confidence_score,
             class_probabilities, predicted_volatility, predicted_max_drawdown,
             predicted_sharpe_ratio, feature_importance, top_risk_features,
             risk_factors, recommendations)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
            RETURNING *`,
            [
                req.user.id,
                feature_record_id,
                new Date(),
                prediction.model_version,
                prediction.risk_score,
                prediction.risk_label,
                prediction.confidence,
                JSON.stringify(prediction.class_probabilities),
                prediction.predicted_volatility,
                prediction.predicted_max_drawdown,
                prediction.predicted_sharpe_ratio,
                JSON.stringify(prediction.feature_importance),
                prediction.top_risk_features,
                prediction.risk_factors,
                prediction.recommendations
            ]
        );

        // Update investor profile
        await pool.query(
            `INSERT INTO investor_profiles 
            (user_id, risk_score, risk_label, last_analysis_date)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (user_id)
            DO UPDATE SET 
                risk_score = EXCLUDED.risk_score,
                risk_label = EXCLUDED.risk_label,
                last_analysis_date = EXCLUDED.last_analysis_date,
                updated_at = CURRENT_TIMESTAMP`,
            [req.user.id, prediction.risk_score, prediction.risk_label, new Date()]
        );

        res.json({
            features,
            prediction: predictionResult.rows[0],
            analysis_summary: {
                period_start: start_date || '2020-01-01',
                period_end: end_date || new Date(),
                transactions_analyzed: txnResult.rows.length,
                risk_score: prediction.risk_score,
                risk_label: prediction.risk_label
            }
        });
    } catch (error) {
        console.error('Error analyzing risk:', error);
        if (error.response) {
            res.status(error.response.status).json({ error: error.response.data });
        } else {
            res.status(500).json({ error: 'Failed to analyze risk' });
        }
    }
});

// GET /api/risk/predictions/:userId - Get risk prediction history
router.get('/predictions/:userId?', auth, async (req, res) => {
    try {
        const userId = req.params.userId || req.user.id;

        // Only allow users to see their own predictions
        if (userId != req.user.id) {
            return res.status(403).json({ error: 'Access denied' });
        }

        const result = await pool.query(
            `SELECT * FROM risk_predictions 
             WHERE user_id = $1 
             ORDER BY prediction_date DESC 
             LIMIT 50`,
            [userId]
        );

        res.json(result.rows);
    } catch (error) {
        console.error('Error fetching predictions:', error);
        res.status(500).json({ error: 'Failed to fetch predictions' });
    }
});

// GET /api/risk/features/:userId - Get feature history
router.get('/features/:userId?', auth, async (req, res) => {
    try {
        const userId = req.params.userId || req.user.id;

        if (userId != req.user.id) {
            return res.status(403).json({ error: 'Access denied' });
        }

        const result = await pool.query(
            `SELECT * FROM investor_features 
             WHERE user_id = $1 
             ORDER BY analysis_period_end DESC 
             LIMIT 20`,
            [userId]
        );

        res.json(result.rows);
    } catch (error) {
        console.error('Error fetching features:', error);
        res.status(500).json({ error: 'Failed to fetch features' });
    }
});

// GET /api/risk/profile - Get current investor risk profile
router.get('/profile', auth, async (req, res) => {
    try {
        const result = await pool.query(
            `SELECT 
                ip.*,
                u.email,
                u.first_name,
                u.last_name,
                (SELECT COUNT(*) FROM transaction_records WHERE user_id = ip.user_id) as total_transactions,
                (SELECT COUNT(DISTINCT stock_symbol) FROM transaction_records WHERE user_id = ip.user_id) as unique_stocks_traded
            FROM investor_profiles ip
            JOIN users u ON ip.user_id = u.id
            WHERE ip.user_id = $1`,
            [req.user.id]
        );

        if (result.rows.length === 0) {
            // Create default profile
            const newProfile = await pool.query(
                `INSERT INTO investor_profiles (user_id, investor_type, risk_score, risk_label)
                 VALUES ($1, 'moderate', 50, 'Medium')
                 RETURNING *`,
                [req.user.id]
            );
            return res.json(newProfile.rows[0]);
        }

        res.json(result.rows[0]);
    } catch (error) {
        console.error('Error fetching risk profile:', error);
        res.status(500).json({ error: 'Failed to fetch risk profile' });
    }
});

// PUT /api/risk/profile - Update investor profile
router.put('/profile', auth, async (req, res) => {
    try {
        const { investor_type, years_experience, preferred_sectors } = req.body;

        const result = await pool.query(
            `INSERT INTO investor_profiles 
            (user_id, investor_type, years_experience, preferred_sectors)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (user_id)
            DO UPDATE SET 
                investor_type = EXCLUDED.investor_type,
                years_experience = EXCLUDED.years_experience,
                preferred_sectors = EXCLUDED.preferred_sectors,
                updated_at = CURRENT_TIMESTAMP
            RETURNING *`,
            [req.user.id, investor_type, years_experience, preferred_sectors]
        );

        res.json(result.rows[0]);
    } catch (error) {
        console.error('Error updating profile:', error);
        res.status(500).json({ error: 'Failed to update profile' });
    }
});

// GET /api/risk/dashboard - Get comprehensive risk dashboard data
router.get('/dashboard', auth, async (req, res) => {
    try {
        // Get latest prediction
        const predictionResult = await pool.query(
            `SELECT * FROM risk_predictions 
             WHERE user_id = $1 
             ORDER BY prediction_date DESC 
             LIMIT 1`,
            [req.user.id]
        );

        // Get latest features
        const featuresResult = await pool.query(
            `SELECT * FROM investor_features 
             WHERE user_id = $1 
             ORDER BY analysis_period_end DESC 
             LIMIT 1`,
            [req.user.id]
        );

        // Get profile
        const profileResult = await pool.query(
            'SELECT * FROM investor_profiles WHERE user_id = $1',
            [req.user.id]
        );

        // Get risk trend (last 10 predictions)
        const trendResult = await pool.query(
            `SELECT 
                prediction_date,
                predicted_risk_score,
                predicted_risk_label,
                confidence_score
             FROM risk_predictions 
             WHERE user_id = $1 
             ORDER BY prediction_date DESC 
             LIMIT 10`,
            [req.user.id]
        );

        // Get transaction summary
        const txnSummary = await pool.query(
            `SELECT 
                COUNT(*) as total_transactions,
                COUNT(DISTINCT stock_symbol) as unique_stocks,
                SUM(CASE WHEN action = 'BUY' THEN transaction_value ELSE 0 END) as total_invested,
                MIN(transaction_date) as first_transaction,
                MAX(transaction_date) as last_transaction
             FROM transaction_records
             WHERE user_id = $1`,
            [req.user.id]
        );

        res.json({
            current_prediction: predictionResult.rows[0] || null,
            current_features: featuresResult.rows[0] || null,
            profile: profileResult.rows[0] || null,
            risk_trend: trendResult.rows,
            transaction_summary: txnSummary.rows[0]
        });
    } catch (error) {
        console.error('Error fetching dashboard:', error);
        res.status(500).json({ error: 'Failed to fetch dashboard data' });
    }
});

// POST /api/risk/validate - Validate prediction against actual outcomes
router.post('/validate', auth, async (req, res) => {
    try {
        const { prediction_id, actual_risk_score, actual_risk_label } = req.body;

        const result = await pool.query(
            `UPDATE risk_predictions 
             SET 
                actual_risk_score = $1,
                actual_risk_label = $2,
                prediction_error = ABS(predicted_risk_score - $1),
                is_correct_classification = (predicted_risk_label = $2)
             WHERE id = $3 AND user_id = $4
             RETURNING *`,
            [actual_risk_score, actual_risk_label, prediction_id, req.user.id]
        );

        if (result.rows.length === 0) {
            return res.status(404).json({ error: 'Prediction not found' });
        }

        res.json(result.rows[0]);
    } catch (error) {
        console.error('Error validating prediction:', error);
        res.status(500).json({ error: 'Failed to validate prediction' });
    }
});

module.exports = router;
