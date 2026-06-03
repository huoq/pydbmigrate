# pydbmigrate

轻量级、多数据库支持的 Python 数据库迁移管理工具。CLI + Python API 双模式驱动，无需复杂配置。

## 安装

```bash
pip install pydbmigrate
```

可选驱动：psycopg2（PostgreSQL）、mysql-connector-python（MySQL）、pyodbc（SQL Server）

## 快速开始

### 初始化

```bash
pydbmigrate -d sqlite:///dev.db init
pydbmigrate -d postgresql://user:pass@localhost/db init
```

创建 `./migrations/` 目录和追踪表 `_migrations`。

### 创建迁移

```bash
pydbmigrate create add_users_table
```

生成 `migrations/20250101000000_add_users_table.sql`：

```sql
-- UP
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- DOWN
DROP TABLE users;
```

### 执行迁移

```bash
pydbmigrate -d sqlite:///dev.db up            # 应用全部
pydbmigrate -d sqlite:///dev.db up --dry-run   # 预览
pydbmigrate -d sqlite:///dev.db down 2         # 回滚 2 步
pydbmigrate -d sqlite:///dev.db status         # 查看状态
```

### Engine API

```python
from pydbmigrate.engine import MigrationEngine

engine = MigrationEngine("sqlite:///dev.db", "./migrations")
engine.init()
engine.up()
engine.down(2)
engine.status()
```

## CLI

| 命令 | 功能 |
|------|------|
| `init` | 初始化迁移目录和追踪表 |
| `create <name>` | 生成时间戳迁移文件 |
| `up` | 应用所有待迁移（`--dry-run` 预览） |
| `down <steps>` | 回滚 N 步（`--dry-run` 预览） |
| `status` | 显示迁移状态 |

全局选项：`-d / --database`（DSN），`-m / --migrations-dir`（默认 `./migrations`），支持 `DB_DSN` 环境变量。

## 数据库支持

| 数据库 | 驱动 | DSN 示例 |
|--------|------|----------|
| SQLite | 内置 | `sqlite:///path/to/db.sqlite` |
| PostgreSQL | psycopg2 | `postgresql://user:pass@host/db` |
| MySQL | mysql-connector | `mysql://user:pass@host/db` |
| SQL Server | pyodbc | `mssql://user:pass@host/db` |

## License

MIT
