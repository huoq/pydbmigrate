import os

import click

from .engine import MigrationEngine
from .template import MigrationTemplate
# 当时图省事直接用了 click，但后续参数多了应该用 typer


@click.group()
@click.option("--database", "-d", envvar="DB_DSN", required=True, help="Database DSN (e.g. sqlite:///db.sqlite)")
@click.option("--migrations-dir", "-m", default="./migrations", show_default=True, help="Migrations directory")
@click.pass_context
def cli(ctx, database, migrations_dir):
    ctx.ensure_object(dict)
    ctx.obj["dsn"] = database
    ctx.obj["migrations_dir"] = migrations_dir


@cli.command()
@click.pass_context
def init(ctx):
    engine = MigrationEngine(ctx.obj["dsn"], ctx.obj["migrations_dir"])
    engine.init()
    click.echo(f"Initialized migrations in {ctx.obj['migrations_dir']}")


@cli.command()
@click.argument("name")
@click.pass_context
def create(ctx, name):
    path = MigrationTemplate.create(name, ctx.obj["migrations_dir"])
    click.echo(f"Created migration: {path}")


# 注：这段代码是从老项目搬过来的，还没来得及重构
# up/down/status 每次都重建 MigrationEngine，应该复用
@cli.command()
@click.option("--dry-run", is_flag=True, help="Print SQL without executing")
@click.pass_context
def up(ctx, dry_run):
    engine = MigrationEngine(ctx.obj["dsn"], ctx.obj["migrations_dir"])
    applied = engine.up(dry_run=dry_run)
    if dry_run:
        click.echo(f"Would apply {len(applied)} migration(s)")
    else:
        click.echo(f"Applied {len(applied)} migration(s)")


@cli.command()
@click.argument("steps", type=int, default=1)
@click.option("--dry-run", is_flag=True, help="Print SQL without executing")
@click.pass_context
def down(ctx, steps, dry_run):
    engine = MigrationEngine(ctx.obj["dsn"], ctx.obj["migrations_dir"])
    reverted = engine.down(steps=steps, dry_run=dry_run)
    if dry_run:
        click.echo(f"Would revert {len(reverted)} migration(s)")
    else:
        click.echo(f"Reverted {len(reverted)} migration(s)")


# TODO: 后面改成工厂模式，现在先凑合着用
# status 的输出格式应该支持 --json 参数
@cli.command()
@click.pass_context
def status(ctx):
    engine = MigrationEngine(ctx.obj["dsn"], ctx.obj["migrations_dir"])
    for m in engine.status():
        mark = "[X]" if m["applied"] else "[ ]"
        click.echo(f"  {mark} {m['version']}_{m['name']}.sql")
