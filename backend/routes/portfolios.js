const express = require('express');
const router = express.Router();
const db = require('../config/database');
const authMiddleware = require('../middleware/auth');

// @route   GET /api/portfolios
// @desc    Get all portfolios for user
// @access  Private
router.get('/', authMiddleware, async (req, res) => {
  try {
    const result = await db.query(
      `SELECT p.*, 
              COUNT(h.id) as holdings_count,
              COALESCE(SUM(h.quantity * h.current_price), 0) as total_value
       FROM portfolios p
       LEFT JOIN holdings h ON p.id = h.portfolio_id
       WHERE p.user_id = $1
       GROUP BY p.id
       ORDER BY p.created_at DESC`,
      [req.userId]
    );

    res.json({ portfolios: result.rows });
  } catch (error) {
    console.error('Get portfolios error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   GET /api/portfolios/:id
// @desc    Get portfolio by ID
// @access  Private
router.get('/:id', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;

    const result = await db.query(
      `SELECT p.*, 
              COUNT(h.id) as holdings_count,
              COALESCE(SUM(h.quantity * h.current_price), 0) as total_value,
              COALESCE(SUM(h.quantity * h.purchase_price), 0) as initial_value
       FROM portfolios p
       LEFT JOIN holdings h ON p.id = h.portfolio_id
       WHERE p.id = $1 AND p.user_id = $2
       GROUP BY p.id`,
      [id, req.userId]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'Portfolio not found' });
    }

    // Get holdings
    const holdings = await db.query(
      'SELECT * FROM holdings WHERE portfolio_id = $1 ORDER BY ticker',
      [id]
    );

    const portfolio = {
      ...result.rows[0],
      holdings: holdings.rows
    };

    res.json({ portfolio });
  } catch (error) {
    console.error('Get portfolio error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   POST /api/portfolios
// @desc    Create new portfolio
// @access  Private
router.post('/', authMiddleware, async (req, res) => {
  try {
    const { name, description, initial_cash } = req.body;

    if (!name) {
      return res.status(400).json({ error: 'Portfolio name is required' });
    }

    const result = await db.query(
      `INSERT INTO portfolios (user_id, name, description, initial_cash)
       VALUES ($1, $2, $3, $4)
       RETURNING *`,
      [req.userId, name, description || null, initial_cash || 0]
    );

    res.status(201).json({ portfolio: result.rows[0] });
  } catch (error) {
    console.error('Create portfolio error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   PUT /api/portfolios/:id
// @desc    Update portfolio
// @access  Private
router.put('/:id', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;
    const { name, description, initial_cash } = req.body;

    const result = await db.query(
      `UPDATE portfolios
       SET name = COALESCE($1, name),
           description = COALESCE($2, description),
           initial_cash = COALESCE($3, initial_cash),
           updated_at = CURRENT_TIMESTAMP
       WHERE id = $4 AND user_id = $5
       RETURNING *`,
      [name, description, initial_cash, id, req.userId]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'Portfolio not found' });
    }

    res.json({ portfolio: result.rows[0] });
  } catch (error) {
    console.error('Update portfolio error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   DELETE /api/portfolios/:id
// @desc    Delete portfolio
// @access  Private
router.delete('/:id', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;

    const result = await db.query(
      'DELETE FROM portfolios WHERE id = $1 AND user_id = $2 RETURNING id',
      [id, req.userId]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'Portfolio not found' });
    }

    res.json({ message: 'Portfolio deleted successfully' });
  } catch (error) {
    console.error('Delete portfolio error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   GET /api/portfolios/:id/performance
// @desc    Get portfolio performance metrics
// @access  Private
router.get('/:id/performance', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;

    // Verify ownership
    const portfolio = await db.query(
      'SELECT id FROM portfolios WHERE id = $1 AND user_id = $2',
      [id, req.userId]
    );

    if (portfolio.rows.length === 0) {
      return res.status(404).json({ error: 'Portfolio not found' });
    }

    // Get holdings with current values
    const holdings = await db.query(
      `SELECT ticker, quantity, purchase_price, current_price,
              (quantity * current_price) as current_value,
              (quantity * purchase_price) as cost_basis,
              ((current_price - purchase_price) / purchase_price * 100) as return_percent
       FROM holdings
       WHERE portfolio_id = $1`,
      [id]
    );

    // Calculate metrics
    const totalValue = holdings.rows.reduce((sum, h) => sum + parseFloat(h.current_value || 0), 0);
    const totalCost = holdings.rows.reduce((sum, h) => sum + parseFloat(h.cost_basis || 0), 0);
    const totalGain = totalValue - totalCost;
    const totalReturn = totalCost > 0 ? (totalGain / totalCost * 100) : 0;

    res.json({
      performance: {
        total_value: totalValue,
        total_cost: totalCost,
        total_gain: totalGain,
        total_return_percent: totalReturn,
        holdings_count: holdings.rows.length
      }
    });
  } catch (error) {
    console.error('Get performance error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

module.exports = router;
