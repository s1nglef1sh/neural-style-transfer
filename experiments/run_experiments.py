"""
批量实验脚本

运行论文中各组实验，生成对比图和分析数据。

实验列表：
    实验1：β（风格权重）扫描
    实验2：α（内容权重）扫描
    实验3：不同风格图对比
    实验4：不同内容图对比
    实验5：Gram 矩阵热力图可视化
"""

import os
import sys
import json
import torch
import numpy as np
import matplotlib
matplotlib.use('Agg')  # 非交互式后端，用于服务器环境
import matplotlib.pyplot as plt
from PIL import Image

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

from model import VGGFeatureExtractor
from utils import preprocess_image, save_image, tensor_to_pil, prepare_image_grid
from run import run_style_transfer


def experiment1_beta_scan(content_path, style_path, output_dir='outputs/exp1_beta',
                          size=256, device='cpu'):
    """
    实验1：风格权重 β 的影响。

    固定 α=1, γ=1e-6，扫描 β ∈ {1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8}
    """
    print("=" * 60)
    print("实验1: β（风格权重）扫描")
    print("=" * 60)

    model = VGGFeatureExtractor().to(device)
    model.eval()

    content_img = preprocess_image(content_path, target_size=size, device=device)
    style_img = preprocess_image(style_path, target_size=size, device=device)

    beta_values = [1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8]
    results = []

    for beta in beta_values:
        print(f"\n--- β = {beta:.0e} ---")
        exp_dir = os.path.join(output_dir, f'beta_{beta:.0e}')
        os.makedirs(exp_dir, exist_ok=True)

        gen_img, loss_history = run_style_transfer(
            content_img, style_img, model,
            alpha=1.0, beta=beta, gamma=1e-6,
            num_steps=300, optimizer_type='lbfgs',
            output_dir=exp_dir, prefix=f'beta_{beta:.0e}',
            save_intermediate=False
        )

        # 同时保存到总输出目录
        save_image(gen_img, os.path.join(output_dir, f'beta_{beta:.0e}.png'))

        results.append({
            'beta': beta,
            'final_loss': loss_history[-1] if loss_history else {}
        })

    # 保存损失记录
    with open(os.path.join(output_dir, 'results.json'), 'w') as f:
        json.dump(results, f, indent=2)

    # 生成对比图
    image_paths = [os.path.join(output_dir, f'beta_{b:.0e}.png') for b in beta_values]
    images = [Image.open(p) for p in image_paths if os.path.exists(p)]
    if images:
        grid = prepare_image_grid(images, ncols=4, padding=8)
        grid.save(os.path.join(output_dir, 'comparison_grid.png'))
        print(f"\n对比网格图已保存至: {os.path.join(output_dir, 'comparison_grid.png')}")

    print("\n实验1 完成！")
    return results


def experiment2_alpha_scan(content_path, style_path, output_dir='outputs/exp2_alpha',
                           size=256, device='cpu'):
    """
    实验2：内容权重 α 的影响。

    固定 β=1e6, γ=1e-6，扫描 α ∈ {0.1, 1, 10, 100}
    """
    print("\n" + "=" * 60)
    print("实验2: α（内容权重）扫描")
    print("=" * 60)

    model = VGGFeatureExtractor().to(device)
    model.eval()

    content_img = preprocess_image(content_path, target_size=size, device=device)
    style_img = preprocess_image(style_path, target_size=size, device=device)

    alpha_values = [0.1, 1.0, 10.0, 100.0]
    results = []

    for alpha in alpha_values:
        print(f"\n--- α = {alpha} ---")
        exp_dir = os.path.join(output_dir, f'alpha_{alpha}')
        os.makedirs(exp_dir, exist_ok=True)

        gen_img, loss_history = run_style_transfer(
            content_img, style_img, model,
            alpha=alpha, beta=1e6, gamma=1e-6,
            num_steps=300, optimizer_type='lbfgs',
            output_dir=exp_dir, prefix=f'alpha_{alpha}',
            save_intermediate=False
        )

        save_image(gen_img, os.path.join(output_dir, f'alpha_{alpha}.png'))

        results.append({
            'alpha': alpha,
            'final_loss': loss_history[-1] if loss_history else {}
        })

    with open(os.path.join(output_dir, 'results.json'), 'w') as f:
        json.dump(results, f, indent=2)

    # 生成对比图
    image_paths = [os.path.join(output_dir, f'alpha_{a}.png') for a in alpha_values]
    images = [Image.open(p) for p in image_paths if os.path.exists(p)]
    if images:
        grid = prepare_image_grid(images, ncols=4, padding=8)
        grid.save(os.path.join(output_dir, 'comparison_grid.png'))

    print("\n实验2 完成！")
    return results


