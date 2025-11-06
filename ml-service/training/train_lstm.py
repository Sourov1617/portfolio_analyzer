"""
Train LSTM Model on S&P 500 Dataset
Implements full training pipeline with 80/20 split
"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import joblib
import json
import os
import sys
from datetime import datetime
import matplotlib.pyplot as plt

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from models.lstm_model import StockLSTM, StockGRU, MultiHorizonLSTM
from training.data_loader import (
    load_sp500_data, 
    prepare_data_for_training, 
    split_train_test,
    save_processed_data
)

# Hyperparameters
SEQUENCE_LENGTH = 60  # 60 days lookback
INPUT_SIZE = 15  # Number of features
HIDDEN_SIZE = 100
NUM_LAYERS = 3
DROPOUT = 0.2
BATCH_SIZE = 64
EPOCHS = 100
LEARNING_RATE = 0.001
PATIENCE = 20  # Early stopping patience
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

print(f"Using device: {DEVICE}")

def train_epoch(model, train_loader, criterion, optimizer, device):
    """Train for one epoch"""
    model.train()
    epoch_loss = 0
    num_batches = 0
    
    for X_batch, y_batch in train_loader:
        X_batch = X_batch.to(device)
        y_batch = y_batch.to(device)
        
        # Forward pass
        optimizer.zero_grad()
        predictions, _ = model(X_batch)
        loss = criterion(predictions, y_batch)
        
        # Backward pass
        loss.backward()
        
        # Gradient clipping to prevent exploding gradients
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        
        optimizer.step()
        
        epoch_loss += loss.item()
        num_batches += 1
    
    return epoch_loss / num_batches

def validate(model, X_test, y_test, criterion, device):
    """Validate model"""
    model.eval()
    
    with torch.no_grad():
        X_test = X_test.to(device)
        y_test = y_test.to(device)
        
        predictions, _ = model(X_test)
        loss = criterion(predictions, y_test)
        
        # Calculate metrics
        rmse = torch.sqrt(loss)
        mape = torch.mean(torch.abs((y_test - predictions) / (y_test + 1e-8))) * 100
        
    return loss.item(), rmse.item(), mape.item()

def plot_training_history(train_losses, val_losses, save_path):
    """Plot and save training history"""
    plt.figure(figsize=(12, 5))
    
    plt.subplot(1, 2, 1)
    plt.plot(train_losses, label='Train Loss', linewidth=2)
    plt.plot(val_losses, label='Validation Loss', linewidth=2)
    plt.xlabel('Epoch')
    plt.ylabel('Loss (MSE)')
    plt.title('Training and Validation Loss')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    plt.plot(train_losses, label='Train Loss', linewidth=2)
    plt.plot(val_losses, label='Validation Loss', linewidth=2)
    plt.xlabel('Epoch')
    plt.ylabel('Loss (MSE)')
    plt.title('Training Loss (Log Scale)')
    plt.yscale('log')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    print(f"✓ Training plot saved to {save_path}")

def train_model(horizon=7, model_name='lstm_7day'):
    """
    Main training function
    
    Args:
        horizon: Prediction horizon (7, 30, or 90 days)
        model_name: Name for saving the model
    """
    
    print("="*80)
    print(f"Training LSTM Model for {horizon}-Day Prediction")
    print("="*80)
    
    # Step 1: Load and prepare data
    print("\n[1/5] Loading S&P 500 Dataset...")
    data_dir = '../../S&P stock data set/individual_stocks_5yr/individual_stocks_5yr'
    
    if not os.path.exists(data_dir):
        print(f"✗ Error: Data directory not found: {data_dir}")
        print("Please ensure S&P 500 dataset is in the correct location")
        return
    
    stock_data = load_sp500_data(data_dir)
    
    if len(stock_data) == 0:
        print("✗ Error: No stock data loaded")
        return
    
    print(f"\n[2/5] Preparing Training Data (Horizon: {horizon} days)...")
    X_all, y_all, scaler = prepare_data_for_training(
        stock_data, 
        sequence_length=SEQUENCE_LENGTH, 
        horizon=horizon
    )
    
    print(f"\n[3/5] Splitting Data (80% Train, 20% Test)...")
    X_train, X_test, y_train, y_test = split_train_test(X_all, y_all, test_size=0.2)
    
    # Save processed data
    save_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    save_processed_data(X_train, X_test, y_train, y_test, scaler, save_dir)
    
    # Convert to PyTorch tensors
    X_train_tensor = torch.FloatTensor(X_train)
    y_train_tensor = torch.FloatTensor(y_train).unsqueeze(1)
    X_test_tensor = torch.FloatTensor(X_test)
    y_test_tensor = torch.FloatTensor(y_test).unsqueeze(1)
    
    # Create DataLoader
    train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    
    print(f"\n[4/5] Initializing Model...")
    # Initialize model
    model = StockLSTM(
        input_size=INPUT_SIZE,
        hidden_size=HIDDEN_SIZE,
        num_layers=NUM_LAYERS,
        dropout=DROPOUT
    ).to(DEVICE)
    
    print(f"Model Architecture:")
    print(f"  - Input Size: {INPUT_SIZE}")
    print(f"  - Hidden Size: {HIDDEN_SIZE}")
    print(f"  - Num Layers: {NUM_LAYERS}")
    print(f"  - Dropout: {DROPOUT}")
    print(f"  - Total Parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # Loss and optimizer
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, 
        mode='min',
        patience=10, 
        factor=0.5,
        verbose=True
    )
    
    print(f"\n[5/5] Training Model...")
    print(f"  - Batch Size: {BATCH_SIZE}")
    print(f"  - Max Epochs: {EPOCHS}")
    print(f"  - Learning Rate: {LEARNING_RATE}")
    print(f"  - Early Stopping Patience: {PATIENCE}")
    print("-"*80)
    
    # Training loop
    best_val_loss = float('inf')
    patience_counter = 0
    train_losses = []
    val_losses = []
    
    start_time = datetime.now()
    
    for epoch in range(EPOCHS):
        # Train
        train_loss = train_epoch(model, train_loader, criterion, optimizer, DEVICE)
        
        # Validate
        val_loss, val_rmse, val_mape = validate(model, X_test_tensor, y_test_tensor, criterion, DEVICE)
        
        train_losses.append(train_loss)
        val_losses.append(val_loss)
        
        # Print progress
        print(f"Epoch [{epoch+1:3d}/{EPOCHS}] | "
              f"Train Loss: {train_loss:.6f} | "
              f"Val Loss: {val_loss:.6f} | "
              f"Val RMSE: {val_rmse:.6f} | "
              f"Val MAPE: {val_mape:.2f}%")
        
        # Learning rate scheduling
        scheduler.step(val_loss)
        
        # Early stopping and model saving
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            patience_counter = 0
            
            # Save best model
            model_save_path = os.path.join(
                os.path.dirname(__file__), 
                '..', 
                'saved_models', 
                f'{model_name}.pth'
            )
            os.makedirs(os.path.dirname(model_save_path), exist_ok=True)
            torch.save(model.state_dict(), model_save_path)
            
            print(f"  ✓ Model saved! (Val Loss improved to {val_loss:.6f})")
        else:
            patience_counter += 1
            if patience_counter >= PATIENCE:
                print(f"\n✓ Early stopping triggered after {epoch+1} epochs")
                break
    
    training_time = datetime.now() - start_time
    
    # Final evaluation
    print("\n" + "="*80)
    print("Final Evaluation on Test Set")
    print("="*80)
    
    model.eval()
    with torch.no_grad():
        test_predictions, _ = model(X_test_tensor.to(DEVICE))
        test_loss = criterion(test_predictions, y_test_tensor.to(DEVICE))
        test_rmse = torch.sqrt(test_loss)
        test_mape = torch.mean(torch.abs(
            (y_test_tensor.to(DEVICE) - test_predictions) / (y_test_tensor.to(DEVICE) + 1e-8)
        )) * 100
    
    print(f"Test MSE:  {test_loss.item():.6f}")
    print(f"Test RMSE: {test_rmse.item():.6f}")
    print(f"Test MAPE: {test_mape.item():.2f}%")
    print(f"Training Time: {training_time}")
    
    # Save metadata
    metadata = {
        'model_name': model_name,
        'horizon_days': horizon,
        'sequence_length': SEQUENCE_LENGTH,
        'input_size': INPUT_SIZE,
        'hidden_size': HIDDEN_SIZE,
        'num_layers': NUM_LAYERS,
        'dropout': DROPOUT,
        'test_mse': test_loss.item(),
        'test_rmse': test_rmse.item(),
        'test_mape': test_mape.item(),
        'training_time': str(training_time),
        'trained_on': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'num_stocks': len(stock_data),
        'total_sequences': len(X_all)
    }
    
    metadata_path = os.path.join(
        os.path.dirname(__file__), 
        '..', 
        'saved_models', 
        f'{model_name}_metadata.json'
    )
    
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=4)
    
    print(f"\n✓ Metadata saved to {metadata_path}")
    
    # Plot training history
    plot_path = os.path.join(
        os.path.dirname(__file__), 
        '..', 
        'saved_models', 
        f'{model_name}_training_plot.png'
    )
    plot_training_history(train_losses, val_losses, plot_path)
    
    print("\n" + "="*80)
    print("✓ Training Complete!")
    print("="*80)

if __name__ == '__main__':
    # Train models for different horizons
    
    # 7-day prediction model
    print("\n\n")
    train_model(horizon=7, model_name='lstm_7day')
    
    # Optionally train 30-day and 90-day models
    # Uncomment below to train additional models
    
    # print("\n\n")
    # train_model(horizon=30, model_name='lstm_30day')
    
    # print("\n\n")
    # train_model(horizon=90, model_name='lstm_90day')
