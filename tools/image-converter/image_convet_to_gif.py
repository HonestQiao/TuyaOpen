#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
6色GIF转换工具（方案2优化：RGB加权颜色距离）
解决问题：白色毛发被天空蓝色污染，同时保留自然仿色过渡
"""

import argparse
import time
from PIL import Image
import numpy as np

def init_6color_palette():
    """初始化6色调色板（同6-color.act）"""
    core_colors = [
        0, 0, 0,       # 索引0：黑色
        255, 255, 255, # 索引1：白色（重点保护）
        255, 255, 0,   # 索引2：黄色
        255, 0, 0,     # 索引3：红色
        0, 0, 255,     # 索引4：蓝色
        0, 255, 0      # 索引5：绿色
    ]
    palette = core_colors + [0] * (768 - len(core_colors))
    return palette

def floyd_steinberg_dithering(img_rgb, palette, dither_step=1,
                              r_weight=0.35, g_weight=0.45, b_weight=0.2):
    """
    优化版仿色算法：RGB加权颜色距离（降低蓝色权重）
    :param r/g/b_weight: RGB通道权重（总和建议为1），降低b_weight减少蓝色干扰
    """
    dither_step = max(1, min(10, dither_step))
    start_time = time.time()
    palette_np = np.array(palette).reshape(-1, 3)[:6]
    img_array = np.array(img_rgb, dtype=np.float32)
    height, width = img_array.shape[:2]

    # 归一化权重（避免总和不为1导致的计算偏差）
    total_weight = r_weight + g_weight + b_weight
    weights = np.array([r_weight, g_weight, b_weight]) / total_weight

    total_process_pixels = ((height + dither_step - 1) // dither_step) * ((width + dither_step - 1) // dither_step)
    processed_pixels = 0

    print(f"\n📌 开始仿色处理 | RGB权重：R={r_weight:.2f}, G={g_weight:.2f}, B={b_weight:.2f} | 步长：{dither_step}")
    print("-" * 60)

    for y in range(0, height, dither_step):
        for x in range(0, width, dither_step):
            old_pixel = img_array[y, x].copy()

            # 核心优化：加权颜色距离计算（降低蓝色权重）
            # 普通距离：sqrt((R1-R2)² + (G1-G2)² + (B1-B2)²)
            # 加权距离：sqrt((R1-R2)*Wr² + (G1-G2)*Wg² + (B1-B2)*Wb²)
            weighted_diff = (palette_np - old_pixel) * weights
            distances = np.sqrt(np.sum(weighted_diff **2, axis=1))
            closest_idx = np.argmin(distances)
            new_pixel = palette_np[closest_idx]

            # 按步长填充像素
            for dy in range(dither_step):
                for dx in range(dither_step):
                    ny = y + dy
                    nx = x + dx
                    if ny < height and nx < width:
                        img_array[ny, nx] = new_pixel

            # 误差扩散（仅非白色区域优化：避免纯白区域被污染）
            # 额外优化：白色像素（亮度>95%）不扩散误差
            brightness = np.dot(old_pixel, [0.299, 0.587, 0.114]) / 255.0
            if brightness < 0.95:
                error = old_pixel - new_pixel
                # 误差扩散（调整步长适配）
                if x + dither_step < width:
                    img_array[y, x+dither_step] += error * 7/16
                if y + dither_step < height and x - dither_step >= 0:
                    img_array[y+dither_step, x-dither_step] += error * 3/16
                if y + dither_step < height:
                    img_array[y+dither_step, x] += error * 5/16
                if y + dither_step < height and x + dither_step < width:
                    img_array[y+dither_step, x+dither_step] += error * 1/16

            processed_pixels += 1

        # 进度输出
        if (y // dither_step) % 10 == 0 or y == height - dither_step:
            progress = (processed_pixels / total_process_pixels) * 100
            elapsed = time.time() - start_time
            eta = (elapsed / processed_pixels) * (total_process_pixels - processed_pixels) if processed_pixels > 0 else 0
            print(f"进度：{progress:5.1f}% | 已处理行：{y+dither_step:4d}/{height} | 耗时：{elapsed:.2f}s | 剩余：{eta:.2f}s", end="\r")

    print()
    print(f"✅ 仿色处理完成 | 加权距离优化已生效 | 总耗时：{time.time() - start_time:.2f}s")
    print("-" * 60)

    # 转换为RGB图片并量化
    img_dithered = Image.fromarray(np.clip(img_array, 0, 255).astype(np.uint8), mode="RGB")
    palette_img = Image.new("P", (1, 1))
    palette_img.putpalette(palette)
    img_indexed = img_dithered.quantize(palette=palette_img)

    return img_indexed

def convert_to_6color_gif(input_path, output_path, dither_step=1,
                          r_weight=0.35, g_weight=0.45, b_weight=0.2):
    """主转换函数：新增RGB权重参数"""
    stage_start = time.time()

    # 阶段1：加载图片
    print("\n【阶段1/4】加载图片")
    try:
        with Image.open(input_path) as img:
            img_rgb = img.convert("RGB")
        load_time = time.time() - stage_start
        print(f"✅ 加载完成 | 路径：{input_path} | 尺寸：{img_rgb.size} | 耗时：{load_time:.2f}s")
    except FileNotFoundError:
        raise FileNotFoundError(f"❌ 输入文件不存在：{input_path}")
    except Exception as e:
        raise RuntimeError(f"❌ 加载失败：{str(e)}")

    # 阶段2：初始化调色板
    stage_start = time.time()
    print("\n【阶段2/4】初始化6色调色板")
    palette = init_6color_palette()
    palette_time = time.time() - stage_start
    print(f"✅ 调色板初始化完成 | 耗时：{palette_time:.2f}s")

    # 阶段3：仿色处理（RGB加权优化）
    stage_start = time.time()
    print(f"\n【阶段3/4】执行扩散仿色 | 步长：{dither_step} | RGB权重：R={r_weight:.2f}, G={g_weight:.2f}, B={b_weight:.2f}")
    img_dithered = floyd_steinberg_dithering(img_rgb, palette, dither_step, r_weight, g_weight, b_weight)
    dither_time = time.time() - stage_start
    print(f"✅ 仿色完成 | 耗时：{dither_time:.2f}s")

    # 阶段4：保存GIF
    stage_start = time.time()
    print("\n【阶段4/4】保存6色GIF文件")
    img_dithered.save(
        output_path,
        format="GIF",
        optimize=False,
        loop=0,
        disposal=0
    )
    save_time = time.time() - stage_start
    print(f"✅ 保存完成 | 路径：{output_path} | 耗时：{save_time:.2f}s")

    # 总耗时统计
    total_time = load_time + palette_time + dither_time + save_time
    print("\n" + "="*60)
    print(f"🎉 全部转换完成 | 总耗时：{total_time:.2f}s | RGB权重：R={r_weight:.2f}, G={g_weight:.2f}, B={b_weight:.2f}")
    print(f"📊 耗时分布：加载({load_time:.2f}s) + 调色板({palette_time:.2f}s) + 仿色({dither_time:.2f}s) + 保存({save_time:.2f}s)")
    print("="*60)

def main():
    """解析命令行参数：新增RGB权重参数"""
    parser = argparse.ArgumentParser(
        description="6色GIF转换工具（方案2：RGB加权颜色距离优化）",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="示例：\n"
               "  默认权重（推荐）：python image_convet_to_gif.py -i dog.jpg -o test.gif -s 1\n"
               "  更低蓝色权重：python image_convet_to_gif.py -i dog.jpg -o test.gif -s 1 -b 0.1\n"
               "  自定义权重：python image_convet_to_gif.py -i dog.jpg -o test.gif -s 1 -r 0.4 -g 0.5 -b 0.1"
    )
    # 基础参数
    parser.add_argument("-i", "--input", required=True, help="输入图片路径（JPG/PNG/BMP等）")
    parser.add_argument("-o", "--output", required=True, help="输出GIF路径（建议后缀为.gif）")
    parser.add_argument("-s", "--dither-step",
                        type=int,
                        default=1,
                        choices=range(1, 11),
                        help="仿色细粒度步长（1-10，默认1）：1=最细腻，10=最粗糙")
    # 新增：RGB通道权重（降低B权重减少蓝色干扰）
    parser.add_argument("-r", "--r-weight",
                        type=float,
                        default=0.35,
                        help="R通道权重（默认0.35，建议0.3-0.45）")
    parser.add_argument("-g", "--g-weight",
                        type=float,
                        default=0.45,
                        help="G通道权重（默认0.45，建议0.4-0.55）")
    parser.add_argument("-b", "--b-weight",
                        type=float,
                        default=0.2,
                        help="B通道权重（默认0.2，建议0.1-0.25，值越小蓝色干扰越少）")

    args = parser.parse_args()

    # 程序启动日志
    print("="*60)
    print("6色GIF转换工具（RGB加权优化版）")
    print(f"启动时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"仿色步长：{args.dither_step} | RGB权重：R={args.r_weight:.2f}, G={args.g_weight:.2f}, B={args.b_weight:.2f}")
    print("="*60)

    try:
        convert_to_6color_gif(args.input, args.output, args.dither_step,
                              args.r_weight, args.g_weight, args.b_weight)
    except Exception as e:
        print(f"\n❌ 转换失败：{str(e)}")

if __name__ == '__main__':
    main()