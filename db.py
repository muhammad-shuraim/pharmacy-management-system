import sqlite3
from datetime import date

DB_NAME = "pharmacy.db"


def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = connect()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS medicines (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        name           TEXT    NOT NULL,
        category       TEXT    NOT NULL,
        price          REAL    NOT NULL,
        stock          INTEGER NOT NULL,
        expiry         TEXT    NOT NULL,
        purchase_price REAL    DEFAULT 0
    )""")
    # Add purchase_price column if upgrading from old db
    try:
        c.execute("ALTER TABLE medicines ADD COLUMN purchase_price REAL DEFAULT 0")
    except Exception:
        pass  # column already exists

    c.execute("""CREATE TABLE IF NOT EXISTS bills (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        bill_date     TEXT    NOT NULL,
        bill_time     TEXT    NOT NULL,
        customer_name TEXT    DEFAULT 'Walk-in',
        grand_total   REAL    NOT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS bill_items (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        bill_id        INTEGER NOT NULL,
        medicine_id    INTEGER NOT NULL,
        medicine       TEXT    NOT NULL,
        qty            INTEGER NOT NULL,
        unit_price     REAL    NOT NULL,
        discount       REAL    DEFAULT 0,
        total          REAL    NOT NULL,
        purchase_price REAL    DEFAULT 0,
        profit         REAL    DEFAULT 0,
        FOREIGN KEY (bill_id) REFERENCES bills(id)
    )""")
    try:
        c.execute("ALTER TABLE bill_items ADD COLUMN purchase_price REAL DEFAULT 0")
        c.execute("ALTER TABLE bill_items ADD COLUMN profit REAL DEFAULT 0")
    except Exception:
        pass

    c.execute("""CREATE TABLE IF NOT EXISTS suppliers (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT NOT NULL,
        company TEXT NOT NULL,
        phone   TEXT NOT NULL,
        email   TEXT DEFAULT '',
        address TEXT DEFAULT '',
        notes   TEXT DEFAULT ''
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS supplier_payments (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_id  INTEGER NOT NULL,
        amount       REAL    NOT NULL,
        payment_date TEXT    NOT NULL,
        method       TEXT    DEFAULT 'Cash',
        description  TEXT    DEFAULT '',
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS daily_stats (
        stat_date   TEXT PRIMARY KEY,
        total_meds  INTEGER DEFAULT 0,
        low_stock   INTEGER DEFAULT 0,
        expired     INTEGER DEFAULT 0
    )""")

    conn.commit()
    conn.close()


# ── Daily Stats Snapshot ───────────────────────────────────────────

def record_daily_snapshot():
    """Call once per day on startup to record today's medicine counts."""
    from datetime import date as _date
    today = _date.today().isoformat()
    conn  = connect()
    c     = conn.cursor()
    # Only record once per day
    exists = c.execute("SELECT 1 FROM daily_stats WHERE stat_date=?",
                       (today,)).fetchone()
    if not exists:
        c.execute("SELECT COUNT(*) FROM medicines").fetchone()
        total   = c.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
        low     = c.execute("SELECT COUNT(*) FROM medicines WHERE stock<=10").fetchone()[0]
        exp     = c.execute("SELECT COUNT(*) FROM medicines WHERE expiry<?",
                            (today,)).fetchone()[0]
        c.execute("INSERT INTO daily_stats(stat_date,total_meds,low_stock,expired) VALUES(?,?,?,?)",
                  (today, total, low, exp))
        conn.commit()
    conn.close()


def get_daily_stats_range(days=7):
    """Return last N days of daily_stats. Fills missing days with nearest value."""
    from datetime import date as _date, timedelta
    today  = _date.today()
    conn   = connect()
    rows   = {}
    for r in conn.execute(
        "SELECT stat_date, total_meds, low_stock, expired FROM daily_stats "
        "WHERE stat_date >= ? ORDER BY stat_date",
        ((today - timedelta(days=days-1)).isoformat(),)):
        rows[r[0]] = tuple(r)
    conn.close()

    result = []
    prev   = None
    for i in range(days-1, -1, -1):
        d    = (today - timedelta(days=i)).isoformat()
        label = (_date.today() - timedelta(days=i)).strftime("%a\n%d")
        if d in rows:
            result.append((d, label, rows[d][1], rows[d][2], rows[d][3]))
            prev = rows[d]
        elif prev:
            result.append((d, label, prev[1], prev[2], prev[3]))
        else:
            result.append((d, label, 0, 0, 0))
    return result   # list of (date, label, total, low_stock, expired)


# ── Medicines ──────────────────────────────────────────────────────

def add_medicine(name, category, price, stock, expiry, purchase_price=0):
    conn = connect()
    conn.execute(
        "INSERT INTO medicines(name,category,price,stock,expiry,purchase_price) VALUES(?,?,?,?,?,?)",
        (name, category, float(price), int(stock), expiry, float(purchase_price)))
    conn.commit(); conn.close()


def get_medicines():
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT id,name,category,price,stock,expiry,purchase_price FROM medicines ORDER BY name")]
    conn.close(); return rows


def get_low_stock(threshold=10):
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT id,name,category,price,stock,expiry,purchase_price FROM medicines WHERE stock<=? ORDER BY stock",
        (threshold,))]
    conn.close(); return rows


def get_expired():
    today = date.today().isoformat()
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT id,name,category,price,stock,expiry,purchase_price FROM medicines WHERE expiry<=? ORDER BY expiry",
        (today,))]
    conn.close(); return rows