def experiment3_style_comparison(content_path, style_paths, output_dir='outputs/exp3_styles',
                                 size=256, device='cpu'):
    """
    实验3：不同风格图对比。

    固定一张内容图，用多张不同风格图进行迁移。
    """
    print("\n" + "=" * 60)
    print("实验3: 不同风格图对比")
    print("=" * 60)

    model = VGGFeatureExtractor().to(device)
    model.eval()

    content_img = preprocess_image(content_path, target_size=size, device=device)
    results = []

    for style_path in style_paths:
        style_name = os.path.splitext(os.path.basename(style_path))[0]
        print(f"\n--- 风格: {style_name} ---")
        exp_dir = os.path.join(output_dir, style_name)
        os.makedirs(exp_dir, exist_ok=True)

        style_img = preprocess_image(style_path, target_size=size, device=device)

        gen_img, loss_history = run_style_transfer(
            content_img, style_img, model,
            alpha=1.0, beta=1e6, gamma=1e-6,
            num_steps=300, optimizer_type='lbfgs',
            output_dir=exp_dir, prefix=style_name,
            save_intermediate=False
        )

        save_image(gen_img, os.path.join(output_dir, f'{style_name}.png'))
        results.append({
            'style': style_name,
            'final_loss': loss_history[-1] if loss_history else {}
        })

    with open(os.path.join(output_dir, 'results.json'), 'w') as f:
        json.dump(results, f, indent=2)

    # 生成对比图
    image_paths = [os.path.join(output_dir, f'{os.path.splitext(os.path.basename(s))[0]}.png')
                   for s in style_paths]
    images = [Image.open(p) for p in image_paths if os.path.exists(p)]
    if images:
        # 插入原内容图作为参考
        content_pil = tensor_to_pil(content_img)
        all_images = [content_pil] + images
        grid = prepare_image_grid(all_images, ncols=len(all_images), padding=8)
        grid.save(os.path.join(output_dir, 'comparison_grid.png'))

    print("\n实验3 完成！")
    return results


def experiment4_content_comparison(content_paths, style_path, output_dir='outputs/exp4_contents',
                                   size=256, device='cpu'):
    """
    实验4：不同内容图对比。

    固定一张风格图，用多张不同内容图进行迁移。
    """
    print("\n" + "=" * 60)
    print("实验4: 不同内容图对比")
    print("=" * 60)

    model = VGGFeatureExtractor().to(device)
    model.eval()

    style_img = preprocess_image(style_path, target_size=size, device=device)
    results = []

    for content_path in content_paths:
        content_name = os.path.splitext(os.path.basename(content_path))[0]
        print(f"\n--- 内容: {content_name} ---")
        exp_dir = os.path.join(output_dir, content_name)
        os.makedirs(exp_dir, exist_ok=True)

        content_img = preprocess_image(content_path, target_size=size, device=device)

        gen_img, loss_history = run_style_transfer(
            content_img, style_img, model,
            alpha=1.0, beta=1e6, gamma=1e-6,
            num_steps=300, optimizer_type='lbfgs',
            output_dir=exp_dir, prefix=content_name,
            save_intermediate=False
        )

        save_image(gen_img, os.path.join(output_dir, f'{content_name}.png'))
        results.append({
            'content': content_name,
            'final_loss': loss_history[-1] if loss_history else {}
        })

    with open(os.path.join(output_dir, 'results.json'), 'w') as f:
        json.dump(results, f, indent=2)

    # 生成对比图
    image_paths = [os.path.join(output_dir, f'{os.path.splitext(os.path.basename(c))[0]}.png')
                   for c in content_paths]
    images = [Image.open(p) for p in image_paths if os.path.exists(p)]
    if images:
        grid = prepare_image_grid(images, ncols=min(4, len(images)), padding=8)
        grid.save(os.path.join(output_dir, 'comparison_grid.png'))

    print("\n实验4 完成！")
    return results


