"""
快速批量实验（CPU优化版）
128px, 200步, 约5分钟/组
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import torch
from model import VGGFeatureExtractor
from utils import preprocess_image, save_image, tensor_to_pil, prepare_image_grid
from run import run_style_transfer
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__)) + '/..'
CONTENT_DIR = os.path.join(BASE, 'data/content')
STYLE_DIR = os.path.join(BASE, 'data/style')
OUT = os.path.join(BASE, 'outputs')

SIZE = 128
STEPS = 200
DEVICE = 'cpu'

def get_files(d):
    return sorted([os.path.join(d,f) for f in os.listdir(d) if f.lower().endswith(('.jpg','.jpeg','.png','.bmp'))])

def run_one(content, style, out_dir, prefix, alpha=1.0, beta=1e6):
    model = VGGFeatureExtractor().to(DEVICE).eval()
    c = preprocess_image(content, SIZE, DEVICE)
    s = preprocess_image(style, SIZE, DEVICE)
    gen, _ = run_style_transfer(c, s, model, alpha=alpha, beta=beta, gamma=1e-6,
                                num_steps=STEPS, output_dir=out_dir, prefix=prefix,
                                save_intermediate=False)
    return gen

contents = get_files(CONTENT_DIR)
styles = get_files(STYLE_DIR)
print(f"内容图: {len(contents)}张, 风格图: {len(styles)}张")
start_all = time.time()

# === 实验1: β扫描 ===
print("\n" + "="*50 + "\n实验1: β扫描\n" + "="*50)
d = os.path.join(OUT, 'exp1_beta'); os.makedirs(d, exist_ok=True)
betas = [1e3, 1e4, 1e5, 1e6, 1e7, 1e8]
for b in betas:
    print(f"β={b:.0e}..."); t0 = time.time()
    gen = run_one(contents[0], styles[0], d, f'beta_{b:.0e}', beta=b)
    save_image(gen, os.path.join(d, f'beta_{b:.0e}.png'))
    print(f"  用时: {time.time()-t0:.0f}s")

# === 实验2: α扫描 ===
print("\n" + "="*50 + "\n实验2: α扫描\n" + "="*50)
d = os.path.join(OUT, 'exp2_alpha'); os.makedirs(d, exist_ok=True)
alphas = [0.1, 1.0, 10.0, 100.0]
for a in alphas:
    print(f"α={a}..."); t0 = time.time()
    gen = run_one(contents[0], styles[0], d, f'alpha_{a}', alpha=a)
    save_image(gen, os.path.join(d, f'alpha_{a}.png'))
    print(f"  用时: {time.time()-t0:.0f}s")

# === 实验3: 风格对比 ===
print("\n" + "="*50 + "\n实验3: 不同风格图对比\n" + "="*50)
d = os.path.join(OUT, 'exp3_styles'); os.makedirs(d, exist_ok=True)
for s in styles:
    sn = os.path.splitext(os.path.basename(s))[0]
    print(f"风格={sn}..."); t0 = time.time()
    gen = run_one(contents[0], s, d, sn)
    save_image(gen, os.path.join(d, f'{sn}.png'))
    print(f"  用时: {time.time()-t0:.0f}s")

# === 实验4: 内容对比 ===
print("\n" + "="*50 + "\n实验4: 不同内容图对比\n" + "="*50)
d = os.path.join(OUT, 'exp4_contents'); os.makedirs(d, exist_ok=True)
for c in contents[:5]:
    cn = os.path.splitext(os.path.basename(c))[0]
    print(f"内容={cn}..."); t0 = time.time()
    gen = run_one(c, styles[0], d, cn)
    save_image(gen, os.path.join(d, f'{cn}.png'))
    print(f"  用时: {time.time()-t0:.0f}s")

# === 最终效果: 全部7×5组合 (选代表性的) ===
print("\n" + "="*50 + "\n最终精选: 滕王阁 × 星空 (512px, 500步高质量)\n" + "="*50)
d = os.path.join(OUT, 'final_showcase'); os.makedirs(d, exist_ok=True)
model = VGGFeatureExtractor().to(DEVICE).eval()
c = preprocess_image(contents[5], 512, DEVICE)  # tengwang_pavilion
s = preprocess_image(styles[0], 512, DEVICE)     # starry_night
t0 = time.time()
gen, _ = run_style_transfer(c, s, model, alpha=1.0, beta=1e6, gamma=1e-6,
                            num_steps=500, output_dir=d, prefix='showcase',
                            save_intermediate=True)
save_image(gen, os.path.join(d, 'showcase_final.png'))
print(f"总用时: {time.time()-t0:.0f}s")

print(f"\n全部实验完成! 总用时: {(time.time()-start_all)/60:.1f}分钟")
