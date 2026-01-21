#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GIF转BMP工具（适配6色调色板GIF，保证颜色100%还原）
使用方式：python gif2bmp.py -i 输入GIF路径 -o 输出BMP路径
示例：python gif2bmp.py -i test.gif -o output.bmp
"""

import argparse
import time
from PIL import Image
import numpy as np

def gif_to_bmp(gif_path, bmp_path):
    """
    将6色GIF转换为BMP图片，保证颜色完全还原
    :param gif_path: 输入GIF文件路径
    :param bmp_path: 输出BMP文件路径
    """
    start_time = time.time()
    print("="*60)
    print("GIF转BMP工具（6色调色板专用）")
    print(f"启动时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    # 阶段1：读取GIF文件并验证
    print("\n【阶段1/3】读取并验证GIF文件")
    try:
        # 打开GIF，指定格式避免自动调色板转换
        with Image.open(gif_path) as img:
            # 只处理第一帧（我们生成的是单帧GIF）
            img.seek(0)
            # 转换为RGB模式（避免调色板映射偏差）
            gif_rgb = img.convert("RGB")
            gif_size = gif_rgb.size
            gif_mode = img.mode
            
        print(f"✅ GIF读取成功 | 路径：{gif_path}")
        print(f"   尺寸：{gif_size[0]}×{gif_size[1]} | 原始模式：{gif_mode}")
        load_time = time.time() - start_time
        print(f"   耗时：{load_time:.2f}s")
    except FileNotFoundError:
        raise FileNotFoundError(f"❌ 找不到GIF文件：{gif_path}")
    except Exception as e:
        raise RuntimeError(f"❌ 读取GIF失败：{str(e)}")

    # 阶段2：验证6色核心颜色（确保颜色正常）
    print("\n【阶段2/3】验证核心颜色（6色调色板）")
    # 提取图片中的所有唯一颜色
    pixel_data = np.array(gif_rgb)
    unique_colors = np.unique(pixel_data.reshape(-1, 3), axis=0)
    # 6色基准（和我们生成GIF的调色板一致）
    base_colors = {
        "黑色": (0, 0, 0),
        "白色": (255, 255, 255),
        "黄色": (255, 255, 0),
        "红色": (255, 0, 0),
        "蓝色": (0, 0, 255),
        "绿色": (0, 255, 0)
    }
    
    # 检查核心颜色是否存在
    missing_colors = []
    for color_name, color_rgb in base_colors.items():
        if not any(np.all(unique_colors == color_rgb, axis=1)):
            missing_colors.append(color_name)
        else:
            print(f"   ✅ 检测到{color_name}：{color_rgb}")
    
    if missing_colors:
        print(f"   ⚠️  警告：未检测到部分核心颜色：{', '.join(missing_colors)}（非致命，可能是图片不含该颜色）")
    else:
        print("   ✅ 所有6种核心颜色均验证通过！")
    color_check_time = time.time() - start_time - load_time
    print(f"   耗时：{color_check_time:.2f}s")

    # 阶段3：生成BMP文件（24位真彩色，保证颜色无损失）
    print("\n【阶段3/3】生成BMP文件")
    try:
        # 保存为24位BMP（PIL默认的BMP格式，无压缩，颜色100%还原）
        gif_rgb.save(bmp_path, format="BMP")
        save_time = time.time() - start_time - load_time - color_check_time
        print(f"✅ BMP生成成功 | 路径：{bmp_path}")
        print(f"   格式：24位真彩色BMP | 尺寸：{gif_size[0]}×{gif_size[1]}")
        print(f"   耗时：{save_time:.2f}s")
    except Exception as e:
        raise RuntimeError(f"❌ 保存BMP失败：{str(e)}")

    # 总耗时统计
    total_time = time.time() - start_time
    print("\n" + "="*60)
    print(f"🎉 GIF转BMP完成 | 总耗时：{total_time:.2f}s")
    print(f"📊 耗时分布：读取({load_time:.2f}s) + 颜色验证({color_check_time:.2f}s) + 保存({save_time:.2f}s)")
    print("="*60)

def main():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="GIF转BMP工具（适配6色调色板GIF，保证颜色100%还原）",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="示例：\n"
               "  基础用法：python gif2bmp.py -i test.gif -o output.bmp\n"
               "  批量处理（可结合shell）：for f in *.gif; do python gif2bmp.py -i $f -o ${f%.gif}.bmp; done"
    )
    parser.add_argument("-i", "--input", required=True, help="输入GIF文件路径（支持相对/绝对路径）")
    parser.add_argument("-o", "--output", required=True, help="输出BMP文件路径（建议后缀为.bmp）")
    
    args = parser.parse_args()
    
    try:
        gif_to_bmp(args.input, args.output)
    except Exception as e:
        print(f"\n❌ 转换失败：{str(e)}")

if __name__ == '__main__':
    main()
