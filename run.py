"""
训练/优化循环模块

实现神经风格迁移的核心优化流程：
使用 LBFGS 优化器迭代更新生成图像的像素值，
使其同时匹配内容图的内容和风格图的风格。

支持 LBFGS 和 Adam 两种优化器。
"""

import torch
import torch.optim as optim
from model import VGGFeatureExtractor
from losses import total_loss
from utils import save_image
import os
import time


def run_style_transfer(content_img, style_img, model,
                       alpha=1.0, beta=1e6, gamma=1e-6,
                       num_steps=300, optimizer_type='lbfgs',
                       learning_rate=0.1, save_intermediate=True,
                       output_dir='outputs', prefix='result'):
    """
    执行神经风格迁移优化。

    Args:
        content_img: 内容图 Tensor, shape [1, 3, H, W], 值域 [0, 1]
        style_img: 风格图 Tensor, shape [1, 3, H, W], 值域 [0, 1]
        model: VGGFeatureExtractor 实例
        alpha: 内容损失权重
        beta: 风格损失权重
        gamma: TV 损失权重
        num_steps: 优化迭代步数
        optimizer_type: 优化器类型 ('lbfgs' 或 'adam')
        learning_rate: Adam 优化器的学习率（LBFGS 忽略此参数）
        save_intermediate: 是否保存中间结果
        output_dir: 输出目录
        prefix: 输出文件前缀

    Returns:
        tuple: (最终生成图 Tensor, 损失历史列表)
    """
    device = content_img.device
    model = model.to(device)
    model.eval()

    # 将内容图和风格图移到设备上
    content_img = content_img.to(device)
    style_img = style_img.to(device)

    # 预计算内容特征和风格特征（这些在优化过程中不变）
    with torch.no_grad():
        content_features, _ = model(content_img)
        _, style_features = model(style_img)

    # 初始化生成图为内容图的副本（确保内存连续）
    generated_img = content_img.clone().detach().contiguous()
    generated_img.requires_grad_(True)

    # 选择优化器
    if optimizer_type.lower() == 'lbfgs':
        optimizer = optim.LBFGS([generated_img])
    elif optimizer_type.lower() == 'adam':
        optimizer = optim.Adam([generated_img], lr=learning_rate)
    else:
        raise ValueError(f"不支持的优化器类型: {optimizer_type}，请使用 'lbfgs' 或 'adam'")

    loss_history = []
    os.makedirs(output_dir, exist_ok=True)

    print(f"开始优化: α={alpha}, β={beta}, γ={gamma}, 步数={num_steps}, 优化器={optimizer_type}")
    print(f"输出目录: {output_dir}")
    start_time = time.time()

    if optimizer_type.lower() == 'lbfgs':
        # LBFGS 使用 closure 模式
        def closure():
            optimizer.zero_grad()

            gen_content, gen_style = model(generated_img)
            # 合并生成图的特征字典（内容层+风格层key不重叠）
            gen_features = {**gen_content, **gen_style}
            t_loss, c_loss, s_loss, t_loss_val = total_loss(
                gen_features,
                content_features, style_features,
                generated_img, alpha, beta, gamma
            )
            t_loss.backward()

            loss_history.append({
                'total': t_loss.item(),
                'content': c_loss,
                'style': s_loss,
                'tv': t_loss_val
            })

            return t_loss

        for step in range(num_steps):
            optimizer.step(closure)

            # 确保像素值在有效范围内
            with torch.no_grad():
                generated_img.clamp_(0, 1)

            # 每 50 步打印进度
            if (step + 1) % 50 == 0:
                current_loss = loss_history[-1]
                elapsed = time.time() - start_time
                print(f"  步骤 [{step+1:4d}/{num_steps}] "
                      f"总损失: {current_loss['total']:.2f} "
                      f"内容: {current_loss['content']:.4f} "
                      f"风格: {current_loss['style']:.4f} "
                      f"TV: {current_loss['tv']:.6f} "
                      f"用时: {elapsed:.1f}s")

            # 保存中间结果
            if save_intermediate and (step + 1) % 100 == 0:
                save_path = os.path.join(output_dir, f"{prefix}_step{step+1:04d}.png")
                save_image(generated_img, save_path)

    else:
        # Adam 优化器
        for step in range(num_steps):
            optimizer.zero_grad()

            gen_content, gen_style = model(generated_img)
            # 合并生成图的特征字典（内容层+风格层key不重叠）
            gen_features = {**gen_content, **gen_style}
            t_loss, c_loss, s_loss, t_loss_val = total_loss(
                gen_features,
                content_features, style_features,
                generated_img, alpha, beta, gamma
            )
            t_loss.backward()
            optimizer.step()

            # 确保像素值在有效范围内
            with torch.no_grad():
                generated_img.clamp_(0, 1)

            loss_history.append({
                'total': t_loss.item(),
                'content': c_loss,
                'style': s_loss,
                'tv': t_loss_val
            })

            if (step + 1) % 100 == 0:
                current_loss = loss_history[-1]
                elapsed = time.time() - start_time
                print(f"  步骤 [{step+1:4d}/{num_steps}] "
                      f"总损失: {current_loss['total']:.2f} "
                      f"内容: {current_loss['content']:.4f} "
                      f"风格: {current_loss['style']:.4f} "
                      f"TV: {current_loss['tv']:.6f} "
                      f"用时: {elapsed:.1f}s")

            if save_intermediate and (step + 1) % 500 == 0:
                save_path = os.path.join(output_dir, f"{prefix}_step{step+1:04d}.png")
                save_image(generated_img, save_path)

    # 最终 clamp
    with torch.no_grad():
        generated_img.clamp_(0, 1)

    elapsed = time.time() - start_time
    print(f"优化完成! 总用时: {elapsed:.1f}s ({elapsed/60:.1f}分钟)")

    # 保存最终结果
    final_path = os.path.join(output_dir, f"{prefix}_final.png")
    save_image(generated_img, final_path)
    print(f"结果已保存至: {final_path}")

    return generated_img, loss_history
