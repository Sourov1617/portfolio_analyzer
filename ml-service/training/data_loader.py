"""
Data Preprocessing for S&P 500 Stock Dataset
Loads data from individual_stocks_5yr folder
"""
import pandas as pd
import numpy as np
import os
import glob
from sklearn.preprocessing import MinMaxScaler
import joblib

def load_sp500_data(data_dir):
    """
    Load all stock data from S&P 500 dataset
    
    Args:
        data_dir: Path to directory containing individual stock CSV files
    
    Returns:
        Dictionary {ticker: DataFrame}
    """
    stock_data = {}
    
    # Find all CSV files
    csv_files = glob.glob(os.path.join(data_dir, '*.csv'))
    
    print(f"Found {len(csv_files)} stock files")
    
    for file_path in csv_files:
        try:
            # Extract ticker from filename (e.g., "AAPL_data.csv" -> "AAPL")
            filename = os.path.basename(file_path)
            ticker = filename.replace('_data.csv', '').replace('.csv', '')
            
            # Load CSV
            df = pd.read_csv(file_path)
            
            # Ensure date column is datetime
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date')
                df = df.set_index('date')
            elif 'Date' in df.columns:
                df['Date'] = pd.to_datetime(df['Date'])
                df = df.sort_values('Date')
                df = df.set_index('Date')
            
            # Ensure required columns exist
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            df.columns = [col.lower() for col in df.columns]
            
            if all(col in df.columns for col in required_cols):
                # Rename to standard format
                df = df.rename(columns={
                    'open': 'Open',
                    'high': 'High',
                    'low': 'Low',
                    'close': 'Close',
                    'volume': 'Volume'
                })
                
                # Remove any rows with missing data
                df = df.dropna()
                
                # Only keep stocks with sufficient data (at least 500 days)
                if len(df) >= 500:
                    stock_data[ticker] = df
                    print(f"✓ Loaded {ticker}: {len(df)} days")
                else:
                    print(f"✗ Skipped {ticker}: Insufficient data ({len(df)} days)")
            else:
                print(f"✗ Skipped {ticker}: Missing required columns")
                
        except Exception as e:
            print(f"✗ Error loading {file_path}: {str(e)}")
    
    print(f"\n✓ Successfully loaded {len(stock_data)} stocks")
    return stock_data

def create_sequences(data, sequence_length=60, target_col_idx=3):
    """
    Create sequences for LSTM training
    
    Args:
        data: Numpy array of features
        sequence_length: Number of time steps in each sequence
        target_col_idx: Index of target column (Close price, usually index 3)
    
    Returns:
        X: Input sequences (num_samples, sequence_length, num_features)
        y: Target values (num_samples, 1)
    """
    X, y = [], []
    
    for i in range(len(data) - sequence_length):
        X.append(data[i:i+sequence_length])
        y.append(data[i+sequence_length, target_col_idx])  # Predict Close price
    
    return np.array(X), np.array(y)

def prepare_data_for_training(stock_data, sequence_length=60, horizon=1):
    """
    Prepare all stock data for LSTM training
    
    Args:
        stock_data: Dictionary of stock DataFrames
        sequence_length: Lookback window
        horizon: Prediction horizon (1, 7, 30, 90 days)
    
    Returns:
        X_all, y_all: Combined training data
        scaler: Fitted scaler for inverse transform
    """
    from utils.indicators import calculate_features_for_prediction, add_target_variable
    
    all_sequences = []
    all_targets = []
    
    scaler = MinMaxScaler(feature_range=(0, 1))
    
    for ticker, df in stock_data.items():
        try:
            # Add technical indicators
            df_features = calculate_features_for_prediction(df)
            
            if len(df_features) < sequence_length + horizon + 50:
                print(f"Skipping {ticker}: Not enough data after feature engineering")
                continue
            
            # Scale features
            scaled_data = scaler.fit_transform(df_features)
            
            # Create sequences
            X, y = create_sequences(scaled_data, sequence_length=sequence_length)
            
            # Apply horizon shift for multi-day prediction
            if horizon > 1:
                y = y[horizon-1:]
                X = X[:len(y)]
            
            all_sequences.append(X)
            all_targets.append(y)
            
            print(f"✓ Processed {ticker}: {len(X)} sequences")
            
        except Exception as e:
            print(f"✗ Error processing {ticker}: {str(e)}")
    
    # Combine all data
    X_all = np.concatenate(all_sequences, axis=0)
    y_all = np.concatenate(all_targets, axis=0)
    
    print(f"\n✓ Total sequences: {len(X_all)}")
    print(f"✓ Input shape: {X_all.shape}")
    print(f"✓ Target shape: {y_all.shape}")
    
    return X_all, y_all, scaler

def split_train_test(X, y, test_size=0.2):
    """
    Split data into train and test sets (80/20 split)
    Important: Time series split, not random!
    
    Args:
        X: Input sequences
        y: Target values
        test_size: Fraction for testing (default 0.2 = 20%)
    
    Returns:
        X_train, X_test, y_train, y_test
    """
    split_idx = int(len(X) * (1 - test_size))
    
    X_train = X[:split_idx]
    X_test = X[split_idx:]
    y_train = y[:split_idx]
    y_test = y[split_idx:]
    
    print(f"\n✓ Train set: {len(X_train)} samples ({(1-test_size)*100:.0f}%)")
    print(f"✓ Test set: {len(X_test)} samples ({test_size*100:.0f}%)")
    
    return X_train, X_test, y_train, y_test

def save_processed_data(X_train, X_test, y_train, y_test, scaler, save_dir='../ml-service/data'):
    """
    Save processed data and scaler for later use
    """
    os.makedirs(save_dir, exist_ok=True)
    
    np.save(os.path.join(save_dir, 'X_train.npy'), X_train)
    np.save(os.path.join(save_dir, 'X_test.npy'), X_test)
    np.save(os.path.join(save_dir, 'y_train.npy'), y_train)
    np.save(os.path.join(save_dir, 'y_test.npy'), y_test)
    
    joblib.dump(scaler, os.path.join(save_dir, 'scaler.pkl'))
    
    print(f"\n✓ Saved processed data to {save_dir}")

if __name__ == '__main__':
    # Example usage
    data_dir = '../../S&P stock data set/individual_stocks_5yr/individual_stocks_5yr'
    
    print("="*60)
    print("Loading S&P 500 Stock Data")
    print("="*60)
    
    stock_data = load_sp500_data(data_dir)
    
    print("\n" + "="*60)
    print("Preparing Training Data")
    print("="*60)
    
    X_all, y_all, scaler = prepare_data_for_training(stock_data, sequence_length=60, horizon=1)
    
    print("\n" + "="*60)
    print("Splitting Train/Test (80/20)")
    print("="*60)
    
    X_train, X_test, y_train, y_test = split_train_test(X_all, y_all, test_size=0.2)
    
    print("\n" + "="*60)
    print("Saving Processed Data")
    print("="*60)
    
    save_processed_data(X_train, X_test, y_train, y_test, scaler)
    
    print("\n✓ Data preprocessing complete!")
