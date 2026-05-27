# 研习记录

本地优先的习题册记录工具。第一版目标是跑通科目、习题册、小节、选择题/简答题记录和小节统计。

## 架构

- `backend/`: Python FastAPI + SQLite
- `frontend/`: React + Vite
- `frontend/public/assets/background.jpg`: 毛玻璃背景图

## 启动后端

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端地址通常是 `http://127.0.0.1:5173`。

## 验证

```bash
cd backend
.venv/bin/python run_tests.py

cd ../frontend
npm run build
```
