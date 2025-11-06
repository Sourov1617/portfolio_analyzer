const express = require('express');
const router = express.Router();
const pool = require('../config/database');
const auth = require('../middleware/auth');
const Joi = require('joi');

// Validation schemas
const transactionSchema = Joi.object({
    portfolio_id: Joi.number().integer().required(),
    stock_symbol: Joi.string().max(10).uppercase().required(),
    stock_name: Joi.string().max(255).optional(),
    action: Joi.string().valid('BUY', 'SELL').required(),
    quantity: Joi.number().positive().required(),
    price: Joi.number().positive().required(),
    transaction_date: Joi.date().optional(),
    fees: Joi.number().min(0).optional(),
    portfolio_value_at_time: Joi.number().positive().optional(),
    market_volatility: Joi.number().optional(),
    sector: Joi.string().max(100).optional(),
    notes: Joi.string().optional()
});

const bulkUploadSchema = Joi.object({
    portfolio_id: Joi.number().integer().required(),
    transactions: Joi.array().items(Joi.object({
        transaction_date: Joi.date().required(),
        stock_symbol: Joi.string().max(10).uppercase().required(),
        stock_name: Joi.string().max(255).optional(),
        action: Joi.string().valid('BUY', 'SELL').required(),
        quantity: Joi.number().positive().required(),
        price: Joi.number().positive().required(),
        fees: Joi.number().min(0).optional(),
        sector: Joi.string().optional(),
        notes: Joi.string().optional()
    })).min(1).required()
});

// GET /api/transactions/portfolio/:portfolioId - Get all transactions for a portfolio
router.get('/portfolio/:portfolioId', auth, async (req, res) => {
    try {
        const { portfolioId } = req.params;
        const { startDate, endDate, action, symbol } = req.query;

        // Verify portfolio belongs to user
        const portfolioCheck = await pool.query(
            'SELECT id FROM portfolios WHERE id = $1 AND user_id = $2',
            [portfolioId, req.user.id]
        );

        if (portfolioCheck.rows.length === 0) {
            return res.status(404).json({ error: 'Portfolio not found' });
        }

        // Build query
        let query = `
            SELECT 
                id,
                stock_symbol,
                stock_name,
                action,
                quantity,
                price,
                transaction_value,
                fees,
                portfolio_value_at_time,
                market_volatility,
                sector,
                transaction_date,
                notes,
                created_at
            FROM transaction_records
            WHERE user_id = $1 AND portfolio_id = $2
        `;
        const params = [req.user.id, portfolioId];
        let paramCount = 2;

        if (startDate) {
            paramCount++;
            query += ` AND transaction_date >= $${paramCount}`;
            params.push(startDate);
        }

        if (endDate) {
            paramCount++;
            query += ` AND transaction_date <= $${paramCount}`;
            params.push(endDate);
        }

        if (action) {
            paramCount++;
            query += ` AND action = $${paramCount}`;
            params.push(action.toUpperCase());
        }

        if (symbol) {
            paramCount++;
            query += ` AND stock_symbol = $${paramCount}`;
            params.push(symbol.toUpperCase());
        }

        query += ' ORDER BY transaction_date DESC';

        const result = await pool.query(query, params);

        // Compute summary statistics
        const transactions = result.rows;
        const summary = {
            total_transactions: transactions.length,
            total_buys: transactions.filter(t => t.action === 'BUY').length,
            total_sells: transactions.filter(t => t.action === 'SELL').length,
            total_buy_value: transactions
                .filter(t => t.action === 'BUY')
                .reduce((sum, t) => sum + parseFloat(t.transaction_value), 0),
            total_sell_value: transactions
                .filter(t => t.action === 'SELL')
                .reduce((sum, t) => sum + parseFloat(t.transaction_value), 0),
            unique_stocks: [...new Set(transactions.map(t => t.stock_symbol))].length
        };

        res.json({
            transactions,
            summary
        });
    } catch (error) {
        console.error('Error fetching transactions:', error);
        res.status(500).json({ error: 'Failed to fetch transactions' });
    }
});

// POST /api/transactions - Add a new transaction
router.post('/', auth, async (req, res) => {
    try {
        const { error } = transactionSchema.validate(req.body);
        if (error) {
            return res.status(400).json({ error: error.details[0].message });
        }

        const {
            portfolio_id,
            stock_symbol,
            stock_name,
            action,
            quantity,
            price,
            transaction_date,
            fees = 0,
            portfolio_value_at_time,
            market_volatility,
            sector,
            notes
        } = req.body;

        // Verify portfolio belongs to user
        const portfolioCheck = await pool.query(
            'SELECT id FROM portfolios WHERE id = $1 AND user_id = $2',
            [portfolio_id, req.user.id]
        );

        if (portfolioCheck.rows.length === 0) {
            return res.status(404).json({ error: 'Portfolio not found' });
        }

        // Calculate transaction value
        const transaction_value = quantity * price + fees;

        const result = await pool.query(
            `INSERT INTO transaction_records 
            (user_id, portfolio_id, transaction_date, stock_symbol, stock_name, 
             action, quantity, price, transaction_value, fees, portfolio_value_at_time, 
             market_volatility, sector, notes)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            RETURNING *`,
            [
                req.user.id,
                portfolio_id,
                transaction_date || new Date(),
                stock_symbol.toUpperCase(),
                stock_name,
                action.toUpperCase(),
                quantity,
                price,
                transaction_value,
                fees,
                portfolio_value_at_time,
                market_volatility,
                sector,
                notes
            ]
        );

        res.status(201).json(result.rows[0]);
    } catch (error) {
        console.error('Error creating transaction:', error);
        res.status(500).json({ error: 'Failed to create transaction' });
    }
});