def experiment5_gram_visualization(content_path, style_path, output_dir='outputs/exp5_gram',
                                   size=256, device='cpu'):
    """
    实验5：Gram 矩阵可视化。

    提取各风格层的特征图，计算 Gram 矩阵并绘制热力图。
    同时可视化各层的特征图（取前几个通道）。
    """
    print("\n" + "=" * 60)
    print("实验5: Gram 矩阵可视化")
    print("=" * 60)

    os.makedirs(output_dir, exist_ok=True)

    model = VGGFeatureExtractor().to(device)
    model.eval()

    content_img = preprocess_image(content_path, target_size=size, device=device)
    style_img = preprocess_image(style_path, target_size=size, device=device)

    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False

    style_layers = ['0', '5', '10', '19', '28']
    layer_names = ['conv1_1', 'conv2_1', 'conv3_1', 'conv4_1', 'conv5_1']

    with torch.no_grad():
        _, content_style_features = model(content_img)
        _, style_style_features = model(style_img)

    # 绘制 Gram 矩阵热力图
    for layer, name in zip(style_layers, layer_names):
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))

        for ax, features, title in [
            (axes[0], content_style_features, f'内容图 - {name}'),
            (axes[1], style_style_features, f'风格图 - {name}')
        ]:
            feat = features[layer].squeeze(0)  # [C, H, W]
            C = feat.shape[0]
            # 计算 Gram 矩阵
            F = feat.view(C, -1)
            gram = torch.mm(F, F.t()) / (C * feat.shape[1] * feat.shape[2])
            gram_np = gram.cpu().numpy()

            # 只显示前 32 个通道（太多看不清）
            display_c = min(32, C)
            im = ax.imshow(gram_np[:display_c, :display_c], cmap='viridis', aspect='auto')
            ax.set_title(title, fontsize=12)
            plt.colorbar(im, ax=ax)

        plt.tight_layout()
        save_path = os.path.join(output_dir, f'gram_{name}.png')
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"  已保存 Gram 矩阵热力图: {save_path}")

    # 可视化风格图各层的部分特征图通道
    for layer, name in zip(style_layers, layer_names):
        feat = style_style_features[layer].squeeze(0).cpu().numpy()  # [C, H, W]
        C = feat.shape[0]
        n_display = min(8, C)  # 显示前8个通道

        fig, axes = plt.subplots(1, n_display, figsize=(n_display * 2, 2))
        if n_display == 1:
            axes = [axes]
        for i in range(n_display):
            axes[i].imshow(feat[i], cmap='viridis')
            axes[i].axis('off')
            axes[i].set_title(f'ch{i}', fontsize=8)

        plt.suptitle(f'风格图 {name} 前 {n_display} 个通道', fontsize=12)
        plt.tight_layout()
        save_path = os.path.join(output_dir, f'features_{name}.png')
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"  已保存特征图通道可视化: {save_path}")

    print("\n实验5 完成！")


def run_all_experiments(content_dir='data/content', style_dir='data/style',
                        size=256, device='cpu'):
    """
    运行所有实验。

    Args:
        content_dir: 内容图像目录
        style_dir: 风格图像目录
        size: 图像尺寸
        device: 运行设备
    """
    # 获取所有内容图和风格图
    content_files = sorted([
        os.path.join(content_dir, f) for f in os.listdir(content_dir)
        if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))
    ])
    style_files = sorted([
        os.path.join(style_dir, f) for f in os.listdir(style_dir)
        if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))
    ])

    if not content_files:
        print(f"错误: 内容图目录 {content_dir} 下没有找到图像文件！")
        print("请先将内容图（自拍照片等）放入 data/content/ 目录")
        return
    if not style_files:
        print(f"错误: 风格图目录 {style_dir} 下没有找到图像文件！")
        print("请先将风格图（名画等）放入 data/style/ 目录")
        return

    print(f"找到 {len(content_files)} 张内容图, {len(style_files)} 张风格图")

    # 选择默认的测试图像对
    default_content = content_files[0]
    default_style = style_files[0]

    print(f"\n使用默认内容图: {default_content}")
    print(f"使用默认风格图: {default_style}")

    # 实验1：β 扫描
    experiment1_beta_scan(default_content, default_style,
                          output_dir='outputs/exp1_beta', size=size, device=device)

    # 实验2：α 扫描
    experiment2_alpha_scan(default_content, default_style,
                           output_dir='outputs/exp2_alpha', size=size, device=device)

    # 实验3：不同风格图对比
    experiment3_style_comparison(default_content, style_files,
                                 output_dir='outputs/exp3_styles', size=size, device=device)

    # 实验4：不同内容图对比（最多选 5 张避免时间太长）
    selected_content = content_files[:min(5, len(content_files))]
    experiment4_content_comparison(selected_content, default_style,
                                   output_dir='outputs/exp4_contents', size=size, device=device)

    # 实验5：Gram 矩阵可视化
    experiment5_gram_visualization(default_content, default_style,
                                   output_dir='outputs/exp5_gram', size=size, device=device)

    print("\n" + "=" * 60)
    print("所有实验完成！")
    print("=" * 60)
    print("\n结果汇总:")
    print("  实验1 (β扫描):    outputs/exp1_beta/")
    print("  实验2 (α扫描):    outputs/exp2_alpha/")
    print("  实验3 (风格对比):  outputs/exp3_styles/")
    print("  实验4 (内容对比):  outputs/exp4_contents/")
    print("  实验5 (Gram可视化): outputs/exp5_gram/")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='运行神经风格迁移批量实验')
    parser.add_argument('--content-dir', type=str, default='data/content',
                        help='内容图像目录')
    parser.add_argument('--style-dir', type=str, default='data/style',
                        help='风格图像目录')
    parser.add_argument('--size', type=int, default=256,
                        help='图像尺寸')
    parser.add_argument('--device', type=str, default='auto',
                        choices=['auto', 'cpu', 'cuda'],
                        help='运行设备')

    args = parser.parse_args()

    if args.device == 'auto':
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
    else:
        device = args.device

    print(f"使用设备: {device}")

    run_all_experiments(
        content_dir=args.content_dir,
        style_dir=args.style_dir,
        size=args.size,
        device=device
    )
