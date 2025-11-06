"""
Training Pipeline for Portfolio Risk LSTM Model
Implements 70/15/15 train/validation/test split with cross-validation
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, random_split
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support,
    confusion_matrix, classification_report,
    mean_squared_error, mean_absolute_error, r2_score
)
import joblib
import json
from pathlib import Path
from typing import Tuple, Dict, List
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns

import sys
sys.path.append('..')
from models.risk_lstm import PortfolioRiskLSTM, MultiTaskLoss
from utils.transaction_features import TransactionFeatureEngineer, compute_risk_label


class PortfolioRiskDataset(Dataset):
    """
    PyTorch Dataset for portfolio risk prediction
    """
    
    def __init__(
        self,
        sequences: np.ndarray,
        risk_labels: np.ndarray,
        risk_scores: np.ndarray
    ):
        """
        Args:
            sequences: (num_samples, sequence_length, num_features)
            risk_labels: (num_samples,) - categorical labels (0, 1, 2)
            risk_scores: (num_samples,) - continuous scores (0-100)
        """
        self.sequences = torch.FloatTensor(sequences)
        self.risk_labels = torch.LongTensor(risk_labels)
        self.risk_scores = torch.FloatTensor(risk_scores).unsqueeze(-1)
        
    def __len__(self):
        return len(self.sequences)
    
    def __getitem__(self, idx):
        return {
            'sequence': self.sequences[idx],
            'risk_label': self.risk_labels[idx],
            'risk_score': self.risk_scores[idx]
        }


class RiskModelTrainer:
    """
    Trainer for Portfolio Risk LSTM model
    """
    
    def __init__(
        self,
        model: nn.Module,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu',
        save_dir: str = './saved_models'
    ):
        self.model = model.to(device)
        self.device = device
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        
        self.history = {
            'train_loss': [],
            'train_acc': [],
            'val_loss': [],
            'val_acc': [],
            'train_reg_loss': [],
            'val_reg_loss': []
        }
        
    def train_epoch(
        self,
        train_loader: DataLoader,
        criterion: nn.Module,
        optimizer: optim.Optimizer
    ) -> Tuple[float, float]:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        correct = 0
        total = 0
        
        pbar = tqdm(train_loader, desc='Training')
        for batch in pbar:
            sequences = batch['sequence'].to(self.device)
            risk_labels = batch['risk_label'].to(self.device)
            risk_scores = batch['risk_score'].to(self.device)
            
            # Forward pass
            class_logits, pred_scores = self.model(sequences)
            
            # Compute loss
            loss, loss_dict = criterion(
                class_logits, risk_labels,
                pred_scores, risk_scores
            )
            
            # Backward pass
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            optimizer.step()
            
            # Metrics
            total_loss += loss.item()
            _, predicted = torch.max(class_logits, 1)
            total += risk_labels.size(0)
            correct += (predicted == risk_labels).sum().item()
            
            # Update progress bar
            pbar.set_postfix({
                'loss': f"{loss.item():.4f}",
                'acc': f"{100 * correct / total:.2f}%"
            })
        
        avg_loss = total_loss / len(train_loader)
        accuracy = correct / total
        
        return avg_loss, accuracy
    
    def validate(
        self,
        val_loader: DataLoader,
        criterion: nn.Module
    ) -> Tuple[float, float, Dict]:
        """Validate the model"""
        self.model.eval()
        total_loss = 0
        correct = 0
        total = 0
        
        all_preds = []
        all_labels = []
        all_scores = []
        all_true_scores = []
        
        with torch.no_grad():
            for batch in val_loader:
                sequences = batch['sequence'].to(self.device)
                risk_labels = batch['risk_label'].to(self.device)
                risk_scores = batch['risk_score'].to(self.device)
                
                # Forward pass
                class_logits, pred_scores = self.model(sequences)
                
                # Compute loss
                loss, _ = criterion(
                    class_logits, risk_labels,
                    pred_scores, risk_scores
                )
                
                total_loss += loss.item()
                _, predicted = torch.max(class_logits, 1)
                total += risk_labels.size(0)
                correct += (predicted == risk_labels).sum().item()
                
                # Collect predictions
                all_preds.extend(predicted.cpu().numpy())
                all_labels.extend(risk_labels.cpu().numpy())
                all_scores.extend(pred_scores.cpu().numpy())
                all_true_scores.extend(risk_scores.cpu().numpy())
        
        avg_loss = total_loss / len(val_loader)
        accuracy = correct / total
        
        # Compute detailed metrics
        metrics = self._compute_metrics(
            np.array(all_labels),
            np.array(all_preds),
            np.array(all_true_scores),
            np.array(all_scores)
        )
        
        return avg_loss, accuracy, metrics
    
    def _compute_metrics(
        self,
        true_labels: np.ndarray,
        pred_labels: np.ndarray,
        true_scores: np.ndarray,
        pred_scores: np.ndarray
    ) -> Dict:
        """Compute comprehensive metrics"""
        # Classification metrics
        precision, recall, f1, _ = precision_recall_fscore_support(
            true_labels, pred_labels, average=None, zero_division=0
        )
        
        precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
            true_labels, pred_labels, average='macro', zero_division=0
        )
        
        # Regression metrics
        rmse = np.sqrt(mean_squared_error(true_scores, pred_scores))
        mae = mean_absolute_error(true_scores, pred_scores)
        r2 = r2_score(true_scores, pred_scores)
        mape = np.mean(np.abs((true_scores - pred_scores) / (true_scores + 1e-8))) * 100
        
        # Confusion matrix
        cm = confusion_matrix(true_labels, pred_labels)
        
        return {
            'precision_per_class': precision.tolist(),
            'recall_per_class': recall.tolist(),
            'f1_per_class': f1.tolist(),
            'precision_macro': precision_macro,
            'recall_macro': recall_macro,
            'f1_macro': f1_macro,
            'rmse': rmse,
            'mae': mae,
            'r2': r2,
            'mape': mape,
            'confusion_matrix': cm.tolist()
        }
    
    def train(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        num_epochs: int = 100,
        learning_rate: float = 0.001,
        patience: int = 15,
        model_name: str = 'risk_lstm'
    ):
        """
        Full training loop with early stopping
        """
        # Loss and optimizer
        criterion = MultiTaskLoss(
            classification_weight=1.0,
            regression_weight=0.5
        )
        optimizer = optim.Adam(self.model.parameters(), lr=learning_rate)
        scheduler = optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode='min', patience=5, factor=0.5, verbose=True
        )
        
        best_val_loss = float('inf')
        patience_counter = 0
        best_model_state = None
        
        print(f"\n{'='*60}")
        print(f"Training {model_name}")
        print(f"Device: {self.device}")
        print(f"Model parameters: {sum(p.numel() for p in self.model.parameters()):,}")
        print(f"{'='*60}\n")
        
        for epoch in range(num_epochs):
            print(f"\nEpoch {epoch+1}/{num_epochs}")
            print("-" * 40)
            
            # Train
            train_loss, train_acc = self.train_epoch(train_loader, criterion, optimizer)
            
            # Validate
            val_loss, val_acc, val_metrics = self.validate(val_loader, criterion)
            
            # Update scheduler
            scheduler.step(val_loss)
            
            # Save history
            self.history['train_loss'].append(train_loss)
            self.history['train_acc'].append(train_acc)
            self.history['val_loss'].append(val_loss)
            self.history['val_acc'].append(val_acc)
            
            print(f"Train Loss: {train_loss:.4f} | Train Acc: {train_acc*100:.2f}%")
            print(f"Val Loss: {val_loss:.4f} | Val Acc: {val_acc*100:.2f}%")
            print(f"Val F1 (macro): {val_metrics['f1_macro']:.4f}")
            print(f"Val RMSE: {val_metrics['rmse']:.4f}")
            
            # Early stopping
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
                best_model_state = self.model.state_dict().copy()
                
                # Save checkpoint
                self.save_checkpoint(model_name, epoch, val_metrics)
                print("✓ Saved best model")
            else:
                patience_counter += 1
                print(f"Patience: {patience_counter}/{patience}")
                
                if patience_counter >= patience:
                    print("\nEarly stopping triggered!")
                    break
        
        # Load best model
        if best_model_state is not None:
            self.model.load_state_dict(best_model_state)
        
        print("\n" + "="*60)
        print("Training Complete!")
        print(f"Best Validation Loss: {best_val_loss:.4f}")
        print("="*60 + "\n")
        
        return self.history
    
    def save_checkpoint(self, model_name: str, epoch: int, metrics: Dict):
        """Save model checkpoint"""
        checkpoint_path = self.save_dir / f"{model_name}_best.pth"
        
        torch.save({
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'metrics': metrics,
            'history': self.history
        }, checkpoint_path)
        
    def plot_training_history(self, save_path: str = None):
        """Plot training curves"""
        fig, axes = plt.subplots(1, 2, figsize=(15, 5))
        
        # Loss plot
        axes[0].plot(self.history['train_loss'], label='Train Loss')
        axes[0].plot(self.history['val_loss'], label='Val Loss')
        axes[0].set_xlabel('Epoch')
        axes[0].set_ylabel('Loss')
        axes[0].set_title('Training and Validation Loss')
        axes[0].legend()
        axes[0].grid(True)
        
        # Accuracy plot
        axes[1].plot(self.history['train_acc'], label='Train Accuracy')
        axes[1].plot(self.history['val_acc'], label='Val Accuracy')
        axes[1].set_xlabel('Epoch')
        axes[1].set_ylabel('Accuracy')
        axes[1].set_title('Training and Validation Accuracy')
        axes[1].legend()
        axes[1].grid(True)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Training plot saved to {save_path}")
        else:
            plt.show()


def prepare_sequences_from_features(
    features_df: pd.DataFrame,
    sequence_length: int = 10,
    user_id_col: str = 'user_id'
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, List[str]]:
    """
    Prepare sequences from engineered features
    
    Args:
        features_df: DataFrame with features computed over time windows
        sequence_length: Number of time steps in each sequence
        user_id_col: Column name for user ID
        
    Returns:
        sequences, risk_labels, risk_scores, feature_names
    """
    # Define feature columns (exclude metadata)
    exclude_cols = [user_id_col, 'period_start', 'period_end', 'risk_label', 'risk_score']
    feature_cols = [col for col in features_df.columns if col not in exclude_cols]
    
    # Encode risk labels
    label_encoder = LabelEncoder()
    features_df['risk_label_encoded'] = label_encoder.fit_transform(features_df['risk_label'])
    
    # Group by user and create sequences
    sequences = []
    labels = []
    scores = []
    
    for user_id in features_df[user_id_col].unique():
        user_data = features_df[features_df[user_id_col] == user_id].sort_values('period_end')
        
        if len(user_data) < sequence_length:
            continue  # Skip users with insufficient data
        
        # Create overlapping sequences
        for i in range(len(user_data) - sequence_length):
            seq = user_data.iloc[i:i+sequence_length][feature_cols].values
            label = user_data.iloc[i+sequence_length]['risk_label_encoded']
            score = user_data.iloc[i+sequence_length]['risk_score']
            
            sequences.append(seq)
            labels.append(label)
            scores.append(score)
    
    sequences = np.array(sequences)
    labels = np.array(labels)
    scores = np.array(scores)
    
    return sequences, labels, scores, feature_cols


def train_test_split_sequential(
    sequences: np.ndarray,
    labels: np.ndarray,
    scores: np.ndarray,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15
) -> Tuple:
    """
    Split data into train/val/test maintaining chronological order
    """
    n_samples = len(sequences)
    train_idx = int(n_samples * train_ratio)
    val_idx = int(n_samples * (train_ratio + val_ratio))
    
    train_seq = sequences[:train_idx]
    train_labels = labels[:train_idx]
    train_scores = scores[:train_idx]
    
    val_seq = sequences[train_idx:val_idx]
    val_labels = labels[train_idx:val_idx]
    val_scores = scores[train_idx:val_idx]
    
    test_seq = sequences[val_idx:]
    test_labels = labels[val_idx:]
    test_scores = scores[val_idx:]
    
    return (train_seq, train_labels, train_scores,
            val_seq, val_labels, val_scores,
            test_seq, test_labels, test_scores)


# Example usage
if __name__ == "__main__":
    # This would be loaded from your actual feature engineering pipeline
    print("Portfolio Risk LSTM Training Pipeline")
    print("="*60)
    
    # Hyperparameters
    num_features = 43
    hidden_size = 128
    num_layers = 2
    num_classes = 3
    dropout = 0.3
    batch_size = 32
    num_epochs = 100
    learning_rate = 0.001
    sequence_length = 10
    
    # Create model
    model = PortfolioRiskLSTM(
        num_features=num_features,
        hidden_size=hidden_size,
        num_layers=num_layers,
        num_classes=num_classes,
        dropout=dropout
    )
    
    print(f"Model created with {sum(p.numel() for p in model.parameters()):,} parameters")
    print("\nNote: Replace this with your actual training data")
    print("Expected data format:")
    print("  - sequences: (num_samples, sequence_length, num_features)")
    print("  - labels: (num_samples,) - risk labels (0=Low, 1=Medium, 2=High)")
    print("  - scores: (num_samples,) - continuous risk scores (0-100)")