// POST /api/transactions/bulk - Bulk upload transactions (CSV import)
router.post('/bulk', auth, async (req, res) => {
    try {
        const { error } = bulkUploadSchema.validate(req.body);
        if (error) {
            return res.status(400).json({ error: error.details[0].message });
        }

        const { portfolio_id, transactions } = req.body;

        // Verify portfolio belongs to user
        const portfolioCheck = await pool.query(
            'SELECT id FROM portfolios WHERE id = $1 AND user_id = $2',
            [portfolio_id, req.user.id]
        );

        if (portfolioCheck.rows.length === 0) {
            return res.status(404).json({ error: 'Portfolio not found' });
        }

        const client = await pool.connect();
        const inserted = [];
        const errors = [];

        try {
            await client.query('BEGIN');

            for (let i = 0; i < transactions.length; i++) {
                const txn = transactions[i];
                const transaction_value = txn.quantity * txn.price + (txn.fees || 0);

                try {
                    const result = await client.query(
                        `INSERT INTO transaction_records 
                        (user_id, portfolio_id, transaction_date, stock_symbol, stock_name, 
                         action, quantity, price, transaction_value, fees, sector, notes)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                        RETURNING *`,
                        [
                            req.user.id,
                            portfolio_id,
                            txn.transaction_date,
                            txn.stock_symbol.toUpperCase(),
                            txn.stock_name,
                            txn.action.toUpperCase(),
                            txn.quantity,
                            txn.price,
                            transaction_value,
                            txn.fees || 0,
                            txn.sector,
                            txn.notes
                        ]
                    );
                    inserted.push(result.rows[0]);
                } catch (err) {
                    errors.push({
                        row: i + 1,
                        transaction: txn,
                        error: err.message
                    });
                }
            }

            await client.query('COMMIT');

            res.status(201).json({
                success: true,
                inserted: inserted.length,
                errors: errors.length,
                transactions: inserted,
                failed: errors
            });
        } catch (error) {
            await client.query('ROLLBACK');
            throw error;
        } finally {
            client.release();
        }
    } catch (error) {
        console.error('Error bulk uploading transactions:', error);
        res.status(500).json({ error: 'Failed to upload transactions' });
    }
});

// GET /api/transactions/user - Get all transactions for current user
router.get('/user', auth, async (req, res) => {
    try {
        const { startDate, endDate, limit = 100 } = req.query;

        let query = `
            SELECT 
                tr.*,
                p.name as portfolio_name
            FROM transaction_records tr
            JOIN portfolios p ON tr.portfolio_id = p.id
            WHERE tr.user_id = $1
        `;
        const params = [req.user.id];
        let paramCount = 1;

        if (startDate) {
            paramCount++;
            query += ` AND tr.transaction_date >= $${paramCount}`;
            params.push(startDate);
        }

        if (endDate) {
            paramCount++;
            query += ` AND tr.transaction_date <= $${paramCount}`;
            params.push(endDate);
        }

        query += ` ORDER BY tr.transaction_date DESC LIMIT $${paramCount + 1}`;
        params.push(limit);

        const result = await pool.query(query, params);
        res.json(result.rows);
    } catch (error) {
        console.error('Error fetching user transactions:', error);
        res.status(500).json({ error: 'Failed to fetch transactions' });
    }
});

// DELETE /api/transactions/:id - Delete a transaction
router.delete('/:id', auth, async (req, res) => {
    try {
        const { id } = req.params;

        const result = await pool.query(
            'DELETE FROM transaction_records WHERE id = $1 AND user_id = $2 RETURNING *',
            [id, req.user.id]
        );

        if (result.rows.length === 0) {
            return res.status(404).json({ error: 'Transaction not found' });
        }

        res.json({ message: 'Transaction deleted', transaction: result.rows[0] });
    } catch (error) {
        console.error('Error deleting transaction:', error);
        res.status(500).json({ error: 'Failed to delete transaction' });
    }
});

// GET /api/transactions/stats/summary - Get transaction statistics
router.get('/stats/summary', auth, async (req, res) => {
    try {
        const result = await pool.query(
            `SELECT 
                COUNT(*) as total_transactions,
                COUNT(DISTINCT stock_symbol) as unique_stocks,
                COUNT(DISTINCT portfolio_id) as portfolios_with_transactions,
                SUM(CASE WHEN action = 'BUY' THEN 1 ELSE 0 END) as total_buys,
                SUM(CASE WHEN action = 'SELL' THEN 1 ELSE 0 END) as total_sells,
                SUM(CASE WHEN action = 'BUY' THEN transaction_value ELSE 0 END) as total_buy_value,
                SUM(CASE WHEN action = 'SELL' THEN transaction_value ELSE 0 END) as total_sell_value,
                AVG(transaction_value) as avg_transaction_value,
                MIN(transaction_date) as first_transaction,
                MAX(transaction_date) as last_transaction
            FROM transaction_records
            WHERE user_id = $1`,
            [req.user.id]
        );

        res.json(result.rows[0]);
    } catch (error) {
        console.error('Error fetching transaction stats:', error);
        res.status(500).json({ error: 'Failed to fetch statistics' });
    }
});

module.exports = router;