def get_stats():
    today = date.today().isoformat()
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM medicines");                              total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM medicines WHERE stock<=10");              low   = c.fetchone()[0]
    c.execute("SELECT COALESCE(SUM(price*stock),0) FROM medicines");         val   = round(c.fetchone()[0], 2)
    c.execute("SELECT COUNT(DISTINCT category) FROM medicines");              cats  = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM medicines WHERE expiry<=?", (today,));   exp   = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM bills WHERE bill_date=?",  (today,));    bills_today = c.fetchone()[0]
    c.execute("SELECT COALESCE(SUM(grand_total),0) FROM bills WHERE bill_date=?", (today,)); sales_today = round(c.fetchone()[0], 2)
    conn.close()
    return {"total": total, "low_stock": low, "inventory_value": val,
            "categories": cats, "expired": exp,
            "bills_today": bills_today, "sales_today": sales_today}


def delete_medicine(mid):
    conn = connect()
    conn.execute("DELETE FROM medicines WHERE id=?", (mid,))
    conn.commit(); conn.close()


def update_medicine(mid, name, category, price, stock, expiry, purchase_price=0):
    conn = connect()
    conn.execute(
        "UPDATE medicines SET name=?,category=?,price=?,stock=?,expiry=?,purchase_price=? WHERE id=?",
        (name, category, float(price), int(stock), expiry, float(purchase_price), mid))
    conn.commit(); conn.close()


def update_stock(mid, new_stock):
    conn = connect()
    conn.execute("UPDATE medicines SET stock=? WHERE id=?", (int(new_stock), mid))
    conn.commit(); conn.close()


def search_medicine(query):
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT id,name,category,price,stock,expiry,purchase_price FROM medicines WHERE name LIKE ? OR category LIKE ? ORDER BY name",
        (f"%{query}%", f"%{query}%"))]
    conn.close(); return rows


def get_medicine_by_name(name):
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT id,name,category,price,stock,expiry,purchase_price FROM medicines WHERE LOWER(name)=LOWER(?)", (name,))
    row = c.fetchone(); conn.close()
    return tuple(row) if row else None


def get_medicine_by_id(mid):
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT id,name,category,price,stock,expiry,purchase_price FROM medicines WHERE id=?", (mid,))
    row = c.fetchone(); conn.close()
    return tuple(row) if row else None


# ── Bills ──────────────────────────────────────────────────────────

def save_bill(customer_name, grand_total, items):
    """
    items = list of dicts:
      {id, name, qty, unit_price, discount, total}
    Returns the new bill_id.
    """
    from datetime import datetime
    now  = datetime.now()
    d    = now.strftime("%Y-%m-%d")
    t    = now.strftime("%H:%M:%S")
    conn = connect()
    cur  = conn.cursor()
    cur.execute(
        "INSERT INTO bills(bill_date,bill_time,customer_name,grand_total) VALUES(?,?,?,?)",
        (d, t, customer_name or "Walk-in", round(grand_total, 2)))
    bill_id = cur.lastrowid
    for it in items:
        profit = round((it["unit_price"] - it.get("purchase_price",0)) * it["qty"] * (1 - it.get("discount",0)/100), 2)
        cur.execute(
            "INSERT INTO bill_items(bill_id,medicine_id,medicine,qty,unit_price,discount,total,purchase_price,profit) VALUES(?,?,?,?,?,?,?,?,?)",
            (bill_id, it["id"], it["name"], it["qty"],
             it["unit_price"], it.get("discount", 0), round(it["total"], 2),
             it.get("purchase_price", 0), profit))
    conn.commit(); conn.close()
    return bill_id


def get_bills(filter_date=None):
    """Return bills newest-first. If filter_date given (YYYY-MM-DD) filter by date."""
    conn = connect()
    if filter_date:
        rows = [tuple(r) for r in conn.execute(
            "SELECT id,bill_date,bill_time,customer_name,grand_total FROM bills WHERE bill_date=? ORDER BY id DESC",
            (filter_date,))]
    else:
        rows = [tuple(r) for r in conn.execute(
            "SELECT id,bill_date,bill_time,customer_name,grand_total FROM bills ORDER BY id DESC LIMIT 200")]
    conn.close(); return rows


