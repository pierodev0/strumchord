from dataclasses import dataclass


@dataclass
class ModelConfig:
    n_freq: int = 144
    n_classes: int = 170
    seq_len: int = 108
    hidden_size: int = 128
    num_layers: int = 8
    num_heads: int = 4
    total_key_depth: int = 128
    total_value_depth: int = 128
    filter_size: int = 128
    input_dropout: float = 0.2
    layer_dropout: float = 0.2
    attention_dropout: float = 0.2
    relu_dropout: float = 0.2
    sample_rate: int = 22050
    hop_length: int = 2048
    n_bins: int = 144
    bins_per_octave: int = 24
    frame_duration: float = 0.09288

    def to_btc_config(self) -> dict:
        return {
            'feature_size': self.n_freq,
            'num_chords': self.n_classes,
            'seq_len': self.seq_len,
            'hidden_size': self.hidden_size,
            'num_layers': self.num_layers,
            'num_heads': self.num_heads,
            'total_key_depth': self.total_key_depth,
            'total_value_depth': self.total_value_depth,
            'filter_size': self.filter_size,
            'input_dropout': self.input_dropout,
            'layer_dropout': self.layer_dropout,
            'attention_dropout': self.attention_dropout,
            'relu_dropout': self.relu_dropout,
        }
