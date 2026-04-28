# Meme Pet Battle — 后端 API

基于 **FastAPI** 的表情包鉴定服务：接收图片上传，保存到本地后调用视觉模型（或模拟数据）返回战斗属性 JSON，并将结果写入数据库。

## 功能

- `POST /api/v1/identify`：multipart 上传图片字段名 **`file`**
- 文件保存目录：`uploads/`（相对项目根目录）
- 返回字段：`name`、`attack`、`defense`、`speed`、`hp`、`skill`、`rarity`、`emotion`
- 默认 **mock** 模式随机生成属性；可切换 **OpenAI 兼容接口** 或 **阿里云 DashScope（通义千问 VL）**

## 项目结构

```
backend/
├── app/
│   ├── main.py                 # FastAPI 应用入口
│   ├── core/
│   │   ├── config.py           # 环境变量 / 配置
│   │   └── database.py         # SQLAlchemy 引擎与 Session
│   ├── api/v1/
│   │   ├── identify.py         # /identify 路由
│   │   └── __init__.py         # 聚合 v1 路由
│   ├── models/
│   │   └── meme_identification.py  # ORM：鉴定记录
│   ├── schemas/
│   │   └── identify.py         # Pydantic 响应模型
│   └── services/
│       ├── storage.py          # 保存上传文件
│       └── vision_service.py   # 视觉鉴定（mock / API）
├── uploads/                    # 运行时上传目录（git 忽略内容，保留 .gitkeep）
├── data/                       # SQLite 默认路径（启动时创建）
├── requirements.txt
├── .env.example
└── README.md
```

## 快速开始

### 1. 创建虚拟环境并安装依赖

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux / macOS

pip install -r requirements.txt
```

### 2. 配置（可选）

复制 `.env.example` 为 `.env`，按需填写 API Key。

不配置时，`VISION_PROVIDER` 默认为 `mock`，无需联网密钥即可开发调试。

推荐最小配置（DashScope）：

```env
VISION_PROVIDER=dashscope
DASHSCOPE_API_KEY=你的密钥
MEME_STYLE=MILD
```

可选 OpenAI 配置：

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_VISION_MODEL=gpt-4o-mini
```

### 3. 启动服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

浏览器打开：<http://127.0.0.1:8000/docs> 查看 Swagger。

说明：`--host 0.0.0.0` 表示服务监听所有网卡地址，浏览器请访问 `127.0.0.1` 或 `localhost`，不要直接访问 `0.0.0.0`。

### 4. 调用示例

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/identify" ^
  -H "accept: application/json" ^
  -F "file=@C:/path/to/meme.png"
```

成功时返回示例：

```json
{
  "name": "愤怒的狗头",
  "attack": 72,
  "defense": 45,
  "speed": 88,
  "hp": 60,
  "skill": "会心一击",
  "rarity": "稀有",
  "emotion": "愤怒"
}
```

## 视觉模型配置说明

| `VISION_PROVIDER` | 说明 |
|-------------------|------|
| `mock` | 不调用外部 API，随机生成属性（默认） |
| `openai` | 使用 `OPENAI_*` 调用 OpenAI 兼容 Chat Completions（如 `gpt-4o-mini`） |
| `dashscope` | 使用 `DASHSCOPE_API_KEY`，请求阿里云兼容模式接口（当前实现固定模型 `qwen-vl-plus`） |

可选风格参数：

- `MEME_STYLE=MILD`：轻梗风格，偏稳健、可读。
- `MEME_STYLE=MEME_EXTREME`：夸张抽象、贴近网络热梗，节目效果更强。

兜底行为（当前实现）：

- `dashscope` 分支调用失败、返回非预期 JSON、或缺少 `DASHSCOPE_API_KEY` 时，会回退为固定默认属性：`普通表情包 / 50`。
- `openai` 分支调用失败时，回退为随机 mock 结果。
- 原始模型文本（或错误信息）会写入数据库字段 `raw_model_response`（若适用）。

日志判定建议：

- 看到 `DashScope parse success: using model result`：本次结果来自真实模型。
- 看到 `DashScope fallback...`：本次结果来自兜底逻辑。

## 数据库

默认 **SQLite**：`./data/app.db`。启动时在 `app.main` 的 `startup` 中执行 `create_all` 创建表。

换用 PostgreSQL 等时，修改 `DATABASE_URL` 并安装对应驱动（如 `psycopg[binary]`）。

## 健康检查

`GET /health` 返回 `{"status":"ok"}`。

## 许可证

按你的仓库策略自行补充。
