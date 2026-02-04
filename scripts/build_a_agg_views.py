import os
from pathlib import Path
import psycopg2

def sanitize_name(name):
    return (
        name.lower()
        .replace('&', 'and')
        .replace('-', '_')
        .replace(' ', '_')
        .replace('/', '_')
        .replace('.', '_')
        .replace('__', '_')
    )

DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "stock_data"
DB_USER = "stock_user"
DB_PASS = "stock_password"

BY_CATEGORY_DIR = Path(__file__).parent.parent / 'app/data/symbols/nasdaq/by_category'

def get_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )

def main():
    conn = get_connection()
    cur = conn.cursor()
    for a in BY_CATEGORY_DIR.iterdir():
        if not a.is_dir():
            continue
        main_cat = sanitize_name(a.name)
        subcats = []
        for a1 in a.iterdir():
            if not a1.is_dir():
                continue
            subcat = sanitize_name(a1.name)
            table_name = f"nasdaq_{main_cat}_{subcat}_agg3y"
            # Check if table exists
            cur.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = %s
                )
            """, (table_name,))
            if cur.fetchone()[0]:
                subcats.append((subcat, table_name))
        if not subcats:
            continue
        view_name = f"nasdaq_{main_cat}_agg3y"
        print(f"Creating view: {view_name}")
        union_sql = []
        for subcat, table_name in subcats:
            union_sql.append(f"SELECT *, '{subcat}' AS subcategory FROM {table_name}")
        view_sql = f"CREATE OR REPLACE VIEW {view_name} AS\n" + "\nUNION ALL\n".join(union_sql) + ";"
        cur.execute(view_sql)
        conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
