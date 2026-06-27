"""
VGG-19 特征提取器

基于预训练 VGG-19 网络，提取内容特征和风格特征。
- 内容层：conv4_2（索引 21）
- 风格层：conv1_1, conv2_1, conv3_1, conv4_1, conv5_1（索引 0, 5, 10, 19, 28）

参考论文：Gatys et al., "A Neural Algorithm of Artistic Style", 2015
"""

import torch
import torch.nn as nn
from torchvision import models
from torchvision.models import VGG19_Weights


class VGGFeatureExtractor(nn.Module):
    """
    VGG-19 特征提取器，用于神经风格迁移。

    使用 ImageNet 预训练权重，冻结所有参数。
    从指定的中间层提取特征图，分别用于计算内容损失和风格损失。
    """

    # VGG-19 各层在 nn.Sequential 中的索引（仅卷积层 + ReLU，不含池化层索引）
    # 内容层：conv4_2（第 21 个模块，即第 4 个卷积块的第 2 个卷积层）
    # 风格层：每个卷积块的第 1 个卷积层
    CONTENT_LAYERS = {'21'}  # conv4_2
    STYLE_LAYERS = {'0', '5', '10', '19', '28'}  # conv1_1, conv2_1, conv3_1, conv4_1, conv5_1

    def __init__(self):
        super(VGGFeatureExtractor, self).__init__()

        # 加载预训练 VGG-19 模型
        vgg = models.vgg19(weights=VGG19_Weights.IMAGENET1K_V1)
        self.features = vgg.features

        # 冻结所有参数——我们只提取特征，不训练 VGG
        for param in self.parameters():
            param.requires_grad = False

        # ImageNet 归一化参数
        self.mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)

        # 确保 mean/std 与输入在同一设备上（注册为 buffer 会自动跟随 model 移动）
        self.register_buffer('normalize_mean', self.mean)
        self.register_buffer('normalize_std', self.std)

    def forward(self, x):
        """
        前向传播，返回各目标层的特征图。

        Args:
            x: 输入图像张量，shape [1, 3, H, W]，值域 [0, 1]

        Returns:
            tuple: (content_features, style_features)
                - content_features: dict，键为层名，值为特征图张量
                - style_features: dict，键为层名，值为特征图张量
        """
        # ImageNet 归一化
        x = (x - self.normalize_mean) / self.normalize_std

        content_features = {}
        style_features = {}

        for name, layer in self.features._modules.items():
            x = layer(x)

            if name in self.CONTENT_LAYERS:
                content_features[name] = x

            if name in self.STYLE_LAYERS:
                style_features[name] = x

        return content_features, style_features


def get_content_layers():
    """返回内容层名称列表"""
    return list(VGGFeatureExtractor.CONTENT_LAYERS)


def get_style_layers():
    """返回风格层名称列表"""
    return list(VGGFeatureExtractor.STYLE_LAYERS)
