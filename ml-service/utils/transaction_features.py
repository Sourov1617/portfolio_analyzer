"""
Transaction Feature Engineering Module
Extracts behavioral and financial features from investor transaction data
Following the methodology for portfolio risk prediction
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')


class TransactionFeatureEngineer:
    """
    Extract features from transaction data for LSTM risk prediction model
    """
    
    def __init__(self, lookback_days: int = 90):
        """
        Args:
            lookback_days: Number of days to look back for feature calculation
        """
        self.lookback_days = lookback_days
        
    def compute_features_for_investor(
        self, 
        transactions_df: pd.DataFrame,
        holdings_df: pd.DataFrame = None,
        market_data_df: pd.DataFrame = None
    ) -> Dict:
        """
        Compute all features for a single investor from their transaction history
        
        Args:
            transactions_df: DataFrame with columns:
                - transaction_date, stock_symbol, action (BUY/SELL), 
                - quantity, price, transaction_value, portfolio_value_at_time
            holdings_df: Current holdings (optional)
            market_data_df: Market data for context (optional)
            
        Returns:
            Dictionary of computed features
        """
        if transactions_df.empty:
            return self._get_empty_features()
        
        # Ensure datetime
        transactions_df['transaction_date'] = pd.to_datetime(transactions_df['transaction_date'])
        transactions_df = transactions_df.sort_values('transaction_date')
        
        features = {}
        
        # 1. Trading Behavior Features
        features.update(self._compute_trading_behavior(transactions_df))
        
        # 2. Portfolio Composition Features
        features.update(self._compute_portfolio_composition(transactions_df, holdings_df))
        
        # 3. Holding Behavior Features
        features.update(self._compute_holding_behavior(transactions_df))
        
        # 4. Performance Features
        features.update(self._compute_performance_features(transactions_df))
        
        # 5. Risk Exposure Features
        features.update(self._compute_risk_exposure(transactions_df, market_data_df))
        
        # 6. Market Timing Features
        features.update(self._compute_market_timing(transactions_df, market_data_df))
        
        # 7. Behavioral Indicators
        features.update(self._compute_behavioral_indicators(transactions_df))
        
        return features
    
    def _compute_trading_behavior(self, df: pd.DataFrame) -> Dict:
        """Trading frequency and patterns"""
        # Time period
        days_span = (df['transaction_date'].max() - df['transaction_date'].min()).days
        months_span = max(days_span / 30, 1)
        
        total_trades = len(df)
        buys = len(df[df['action'] == 'BUY'])
        sells = len(df[df['action'] == 'SELL'])
        
        return {
            'trading_frequency': total_trades / months_span,  # Trades per month
            'total_trades': total_trades,
            'buy_count': buys,
            'sell_count': sells,
            'buy_sell_ratio': buys / max(sells, 1),
            'avg_trade_size': df['transaction_value'].mean(),
            'median_trade_size': df['transaction_value'].median(),
            'max_trade_size': df['transaction_value'].max(),
            'trade_size_std': df['transaction_value'].std(),
        }
    
    def _compute_portfolio_composition(self, df: pd.DataFrame, holdings_df: pd.DataFrame = None) -> Dict:
        """Portfolio diversification and concentration"""
        # Number of unique stocks traded
        unique_stocks = df['stock_symbol'].nunique()
        
        # Calculate Herfindahl Index (concentration)
        # Based on transaction values
        total_value = df[df['action'] == 'BUY']['transaction_value'].sum()
        if total_value > 0:
            stock_values = df[df['action'] == 'BUY'].groupby('stock_symbol')['transaction_value'].sum()
            weights = stock_values / total_value
            herfindahl_index = (weights ** 2).sum()
        else:
            herfindahl_index = 1.0
        
        # Sector diversification (if available)
        sector_diversification = df['sector'].nunique() if 'sector' in df.columns else 0
        
        # Top holding percentage
        if total_value > 0:
            top_holding_pct = (stock_values.max() / total_value) if len(stock_values) > 0 else 0
        else:
            top_holding_pct = 0
        
        return {
            'portfolio_diversification': unique_stocks,
            'concentration_index': herfindahl_index,
            'sector_diversification': sector_diversification,
            'top_holding_percentage': top_holding_pct,
        }
    
    def _compute_holding_behavior(self, df: pd.DataFrame) -> Dict:
        """How long positions are held"""
        holding_periods = []
        
        # Match buys with sells for each stock
        for stock in df['stock_symbol'].unique():
            stock_df = df[df['stock_symbol'] == stock].copy()
            buys = stock_df[stock_df['action'] == 'BUY'].sort_values('transaction_date')
            sells = stock_df[stock_df['action'] == 'SELL'].sort_values('transaction_date')
            
            # Simple FIFO matching
            for _, sell in sells.iterrows():
                matching_buys = buys[buys['transaction_date'] < sell['transaction_date']]
                if not matching_buys.empty:
                    first_buy = matching_buys.iloc[0]
                    holding_days = (sell['transaction_date'] - first_buy['transaction_date']).days
                    holding_periods.append(holding_days)
        
        if holding_periods:
            return {
                'avg_holding_period': np.mean(holding_periods),
                'median_holding_period': np.median(holding_periods),
                'max_holding_period': np.max(holding_periods),
                'min_holding_period': np.min(holding_periods),
                'holding_period_std': np.std(holding_periods),
            }
        else:
            return {
                'avg_holding_period': 0,
                'median_holding_period': 0,
                'max_holding_period': 0,
                'min_holding_period': 0,
                'holding_period_std': 0,
            }
    
    def _compute_performance_features(self, df: pd.DataFrame) -> Dict:
        """Performance metrics from transactions"""
        # Calculate realized gains/losses
        gains_losses = []
        
        for stock in df['stock_symbol'].unique():
            stock_df = df[df['stock_symbol'] == stock].copy()
            buys = stock_df[stock_df['action'] == 'BUY']
            sells = stock_df[stock_df['action'] == 'SELL']
            
            if not sells.empty and not buys.empty:
                avg_buy_price = (buys['price'] * buys['quantity']).sum() / buys['quantity'].sum()
                avg_sell_price = (sells['price'] * sells['quantity']).sum() / sells['quantity'].sum()
                gain_loss = (avg_sell_price - avg_buy_price) / avg_buy_price
                gains_losses.append(gain_loss)
        
        # Win rate
        profitable_trades = sum(1 for gl in gains_losses if gl > 0)
        win_rate = profitable_trades / len(gains_losses) if gains_losses else 0
        
        # Gain/Loss ratio
        gains = [gl for gl in gains_losses if gl > 0]
        losses = [abs(gl) for gl in gains_losses if gl < 0]
        gain_loss_ratio = (np.mean(gains) if gains else 0) / (np.mean(losses) if losses else 1)
        
        # Turnover ratio (total trading volume / average portfolio value)
        total_volume = df['transaction_value'].sum()
        avg_portfolio_value = df['portfolio_value_at_time'].mean() if 'portfolio_value_at_time' in df.columns else 1
        turnover_ratio = total_volume / avg_portfolio_value if avg_portfolio_value > 0 else 0
        
        # Total return
        total_return = np.sum(gains_losses) if gains_losses else 0
        
        return {
            'turnover_ratio': turnover_ratio,
            'gain_loss_ratio': gain_loss_ratio,
            'win_rate': win_rate,
            'realized_gain_loss': total_return,
            'avg_gain': np.mean(gains) if gains else 0,
            'avg_loss': np.mean(losses) if losses else 0,
            'total_return': total_return,
        }
    
    def _compute_risk_exposure(self, df: pd.DataFrame, market_data: pd.DataFrame = None) -> Dict:
        """Risk metrics and exposure"""
        # Portfolio returns (if portfolio_value_at_time available)
        if 'portfolio_value_at_time' in df.columns:
            portfolio_values = df.sort_values('transaction_date')['portfolio_value_at_time']
            returns = portfolio_values.pct_change().dropna()
            
            if len(returns) > 0:
                volatility = returns.std() * np.sqrt(252)  # Annualized
                sharpe_ratio = (returns.mean() * 252) / volatility if volatility > 0 else 0
                
                # Sortino ratio (downside deviation)
                downside_returns = returns[returns < 0]
                downside_deviation = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else 0
                sortino_ratio = (returns.mean() * 252) / downside_deviation if downside_deviation > 0 else 0
                
                # Max drawdown
                cumulative_returns = (1 + returns).cumprod()
                running_max = cumulative_returns.expanding().max()
                drawdown = (cumulative_returns - running_max) / running_max
                max_drawdown = drawdown.min()
                
                # VaR and CVaR
                var_95 = np.percentile(returns, 5)
                var_99 = np.percentile(returns, 1)
                cvar_95 = returns[returns <= var_95].mean()
                
            else:
                volatility = 0
                sharpe_ratio = 0
                sortino_ratio = 0
                max_drawdown = 0
                var_95 = 0
                var_99 = 0
                cvar_95 = 0
        else:
            volatility = 0
            sharpe_ratio = 0
            sortino_ratio = 0
            max_drawdown = 0
            var_95 = 0
            var_99 = 0
            cvar_95 = 0
        
        # Beta and Alpha (if market data available)
        beta = 0.0
        alpha = 0.0
        if market_data is not None and 'portfolio_value_at_time' in df.columns:
            # Compute beta against market
            # This would require aligning portfolio returns with market returns
            pass
        
        return {
            'portfolio_volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'max_drawdown': abs(max_drawdown),
            'var_95': abs(var_95),
            'var_99': abs(var_99),
            'cvar_95': abs(cvar_95),
            'beta': beta,
            'alpha': alpha,
        }
    
    def _compute_market_timing(self, df: pd.DataFrame, market_data: pd.DataFrame = None) -> Dict:
        """Market timing behavior"""
        if 'market_volatility' not in df.columns:
            return {
                'buys_during_high_volatility': 0,
                'sells_during_high_volatility': 0,
                'buys_during_low_volatility': 0,
                'sells_during_low_volatility': 0,
                'market_timing_score': 0,
            }
        
        # Define high/low volatility thresholds
        vol_median = df['market_volatility'].median()
        
        buys = df[df['action'] == 'BUY']
        sells = df[df['action'] == 'SELL']
        
        buys_high_vol = len(buys[buys['market_volatility'] > vol_median])
        buys_low_vol = len(buys[buys['market_volatility'] <= vol_median])
        sells_high_vol = len(sells[sells['market_volatility'] > vol_median])
        sells_low_vol = len(sells[sells['market_volatility'] <= vol_median])
        
        # Market timing score: buy low vol, sell high vol is good
        # Score = (buys_low + sells_high) / total - 0.5 (range: -0.5 to 0.5)
        total = len(df)
        market_timing_score = ((buys_low_vol + sells_high_vol) / total - 0.5) if total > 0 else 0
        
        return {
            'buys_during_high_volatility': buys_high_vol,
            'sells_during_high_volatility': sells_high_vol,
            'buys_during_low_volatility': buys_low_vol,
            'sells_during_low_volatility': sells_low_vol,
            'market_timing_score': market_timing_score,
        }
    
    def _compute_behavioral_indicators(self, df: pd.DataFrame) -> Dict:
        """Behavioral trading patterns"""
        # Overtrading score (based on trading frequency relative to typical)
        days_span = (df['transaction_date'].max() - df['transaction_date'].min()).days
        trades_per_day = len(df) / max(days_span, 1)
        overtrading_score = min(trades_per_day / 0.5, 1.0)  # 0.5 trades/day as baseline
        
        # Panic selling score (large sells during high volatility)
        if 'market_volatility' in df.columns:
            sells = df[df['action'] == 'SELL']
            if len(sells) > 0:
                vol_90th = df['market_volatility'].quantile(0.9)
                panic_sells = sells[sells['market_volatility'] > vol_90th]
                panic_selling_score = len(panic_sells) / len(sells)
            else:
                panic_selling_score = 0
            
            # FOMO buying score (large buys during low volatility/high prices)
            buys = df[df['action'] == 'BUY']
            if len(buys) > 0:
                vol_10th = df['market_volatility'].quantile(0.1)
                fomo_buys = buys[buys['market_volatility'] < vol_10th]
                fomo_buying_score = len(fomo_buys) / len(buys)
            else:
                fomo_buying_score = 0
        else:
            panic_selling_score = 0
            fomo_buying_score = 0
        
        return {
            'overtrading_score': overtrading_score,
            'panic_selling_score': panic_selling_score,
            'fomo_buying_score': fomo_buying_score,
        }
    
    def _get_empty_features(self) -> Dict:
        """Return zero features when no transactions"""
        return {
            'trading_frequency': 0,
            'total_trades': 0,
            'buy_count': 0,
            'sell_count': 0,
            'buy_sell_ratio': 0,
            'avg_trade_size': 0,
            'median_trade_size': 0,
            'max_trade_size': 0,
            'trade_size_std': 0,
            'portfolio_diversification': 0,
            'concentration_index': 1.0,
            'sector_diversification': 0,
            'top_holding_percentage': 0,
            'avg_holding_period': 0,
            'median_holding_period': 0,
            'max_holding_period': 0,
            'min_holding_period': 0,
            'holding_period_std': 0,
            'turnover_ratio': 0,
            'gain_loss_ratio': 0,
            'win_rate': 0,
            'realized_gain_loss': 0,
            'avg_gain': 0,
            'avg_loss': 0,
            'total_return': 0,
            'portfolio_volatility': 0,
            'sharpe_ratio': 0,
            'sortino_ratio': 0,
            'max_drawdown': 0,
            'var_95': 0,
            'var_99': 0,
            'cvar_95': 0,
            'beta': 0,
            'alpha': 0,
            'buys_during_high_volatility': 0,
            'sells_during_high_volatility': 0,
            'buys_during_low_volatility': 0,
            'sells_during_low_volatility': 0,
            'market_timing_score': 0,
            'overtrading_score': 0,
            'panic_selling_score': 0,
            'fomo_buying_score': 0,
        }
    
    def create_time_series_features(
        self,
        transactions_df: pd.DataFrame,
        window_days: int = 30,
        step_days: int = 7
    ) -> pd.DataFrame:
        """
        Create time series of features for LSTM input
        
        Args:
            transactions_df: All transactions for an investor
            window_days: Rolling window size for feature computation
            step_days: Step size between windows
            
        Returns:
            DataFrame with features for each time window
        """
        transactions_df['transaction_date'] = pd.to_datetime(transactions_df['transaction_date'])
        transactions_df = transactions_df.sort_values('transaction_date')
        
        start_date = transactions_df['transaction_date'].min()
        end_date = transactions_df['transaction_date'].max()
        
        features_list = []
        current_date = start_date + timedelta(days=window_days)
        
        while current_date <= end_date:
            window_start = current_date - timedelta(days=window_days)
            window_df = transactions_df[
                (transactions_df['transaction_date'] >= window_start) &
                (transactions_df['transaction_date'] <= current_date)
            ]
            
            if not window_df.empty:
                features = self.compute_features_for_investor(window_df)
                features['period_start'] = window_start
                features['period_end'] = current_date
                features_list.append(features)
            
            current_date += timedelta(days=step_days)
        
        return pd.DataFrame(features_list)


def compute_risk_label(features: Dict, thresholds: Dict = None) -> str:
    """
    Classify risk level based on features
    
    Args:
        features: Feature dictionary
        thresholds: Custom thresholds for risk classification
        
    Returns:
        'Low', 'Medium', or 'High'
    """
    if thresholds is None:
        thresholds = {
            'volatility': {'low': 0.15, 'high': 0.30},
            'sharpe': {'low': 0.5, 'high': 1.0},
            'max_drawdown': {'low': 0.10, 'high': 0.20},
        }
    
    risk_score = 0
    
    # Volatility contribution
    vol = features.get('portfolio_volatility', 0)
    if vol > thresholds['volatility']['high']:
        risk_score += 2
    elif vol > thresholds['volatility']['low']:
        risk_score += 1
    
    # Sharpe ratio contribution (inverse - lower is riskier)
    sharpe = features.get('sharpe_ratio', 0)
    if sharpe < thresholds['sharpe']['low']:
        risk_score += 2
    elif sharpe < thresholds['sharpe']['high']:
        risk_score += 1
    
    # Max drawdown contribution
    mdd = features.get('max_drawdown', 0)
    if mdd > thresholds['max_drawdown']['high']:
        risk_score += 2
    elif mdd > thresholds['max_drawdown']['low']:
        risk_score += 1
    
    # Classify based on score
    if risk_score >= 5:
        return 'High'
    elif risk_score >= 3:
        return 'Medium'
    else:
        return 'Low'


# Example usage
if __name__ == "__main__":
    # Sample transaction data
    sample_data = {
        'transaction_date': pd.date_range('2023-01-01', periods=50, freq='D'),
        'stock_symbol': np.random.choice(['AAPL', 'GOOGL', 'MSFT', 'TSLA'], 50),
        'action': np.random.choice(['BUY', 'SELL'], 50),
        'quantity': np.random.randint(1, 100, 50),
        'price': np.random.uniform(100, 200, 50),
    }
    sample_data['transaction_value'] = sample_data['price'] * sample_data['quantity']
    sample_data['portfolio_value_at_time'] = 100000
    
    df = pd.DataFrame(sample_data)
    
    engineer = TransactionFeatureEngineer()
    features = engineer.compute_features_for_investor(df)
    
    print("Extracted Features:")
    for key, value in features.items():
        print(f"  {key}: {value:.4f}" if isinstance(value, float) else f"  {key}: {value}")
    
    risk_label = compute_risk_label(features)
    print(f"\nRisk Label: {risk_label}")
