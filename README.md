# 神经风格迁移 (Neural Style Transfer)

基于 Gatys et al. 2015 论文 *"A Neural Algorithm of Artistic Style"* 的 PyTorch 实现。

## 📖 算法简介

神经风格迁移使用预训练的 VGG-19 卷积神经网络，将一张**内容图像**（如照片）与一张**风格图像**（如名画）融合，生成同时保留内容结构和风格纹理的新图像。

核心思想：
- **内容表示**：VGG-19 高层（conv4_2）的特征图
- **风格表示**：VGG-19 多层特征图的 Gram 矩阵（捕获纹理和色彩信息）
- **优化目标**：最小化 `α·L_content + β·L_style + γ·L_tv`

## 🚀 快速开始

### 环境配置

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 准备数据
# 将内容图（照片）放入 data/content/
# 将风格图（名画）放入 data/style/
```

### 基础用法

```bash
# 使用默认参数运行
python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg

# 高清输出 + 更多迭代步数
python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg \
               --size 512 --steps 500

# 自定义风格权重（更强烈的风格效果）
python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg \
               --beta 1e7

# 保存到指定目录
python main.py --content data/content/photo.jpg --style data/style/starry_night.jpg \
               --output outputs/my_experiment --prefix my_nst
```

### 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--content` | 必需 | 内容图像路径 |
| `--style` | 必需 | 风格图像路径 |
| `--size` | 256 | 输出图像尺寸（像素） |
| `--alpha` | 1.0 | 内容损失权重 |
| `--beta` | 1e6 | 风格损失权重（越大风格越明显） |
| `--gamma` | 1e-6 | TV 损失权重（抑制噪声） |
| `--steps` | 300 | LBFGS 迭代步数 |
| `--optimizer` | lbfgs | 优化器（lbfgs / adam） |
| `--output` | outputs | 输出目录 |

## 📁 项目结构

```
neural_style_transfer/
├── main.py                    # 主程序入口
├── model.py                   # VGG-19 特征提取器
├── losses.py                  # 损失函数（内容/风格/TV）
├── utils.py                   # 图像处理工具
├── run.py                     # 训练优化循环
├── requirements.txt           # 依赖清单
├── experiments/
│   └── run_experiments.py     # 批量实验脚本
├── data/
│   ├── content/               # 内容图像（放入你的照片）
│   └── style/                 # 风格图像（放入名画）
└── outputs/                   # 生成结果
```

## 🔬 运行实验

```bash
# 运行全部 5 组实验
python experiments/run_experiments.py

# 指定图像尺寸和设备
python experiments/run_experiments.py --size 256 --device cuda
```

实验包括：
1. β（风格权重）扫描 — 1e2 ~ 1e8
2. α（内容权重）扫描 — 0.1 ~ 100
3. 不同风格图对比
4. 不同内容图对比
5. Gram 矩阵热力图可视化

## 📝 参考文献

- Gatys, L. A., Ecker, A. S., & Bethge, M. (2015). *A Neural Algorithm of Artistic Style.* arXiv:1508.06576.
- Simonyan, K., & Zisserman, A. (2014). *Very Deep Convolutional Networks for Large-Scale Image Recognition.* arXiv:1409.1556.

## 📄 许可证

本项目仅用于学术/课程用途。
