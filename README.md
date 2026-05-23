# 简单笔记网站

一个简单的笔记应用，使用 Flask 构建，支持创建、编辑和删除笔记。

## 功能特点

- 创建新笔记
- 编辑已有笔记
- 删除笔记（在编辑界面可以通过浏览器删除键删除）
- 显示笔记创建和更新时间

## 运行方法

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 运行应用：
```bash
python app.py
```

3. 打开浏览器，访问：http://localhost:5000

## 项目结构

```
.
├── app.py          # Flask 后端应用
├── requirements.txt # Python 依赖
├── notes.db        # SQLite 数据库（自动创建）
├── static/
│   ├── style.css   # 样式文件
│   └── script.js   # 前端 JavaScript
└── templates/
    └── index.html  # 主页面
```

## 技术栈

- 后端：Flask + SQLite
- 前端：HTML + CSS + JavaScript (原生)
- 数据库：SQLite