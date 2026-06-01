# 研习记录

本地优先的习题册复习记录工具，用来替代把答案写在备忘录里的方式。当前版本先把记录、复习、二刷、统计做顺；OCR、自动识别、自动备份和服务器部署留作后续扩展。

## 当前状态

- 本地电脑运行，前端访问 `http://127.0.0.1:5173`
- 后端接口运行在 `http://127.0.0.1:8000`
- 访问密码：`admin`
- 数据保存在本机 SQLite：`backend/data/study.sqlite`
- 数据库、虚拟环境、依赖缓存和构建产物已加入 `.gitignore`，不会提交到仓库

## 已完成功能

- 科目管理：新增、重命名、删除/隐藏科目
- 习题册管理：按科目新增、重命名、删除/隐藏习题册
- 小节记录：记录章节号和电子书起始页码，不录题干
- 选择题录入：支持题号范围、标准答案、错题速记
- 简答题录入：按题号生成题目，并逐题选择正确、错误、未做
- 二刷记录：更新题目结果时保留作答历史
- 复习筛选：曾经错过、最近一次错误、未做题目
- 小节统计：正确率、错误数、未做数、错误题编号
- 备份导入导出：JSON 完整备份
- 本地密码页：无账号体系，只用访问密码进入
- UI：基于真实背景图的 Liquid Glass / visionOS 风格玻璃界面

## 项目结构

```text
study-record-app/
  backend/
    app/
      main.py             FastAPI 接口
      repository.py       SQLite 数据访问
      exercise_logic.py   题号、答案、统计逻辑
    tests/                后端测试
    data/                 本地 SQLite 数据库，已忽略提交
  frontend/
    src/
      main.jsx            React 页面和交互逻辑
      styles.css          Liquid Glass 视觉样式
    public/assets/
      background.jpg      玻璃背景图
```

## 启动后端

第一次运行：

```bash
cd /Users/tsuki/python_study/study-record-app/backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

以后已有 `.venv` 时：

```bash
cd /Users/tsuki/python_study/study-record-app/backend
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

健康检查：

```bash
curl http://127.0.0.1:8000/api/health
```

返回 `{"status":"ok"}` 表示后端正常。

## 启动前端

第一次运行：

```bash
cd /Users/tsuki/python_study/study-record-app/frontend
npm install
npm run dev
```

以后依赖已安装时：

```bash
cd /Users/tsuki/python_study/study-record-app/frontend
npm run dev
```

打开：

```text
http://127.0.0.1:5173
```

只需要日常访问前端页面；前端会自动调用 `8000` 端口的后端接口。

## 验证

后端测试：

```bash
cd /Users/tsuki/python_study/study-record-app/backend
.venv/bin/python run_tests.py
```

前端构建：

```bash
cd /Users/tsuki/python_study/study-record-app/frontend
npm run build
```

## 备份与迁移

当前推荐使用页面里的“导出完整备份”生成 JSON 文件，再用“导入备份”恢复。这个 JSON 文件适合换电脑、离职前迁移或手动备份。

本地数据库文件在：

```text
/Users/tsuki/python_study/study-record-app/backend/data/study.sqlite
```

注意：这个数据库文件不会被 Git 提交。Git 仓库只保存程序代码，不保存你的学习数据。

## 后续方向

- PDF 复习讲义导出
- 更完整的逐题备注编辑
- 自动备份到本地目录或云盘
- OCR / 自动识别电子书题号和答案
- 服务器部署，改成无需本机启动即可访问
- 更正式的账号与权限体系
