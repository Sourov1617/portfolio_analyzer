const express = require('express');
const router = express.Router();
const axios = require('axios');
const db = require('../config/database');
const authMiddleware = require('../middleware/auth');

const ML_SERVICE_URL = process.env.ML_SERVICE_URL || 'http://localhost:5001';

// @route   POST /api/analysis/predict
// @desc    Get stock price prediction
// @access  Private
router.post('/predict', authMiddleware, async (req, res) => {
  try {
    const { ticker, horizon } = req.body;

    if (!ticker) {
      return res.status(400).json({ error: 'Ticker is required' });
    }

    // Call ML service
    const response = await axios.post(`${ML_SERVICE_URL}/predict`, {
      ticker: ticker.toUpperCase(),
      horizon: horizon || 7
    });

    // Store prediction in database
    await db.query(
      `INSERT INTO predictions (ticker, prediction_date, target_date, predicted_price, confidence_score, horizon_days, model_version)
       VALUES ($1, CURRENT_DATE, $2, $3, $4, $5, 'lstm_v1')`,
      [
        ticker.toUpperCase(),
        response.data.target_date,
        response.data.predicted_price,
        response.data.confidence,
        horizon || 7
      ]
    );

    res.json(response.data);
  } catch (error) {
    console.error('Prediction error:', error);
    if (error.response) {
      return res.status(error.response.status).json(error.response.data);
    }
    res.status(500).json({ error: 'Failed to get prediction' });
  }
});

// @route   POST /api/analysis/optimize
// @desc    Optimize portfolio allocation
// @access  Private
router.post('/optimize', authMiddleware, async (req, res) => {
  try {
    const { portfolio_id, risk_tolerance } = req.body;

    if (!portfolio_id) {
      return res.status(400).json({ error: 'Portfolio ID is required' });
    }

    // Get holdings
    const holdings = await db.query(
      `SELECT h.ticker, 
              (h.quantity * h.current_price) as value,
              SUM(h.quantity * h.current_price) OVER () as total_value
       FROM holdings h
       WHERE h.portfolio_id = $1`,
      [portfolio_id]
    );

    if (holdings.rows.length === 0) {
      return res.status(400).json({ error: 'Portfolio has no holdings' });
    }

    // Calculate current weights
    const tickers = holdings.rows.map(h => h.ticker);
    const current_weights = {};
    holdings.rows.forEach(h => {
      current_weights[h.ticker] = parseFloat(h.value) / parseFloat(h.total_value);
    });

    // Get user's risk profile
    const user = await db.query(
      `SELECT u.risk_profile FROM users u
       JOIN portfolios p ON u.id = p.user_id
       WHERE p.id = $1`,
      [portfolio_id]
    );

    const riskProfile = risk_tolerance || user.rows[0]?.risk_profile || 'moderate';

    // Call ML service
    const response = await axios.post(`${ML_SERVICE_URL}/optimize`, {
      tickers,
      current_weights,
      risk_tolerance: riskProfile
    });

    res.json(response.data);
  } catch (error) {
    console.error('Optimization error:', error);
    if (error.response) {
      return res.status(error.response.status).json(error.response.data);
    }
    res.status(500).json({ error: 'Failed to optimize portfolio' });
  }
});

// @route   POST /api/analysis/risk-metrics
// @desc    Calculate portfolio risk metrics
// @access  Private
router.post('/risk-metrics', authMiddleware, async (req, res) => {
  try {
    const { portfolio_id } = req.body;

    if (!portfolio_id) {
      return res.status(400).json({ error: 'Portfolio ID is required' });
    }

    // Get holdings with weights
    const holdings = await db.query(
      `SELECT h.ticker,
              (h.quantity * h.current_price) as value,
              SUM(h.quantity * h.current_price) OVER () as total_value
       FROM holdings h
       WHERE h.portfolio_id = $1`,
      [portfolio_id]
    );

    if (holdings.rows.length === 0) {
      return res.status(400).json({ error: 'Portfolio has no holdings' });
    }

    // Calculate weights
    const holdingsData = holdings.rows.map(h => ({
      ticker: h.ticker,
      weight: parseFloat(h.value) / parseFloat(h.total_value)
    }));

    // Call ML service
    const response = await axios.post(`${ML_SERVICE_URL}/risk-metrics`, {
      holdings: holdingsData
    });

    res.json(response.data);
  } catch (error) {
    console.error('Risk metrics error:', error);
    if (error.response) {
      return res.status(error.response.status).json(error.response.data);
    }
    res.status(500).json({ error: 'Failed to calculate risk metrics' });
  }
});

// @route   POST /api/analysis/batch-predict
// @desc    Get predictions for multiple stocks
// @access  Private
router.post('/batch-predict', authMiddleware, async (req, res) => {
  try {
    const { portfolio_id, horizon } = req.body;

    if (!portfolio_id) {
      return res.status(400).json({ error: 'Portfolio ID is required' });
    }

    // Get unique tickers from portfolio
    const holdings = await db.query(
      'SELECT DISTINCT ticker FROM holdings WHERE portfolio_id = $1',
      [portfolio_id]
    );

    const tickers = holdings.rows.map(h => h.ticker);

    if (tickers.length === 0) {
      return res.status(400).json({ error: 'Portfolio has no holdings' });
    }

    // Get predictions for all stocks
    const predictions = await Promise.all(
      tickers.map(async (ticker) => {
        try {
          const response = await axios.post(`${ML_SERVICE_URL}/predict`, {
            ticker,
            horizon: horizon || 7
          });
          return response.data;
        } catch (error) {
          console.error(`Prediction failed for ${ticker}:`, error.message);
          return { ticker, error: 'Prediction failed' };
        }
      })
    );

    res.json({ predictions });
  } catch (error) {
    console.error('Batch prediction error:', error);
    res.status(500).json({ error: 'Failed to get batch predictions' });
  }
});

// @route   GET /api/analysis/predictions/history/:ticker
// @desc    Get historical predictions for a ticker
// @access  Private
router.get('/predictions/history/:ticker', authMiddleware, async (req, res) => {
  try {
    const { ticker } = req.params;
    const { limit } = req.query;

    const result = await db.query(
      `SELECT * FROM predictions
       WHERE ticker = $1
       ORDER BY prediction_date DESC
       LIMIT $2`,
      [ticker.toUpperCase(), limit || 30]
    );

    res.json({ predictions: result.rows });
  } catch (error) {
    console.error('Get prediction history error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

module.exports = router;
