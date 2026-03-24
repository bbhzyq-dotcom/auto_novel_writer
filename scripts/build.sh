#!/bin/bash

set -e

echo "安装GUI依赖..."
pip install -r requirements-gui.txt --break-system-packages

echo "安装智能体依赖..."
cd agents && pip install -r requirements.txt --break-system-packages

echo "打包应用程序..."
pyinstaller auto_novel_writer.spec --clean

echo "打包完成！可执行文件位于 dist/AutoNovelWriter"
