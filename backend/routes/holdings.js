const express = require('express');
const router = express.Router();
const db = require('../config/database');
const authMiddleware = require('../middleware/auth');

// @route   GET /api/holdings/portfolio/:portfolioId
// @desc    Get all holdings for a portfolio
// @access  Private
router.get('/portfolio/:portfolioId', authMiddleware, async (req, res) => {
  try {
    const { portfolioId } = req.params;

    // Verify portfolio ownership
    const portfolio = await db.query(
      'SELECT id FROM portfolios WHERE id = $1 AND user_id = $2',
      [portfolioId, req.userId]
    );

    if (portfolio.rows.length === 0) {
      return res.status(404).json({ error: 'Portfolio not found' });
    }

    const result = await db.query(
      `SELECT h.*,
              (h.quantity * h.current_price) as current_value,
              (h.quantity * h.purchase_price) as cost_basis,
              ((h.current_price - h.purchase_price) / h.purchase_price * 100) as return_percent,
              (h.quantity * h.current_price - h.quantity * h.purchase_price) as gain_loss
       FROM holdings h
       WHERE h.portfolio_id = $1
       ORDER BY h.current_value DESC`,
      [portfolioId]
    );

    res.json({ holdings: result.rows });
  } catch (error) {
    console.error('Get holdings error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   POST /api/holdings
// @desc    Add new holding
// @access  Private
router.post('/', authMiddleware, async (req, res) => {
  try {
    const {
      portfolio_id,
      ticker,
      company_name,
      quantity,
      purchase_price,
      purchase_date,
      sector
    } = req.body;

    // Verify portfolio ownership
    const portfolio = await db.query(
      'SELECT id FROM portfolios WHERE id = $1 AND user_id = $2',
      [portfolio_id, req.userId]
    );

    if (portfolio.rows.length === 0) {
      return res.status(404).json({ error: 'Portfolio not found' });
    }

    // Insert holding
    const result = await db.query(
      `INSERT INTO holdings (portfolio_id, ticker, company_name, quantity, purchase_price, purchase_date, current_price, sector)
       VALUES ($1, $2, $3, $4, $5, $6, $5, $7)
       RETURNING *`,
      [portfolio_id, ticker.toUpperCase(), company_name, quantity, purchase_price, purchase_date, sector]
    );

    // Log transaction
    await db.query(
      `INSERT INTO transactions (portfolio_id, ticker, transaction_type, quantity, price, notes)
       VALUES ($1, $2, 'BUY', $3, $4, 'Initial purchase')`,
      [portfolio_id, ticker.toUpperCase(), quantity, purchase_price]
    );

    res.status(201).json({ holding: result.rows[0] });
  } catch (error) {
    console.error('Add holding error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   PUT /api/holdings/:id
// @desc    Update holding
// @access  Private
router.put('/:id', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;
    const { quantity, purchase_price, purchase_date } = req.body;

    // Verify holding ownership
    const holding = await db.query(
      `SELECT h.* FROM holdings h
       JOIN portfolios p ON h.portfolio_id = p.id
       WHERE h.id = $1 AND p.user_id = $2`,
      [id, req.userId]
    );

    if (holding.rows.length === 0) {
      return res.status(404).json({ error: 'Holding not found' });
    }

    const result = await db.query(
      `UPDATE holdings
       SET quantity = COALESCE($1, quantity),
           purchase_price = COALESCE($2, purchase_price),
           purchase_date = COALESCE($3, purchase_date),
           last_updated = CURRENT_TIMESTAMP
       WHERE id = $4
       RETURNING *`,
      [quantity, purchase_price, purchase_date, id]
    );

    res.json({ holding: result.rows[0] });
  } catch (error) {
    console.error('Update holding error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   DELETE /api/holdings/:id
// @desc    Delete holding
// @access  Private
router.delete('/:id', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;

    // Verify holding ownership and get details
    const holding = await db.query(
      `SELECT h.* FROM holdings h
       JOIN portfolios p ON h.portfolio_id = p.id
       WHERE h.id = $1 AND p.user_id = $2`,
      [id, req.userId]
    );

    if (holding.rows.length === 0) {
      return res.status(404).json({ error: 'Holding not found' });
    }

    const h = holding.rows[0];

    // Log sell transaction
    await db.query(
      `INSERT INTO transactions (portfolio_id, ticker, transaction_type, quantity, price, notes)
       VALUES ($1, $2, 'SELL', $3, $4, 'Sold all shares')`,
      [h.portfolio_id, h.ticker, h.quantity, h.current_price || h.purchase_price]
    );

    // Delete holding
    await db.query('DELETE FROM holdings WHERE id = $1', [id]);

    res.json({ message: 'Holding deleted successfully' });
  } catch (error) {
    console.error('Delete holding error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

// @route   PUT /api/holdings/:id/update-price
// @desc    Update current price for holding
// @access  Private
router.put('/:id/update-price', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;
    const { current_price } = req.body;

    if (!current_price) {
      return res.status(400).json({ error: 'Current price is required' });
    }

    // Verify holding ownership
    const holding = await db.query(
      `SELECT h.* FROM holdings h
       JOIN portfolios p ON h.portfolio_id = p.id
       WHERE h.id = $1 AND p.user_id = $2`,
      [id, req.userId]
    );

    if (holding.rows.length === 0) {
      return res.status(404).json({ error: 'Holding not found' });
    }

    const result = await db.query(
      `UPDATE holdings
       SET current_price = $1,
           last_updated = CURRENT_TIMESTAMP
       WHERE id = $2
       RETURNING *`,
      [current_price, id]
    );

    res.json({ holding: result.rows[0] });
  } catch (error) {
    console.error('Update price error:', error);
    res.status(500).json({ error: 'Server error' });
  }
});

module.exports = router;
