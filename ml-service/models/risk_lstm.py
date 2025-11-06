"""
LSTM Model for Portfolio Risk Prediction
Predicts investor risk levels from transaction-derived features
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Tuple, List


class PortfolioRiskLSTM(nn.Module):
    """
    LSTM model for predicting portfolio risk from transaction sequences
    
    Architecture:
    - Input: Sequence of engineered features over time windows
    - LSTM layers with dropout
    - Attention mechanism to focus on important time periods
    - Classification head for risk level (Low/Medium/High)
    - Regression head for continuous risk score
    """
    
    def __init__(
        self,
        num_features: int,
        hidden_size: int = 128,
        num_layers: int = 2,
        num_classes: int = 3,  # Low, Medium, High
        dropout: float = 0.3,
        bidirectional: bool = True
    ):
        super(PortfolioRiskLSTM, self).__init__()
        
        self.num_features = num_features
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.num_classes = num_classes
        self.bidirectional = bidirectional
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=num_features,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional
        )
        
        # Attention mechanism
        lstm_output_size = hidden_size * 2 if bidirectional else hidden_size
        self.attention = nn.Sequential(
            nn.Linear(lstm_output_size, 64),
            nn.Tanh(),
            nn.Linear(64, 1)
        )
        
        # Batch normalization
        self.batch_norm = nn.BatchNorm1d(lstm_output_size)
        
        # Classification head (risk label)
        self.classifier = nn.Sequential(
            nn.Linear(lstm_output_size, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, num_classes)
        )
        
        # Regression head (continuous risk score 0-100)
        self.regressor = nn.Sequential(
            nn.Linear(lstm_output_size, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, 1),
            nn.Sigmoid()  # Output between 0 and 1, multiply by 100 for score
        )
        
    def forward(self, x: torch.Tensor, return_attention: bool = False):
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, sequence_length, num_features)
            return_attention: If True, also return attention weights
            
        Returns:
            class_logits: Classification logits (batch_size, num_classes)
            risk_score: Continuous risk score (batch_size, 1)
            attention_weights: Optional attention weights (batch_size, sequence_length)
        """
        batch_size, seq_len, _ = x.shape
        
        # LSTM forward pass
        lstm_out, (h_n, c_n) = self.lstm(x)  # lstm_out: (batch, seq_len, hidden_size*2)
        
        # Attention mechanism
        attention_scores = self.attention(lstm_out)  # (batch, seq_len, 1)
        attention_weights = F.softmax(attention_scores, dim=1)  # (batch, seq_len, 1)
        
        # Apply attention
        context_vector = torch.sum(attention_weights * lstm_out, dim=1)  # (batch, hidden_size*2)
        
        # Batch normalization
        context_vector = self.batch_norm(context_vector)
        
        # Classification and regression outputs
        class_logits = self.classifier(context_vector)  # (batch, num_classes)
        risk_score = self.regressor(context_vector) * 100  # Scale to 0-100
        
        if return_attention:
            return class_logits, risk_score, attention_weights.squeeze(-1)
        else:
            return class_logits, risk_score


class PortfolioRiskGRU(nn.Module):
    """
    GRU variant for portfolio risk prediction (lighter and faster)
    """
    
    def __init__(
        self,
        num_features: int,
        hidden_size: int = 128,
        num_layers: int = 2,
        num_classes: int = 3,
        dropout: float = 0.3,
        bidirectional: bool = True
    ):
        super(PortfolioRiskGRU, self).__init__()
        
        self.num_features = num_features
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.num_classes = num_classes
        self.bidirectional = bidirectional
        
        # GRU layers
        self.gru = nn.GRU(
            input_size=num_features,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional
        )
        
        gru_output_size = hidden_size * 2 if bidirectional else hidden_size
        
        # Classification head
        self.classifier = nn.Sequential(
            nn.Linear(gru_output_size, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, num_classes)
        )
        
        # Regression head
        self.regressor = nn.Sequential(
            nn.Linear(gru_output_size, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x: torch.Tensor):
        """
        Forward pass
        
        Args:
            x: Input tensor (batch_size, sequence_length, num_features)
            
        Returns:
            class_logits, risk_score
        """
        gru_out, h_n = self.gru(x)
        
        # Use last hidden state
        if self.bidirectional:
            # Concatenate forward and backward final states
            final_hidden = torch.cat((h_n[-2], h_n[-1]), dim=1)
        else:
            final_hidden = h_n[-1]
        
        class_logits = self.classifier(final_hidden)
        risk_score = self.regressor(final_hidden) * 100
        
        return class_logits, risk_score


class MultiTaskRiskLSTM(nn.Module):
    """
    Multi-task LSTM that predicts:
    1. Risk classification (Low/Medium/High)
    2. Continuous risk score (0-100)
    3. Future volatility
    4. Future Sharpe ratio
    5. Future max drawdown
    """
    
    def __init__(
        self,
        num_features: int,
        hidden_size: int = 128,
        num_layers: int = 2,
        num_classes: int = 3,
        dropout: float = 0.3
    ):
        super(MultiTaskRiskLSTM, self).__init__()
        
        # Shared LSTM backbone
        self.lstm = nn.LSTM(
            input_size=num_features,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=True
        )
        
        lstm_output_size = hidden_size * 2
        
        # Shared feature extractor
        self.shared_fc = nn.Sequential(
            nn.Linear(lstm_output_size, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        # Task-specific heads
        # 1. Risk classification
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(128, num_classes)
        )
        
        # 2. Risk score regression
        self.risk_score_head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # 3. Volatility prediction
        self.volatility_head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(128, 1),
            nn.ReLU()  # Volatility is always positive
        )
        
        # 4. Sharpe ratio prediction
        self.sharpe_head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(128, 1)
        )
        
        # 5. Max drawdown prediction
        self.drawdown_head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(128, 1),
            nn.Sigmoid()  # Drawdown is between 0 and 1
        )
        
    def forward(self, x: torch.Tensor):
        """
        Forward pass
        
        Returns:
            Dictionary with all task outputs
        """
        # LSTM encoding
        lstm_out, (h_n, c_n) = self.lstm(x)
        
        # Use last time step
        final_output = lstm_out[:, -1, :]  # (batch, hidden_size*2)
        
        # Shared feature extraction
        shared_features = self.shared_fc(final_output)
        
        # Task-specific predictions
        outputs = {
            'class_logits': self.classifier(shared_features),
            'risk_score': self.risk_score_head(shared_features) * 100,
            'predicted_volatility': self.volatility_head(shared_features),
            'predicted_sharpe': self.sharpe_head(shared_features),
            'predicted_drawdown': self.drawdown_head(shared_features),
        }
        
        return outputs


