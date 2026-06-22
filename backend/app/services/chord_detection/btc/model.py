import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .config import ModelConfig
from .temporal_smoothing import apply_temporal_smoothing


def _gen_bias_mask(max_length):
    np_mask = np.triu(np.full([max_length, max_length], -np.inf), 1)
    return torch.from_numpy(np_mask).float().unsqueeze(0).unsqueeze(1)


def _gen_timing_signal(max_length, channels, min_timescale=1.0, max_timescale=1.0e4):
    position = np.arange(max_length)
    num_timescales = channels // 2
    log_inc = np.log(float(max_timescale) / float(min_timescale)) / max(float(num_timescales) - 1, 1)
    inv = min_timescale * np.exp(np.arange(num_timescales).astype(np.float64) * -log_inc)
    scaled = np.expand_dims(position, 1) * np.expand_dims(inv, 0)
    signal = np.concatenate([np.sin(scaled), np.cos(scaled)], axis=1)
    signal = np.pad(signal, [[0, 0], [0, channels % 2]], 'constant')
    return torch.from_numpy(signal).float().reshape([1, max_length, channels])


class LayerNorm(nn.Module):
    def __init__(self, features, eps=1e-6):
        super().__init__()
        self.gamma = nn.Parameter(torch.ones(features))
        self.beta = nn.Parameter(torch.zeros(features))
        self.eps = eps

    def forward(self, x):
        mean = x.mean(-1, keepdim=True)
        std = x.std(-1, keepdim=True)
        return self.gamma * (x - mean) / (std + self.eps) + self.beta


class SoftmaxOutputLayer(nn.Module):
    def __init__(self, hidden_size, output_size):
        super().__init__()
        self.output_size = output_size
        self.output_projection = nn.Linear(hidden_size, output_size)

    def forward(self, hidden):
        return self.output_projection(hidden)


