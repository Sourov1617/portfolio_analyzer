"""
Quick Training Script - Train LSTM on S&P 500 Data
Run this after setting up the environment
"""
import os
import sys

# Ensure we're in the correct directory
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)
sys.path.insert(0, os.path.dirname(script_dir))

print("=" * 80)
print("AI-Powered Portfolio Analyzer - Model Training")
print("=" * 80)
print("\nThis script will:")
print("1. Load S&P 500 stock data from individual CSV files")
print("2. Add technical indicators (RSI, MACD, Bollinger Bands, etc.)")
print("3. Split data into 80% training, 20% testing")
print("4. Train LSTM neural network with attention mechanism")
print("5. Save trained model and metadata")
print("\nExpected time: 30-60 minutes")
print("=" * 80)

# Check if data directory exists
data_dir = os.path.abspath('../../S&P stock data set/individual_stocks_5yr/individual_stocks_5yr')
print(f"\nChecking for data directory: {data_dir}")

if not os.path.exists(data_dir):
    print(f"\n❌ ERROR: Data directory not found!")
    print(f"Expected location: {data_dir}")
    print("\nPlease ensure your S&P 500 dataset is located at:")
    print("  C:\\Users\\KIIT\\Desktop\\New folder (2)\\S&P stock data set\\individual_stocks_5yr\\individual_stocks_5yr\\")
    print("\nThe directory should contain CSV files like:")
    print("  - AAPL_data.csv")
    print("  - GOOGL_data.csv")
    print("  - MSFT_data.csv")
    print("  - etc.")
    sys.exit(1)

# Count CSV files
import glob
csv_files = glob.glob(os.path.join(data_dir, '*.csv'))
print(f"✓ Found {len(csv_files)} stock data files")

if len(csv_files) == 0:
    print("\n❌ ERROR: No CSV files found in data directory!")
    sys.exit(1)

print("\n" + "=" * 80)
print("Starting Training Process...")
print("=" * 80)

# Import training function
try:
    from train_lstm import train_model
    
    # Train 7-day prediction model
    train_model(horizon=7, model_name='lstm_7day')
    
    print("\n" + "=" * 80)
    print("✓ TRAINING COMPLETE!")
    print("=" * 80)
    print("\nTrained model saved to: ml-service/saved_models/lstm_7day.pth")
    print("\nYou can now start the ML service:")
    print("  cd ml-service")
    print("  python app.py")
    print("\n" + "=" * 80)
    
except ImportError as e:
    print(f"\n❌ ERROR: Failed to import training module: {e}")
    print("\nMake sure you're in the 'training' directory and all dependencies are installed:")
    print("  pip install -r ../requirements.txt")
    sys.exit(1)
    
except Exception as e:
    print(f"\n❌ ERROR during training: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