class RiskPredictionEnsemble(nn.Module):
    """
    Ensemble of LSTM models for more robust predictions
    """
    
    def __init__(
        self,
        num_features: int,
        num_models: int = 3,
        hidden_size: int = 128,
        num_layers: int = 2,
        num_classes: int = 3,
        dropout: float = 0.3
    ):
        super(RiskPredictionEnsemble, self).__init__()
        
        self.num_models = num_models
        
        # Create multiple models with different architectures
        self.models = nn.ModuleList([
            PortfolioRiskLSTM(
                num_features=num_features,
                hidden_size=hidden_size + i * 16,  # Vary hidden size
                num_layers=num_layers,
                num_classes=num_classes,
                dropout=dropout + i * 0.05,  # Vary dropout
                bidirectional=True
            )
            for i in range(num_models)
        ])
        
        # Ensemble weights (learnable)
        self.ensemble_weights = nn.Parameter(torch.ones(num_models) / num_models)
        
    def forward(self, x: torch.Tensor):
        """
        Forward pass through ensemble
        
        Returns:
            Weighted average of all model predictions
        """
        class_logits_list = []
        risk_scores_list = []
        
        # Get predictions from each model
        for model in self.models:
            class_logits, risk_score = model(x)
            class_logits_list.append(class_logits)
            risk_scores_list.append(risk_score)
        
        # Stack predictions
        class_logits_stack = torch.stack(class_logits_list, dim=0)  # (num_models, batch, num_classes)
        risk_scores_stack = torch.stack(risk_scores_list, dim=0)  # (num_models, batch, 1)
        
        # Apply softmax to ensemble weights
        weights = F.softmax(self.ensemble_weights, dim=0)
        
        # Weighted average
        weights_expanded_class = weights.view(-1, 1, 1)
        weights_expanded_score = weights.view(-1, 1, 1)
        
        ensemble_class_logits = (class_logits_stack * weights_expanded_class).sum(dim=0)
        ensemble_risk_score = (risk_scores_stack * weights_expanded_score).sum(dim=0)
        
        return ensemble_class_logits, ensemble_risk_score


# Loss function for multi-task learning
class MultiTaskLoss(nn.Module):
    """
    Combined loss for classification and regression tasks
    """
    
    def __init__(
        self,
        classification_weight: float = 1.0,
        regression_weight: float = 0.5,
        num_classes: int = 3
    ):
        super(MultiTaskLoss, self).__init__()
        
        self.classification_weight = classification_weight
        self.regression_weight = regression_weight
        
        self.classification_loss = nn.CrossEntropyLoss()
        self.regression_loss = nn.MSELoss()
        
    def forward(
        self,
        class_logits: torch.Tensor,
        class_labels: torch.Tensor,
        risk_scores: torch.Tensor,
        true_risk_scores: torch.Tensor
    ) -> Tuple[torch.Tensor, dict]:
        """
        Compute combined loss
        
        Returns:
            total_loss, loss_dict
        """
        # Classification loss
        cls_loss = self.classification_loss(class_logits, class_labels)
        
        # Regression loss
        reg_loss = self.regression_loss(risk_scores, true_risk_scores)
        
        # Combined loss
        total_loss = (
            self.classification_weight * cls_loss +
            self.regression_weight * reg_loss
        )
        
        loss_dict = {
            'total': total_loss.item(),
            'classification': cls_loss.item(),
            'regression': reg_loss.item()
        }
        
        return total_loss, loss_dict


# Example usage
if __name__ == "__main__":
    # Test the model
    batch_size = 32
    sequence_length = 10  # 10 time windows
    num_features = 43  # Number of engineered features
    
    # Create dummy data
    x = torch.randn(batch_size, sequence_length, num_features)
    
    # Create model
    model = PortfolioRiskLSTM(
        num_features=num_features,
        hidden_size=128,
        num_layers=2,
        num_classes=3,
        dropout=0.3
    )
    
    # Forward pass
    class_logits, risk_score, attention_weights = model(x, return_attention=True)
    
    print(f"Input shape: {x.shape}")
    print(f"Class logits shape: {class_logits.shape}")  # (batch_size, 3)
    print(f"Risk scores shape: {risk_score.shape}")  # (batch_size, 1)
    print(f"Attention weights shape: {attention_weights.shape}")  # (batch_size, sequence_length)
    
    # Test multi-task model
    print("\n=== Multi-Task Model ===")
    multitask_model = MultiTaskRiskLSTM(num_features=num_features)
    outputs = multitask_model(x)
    
    for key, value in outputs.items():
        print(f"{key}: {value.shape}")
    
    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    print(f"\nTotal parameters: {total_params:,}")
