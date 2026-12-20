#!/usr/bin/env python3
"""ASP 数据库访问层（SQLite）。"""
import sqlite3, os, json, threading

DB_PATH = "/workspace/asp/db/asp.sqlite"
_local = threading.local()

def connect(path=DB_PATH):
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db(path=DB_PATH):
    schema = open("/workspace/asp/db/schema.sql", encoding="utf-8").read()
    conn = sqlite3.connect(path)
    conn.executescript(schema)
    conn.commit()
    conn.close()
    return path

def get_conn():
    if not hasattr(_local, "conn"):
        _local.conn = connect()
    return _local.conn

# ---- 通用 ----
def upsert(conn, table, key_fields, data):
    """通用 upsert: key_fields 是唯一键列表。"""
    cols = list(data.keys())
    vals = [data[c] for c in cols]
    sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})"
    # SQLite ON CONFLICT 需要唯一索引；用 WHERE EXISTS 兜底
    where = " AND ".join(f"{k}=?" for k in key_fields)
    exists = conn.execute(f"SELECT 1 FROM {table} WHERE {where}", [data[k] for k in key_fields]).fetchone()
    if exists:
        set_cols = [c for c in cols if c not in key_fields]
        if set_cols:
            sql = f"UPDATE {table} SET " + ",".join(f"{c}=?" for c in set_cols) + f" WHERE {where}"
            vals = [data[c] for c in set_cols] + [data[k] for k in key_fields]
        else:
            return
    conn.execute(sql, vals)

def query(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]

def execute(conn, sql, params=()):
    conn.execute(sql, params)
    conn.commit()
