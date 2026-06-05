"""
run_seed.py
───────────
Just run this file to fill the database with 10,000+ medicines.

Command:
    python run_seed.py

This file runs the seed_data.py automatically.
No renaming needed.
"""

import subprocess
import sys
import os

# Get the folder where this file is located
folder = os.path.dirname(os.path.abspath(__file__))

# Try seed_data.py first, then seed_data_py.py (Windows renamed version)
for name in ["seed_data.py", "seed_data_py.py", "seed_data (1).py"]:
    path = os.path.join(folder, name)
    if os.path.exists(path):
        print(f"Found: {name}")
        print("Running seed data...\n")
        result = subprocess.run([sys.executable, path], cwd=folder)
        sys.exit(result.returncode)

# If no file found, run the seed code directly
print("seed_data.py not found — running built-in seed...\n")

import sqlite3
import random
from datetime import date, timedelta, datetime

# Import from db.py in same folder
sys.path.insert(0, folder)
from db import create_table, DB_NAME

random.seed()
create_table()

MEDICINES = [
    ("Panadol 500mg",       "Tablet",    10, 20),
    ("Brufen 400mg",        "Tablet",    18, 40),
    ("Augmentin 625mg",     "Tablet",    80, 180),
    ("Amoxil 500mg",        "Tablet",    12, 30),
    ("Ciprofloxacin 500mg", "Tablet",    15, 35),
    ("Flagyl 400mg",        "Tablet",    10, 22),
    ("Omeprazole 20mg",     "Tablet",     8, 20),
    ("Metformin 500mg",     "Tablet",     5, 14),
    ("Atorvastatin 20mg",   "Tablet",    12, 28),
    ("Amlodipine 5mg",      "Tablet",     5, 15),
    ("Panadol Syrup",       "Syrup",     45, 90),
    ("Brufen Syrup",        "Syrup",     55,110),
    ("Amoxil Syrup",        "Syrup",     65,130),
    ("ORS Sachet",          "Syrup",     20, 40),
    ("Ceftriaxone 1g",      "Injection",120,250),
    ("Dexamethasone Inj",   "Injection", 30, 65),
    ("Normal Saline",       "Other",     60,120),
    ("Betnovate Cream",     "Cream",     80,150),
    ("Cetirizine 10mg",     "Tablet",     5, 12),
    ("Vitamin C 500mg",     "Tablet",     5, 12),
]

TODAY = date.today()

def rnd_stock():
    r = random.random()
    if r < 0.08: return 0
    if r < 0.23: return random.randint(1, 9)
    return random.randint(10, 500)

def rnd_expiry():
    r = random.random()
    if r < 0.15:
        return (TODAY - timedelta(days=random.randint(10,400))).strftime("%Y-%m-%d")
    if r < 0.25:
        return (TODAY + timedelta(days=random.randint(1,60))).strftime("%Y-%m-%d")
    return (TODAY + timedelta(days=random.randint(180,1095))).strftime("%Y-%m-%d")

rows = []
seen = set()
DOSES = ["5mg","10mg","25mg","50mg","100mg","200mg","500mg","1g","SR","Forte","Junior","Plus","XR","MR"]
MAKERS = ["(GSK)","(Abbott)","(Searle)","(Getz)","(PharmEvo)","(Sami)","(Hilton)","(ICI)"]

for name, cat, pmin, pmax in MEDICINES:
    if name not in seen:
        seen.add(name)
        rows.append((name, cat, round(random.uniform(pmin,pmax),2), rnd_stock(), rnd_expiry()))
    for d in DOSES:
        n = f"{name} {d}"
        if n not in seen:
            seen.add(n)
            rows.append((n, cat, round(random.uniform(pmin*0.8,pmax*1.3),2), rnd_stock(), rnd_expiry()))
    for m in MAKERS:
        n = f"{name} {m}"
        if n not in seen:
            seen.add(n)
            rows.append((n, cat, round(random.uniform(pmin*0.9,pmax),2), rnd_stock(), rnd_expiry()))

random.shuffle(rows)
rows = rows[:10200]

conn = sqlite3.connect(os.path.join(folder, DB_NAME))
c = conn.cursor()
for tbl in ("bill_items","bills","supplier_payments","suppliers","medicines"):
    try: c.execute(f"DELETE FROM {tbl}")
    except: pass
try: c.execute("DELETE FROM sqlite_sequence")
except: pass

c.executemany(
    "INSERT INTO medicines(name,category,price,stock,expiry) VALUES(?,?,?,?,?)",
    rows)

conn.commit()
conn.close()

print("="*50)
print("  DATABASE SEEDED SUCCESSFULLY")
print(f"  Medicines: {len(rows):,}")
print("="*50)
print("\nNow run:  python main.py")
