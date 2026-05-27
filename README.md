# 古籍整理平台

基于 FastAPI + Vue3 + Neo4j 构建的古籍数字化整理平台，支持 OCR 识别、文字校对、版本比对、知识图谱构建等功能。

## 功能特性

### 后端模块
- **OCR 识别模块**: 支持古籍扫描件文字提取，集成 Tesseract-OCR
- **文字校对模块**: 提供智能校对建议，支持异体字识别（300+ 常见异体字映射）
- **版本比对模块**: 支持多朝代版本逐字比对和文本比对
- **图谱构建模块**: 基于 Neo4j 图数据库构建古籍知识图谱
- **文件存储模块**: 支持扫描件上传、数字化文档导出
- **用户认证**: JWT 令牌认证，权限管理

### 前端功能
- **古籍预览**: 扫描件预览，支持缩放操作
- **文字编辑**: OCR 结果校对，实时保存
- **多版本比对**: 内嵌/并排视图，差异高亮显示
- **注释管理**: 选中文字添加注释，支持多种注释类型
- **知识图谱**: ECharts 力导向图可视化，实体关系展示
- **异体字查询**: 内置异体字字典，快速查询

## 技术栈

### 后端
- **框架**: FastAPI 0.104.1
- **数据库**: PostgreSQL 15 + SQLAlchemy 2.0
- **图数据库**: Neo4j 5.x
- **OCR 引擎**: Tesseract-OCR + pytesseract
- **文本比对**: diff-match-patch
- **认证**: JWT (python-jose)

### 前端
- **框架**: Vue 3.4 + Vite 5.0
- **UI 组件**: Element Plus 2.4
- **状态管理**: Pinia 2.1
- **路由**: Vue Router 4.2
- **图表**: ECharts 5.4
- **HTTP 客户端**: Axios 1.6

## 快速开始

### 环境要求
- Python 3.9+
- Node.js 16+
- PostgreSQL 13+
- Neo4j 5.x (可选，用于图谱功能)
- Tesseract-OCR (可选，用于 OCR 功能)

### 1. 数据库配置

创建 PostgreSQL 数据库:
```sql
CREATE DATABASE ancient_books;
CREATE USER user WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE ancient_books TO user;
```

### 2. 后端启动

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

后端服务地址: http://localhost:8000
API 文档: http://localhost:8000/docs

### 3. 前端启动

```bash
cd frontend
npm install
npm run dev
```

前端地址: http://localhost:5173

### 一键启动（Windows）

双击 `start_backend.bat` 启动后端
双击 `start_frontend.bat` 启动前端

## 项目结构

```
project27/m43/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── api/               # API 路由
│   │   ├── core/              # 核心配置
│   │   ├── db/                # 数据库连接
│   │   ├── models/            # 数据模型
│   │   ├── schemas/           # Pydantic 模式
│   │   └── services/          # 业务逻辑
│   ├── main.py                # 应用入口
│   ├── requirements.txt       # 依赖列表
│   └── .env                   # 环境变量
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── api/               # API 封装
│   │   ├── components/        # 公共组件
│   │   ├── router/            # 路由配置
│   │   ├── store/             # 状态管理
│   │   ├── styles/            # 全局样式
│   │   ├── views/             # 页面视图
│   │   ├── App.vue            # 根组件
│   │   └── main.js            # 入口文件
│   ├── package.json           # 依赖配置
│   └── vite.config.js         # Vite 配置
├── start_backend.bat          # 后端启动脚本
└── start_frontend.bat         # 前端启动脚本
```

## API 接口

### 认证接口
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/me` - 获取当前用户

### 古籍管理
- `GET /api/books` - 获取古籍列表
- `POST /api/books` - 创建古籍
- `GET /api/books/{id}` - 获取古籍详情
- `PUT /api/books/{id}` - 更新古籍
- `DELETE /api/books/{id}` - 删除古籍

### 版本管理
- `GET /api/books/{bookId}/versions` - 获取版本列表
- `POST /api/books/{bookId}/versions` - 创建版本
- `GET /api/books/versions/{versionId}` - 获取版本详情
- `GET /api/books/versions/{versionId}/pages` - 获取页面列表

### OCR 识别
- `POST /api/ocr/recognize` - OCR 文字识别
- `POST /api/ocr/proofread` - 文字校对
- `GET /api/ocr/variant/{char}` - 异体字查询

### 版本比对
- `POST /api/comparison/compare` - 版本比对
- `POST /api/comparison/compare-chars` - 逐字比对

### 知识图谱
- `GET /api/graph/entities` - 获取实体列表
- `POST /api/graph/entities` - 创建实体
- `GET /api/graph/relations` - 获取关系列表
- `POST /api/graph/relations` - 创建关系
- `POST /api/graph/build` - 从文本构建图谱
- `GET /api/graph/query` - 图谱查询

### 文件存储
- `POST /api/storage/upload` - 上传文件
- `POST /api/storage/upload/batch` - 批量上传
- `GET /api/storage/download/{path}` - 下载文件
- `GET /api/storage/list` - 文件列表
- `DELETE /api/storage/{path}` - 删除文件
- `POST /api/storage/export/text/{versionId}` - 导出文本

### 注释管理
- `GET /api/annotations` - 获取注释列表
- `POST /api/annotations` - 创建注释
- `GET /api/annotations/{id}` - 获取注释详情
- `PUT /api/annotations/{id}` - 更新注释
- `DELETE /api/annotations/{id}` - 删除注释

## 使用说明

### 1. 注册登录
访问 http://localhost:5173/register 注册账号，然后登录系统。

### 2. 创建古籍
点击"古籍管理" → "新建古籍"，填写古籍基本信息。

### 3. 上传版本
在古籍详情页创建版本，上传扫描件图片。

### 4. OCR 识别
进入文字编辑器，点击"OCR 识别"提取扫描件文字。

### 5. 文字校对
使用"校对建议"功能获取智能校对建议，手动修正识别错误。

### 6. 版本比对
在"版本比对"页面选择两个版本，进行逐字或文本比对。

### 7. 知识图谱
在"知识图谱"页面查看和管理实体关系，或从文本自动构建图谱。

### 8. 导出文档
在古籍详情页点击"导出文本"，下载整理后的数字化文档。

## 配置说明

### 后端配置 (backend/.env)
```env
DATABASE_URL=postgresql://user:password@localhost:5432/ancient_books
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
STORAGE_PATH=./storage
UPLOAD_PATH=./uploads
```

### 前端配置 (frontend/vite.config.js)
代理配置已默认指向后端 http://localhost:8000，如需修改请调整 `server.proxy`。

## 注意事项

1. **数据库连接**: 首次启动前请确保 PostgreSQL 服务已启动并创建好数据库
2. **Neo4j 可选**: 知识图谱功能需要 Neo4j 支持，未安装时图谱相关接口会返回错误
3. **Tesseract 可选**: OCR 功能需要安装 Tesseract-OCR 并配置中文语言包，未安装时使用模拟识别
4. **文件存储**: 上传的文件保存在 `backend/uploads` 目录，导出文件保存在 `backend/storage` 目录
5. **生产部署**: 生产环境请修改 `SECRET_KEY`，配置 HTTPS，并使用专业的 WSGI/ASGI 服务器

## 许可证

MIT License
