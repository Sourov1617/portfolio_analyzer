const express = require('express');
const router = express.Router();
const axios = require('axios');
const authMiddleware = require('../middleware/auth');

const ML_SERVICE_URL = process.env.ML_SERVICE_URL || 'http://localhost:5001';

// @route   POST /api/stocks/search
// @desc    Search for stock information
// @access  Private
router.post('/search', authMiddleware, async (req, res) => {
  try {
    const { query } = req.body;

    if (!query) {
      return res.status(400).json({ error: 'Search query is required' });
    }

    // This is a simplified search - in production, use a proper stock search API
    const commonStocks = [
      { ticker: 'AAPL', name: 'Apple Inc.', sector: 'Technology' },
      { ticker: 'GOOGL', name: 'Alphabet Inc.', sector: 'Technology' },
      { ticker: 'MSFT', name: 'Microsoft Corporation', sector: 'Technology' },
      { ticker: 'AMZN', name: 'Amazon.com Inc.', sector: 'Consumer Cyclical' },
      { ticker: 'TSLA', name: 'Tesla Inc.', sector: 'Automotive' },
      { ticker: 'META', name: 'Meta Platforms Inc.', sector: 'Technology' },
      { ticker: 'NVDA', name: 'NVIDIA Corporation', sector: 'Technology' },
      { ticker: 'JPM', name: 'JPMorgan Chase & Co.', sector: 'Financial' },
      { ticker: 'V', name: 'Visa Inc.', sector: 'Financial' },
      { ticker: 'JNJ', name: 'Johnson & Johnson', sector: 'Healthcare' }
    ];

    const results = commonStocks.filter(stock =>
      stock.ticker.toLowerCase().includes(query.toLowerCase()) ||
      stock.name.toLowerCase().includes(query.toLowerCase())
    );

    res.json({ stocks: results });
  } catch (error) {
    console.error('Stock search error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   GET /api/stocks/quote/:ticker
// @desc    Get current stock quote
// @access  Private
router.get('/quote/:ticker', authMiddleware, async (req, res) => {
  try {
    const { ticker } = req.params;

    // In production, use a real-time stock API
    // For now, return mock data
    res.json({
      ticker: ticker.toUpperCase(),
      price: 150.00 + Math.random() * 50,
      change: (Math.random() - 0.5) * 10,
      change_percent: (Math.random() - 0.5) * 5,
      volume: Math.floor(Math.random() * 10000000),
      market_cap: Math.floor(Math.random() * 1000000000000),
      pe_ratio: 15 + Math.random() * 20
    });
  } catch (error) {
    console.error('Get quote error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

module.exports = router;
