#!/bin/bash

cd "$(dirname "$0")"

# 创建虚拟环境（首次）
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi

# 激活
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
streamlit run app.py

# 等待启动
sleep 3

## 打开浏览器
#open http://localhost:8501