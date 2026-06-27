@echo off
echo ========================================
echo   神经风格迁移 - 依赖安装脚本
echo ========================================
echo.
echo 使用清华镜像源加速下载...
echo.

py -m pip install torch torchvision pillow numpy matplotlib ^
    -i https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo ========================================
echo   安装完成！
echo ========================================
pause