def get_bill_items(bill_id):
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT medicine,qty,unit_price,discount,total FROM bill_items WHERE bill_id=? ORDER BY id",
        (bill_id,))]
    conn.close(); return rows


# ── Suppliers ──────────────────────────────────────────────────────

def add_supplier(name, company, phone, email="", address="", notes=""):
    conn = connect()
    conn.execute(
        "INSERT INTO suppliers(name,company,phone,email,address,notes) VALUES(?,?,?,?,?,?)",
        (name, company, phone, email, address, notes))
    conn.commit(); conn.close()


def get_suppliers():
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT id,name,company,phone,email,address,notes FROM suppliers ORDER BY name")]
    conn.close(); return rows


def get_supplier_by_id(sid):
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT id,name,company,phone,email,address,notes FROM suppliers WHERE id=?", (sid,))
    row = c.fetchone(); conn.close()
    return tuple(row) if row else None


def update_supplier(sid, name, company, phone, email, address, notes):
    conn = connect()
    conn.execute(
        "UPDATE suppliers SET name=?,company=?,phone=?,email=?,address=?,notes=? WHERE id=?",
        (name, company, phone, email, address, notes, sid))
    conn.commit(); conn.close()


def delete_supplier(sid):
    conn = connect()
    conn.execute("DELETE FROM suppliers WHERE id=?", (sid,))
    conn.execute("DELETE FROM supplier_payments WHERE supplier_id=?", (sid,))
    conn.commit(); conn.close()


# ── Payments ───────────────────────────────────────────────────────

def add_payment(supplier_id, amount, payment_date, method, description=""):
    conn = connect()
    conn.execute(
        "INSERT INTO supplier_payments(supplier_id,amount,payment_date,method,description) VALUES(?,?,?,?,?)",
        (supplier_id, float(amount), payment_date, method, description))
    conn.commit(); conn.close()


def get_payments(supplier_id):
    conn = connect()
    rows = [tuple(r) for r in conn.execute(
        "SELECT id,amount,payment_date,method,description FROM supplier_payments WHERE supplier_id=? ORDER BY payment_date DESC",
        (supplier_id,))]
    conn.close(); return rows


def get_all_payments():
    conn = connect()
    rows = [tuple(r) for r in conn.execute("""
        SELECT p.id, s.name, s.company, p.amount, p.payment_date, p.method, p.description
        FROM supplier_payments p JOIN suppliers s ON s.id=p.supplier_id
        ORDER BY p.payment_date DESC""")]
    conn.close(); return rows


def delete_payment(pid):
    conn = connect()
    conn.execute("DELETE FROM supplier_payments WHERE id=?", (pid,))
    conn.commit(); conn.close()


def get_supplier_total_paid(supplier_id):
    conn = connect()
    c = conn.cursor()
    c.execute("SELECT COALESCE(SUM(amount),0) FROM supplier_payments WHERE supplier_id=?", (supplier_id,))
    total = c.fetchone()[0]; conn.close()
    return round(total, 2)

# ── Summary Queries ────────────────────────────────────────────────────

def get_summary_data(from_date, to_date):
    """
    Returns summary data between two dates (inclusive).
    from_date, to_date: strings 'YYYY-MM-DD'
    """
    conn = connect()
    c    = conn.cursor()

    # Total sales + bills
    c.execute("""
        SELECT COUNT(*), COALESCE(SUM(grand_total),0)
        FROM bills WHERE bill_date BETWEEN ? AND ?
    """, (from_date, to_date))
    bill_count, total_sales = c.fetchone()

    # Total medicines sold
    c.execute("""
        SELECT COALESCE(SUM(bi.qty),0)
        FROM bill_items bi
        JOIN bills b ON b.id = bi.bill_id
        WHERE b.bill_date BETWEEN ? AND ?
    """, (from_date, to_date))
    units_sold = c.fetchone()[0]

    # Top 10 medicines
    c.execute("""
        SELECT bi.medicine, SUM(bi.qty) as total_qty,
               SUM(bi.total) as total_revenue
        FROM bill_items bi
        JOIN bills b ON b.id = bi.bill_id
        WHERE b.bill_date BETWEEN ? AND ?
        GROUP BY bi.medicine
        ORDER BY total_qty DESC
        LIMIT 10
    """, (from_date, to_date))
    top_medicines = c.fetchall()

    # Daily breakdown (for charts)
    c.execute("""
        SELECT bill_date,
               COUNT(*) as bills,
               COALESCE(SUM(grand_total),0) as sales
        FROM bills
        WHERE bill_date BETWEEN ? AND ?
        GROUP BY bill_date
        ORDER BY bill_date
    """, (from_date, to_date))
    daily_breakdown = c.fetchall()

    # Low stock count
    c.execute("SELECT COUNT(*) FROM medicines WHERE stock<=10")
    low_stock = c.fetchone()[0]

    # Expired count
    from datetime import date as _date
    today = _date.today().isoformat()
    c.execute("SELECT COUNT(*) FROM medicines WHERE expiry<?", (today,))
    expired = c.fetchone()[0]

    conn.close()
    return {
        "bill_count":      int(bill_count),
        "total_sales":     round(float(total_sales), 2),
        "units_sold":      int(units_sold),
        "top_medicines":   [tuple(r) for r in top_medicines],
        "daily_breakdown": [tuple(r) for r in daily_breakdown],
        "low_stock":       int(low_stock),
        "expired":         int(expired),
    }


