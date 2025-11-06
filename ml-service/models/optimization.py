"""
Portfolio Optimization using PyTorch and Modern Portfolio Theory
Implements Markowitz Mean-Variance Optimization
"""
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta

def calculate_returns(prices):
    """Calculate daily returns from price series"""
    returns = prices.pct_change().dropna()
    return returns

def calculate_covariance_matrix(returns):
    """Calculate covariance matrix of returns"""
    return returns.cov()

def calculate_expected_returns(returns, method='mean'):
    """
    Calculate expected returns
    
    Methods:
    - 'mean': Historical mean return
    - 'ewm': Exponentially weighted moving average
    """
    if method == 'mean':
        return returns.mean() * 252  # Annualized
    elif method == 'ewm':
        return returns.ewm(span=252).mean().iloc[-1] * 252
    else:
        return returns.mean() * 252

def portfolio_performance(weights, expected_returns, cov_matrix, risk_free_rate=0.02):
    """
    Calculate portfolio performance metrics
    
    Args:
        weights: Portfolio weights (numpy array or tensor)
        expected_returns: Expected returns for each asset
        cov_matrix: Covariance matrix
        risk_free_rate: Risk-free rate for Sharpe ratio
    
    Returns:
        returns, volatility, sharpe_ratio
    """
    if isinstance(weights, torch.Tensor):
        weights = weights.detach().cpu().numpy()
    
    if isinstance(expected_returns, torch.Tensor):
        expected_returns = expected_returns.detach().cpu().numpy()
    
    if isinstance(cov_matrix, torch.Tensor):
        cov_matrix = cov_matrix.detach().cpu().numpy()
    
    # Portfolio return
    portfolio_return = np.sum(expected_returns * weights)
    
    # Portfolio volatility (risk)
    portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
    
    # Sharpe ratio
    sharpe_ratio = (portfolio_return - risk_free_rate) / portfolio_volatility
    
    return portfolio_return, portfolio_volatility, sharpe_ratio

def optimize_portfolio_pytorch(expected_returns, cov_matrix, risk_tolerance='moderate', 
                                max_position=0.3, min_position=0.0):
    """
    Optimize portfolio using PyTorch gradient descent
    
    Args:
        expected_returns: Tensor of expected returns
        cov_matrix: Covariance matrix tensor
        risk_tolerance: 'conservative', 'moderate', 'aggressive'
        max_position: Maximum weight for single asset
        min_position: Minimum weight for single asset
    
    Returns:
        optimal_weights: Optimized portfolio weights
    """
    n_assets = len(expected_returns)
    
    # Convert to tensors
    if not isinstance(expected_returns, torch.Tensor):
        expected_returns = torch.FloatTensor(expected_returns)
    if not isinstance(cov_matrix, torch.Tensor):
        cov_matrix = torch.FloatTensor(cov_matrix)
    
    # Initialize weights (equal allocation)
    weights = torch.ones(n_assets, requires_grad=True) / n_assets
    
    # Risk aversion coefficient based on risk tolerance
    risk_aversion = {
        'conservative': 3.0,  # More risk-averse
        'moderate': 1.5,
        'aggressive': 0.5  # Less risk-averse
    }.get(risk_tolerance, 1.5)
    
    # Optimizer
    optimizer = torch.optim.Adam([weights], lr=0.01)
    
    # Optimization loop
    for iteration in range(1000):
        optimizer.zero_grad()
        
        # Apply softmax to ensure weights sum to 1
        norm_weights = torch.softmax(weights, dim=0)
        
        # Calculate portfolio return
        portfolio_return = torch.sum(expected_returns * norm_weights)
        
        # Calculate portfolio variance
        portfolio_variance = torch.matmul(
            torch.matmul(norm_weights, cov_matrix), 
            norm_weights
        )
        
        # Objective: Maximize return - risk_aversion * variance
        # (Minimize negative utility)
        loss = -(portfolio_return - risk_aversion * portfolio_variance)
        
        # Add penalty for extreme positions
        position_penalty = torch.sum(torch.relu(norm_weights - max_position))
        loss += 10.0 * position_penalty
        
        loss.backward()
        optimizer.step()
    
    # Final weights
    optimal_weights = torch.softmax(weights, dim=0).detach().numpy()
    
    return optimal_weights

