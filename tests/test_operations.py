"""Tests for migration operations."""
from pydbmigrate.operations.create_table import CreateTableOperation, CreateTableIfNotExists
from pydbmigrate.operations.add_column import AddColumnOperation
from pydbmigrate.operations.drop_column import DropColumnOperation
from pydbmigrate.operations.create_index import CreateIndexOperation, DropIndexOperation
from pydbmigrate.operations.alter_table import AlterTableOperation, RenameTableOperation
from pydbmigrate.operations.data_migration import DataMigrationOperation, BulkInsertOperation
from pydbmigrate.operations.sql_operation import RawSQLOperation, BatchSQLOperation
from pydbmigrate.operations.python_operation import PythonOperation


def test_create_table():
    op = CreateTableOperation("users", [
        {"name": "id", "type": "INTEGER", "primary_key": True},
        {"name": "name", "type": "TEXT", "nullable": False},
    ])
    sql = op.up_sql()
    assert "CREATE TABLE users" in sql
    assert "id INTEGER PRIMARY KEY" in sql
    assert "name TEXT NOT NULL" in sql
    assert "DROP TABLE users" in op.down_sql()


def test_create_table_if_not_exists():
    op = CreateTableIfNotExists("users", [
        {"name": "id", "type": "INTEGER", "primary_key": True},
    ])
    assert "IF NOT EXISTS" in op.up_sql()


def test_add_column():
    op = AddColumnOperation("users", "email", "TEXT", nullable=False, default="''")
    sql = op.up_sql()
    assert "ALTER TABLE users ADD COLUMN" in sql
    assert "NOT NULL" in sql


def test_drop_column():
    op = DropColumnOperation("users", "email")
    assert "DROP COLUMN email" in op.up_sql(dialect="postgres")


def test_create_index():
    op = CreateIndexOperation("users", ["email"], unique=True)
    assert "CREATE UNIQUE INDEX" in op.up_sql()
    assert "DROP INDEX" in op.down_sql()


def test_alter_table():
    op = AlterTableOperation("users", ["RENAME TO old_users"])
    assert "ALTER TABLE users RENAME TO" in op.up_sql()


def test_rename_table():
    op = RenameTableOperation("old", "new")
    assert "RENAME TO new" in op.up_sql()
    assert "RENAME TO old" in op.down_sql()


def test_raw_sql():
    op = RawSQLOperation("SELECT 1", "SELECT 2")
    assert op.up_sql() == "SELECT 1"
    assert op.down_sql() == "SELECT 2"


def test_batch_sql():
    op = BatchSQLOperation(["SELECT 1", "SELECT 2"])
    assert "SELECT 1" in op.up_sql()


def test_data_migration():
    op = DataMigrationOperation(
        "UPDATE users SET status='active'",
        "UPDATE users SET status=NULL",
    )
    assert op.up_sql() == "UPDATE users SET status='active'"
    assert op.down_sql() == "UPDATE users SET status=NULL"


def test_bulk_insert():
    op = BulkInsertOperation("users", [
        {"name": "Alice", "age": 30},
        {"name": "Bob", "age": 25},
    ])
    assert "INSERT INTO users" in op.up_sql()


def test_python_op():
    def up_fn():
        pass

    op = PythonOperation(up_fn=up_fn)
    assert "Python" in op.up_sql()


def test_create_index_drop():
    op = DropIndexOperation("idx_users_email")
    assert "DROP INDEX" in op.up_sql()


def test_add_column_with_default():
    op = AddColumnOperation("users", "age", "INTEGER", nullable=False, default=0)
    sql = op.up_sql()
    assert "NOT NULL" in sql
    assert "DEFAULT 0" in sql


def test_add_column_string_default():
    op = AddColumnOperation("users", "status", "TEXT", default="active")
    sql = op.up_sql()
    assert "DEFAULT 'active'" in sql


def test_add_column_mysql_after():
    op = AddColumnOperation("users", "age", "INTEGER", after="name")
    sql = op.up_sql(dialect="mysql")
    assert "AFTER name" in sql


def test_drop_column_postgres():
    op = DropColumnOperation("users", "email", "TEXT")
    sql = op.up_sql(dialect="postgres")
    assert "DROP COLUMN email" in sql


def test_drop_column_down():
    op = DropColumnOperation("users", "email", "TEXT")
    sql = op.down_sql()
    assert "ADD COLUMN" in sql


def test_create_index_with_using():
    op = CreateIndexOperation("users", ["data"], using="GIST")
    sql = op.up_sql()
    assert "USING GIST" in sql


def test_alter_table_multiple_actions():
    op = AlterTableOperation("users", [
        "ADD COLUMN age INTEGER",
        "DROP COLUMN temp",
    ])
    sql = op.up_sql()
    assert sql.count("ALTER TABLE users") == 2


def test_bulk_insert_empty():
    op = BulkInsertOperation("users", [])
    assert "empty" in op.up_sql()


def test_raw_sql_empty_down():
    op = RawSQLOperation("SELECT 1")
    assert op.down_sql() == ""


def test_python_operation_no_down():
    def up_fn(): pass
    op = PythonOperation(up_fn=up_fn)
    try:
        op.run_down()
        assert False
    except NotImplementedError:
        pass


def test_data_migration_empty():
    op = DataMigrationOperation("SELECT 1", "")
    assert op.up_sql() == "SELECT 1"


def test_rename_table():
    op = RenameTableOperation("old_name", "new_name")
    assert "RENAME TO new_name" in op.up_sql()
    assert "RENAME TO old_name" in op.down_sql()


def test_table_if_not_exists():
    op = CreateTableIfNotExists("users", [
        {"name": "id", "type": "INTEGER", "primary_key": True},
    ])
    sql = op.up_sql()
    assert "IF NOT EXISTS" in sql
