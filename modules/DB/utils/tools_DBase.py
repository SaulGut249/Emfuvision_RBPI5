
from __future__ import annotations
from typing import Iterable, List, Tuple, Dict, Any
from dotenv import load_dotenv
import os, time, urllib.parse



# Load environment variables from .env
load_dotenv()

def _env(name: str, default: str | None = None) -> str | None:
    v = os.getenv(name)
    return v if v is not None and v != "" else default

def _dsn_from_env() -> Tuple[str | None, dict]:
    
    # If a DSN string is provided, use it.
    dsn = _env("SUPABASE_DB_URL") or _env("DATABASE_URL")
    if dsn: # Ensure sslmode
        url = urllib.parse.urlparse(dsn)
        qs = urllib.parse.parse_qs(url.query)
        if "sslmode" not in {k.lower() for k in qs.keys()}:
            sep = "&" if url.query else ""
            dsn = dsn + f"{sep}sslmode=require"
        return dsn, {}
    
    # Or assemble kwargs from PG* envs (or lowercase fallbacks).
    host = _env("PGHOST") or _env("HOST")
    port = _env("PGPORT") or _env("PORT") or "5432"
    user = _env("PGUSER") or _env("USER")
    password = _env("PGPASSWORD") or _env("PASSWORD")
    dbname = _env("PGDATABASE") or _env("DATABASE")
    sslmode = _env("PGSSLMODE") or _env("SSLMODE") or "require"
    kwargs = {}
    if host: kwargs["host"] = host
    if port: kwargs["port"] = port
    if user: kwargs["user"] = user
    if password: kwargs["password"] = password
    if dbname: kwargs["dbname"] = dbname
    if sslmode: kwargs["sslmode"] = sslmode
    return None, kwargs

'''
class DBManagerPG:
    def __init__(self):
        dsn, kw = _dsn_from_env()
        if dsn:
            self.conn = psycopg2.connect(dsn)
        else:
            self.conn = psycopg2.connect(**kw)
        # autocommit false; use context managers to commit.
        with self.conn, self.conn.cursor() as cur:
            # frames
            cur.execute("""
                CREATE TABLE IF NOT EXISTS frames (
                    id       BIGSERIAL PRIMARY KEY,
                    ts       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    width    INTEGER,
                    height   INTEGER,
                    nDet     INTEGER
                );
            """)
            # detections
            cur.execute("""
                CREATE TABLE IF NOT EXISTS detections (
                    id        BIGSERIAL PRIMARY KEY,
                    frame_id  BIGINT REFERENCES frames(id) ON DELETE CASCADE,
                    cls_id    INTEGER,
                    cls_name  TEXT,
                    conf      DOUBLE PRECISION,
                    x1        INTEGER,
                    y1        INTEGER,
                    x2        INTEGER,
                    y2        INTEGER
                );
            """)


    def insert_packet(self, item: Packet) -> int:
        """Inserta 1 frame + N detecciones y devuelve frame_id."""
        h, w = item["size"]
        nDet = item["nDet"]
        dets = item["dets"]
        with self.conn, self.conn.cursor() as cur:
            # frames
            cur.execute(
                "INSERT INTO frames (width, height, nDet) VALUES (%s, %s, %s) RETURNING id",
                (w, h, nDet)
            )
            frame_id = cur.fetchone()[0]
            # detections (bulk)
            if dets:
                rows = []
                for d in dets:
                    x1, y1, x2, y2 = d["bbox"]
                    rows.append((
                        frame_id,
                        int(d.get("cls_id", -1)),
                        str(d.get("cls", "")),
                        float(d.get("conf", 0.0)),
                        int(x1), int(y1), int(x2), int(y2),
                    ))
                psycopg2.extras.execute_values(
                    cur,
                    """
                    INSERT INTO detections
                    (frame_id, cls_id, cls_name, conf, x1, y1, x2, y2)
                    VALUES %s
                    """,
                    rows
                )
        return frame_id

    def close(self):
        self.conn.close()

def send_batch(self, frames_rows: list[dict], det_rows: list[dict]) -> tuple[int, int]:
    """Inserta lotes ya normalizados (como los que produce DBaseWorker._packet_to_rows).
    Espera que frames_rows contenga: id (uuid string), device_id, ts (ISO string), width, height, nDet.
    det_rows: id (uuid string), frame_id (uuid), cls_id, cls_name, conf, x1,y1,x2,y2.
    """
    with self.conn, self.conn.cursor() as cur:
        if frames_rows:
            # Ensure table has matching columns. If tu esquema usa bigserial, adapta mapeo.
            cols = ("id","device_id","ts","width","height","nDet")
            vals = [tuple(fr.get(c) for c in cols) for fr in frames_rows]
            psycopg2.extras.execute_values(
                cur,
                """insert into frames (id, device_id, ts, width, height, nDet)
                    values %s
                    on conflict (id) do update set
                        device_id = EXCLUDED.device_id,
                        ts        = EXCLUDED.ts,
                        width     = EXCLUDED.width,
                        height    = EXCLUDED.height,
                        nDet      = EXCLUDED.nDet
                """,
                vals
            )
        if det_rows:
            cols = ("id","frame_id","cls_id","cls_name","conf","x1","y1","x2","y2")
            vals = [tuple(dr.get(c) for c in cols) for dr in det_rows]
            psycopg2.extras.execute_values(
                cur,
                """insert into detections
                    (id, frame_id, cls_id, cls_name, conf, x1, y1, x2, y2)
                    values %s
                    on conflict (id) do update set
                        frame_id = EXCLUDED.frame_id,
                        cls_id   = EXCLUDED.cls_id,
                        cls_name = EXCLUDED.cls_name,
                        conf     = EXCLUDED.conf,
                        x1       = EXCLUDED.x1,
                        y1       = EXCLUDED.y1,
                        x2       = EXCLUDED.x2,
                        y2       = EXCLUDED.y2
                """,
                vals
            )
    return (len(frames_rows), len(det_rows))
'''