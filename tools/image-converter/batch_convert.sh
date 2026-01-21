#!/bin/bash
# =============================================================================
# 批量图片转换脚本
# 将输入目录中的所有图片转换为电子纸所需的格式
# 输出：预处理图、6色GIF、BMP、C数组
# =============================================================================

set -e  # 遇到错误立即退出

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 默认参数
INPUT_DIR=""
OUTPUT_DIR=""
DITHER_STEP=1
ROTATION=0
R_WEIGHT=0.35
G_WEIGHT=0.45
B_WEIGHT=0.2

# 帮助信息
usage() {
    echo "用法: $0 -i <输入目录> -o <输出目录> [选项]"
    echo ""
    echo "选项:"
    echo "  -i, --input-dir     输入目录（必需）"
    echo "  -o, --output-dir    输出目录（必需）"
    echo "  -s, --dither-step   GIF仿色步长 1-10 (默认: 1)"
    echo "  -r, --rotation      旋转角度 0/90/180/270 (默认: 0)"
    echo "  -wr, --r-weight     R通道权重 (默认: 0.35)"
    echo "  -wg, --g-weight     G通道权重 (默认: 0.45)"
    echo "  -wb, --b-weight     B通道权重 (默认: 0.2)"
    echo "  -h, --help          显示帮助信息"
    echo ""
    echo "示例:"
    echo "  $0 -i ./images -o ./dist"
    echo "  $0 -i ./images -o ./dist -s 2 -r 90"
    exit 1
}

# 解析命令行参数
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            -i|--input-dir)
                INPUT_DIR="$2"
                shift 2
                ;;
            -o|--output-dir)
                OUTPUT_DIR="$2"
                shift 2
                ;;
            -s|--dither-step)
                DITHER_STEP="$2"
                shift 2
                ;;
            -r|--rotation)
                ROTATION="$2"
                shift 2
                ;;
            -wr|--r-weight)
                R_WEIGHT="$2"
                shift 2
                ;;
            -wg|--g-weight)
                G_WEIGHT="$2"
                shift 2
                ;;
            -wb|--b-weight)
                B_WEIGHT="$2"
                shift 2
                ;;
            -h|--help)
                usage
                ;;
            *)
                echo -e "${RED}错误: 未知参数 $1${NC}"
                usage
                ;;
        esac
    done
}

# 检查依赖
check_dependencies() {
    echo -e "${YELLOW}检查依赖...${NC}"

    # 检查 Python
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}错误: 未找到 python3${NC}"
        exit 1
    fi
    echo "  ✓ python3"

    # 检查脚本所在目录
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    CONVERT_SCRIPT="$SCRIPT_DIR/full_convert.py"

    if [[ ! -f "$CONVERT_SCRIPT" ]]; then
        echo -e "${RED}错误: 未找到 full_convert.py${NC}"
        exit 1
    fi
    echo "  ✓ full_convert.py"
}

# 获取支持的文件格式
get_supported_formats() {
    echo "*.jpg *.jpeg *.png *.bmp *.gif *.webp"
}

# 查找所有图片文件
find_images() {
    local input_dir="$1"

    # 使用 find 查找所有图片，支持多种格式
    find "$input_dir" -type f \( \
        -iname "*.jpg" -o \
        -iname "*.jpeg" -o \
        -iname "*.png" -o \
        -iname "*.bmp" -o \
        -iname "*.gif" -o \
        -iname "*.webp" \
    \) | sort
}

# 转换单个图片
convert_image() {
    local input_file="$1"
    local output_dir="$2"
    local dither_step="$3"
    local rotation="$4"
    local r_weight="$5"
    local g_weight="$6"
    local b_weight="$7"

    local filename=$(basename "$input_file")
    local base_name="${filename%.*}"
    local ext="${filename##*.}"

    echo -e "${GREEN}转换: $filename${NC}"

    # 调用转换脚本
    python3 "$SCRIPT_DIR/full_convert.py" \
        -i "$input_file" \
        -o "$output_dir" \
        -s "$dither_step" \
        -r "$rotation" \
        -wr "$r_weight" \
        -wg "$g_weight" \
        -wb "$b_weight" \
        > /dev/null 2>&1

    if [[ $? -eq 0 ]]; then
        echo -e "  ✓ 完成"
    else
        echo -e "  ${RED}失败${NC}"
        return 1
    fi
}

# 主函数
main() {
    parse_args "$@"

    # 检查必需参数
    if [[ -z "$INPUT_DIR" || -z "$OUTPUT_DIR" ]]; then
        echo -e "${RED}错误: 必须指定输入目录和输出目录${NC}"
        usage
    fi

    # 检查输入目录
    if [[ ! -d "$INPUT_DIR" ]]; then
        echo -e "${RED}错误: 输入目录不存在: $INPUT_DIR${NC}"
        exit 1
    fi

    # 创建输出目录
    mkdir -p "$OUTPUT_DIR"

    # 设置脚本目录
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

    # 显示配置
    echo "=============================================="
    echo "批量图片转换配置"
    echo "=============================================="
    echo "输入目录:  $INPUT_DIR"
    echo "输出目录:  $OUTPUT_DIR"
    echo "仿色步长:  $DITHER_STEP"
    echo "旋转角度:  $ROTATION"
    echo "RGB权重:   R=$R_WEIGHT G=$G_WEIGHT B=$B_WEIGHT"
    echo "=============================================="
    echo ""

    # 检查依赖
    check_dependencies

    # 查找图片
    echo -e "${YELLOW}扫描图片文件...${NC}"
    images=$(find_images "$INPUT_DIR")

    if [[ -z "$images" ]]; then
        echo -e "${YELLOW}警告: 在 $INPUT_DIR 中未找到图片文件${NC}"
        exit 0
    fi

    image_count=$(echo "$images" | wc -l)
    echo "找到 $image_count 张图片"
    echo ""

    # 转换所有图片
    success=0
    failed=0

    for image in $images; do
        if convert_image "$image" "$OUTPUT_DIR" "$DITHER_STEP" "$ROTATION" "$R_WEIGHT" "$G_WEIGHT" "$B_WEIGHT"; then
            success=$((success + 1))
        else
            failed=$((failed + 1))
        fi
    done

    echo ""
    echo "=============================================="
    echo "转换完成"
    echo "=============================================="
    echo -e "成功: ${GREEN}$success${NC}"
    if [[ $failed -gt 0 ]]; then
        echo -e "失败: ${RED}$failed${NC}"
    fi
    echo "输出目录: $OUTPUT_DIR"
    echo ""

    # 列出输出文件
    if [[ $success -gt 0 ]]; then
        echo "生成的文件:"
        ls -la "$OUTPUT_DIR"/*.c 2>/dev/null | awk '{print "  " $9}'
    fi
}

main "$@"
