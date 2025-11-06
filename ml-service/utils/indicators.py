"""
Technical Indicators for Stock Analysis
Implements: RSI, MACD, Bollinger Bands, Moving Averages, ATR, Volume indicators
"""
import pandas as pd
import numpy as np

def add_technical_indicators(df):
    """
    Add comprehensive technical analysis indicators to stock dataframe
    
    Args:
        df: DataFrame with columns ['Open', 'High', 'Low', 'Close', 'Volume']
    
    Returns:
        DataFrame with additional technical indicator columns
    """
    df = df.copy()
    
    # Simple Moving Averages
    df['SMA_20'] = df['Close'].rolling(window=20).mean()
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()
    
    # Exponential Moving Averages
    df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
    df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
    
    # MACD (Moving Average Convergence Divergence)
    df['MACD'] = df['EMA_12'] - df['EMA_26']
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
    
    # RSI (Relative Strength Index)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # Bollinger Bands
    df['BB_middle'] = df['Close'].rolling(window=20).mean()
    bb_std = df['Close'].rolling(window=20).std()
    df['BB_upper'] = df['BB_middle'] + (bb_std * 2)
    df['BB_lower'] = df['BB_middle'] - (bb_std * 2)
    df['BB_width'] = df['BB_upper'] - df['BB_lower']
    
    # Average True Range (ATR) - Volatility measure
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = ranges.max(axis=1)
    df['ATR'] = true_range.rolling(14).mean()
    
    # Volume indicators
    df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
    df['Volume_Ratio'] = df['Volume'] / df['Volume_SMA']
    
    # Price momentum
    df['Momentum'] = df['Close'] - df['Close'].shift(10)
    
    # Rate of Change
    df['ROC'] = ((df['Close'] - df['Close'].shift(10)) / df['Close'].shift(10)) * 100
    
    # Stochastic Oscillator
    low_14 = df['Low'].rolling(window=14).min()
    high_14 = df['High'].rolling(window=14).max()
    df['Stochastic_K'] = ((df['Close'] - low_14) / (high_14 - low_14)) * 100
    df['Stochastic_D'] = df['Stochastic_K'].rolling(window=3).mean()
    
    # On Balance Volume (OBV)
    df['OBV'] = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()
    
    # Average Directional Index (ADX) - Trend strength
    plus_dm = df['High'].diff()
    minus_dm = -df['Low'].diff()
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0
    
    tr = true_range
    atr = tr.rolling(14).mean()
    
    plus_di = 100 * (plus_dm.rolling(14).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(14).mean() / atr)
    dx = (np.abs(plus_di - minus_di) / (plus_di + minus_di)) * 100
    df['ADX'] = dx.rolling(14).mean()
    
    return df

def calculate_features_for_prediction(df):
    """
    Select and prepare features for LSTM model input
    
    Returns:
        DataFrame with selected features
    """
    df = add_technical_indicators(df)
    
    # Select most important features
    features = [
        'Open', 'High', 'Low', 'Close', 'Volume',
        'SMA_20', 'SMA_50', 'RSI', 'MACD', 'BB_upper', 'BB_lower',
        'ATR', 'Volume_Ratio', 'ROC', 'Stochastic_K'
    ]
    
    # Drop rows with NaN values
    df_features = df[features].copy()
    df_features = df_features.dropna()
    
    return df_features

def add_target_variable(df, horizon=1):
    """
    Add target variable for prediction (future price)
    
    Args:
        df: DataFrame with Close prices
        horizon: Number of days ahead to predict (1, 7, 30, 90)
    
    Returns:
        DataFrame with 'Target' column
    """
    df = df.copy()
    df['Target'] = df['Close'].shift(-horizon)
    return df.dropna()
