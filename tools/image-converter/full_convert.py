#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图像全流程转换工具
依次执行：预处理 -> 转6色GIF -> 转BMP -> 转C数组
输出所有中间文件和最终C文件到指定目录
"""

import sys
import os
import argparse
import shutil
from prepare_image import prepare_image
from image_convet_to_gif import convert_to_6color_gif
from gif_to_bmp import gif_to_bmp
from bmp_to_c import image_to_c

def main():
    parser = argparse.ArgumentParser(
        description='图像全流程转换工具（预处理→GIF→BMP→C数组）',
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="示例：\n"
               "  基础用法：python full_convert.py -i input.jpg -o output_dir\n"
               "  带旋转参数：python full_convert.py -i input.png -o out -r 90\n"
               "  自定义GIF参数：python full_convert.py -i img.jpg -s 2 -b 0.15"
    )
    
    # 基础参数
    parser.add_argument('-i', '--input', required=True, help='原始输入图片路径（支持任意格式）')
    parser.add_argument('-o', '--output', default='.', help='输出目录（默认当前目录）')
    
    # 预处理参数
    parser.add_argument('-r', '--rotation', type=int, default=0, choices=[0,90,180,270],
                      help='预处理旋转角度（0/90/180/270，默认0）')
    
    # GIF转换参数
    parser.add_argument('-s', '--dither-step', type=int, default=1, choices=range(1,11),
                      help='GIF仿色步长（1-10，默认1）')
    parser.add_argument('-wr', '--r-weight', type=float, default=0.35,
                      help='GIF转换R通道权重（默认0.35）')
    parser.add_argument('-wg', '--g-weight', type=float, default=0.45,
                      help='GIF转换G通道权重（默认0.45）')
    parser.add_argument('-wb', '--b-weight', type=float, default=0.2,
                      help='GIF转换B通道权重（默认0.2）')
    
    args = parser.parse_args()
    
    # 验证输入文件
    if not os.path.exists(args.input):
        print(f"错误：输入文件 '{args.input}' 不存在", file=sys.stderr)
        sys.exit(1)
    
    # 创建输出目录
    os.makedirs(args.output, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(args.input))[0]
    
    # 定义中间文件路径
    preprocessed_img = os.path.join(args.output, f"{base_name}_400x600.jpg")
    gif_img = os.path.join(args.output, f"{base_name}_6color.gif")
    bmp_img = os.path.join(args.output, f"{base_name}.bmp")
    c_file = os.path.join(args.output, f"{base_name}.c")
    
    try:
        print("="*60)
        print(f"开始全流程转换 | 输入文件：{args.input}")
        print(f"输出目录：{os.path.abspath(args.output)}")
        print("="*60)
        
        # 1. 预处理图片
        print("\n【步骤1/4】执行图片预处理...")
        prepare_image(
            input_path=args.input,
            output_path=preprocessed_img,
            rotation=args.rotation
        )
        if not os.path.exists(preprocessed_img):
            raise RuntimeError("预处理图片生成失败")
        
        # 2. 转换为6色GIF
        print("\n【步骤2/4】转换为6色GIF...")
        convert_to_6color_gif(
            input_path=preprocessed_img,
            output_path=gif_img,
            dither_step=args.dither_step,
            r_weight=args.r_weight,
            g_weight=args.g_weight,
            b_weight=args.b_weight
        )
        if not os.path.exists(gif_img):
            raise RuntimeError("GIF文件生成失败")
        
        # 3. 转换为BMP
        print("\n【步骤3/4】转换为BMP...")
        gif_to_bmp(gif_img, bmp_img)
        if not os.path.exists(bmp_img):
            raise RuntimeError("BMP文件生成失败")
        
        # 4. 转换为C数组
        print("\n【步骤4/4】转换为C数组...")
        image_to_c(bmp_img, c_file)
        if not os.path.exists(c_file):
            raise RuntimeError("C文件生成失败")
        
        print("\n" + "="*60)
        print("🎉 全流程转换完成！")
        print(f"中间文件：\n  预处理图：{preprocessed_img}\n  GIF图：{gif_img}\n  BMP图：{bmp_img}")
        print(f"最终文件：{c_file}")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ 转换失败：{str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
