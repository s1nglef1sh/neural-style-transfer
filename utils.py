"""
图像处理工具函数

包含图像的加载、预处理、后处理、保存等功能。
输入输出均为 PIL Image，中间处理使用 PyTorch Tensor。
"""

import torch
import torch.nn.functional as F
from PIL import Image
import numpy as np


# ImageNet 归一化参数
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def load_image(image_path, target_size=None, device='cpu'):
    """
    加载图像并转换为 PyTorch Tensor。

    Args:
        image_path: 图像文件路径
        target_size: 目标尺寸 (H, W)，为 None 则保持原尺寸
        device: 目标设备 ('cpu' 或 'cuda')

    Returns:
        torch.Tensor: shape [1, 3, H, W]，值域 [0, 1]
    """
    img = Image.open(image_path).convert('RGB')

    if target_size is not None:
        img = img.resize((target_size[1], target_size[0]), Image.LANCZOS)

    # 转换为 numpy 数组再转 Tensor
    img_np = np.array(img, dtype=np.float32) / 255.0  # [0, 255] -> [0, 1]

    # [H, W, C] -> [C, H, W] -> [1, C, H, W]
    # .contiguous() 确保内存连续，兼容 PyTorch 2.x 的 LBFGS
    img_tensor = torch.from_numpy(img_np).permute(2, 0, 1).contiguous().unsqueeze(0)
    img_tensor = img_tensor.to(device)

    return img_tensor


def preprocess_image(image_path, target_size=256, device='cpu'):
    """
    预处理图像：加载、resize、转为 Tensor。

    Args:
        image_path: 图像文件路径
        target_size: 目标尺寸（正方形，默认 256）
        device: 目标设备

    Returns:
        torch.Tensor: shape [1, 3, target_size, target_size]，值域 [0, 1]
    """
    return load_image(image_path, target_size=(target_size, target_size), device=device)


def tensor_to_pil(tensor):
    """
    将 Tensor 转换回 PIL Image。

    Args:
        tensor: shape [1, 3, H, W] 或 [3, H, W]，值域 [0, 1]

    Returns:
        PIL.Image
    """
    # 去掉 batch 维度
    if tensor.dim() == 4:
        tensor = tensor.squeeze(0)

    # 移到 CPU，clip 到 [0, 1]
    img = tensor.detach().cpu().clamp(0, 1)

    # [C, H, W] -> [H, W, C] -> numpy -> uint8
    img_np = (img.permute(1, 2, 0).numpy() * 255).astype(np.uint8)

    return Image.fromarray(img_np)


def save_image(tensor, save_path):
    """
    保存 Tensor 为图像文件。

    Args:
        tensor: shape [1, 3, H, W]，值域 [0, 1]
        save_path: 保存路径
    """
    pil_img = tensor_to_pil(tensor)
    pil_img.save(save_path)


def get_image_size(image_path):
    """
    获取图像尺寸。

    Args:
        image_path: 图像文件路径

    Returns:
        tuple: (width, height)
    """
    with Image.open(image_path) as img:
        return img.size


def prepare_image_grid(images, ncols=4, padding=4):
    """
    将多张 PIL Image 排列成网格图，用于实验结果展示。

    Args:
        images: PIL.Image 列表
        ncols: 每行列数
        padding: 图片间距（像素）

    Returns:
        PIL.Image: 拼接后的网格图
    """
    n = len(images)
    nrows = (n + ncols - 1) // ncols

    # 取第一张图的尺寸作为单元格尺寸
    w, h = images[0].size

    # 创建画布
    grid_w = ncols * w + (ncols + 1) * padding
    grid_h = nrows * h + (nrows + 1) * padding
    grid = Image.new('RGB', (grid_w, grid_h), color=(255, 255, 255))

    for idx, img in enumerate(images):
        row = idx // ncols
        col = idx % ncols
        x = padding + col * (w + padding)
        y = padding + row * (h + padding)
        grid.paste(img.resize((w, h), Image.LANCZOS), (x, y))

    return grid