class MultiHeadAttention(nn.Module):
    def __init__(self, input_depth, total_key_depth, total_value_depth,
                 output_depth, num_heads, bias_mask=None, dropout=0.0):
        super().__init__()
        self.num_heads = num_heads
        self.query_scale = (total_key_depth // num_heads) ** -0.5
        self.bias_mask = bias_mask
        self.query_linear = nn.Linear(input_depth, total_key_depth, bias=False)
        self.key_linear = nn.Linear(input_depth, total_key_depth, bias=False)
        self.value_linear = nn.Linear(input_depth, total_value_depth, bias=False)
        self.output_linear = nn.Linear(total_value_depth, output_depth, bias=False)
        self.dropout = nn.Dropout(dropout)

    def _split_heads(self, x):
        B, L, D = x.shape
        return x.view(B, L, self.num_heads, D // self.num_heads).permute(0, 2, 1, 3)

    def _merge_heads(self, x):
        B, H, L, D = x.shape
        return x.permute(0, 2, 1, 3).contiguous().view(B, L, H * D)

    def forward(self, queries, keys, values):
        queries = self._split_heads(self.query_linear(queries)) * self.query_scale
        keys = self._split_heads(self.key_linear(keys))
        values = self._split_heads(self.value_linear(values))
        logits = torch.matmul(queries, keys.permute(0, 1, 3, 2))
        if self.bias_mask is not None:
            sz = logits.shape[-1]
            logits += self.bias_mask[:, :, :sz, :sz].type_as(logits)
        weights = self.dropout(F.softmax(logits, dim=-1))
        return self.output_linear(self._merge_heads(torch.matmul(weights, values)))


class Conv(nn.Module):
    def __init__(self, input_size, output_size, kernel_size, pad_type):
        super().__init__()
        padding = (kernel_size - 1, 0) if pad_type == 'left' else (kernel_size // 2, (kernel_size - 1) // 2)
        self.pad = nn.ConstantPad1d(padding, 0)
        self.conv = nn.Conv1d(input_size, output_size, kernel_size=kernel_size, padding=0)

    def forward(self, inputs):
        return self.conv(self.pad(inputs.permute(0, 2, 1))).permute(0, 2, 1)


class PositionwiseFeedForward(nn.Module):
    def __init__(self, input_depth, filter_size, output_depth,
                 layer_config='ll', padding='left', dropout=0.0):
        super().__init__()
        layers = []
        sizes = ([(input_depth, filter_size)] +
                 [(filter_size, filter_size)] * (len(layer_config) - 2) +
                 [(filter_size, output_depth)])
        for lc, s in zip(list(layer_config), sizes):
            if lc == 'l':
                layers.append(nn.Linear(*s))
            elif lc == 'c':
                layers.append(Conv(*s, kernel_size=3, pad_type=padding))
        self.layers = nn.ModuleList(layers)
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(dropout)

    def forward(self, inputs):
        x = inputs
        for i, layer in enumerate(self.layers):
            x = layer(x)
            if i < len(self.layers):
                x = self.relu(x)
                x = self.dropout(x)
        return x


class _SelfAttentionBlock(nn.Module):
    def __init__(self, hidden_size, total_key_depth, total_value_depth, filter_size,
                 num_heads, bias_mask=None, layer_dropout=0.0, attention_dropout=0.0,
                 relu_dropout=0.0):
        super().__init__()
        self.multi_head_attention = MultiHeadAttention(
            hidden_size, total_key_depth, total_value_depth, hidden_size,
            num_heads, bias_mask, attention_dropout)
        self.positionwise_convolution = PositionwiseFeedForward(
            hidden_size, filter_size, hidden_size, layer_config='cc',
            padding='both', dropout=relu_dropout)
        self.dropout = nn.Dropout(layer_dropout)
        self.layer_norm_mha = LayerNorm(hidden_size)
        self.layer_norm_ffn = LayerNorm(hidden_size)

    def forward(self, inputs):
        x = inputs
        x_norm = self.layer_norm_mha(x)
        y = self.multi_head_attention(x_norm, x_norm, x_norm)
        x = self.dropout(x + y)
        x_norm = self.layer_norm_ffn(x)
        y = self.positionwise_convolution(x_norm)
        y = self.dropout(x + y)
        return y


class _BiDirSelfAttention(nn.Module):
    def __init__(self, hidden_size, total_key_depth, total_value_depth, filter_size,
                 num_heads, max_length, layer_dropout=0.0, attention_dropout=0.0,
                 relu_dropout=0.0):
        super().__init__()
        self.attn_block = _SelfAttentionBlock(
            hidden_size, total_key_depth or hidden_size,
            total_value_depth or hidden_size, filter_size, num_heads,
            _gen_bias_mask(max_length), layer_dropout, attention_dropout, relu_dropout)
        self.backward_attn_block = _SelfAttentionBlock(
            hidden_size, total_key_depth or hidden_size,
            total_value_depth or hidden_size, filter_size, num_heads,
            torch.transpose(_gen_bias_mask(max_length), dim0=2, dim1=3),
            layer_dropout, attention_dropout, relu_dropout)
        self.linear = nn.Linear(hidden_size * 2, hidden_size)

    def forward(self, inputs):
        x, attn_list = inputs
        encoder_outputs = self.attn_block(x)
        reverse_outputs = self.backward_attn_block(x)
        y = self.linear(torch.cat((encoder_outputs, reverse_outputs), dim=2))
        return y, attn_list


class _BiDirSelfAttentionLayers(nn.Module):
    def __init__(self, embedding_size, hidden_size, num_layers, num_heads,
                 total_key_depth, total_value_depth, filter_size, max_length=100,
                 input_dropout=0.0, layer_dropout=0.0, attention_dropout=0.0,
                 relu_dropout=0.0):
        super().__init__()
        self.timing_signal = _gen_timing_signal(max_length, hidden_size)
        self.max_length = max_length
        params = (hidden_size, total_key_depth or hidden_size,
                  total_value_depth or hidden_size, filter_size, num_heads,
                  max_length, layer_dropout, attention_dropout, relu_dropout)
        self.embedding_proj = nn.Linear(embedding_size, hidden_size, bias=False)
        self.self_attn_layers = nn.ModuleList(
            [_BiDirSelfAttention(*params) for _ in range(num_layers)]
        )
        self.layer_norm = LayerNorm(hidden_size)
        self.input_dropout = nn.Dropout(input_dropout)

    def forward(self, inputs):
        x = self.input_dropout(inputs)
        x = self.embedding_proj(x)
        ts = self.timing_signal[:, :x.shape[1], :].type_as(x)
        x = x + ts
        y = x
        weights_list = []
        for layer in self.self_attn_layers:
            y, _ = layer((y, []))
        y = self.layer_norm(y)
        return y, weights_list


class BTC_model(nn.Module):
    def __init__(self, config):
        super().__init__()
        if isinstance(config, ModelConfig):
            config = config.to_btc_config()
        self.timestep = config.get('seq_len', 108)
        params = (config.get('feature_size', 144),
                  config.get('hidden_size', 128),
                  config.get('num_layers', 8),
                  config.get('num_heads', 4),
                  config.get('total_key_depth', 128),
                  config.get('total_value_depth', 128),
                  config.get('filter_size', 128),
                  self.timestep,
                  config.get('input_dropout', 0.2),
                  config.get('layer_dropout', 0.2),
                  config.get('attention_dropout', 0.2),
                  config.get('relu_dropout', 0.2))
        self.self_attn_layers = _BiDirSelfAttentionLayers(*params)
        self.output_layer = SoftmaxOutputLayer(
            hidden_size=config.get('hidden_size', 128),
            output_size=config.get('num_chords', 170))
        self.n_classes = self.output_layer.output_size

    def forward(self, x):
        if x.dim() == 4 and x.size(1) == 1:
            x = x.squeeze(1)
        max_chunk = self.timestep
        original_len = x.shape[1]
        if original_len == 0:
            return torch.zeros(x.shape[0], 0, self.n_classes, device=x.device, dtype=x.dtype)
        chunks = []
        pos = 0
        while pos < original_len:
            chunk = x[:, pos:pos + max_chunk, :]
            if chunk.shape[1] < max_chunk:
                pad = torch.zeros(chunk.shape[0], max_chunk - chunk.shape[1],
                                  chunk.shape[2], device=x.device, dtype=x.dtype)
                chunk = torch.cat((chunk, pad), dim=1)
            attn_out, _ = self.self_attn_layers(chunk)
            chunks.append(attn_out)
            pos += max_chunk
        output = torch.cat(chunks, dim=1)[:, :original_len, :]
        return self.output_layer(output)

    def predict(self, x, per_frame=True, smooth=False, kernel_size=9, use_gaussian=False):
        with torch.no_grad():
            logits = self(x)
            if smooth and logits.dim() >= 2:
                logits = apply_temporal_smoothing(logits, kernel_size, use_gaussian)
            if logits.dim() == 3:
                if per_frame:
                    return logits.argmax(dim=2)
                return logits.mean(dim=1).argmax(dim=1)
            return logits.argmax(dim=1)
