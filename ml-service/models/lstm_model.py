"""
PyTorch LSTM Model for Stock Price Prediction
Multi-layer LSTM with Attention Mechanism
"""
import torch
import torch.nn as nn

class StockLSTM(nn.Module):
    """
    Multi-layer LSTM for stock price prediction with attention
    
    Features:
    - Bidirectional LSTM (optional)
    - Attention mechanism for better long-term dependencies
    - Dropout for regularization
    - Multiple prediction horizons support
    """
    def __init__(self, input_size=15, hidden_size=100, num_layers=3, dropout=0.2, bidirectional=False):
        super(StockLSTM, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.bidirectional = bidirectional
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional
        )
        
        # Attention mechanism
        lstm_output_size = hidden_size * 2 if bidirectional else hidden_size
        self.attention = nn.Linear(lstm_output_size, 1)
        
        # Fully connected layers
        self.fc1 = nn.Linear(lstm_output_size, 50)
        self.fc2 = nn.Linear(50, 1)
        
        # Activation and regularization
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(dropout)
        self.batch_norm = nn.BatchNorm1d(50)
        
    def attention_net(self, lstm_output):
        """
        Apply attention mechanism to LSTM output
        
        Args:
            lstm_output: (batch_size, sequence_length, hidden_size)
        
        Returns:
            context_vector: (batch_size, hidden_size)
        """
        # Calculate attention weights
        attention_weights = torch.softmax(self.attention(lstm_output), dim=1)
        # attention_weights shape: (batch_size, sequence_length, 1)
        
        # Calculate context vector (weighted sum)
        context_vector = torch.sum(attention_weights * lstm_output, dim=1)
        # context_vector shape: (batch_size, hidden_size)
        
        return context_vector, attention_weights
        
    def forward(self, x):
        """
        Forward pass
        
        Args:
            x: Input tensor (batch_size, sequence_length, input_size)
        
        Returns:
            out: Predicted price (batch_size, 1)
        """
        # LSTM forward pass
        lstm_out, (hn, cn) = self.lstm(x)
        # lstm_out shape: (batch_size, sequence_length, hidden_size * num_directions)
        
        # Apply attention mechanism
        context, attention_weights = self.attention_net(lstm_out)
        # context shape: (batch_size, hidden_size)
        
        # Fully connected layers
        out = self.relu(self.fc1(context))
        out = self.batch_norm(out)
        out = self.dropout(out)
        out = self.fc2(out)
        
        return out, attention_weights

class StockGRU(nn.Module):
    """
    Alternative GRU model (lighter, sometimes better performance)
    """
    def __init__(self, input_size=15, hidden_size=100, num_layers=2, dropout=0.2):
        super(StockGRU, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        # GRU layers
        self.gru = nn.GRU(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        # Fully connected layers
        self.fc1 = nn.Linear(hidden_size, 50)
        self.fc2 = nn.Linear(50, 1)
        
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(dropout)
        
    def forward(self, x):
        """
        Forward pass
        
        Args:
            x: Input tensor (batch_size, sequence_length, input_size)
        
        Returns:
            out: Predicted price (batch_size, 1)
        """
        gru_out, _ = self.gru(x)
        # Use last time step output
        out = gru_out[:, -1, :]
        
        out = self.relu(self.fc1(out))
        out = self.dropout(out)
        out = self.fc2(out)
        
        return out

class MultiHorizonLSTM(nn.Module):
    """
    LSTM with multiple output heads for different prediction horizons
    Predicts 7-day, 30-day, and 90-day prices simultaneously
    """
    def __init__(self, input_size=15, hidden_size=100, num_layers=3, dropout=0.2):
        super(MultiHorizonLSTM, self).__init__()
        
        # Shared LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        # Attention
        self.attention = nn.Linear(hidden_size, 1)
        
        # Separate output heads for each horizon
        self.fc_7day = nn.Sequential(
            nn.Linear(hidden_size, 50),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(50, 1)
        )
        
        self.fc_30day = nn.Sequential(
            nn.Linear(hidden_size, 50),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(50, 1)
        )
        
        self.fc_90day = nn.Sequential(
            nn.Linear(hidden_size, 50),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(50, 1)
        )
        
    def forward(self, x):
        """
        Forward pass with multiple outputs
        
        Returns:
            pred_7day, pred_30day, pred_90day
        """
        lstm_out, _ = self.lstm(x)
        
        # Apply attention
        attention_weights = torch.softmax(self.attention(lstm_out), dim=1)
        context = torch.sum(attention_weights * lstm_out, dim=1)
        
        # Multiple predictions
        pred_7day = self.fc_7day(context)
        pred_30day = self.fc_30day(context)
        pred_90day = self.fc_90day(context)
        
        return pred_7day, pred_30day, pred_90day