def optimize_sharpe_ratio(expected_returns, cov_matrix):
    """
    Optimize for maximum Sharpe ratio
    """
    n_assets = len(expected_returns)
    
    if not isinstance(expected_returns, torch.Tensor):
        expected_returns = torch.FloatTensor(expected_returns)
    if not isinstance(cov_matrix, torch.Tensor):
        cov_matrix = torch.FloatTensor(cov_matrix)
    
    weights = torch.ones(n_assets, requires_grad=True) / n_assets
    optimizer = torch.optim.Adam([weights], lr=0.01)
    
    risk_free_rate = 0.02
    
    for iteration in range(1000):
        optimizer.zero_grad()
        
        norm_weights = torch.softmax(weights, dim=0)
        
        portfolio_return = torch.sum(expected_returns * norm_weights)
        portfolio_volatility = torch.sqrt(
            torch.matmul(torch.matmul(norm_weights, cov_matrix), norm_weights)
        )
        
        # Maximize Sharpe ratio (minimize negative Sharpe)
        sharpe = (portfolio_return - risk_free_rate) / (portfolio_volatility + 1e-8)
        loss = -sharpe
        
        loss.backward()
        optimizer.step()
    
    optimal_weights = torch.softmax(weights, dim=0).detach().numpy()
    return optimal_weights

def optimize_portfolio(tickers, current_weights=None, risk_tolerance='moderate'):
    """
    Main portfolio optimization function
    
    Args:
        tickers: List of stock tickers
        current_weights: Current portfolio weights (optional)
        risk_tolerance: 'conservative', 'moderate', 'aggressive'
    
    Returns:
        Dictionary with optimization results
    """
    try:
        # Download historical data
        print(f"Downloading data for {len(tickers)} stocks...")
        data = yf.download(tickers, period='3y', interval='1d', progress=False)['Close']
        
        if isinstance(data, pd.Series):
            data = data.to_frame()
        
        # Calculate returns
        returns = calculate_returns(data)
        
        # Calculate expected returns and covariance
        expected_returns = calculate_expected_returns(returns)
        cov_matrix = calculate_covariance_matrix(returns) * 252  # Annualized
        
        # Optimize
        optimal_weights = optimize_portfolio_pytorch(
            expected_returns.values,
            cov_matrix.values,
            risk_tolerance=risk_tolerance
        )
        
        # Also get max Sharpe ratio portfolio
        max_sharpe_weights = optimize_sharpe_ratio(
            expected_returns.values,
            cov_matrix.values
        )
        
        # Calculate performance metrics
        opt_return, opt_volatility, opt_sharpe = portfolio_performance(
            optimal_weights,
            expected_returns.values,
            cov_matrix.values
        )
        
        max_sharpe_return, max_sharpe_volatility, max_sharpe_ratio = portfolio_performance(
            max_sharpe_weights,
            expected_returns.values,
            cov_matrix.values
        )
        
        # Format results
        result = {
            'tickers': tickers,
            'optimal_weights': {
                ticker: float(weight) 
                for ticker, weight in zip(tickers, optimal_weights)
            },
            'max_sharpe_weights': {
                ticker: float(weight) 
                for ticker, weight in zip(tickers, max_sharpe_weights)
            },
            'current_weights': current_weights if current_weights else {},
            'optimal_portfolio': {
                'expected_return': float(opt_return),
                'expected_volatility': float(opt_volatility),
                'sharpe_ratio': float(opt_sharpe)
            },
            'max_sharpe_portfolio': {
                'expected_return': float(max_sharpe_return),
                'expected_volatility': float(max_sharpe_volatility),
                'sharpe_ratio': float(max_sharpe_ratio)
            },
            'rebalancing_actions': []
        }
        
        # Calculate rebalancing actions if current weights provided
        if current_weights:
            for ticker in tickers:
                current = current_weights.get(ticker, 0)
                optimal = optimal_weights[tickers.index(ticker)]
                diff = optimal - current
                
                if abs(diff) > 0.02:  # Only show if difference > 2%
                    action = 'BUY' if diff > 0 else 'SELL'
                    result['rebalancing_actions'].append({
                        'ticker': ticker,
                        'action': action,
                        'current_weight': float(current),
                        'target_weight': float(optimal),
                        'change': float(diff)
                    })
        
        return result
        
    except Exception as e:
        return {
            'error': str(e),
            'message': 'Failed to optimize portfolio'
        }

if __name__ == '__main__':
    # Example usage
    tickers = ['AAPL', 'GOOGL', 'MSFT', 'AMZN']
    current_weights = {'AAPL': 0.3, 'GOOGL': 0.3, 'MSFT': 0.2, 'AMZN': 0.2}
    
    result = optimize_portfolio(tickers, current_weights, risk_tolerance='moderate')
    
    print("Optimization Results:")
    print(f"Optimal Weights: {result['optimal_weights']}")
    print(f"Expected Return: {result['optimal_portfolio']['expected_return']:.2%}")
    print(f"Expected Volatility: {result['optimal_portfolio']['expected_volatility']:.2%}")
    print(f"Sharpe Ratio: {result['optimal_portfolio']['sharpe_ratio']:.2f}")