def get_period_comparison(cur_from, cur_to, prev_from, prev_to):
    """Compare current period sales vs previous period."""
    conn = connect()
    c    = conn.cursor()
    c.execute("SELECT COALESCE(SUM(grand_total),0) FROM bills WHERE bill_date BETWEEN ? AND ?",
              (cur_from,  cur_to))
    current  = round(float(c.fetchone()[0]), 2)
    c.execute("SELECT COALESCE(SUM(grand_total),0) FROM bills WHERE bill_date BETWEEN ? AND ?",
              (prev_from, prev_to))
    previous = round(float(c.fetchone()[0]), 2)
    conn.close()
    diff    = round(current - previous, 2)
    pct     = round((diff / previous * 100), 1) if previous > 0 else 0.0
    return current, previous, diff, pct


# ── Profit & Inventory Functions ──────────────────────────────────────

def get_inventory_value():
    """Full inventory: selling value, cost value, profit value.
    Safe — works even if purchase_price column does not exist yet.
    """
    conn = connect()
    c    = conn.cursor()

    # Check if purchase_price column exists
    cols = [r[1] for r in c.execute("PRAGMA table_info(medicines)").fetchall()]
    has_purchase = "purchase_price" in cols

    if has_purchase:
        c.execute("""
            SELECT
                COUNT(*) as total_items,
                COALESCE(SUM(price * stock), 0) as selling_value,
                COALESCE(SUM(IFNULL(purchase_price,0) * stock), 0) as cost_value,
                COALESCE(SUM((price - IFNULL(purchase_price,0)) * stock), 0) as profit_value
            FROM medicines
        """)
    else:
        # No purchase_price column — cost = 0
        c.execute("""
            SELECT
                COUNT(*) as total_items,
                COALESCE(SUM(price * stock), 0) as selling_value,
                0 as cost_value,
                0 as profit_value
            FROM medicines
        """)

    row = c.fetchone()
    conn.close()
    return {
        "total_items":    int(row[0]),
        "selling_value":  round(float(row[1]), 2),
        "cost_value":     round(float(row[2]), 2),
        "profit_value":   round(float(row[3]), 2),
    }


def get_profit_report(from_date, to_date):
    """Get profit per medicine between dates."""
    conn = connect()
    rows = [tuple(r) for r in conn.execute("""
        SELECT
            bi.medicine,
            SUM(bi.qty) as total_qty,
            SUM(bi.total) as revenue,
            SUM(bi.purchase_price * bi.qty) as cost,
            SUM(bi.profit) as profit
        FROM bill_items bi
        JOIN bills b ON b.id = bi.bill_id
        WHERE b.bill_date BETWEEN ? AND ?
        GROUP BY bi.medicine
        ORDER BY profit DESC
    """, (from_date, to_date))]
    conn.close()
    return rows


def get_profit_summary(from_date, to_date):
    """Total revenue, cost, profit between dates."""
    conn = connect()
    c    = conn.cursor()
    c.execute("""
        SELECT
            COALESCE(SUM(bi.total), 0) as revenue,
            COALESCE(SUM(bi.purchase_price * bi.qty), 0) as cost,
            COALESCE(SUM(bi.profit), 0) as profit
        FROM bill_items bi
        JOIN bills b ON b.id = bi.bill_id
        WHERE b.bill_date BETWEEN ? AND ?
    """, (from_date, to_date))
    row = c.fetchone()
    conn.close()
    revenue = round(float(row[0]), 2)
    cost    = round(float(row[1]), 2)
    profit  = round(float(row[2]), 2)
    margin  = round((profit / revenue * 100), 1) if revenue > 0 else 0
    return {"revenue": revenue, "cost": cost,
            "profit": profit, "margin": margin}