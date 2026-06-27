"""
神经风格迁移——主程序入口

用法：
    python main.py --content <内容图路径> --style <风格图路径> [选项]

示例：
    # 基础用法
    python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg

    # 自定义超参数
    python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg \\
                   --alpha 1 --beta 1e6 --gamma 1e-6 --size 512 --steps 500

    # 使用 Adam 优化器
    python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg \\
                   --optimizer adam --lr 0.01 --steps 2000
"""

import argparse
import os
import sys
import torch

from model import VGGFeatureExtractor
from utils import preprocess_image, save_image
from run import run_style_transfer


def parse_args():
    parser = argparse.ArgumentParser(
        description='神经风格迁移 (Neural Style Transfer) - 基于 Gatys et al. 2015',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # 必需参数
    parser.add_argument('--content', type=str, required=True,
                        help='内容图像路径')
    parser.add_argument('--style', type=str, required=True,
                        help='风格图像路径')

    # 可选参数——图像
    parser.add_argument('--size', type=int, default=256,
                        help='输出图像尺寸 (默认: 256, 最终结果建议用 512)')

    # 可选参数——超参数
    parser.add_argument('--alpha', type=float, default=1.0,
                        help='内容损失权重 (默认: 1.0)')
    parser.add_argument('--beta', type=float, default=1e6,
                        help='风格损失权重 (默认: 1e6)')
    parser.add_argument('--gamma', type=float, default=1e-6,
                        help='TV 损失权重 (默认: 1e-6)')

    # 可选参数——优化
    parser.add_argument('--steps', type=int, default=300,
                        help='优化迭代步数 (默认: 300)')
    parser.add_argument('--optimizer', type=str, default='lbfgs',
                        choices=['lbfgs', 'adam'],
                        help='优化器类型 (默认: lbfgs)')
    parser.add_argument('--lr', type=float, default=0.1,
                        help='Adam 优化器的学习率 (默认: 0.1, LBFGS 忽略)')

    # 可选参数——输出
    parser.add_argument('--output', type=str, default='outputs',
                        help='输出目录 (默认: outputs)')
    parser.add_argument('--prefix', type=str, default='nst',
                        help='输出文件前缀 (默认: nst)')
    parser.add_argument('--no-intermediate', action='store_true',
                        help='不保存中间结果')
    parser.add_argument('--device', type=str, default='auto',
                        choices=['auto', 'cpu', 'cuda'],
                        help='运行设备 (默认: auto, 自动检测 GPU)')

    return parser.parse_args()


def get_device(device_arg):
    """获取运行设备"""
    if device_arg == 'cuda':
        if torch.cuda.is_available():
            return 'cuda'
        else:
            print("警告: CUDA 不可用，回退到 CPU")
            return 'cpu'
    elif device_arg == 'cpu':
        return 'cpu'
    else:  # auto
        return 'cuda' if torch.cuda.is_available() else 'cpu'


def main():
    args = parse_args()

    # 验证输入文件
    if not os.path.exists(args.content):
        print(f"错误: 内容图像不存在: {args.content}")
        sys.exit(1)
    if not os.path.exists(args.style):
        print(f"错误: 风格图像不存在: {args.style}")
        sys.exit(1)

    # 选择设备
    device = get_device(args.device)
    print(f"使用设备: {device}")

    # 加载图像
    print(f"加载内容图: {args.content}")
    content_img = preprocess_image(args.content, target_size=args.size, device=device)
    print(f"加载风格图: {args.style}")
    style_img = preprocess_image(args.style, target_size=args.size, device=device)

    print(f"图像尺寸: {args.size}×{args.size}")

    # 构建模型
    print("加载 VGG-19 预训练模型...")
    model = VGGFeatureExtractor()
    model.to(device)
    model.eval()
    print("模型加载完成。")

    # 运行风格迁移
    generated_img, loss_history = run_style_transfer(
        content_img=content_img,
        style_img=style_img,
        model=model,
        alpha=args.alpha,
        beta=args.beta,
        gamma=args.gamma,
        num_steps=args.steps,
        optimizer_type=args.optimizer,
        learning_rate=args.lr,
        save_intermediate=not args.no_intermediate,
        output_dir=args.output,
        prefix=args.prefix,
    )

    print("\n完成!")


if __name__ == '__main__':
    main()
