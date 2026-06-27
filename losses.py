"""
损失函数模块

包含神经风格迁移所需的三种损失函数：
1. ContentLoss：内容损失，保留原图的内容结构
2. StyleLoss：风格损失，通过 Gram 矩阵匹配纹理和色彩
3. TVLoss：总变差损失，抑制高频噪声使图像更平滑

参考论文：Gatys et al., "A Neural Algorithm of Artistic Style", 2015
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


def gram_matrix(features):
    """
    计算特征图的 Gram 矩阵。

    Gram 矩阵捕获了特征图各通道之间的相关性，
    这种相关性编码了图像的"风格"信息（纹理、色彩搭配等）。

    Args:
        features: 特征图张量，shape [B, C, H, W]

    Returns:
        Gram 矩阵，shape [B, C, C]
    """
    b, c, h, w = features.shape
    # 将空间维度展平：[B, C, H, W] -> [B, C, H*W]
    F = features.view(b, c, h * w)
    # Gram 矩阵：G = F @ F^T
    G = torch.bmm(F, F.transpose(1, 2))
    # 归一化
    G = G / (c * h * w)
    return G


def content_loss(generated_features, content_features, layer_name='21'):
    """
    内容损失：计算生成图与内容图在指定层的特征图差异。

    使用均方误差（MSE）度量两张图在 VGG 高层特征空间中的相似度。
    仅使用 conv4_2 层。

    Args:
        generated_features: 生成图的特征字典
        content_features: 内容图的特征字典
        layer_name: 使用的特征层名称

    Returns:
        内容损失值（标量）
    """
    gen = generated_features[layer_name]
    con = content_features[layer_name]
    return F.mse_loss(gen, con)


def style_loss(generated_features, style_features, style_layers=None):
    """
    风格损失：计算生成图与风格图在多个层的 Gram 矩阵差异。

    使用五层（conv1_1 到 conv5_1）的 Gram 矩阵 MSE 之和。
    每层等权重。

    Args:
        generated_features: 生成图的特征字典
        style_features: 风格图的特征字典
        style_layers: 使用的风格层名称列表

    Returns:
        风格损失值（标量）
    """
    if style_layers is None:
        style_layers = ['0', '5', '10', '19', '28']

    total_loss = 0.0
    for layer_name in style_layers:
        gen_gram = gram_matrix(generated_features[layer_name])
        style_gram = gram_matrix(style_features[layer_name])
        total_loss += F.mse_loss(gen_gram, style_gram)

    # 各层等权平均
    return total_loss / len(style_layers)


def tv_loss(img):
    """
    总变差损失（Total Variation Loss）。

    计算相邻像素之间的差异，用于抑制生成图像中的高频噪声，
    使图像更加平滑自然。

    Args:
        img: 输入图像张量，shape [B, C, H, W]

    Returns:
        总变差损失值（标量）
    """
    # 水平方向相邻像素差
    h_tv = torch.pow(img[:, :, 1:, :] - img[:, :, :-1, :], 2).mean()
    # 垂直方向相邻像素差
    w_tv = torch.pow(img[:, :, :, 1:] - img[:, :, :, :-1], 2).mean()
    return h_tv + w_tv


def total_loss(generated_features, content_features, style_features,
               generated_img, alpha=1.0, beta=1e6, gamma=1e-6):
    """
    计算神经风格迁移的总损失。

    L_total = α * L_content + β * L_style + γ * L_tv

    Args:
        generated_features: 生成图的特征字典
        content_features: 内容图的特征字典
        style_features: 风格图的特征字典
        generated_img: 生成图像张量（用于计算 TV loss）
        alpha: 内容损失权重（默认 1.0）
        beta: 风格损失权重（默认 1e6）
        gamma: TV 损失权重（默认 1e-6）

    Returns:
        tuple: (total_loss, content_loss_val, style_loss_val, tv_loss_val)
    """
    c_loss = content_loss(generated_features, content_features)
    s_loss = style_loss(generated_features, style_features)
    t_loss = tv_loss(generated_img)

    t_loss_val = alpha * c_loss + beta * s_loss + gamma * t_loss

    return t_loss_val, c_loss.item(), s_loss.item(), t_loss.item()
