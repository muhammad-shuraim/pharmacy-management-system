"""
seed_data.py  —  Full Test Data for Pharmacy Management System
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Inserts 10,000+ medicines with RANDOM mixed data:
  - Normal stock, low stock, zero stock
  - Future expiry, near expiry, already expired
  - All categories mixed randomly (not in sequence)
  - 10 suppliers with payment history
  - 500+ bills across last 90 days
  - Prices in PKR realistic range

Run ONCE:  python seed_data.py
"""

import sqlite3
import random
from datetime import date, timedelta, datetime
from db import create_table, DB_NAME

random.seed()          # truly random every run
create_table()

# ══════════════════════════════════════════════════════════════════
# DATA POOLS
# ══════════════════════════════════════════════════════════════════

BRANDS = [
    # (brand, generic, category, min_price, max_price)
    # ── Tablets ──────────────────────────────────────────────────
    ("Panadol",             "Paracetamol 500mg",            "Tablet",    8,   18),
    ("Panadol Extra",       "Paracetamol+Caffeine",         "Tablet",    12,  25),
    ("Ponstan",             "Mefenamic Acid 500mg",         "Tablet",    25,  55),
    ("Ponstan Forte",       "Mefenamic Acid 250mg",         "Tablet",    15,  32),
    ("Brufen",              "Ibuprofen 400mg",              "Tablet",    18,  40),
    ("Brufen Retard",       "Ibuprofen SR 800mg",           "Tablet",    30,  65),
    ("Augmentin",           "Amoxicillin+Clavulanate 625mg","Tablet",    80,  180),
    ("Augmentin 1g",        "Amoxicillin+Clavulanate 1g",  "Tablet",    120, 250),
    ("Amoxil",              "Amoxicillin 500mg",            "Tablet",    12,  30),
    ("Amoxil 250",          "Amoxicillin 250mg",            "Tablet",    8,   20),
    ("Ciprofloxacin",       "Ciprofloxacin 500mg",         "Tablet",    15,  35),
    ("Cipro 250",           "Ciprofloxacin 250mg",         "Tablet",    10,  22),
    ("Flagyl",              "Metronidazole 400mg",          "Tablet",    10,  22),
    ("Flagyl 200",          "Metronidazole 200mg",          "Tablet",    6,   15),
    ("Omeprazole",          "Omeprazole 20mg",              "Tablet",    8,   20),
    ("Omeprazole 40",       "Omeprazole 40mg",              "Tablet",    12,  28),
    ("Nexium",              "Esomeprazole 40mg",            "Tablet",    35,  75),
    ("Nexium 20",           "Esomeprazole 20mg",            "Tablet",    25,  55),
    ("Losec",               "Omeprazole 20mg (Losec)",      "Tablet",    30,  65),
    ("Pantoprazole",        "Pantoprazole 40mg",            "Tablet",    10,  25),
    ("Pantoprazole 20",     "Pantoprazole 20mg",            "Tablet",    8,   18),
    ("Rabeprazole",         "Rabeprazole 20mg",             "Tablet",    15,  35),
    ("Lansoprazole",        "Lansoprazole 30mg",            "Tablet",    12,  28),
    ("Zantac",              "Ranitidine 150mg",             "Tablet",    8,   18),
    ("Zantac 300",          "Ranitidine 300mg",             "Tablet",    12,  25),
    ("Atorvastatin",        "Atorvastatin 20mg",            "Tablet",    12,  28),
    ("Atorvastatin 40",     "Atorvastatin 40mg",            "Tablet",    18,  40),
    ("Lipitor",             "Atorvastatin 40mg (Lipitor)",  "Tablet",    55,  120),
    ("Crestor",             "Rosuvastatin 10mg",            "Tablet",    40,  90),
    ("Crestor 20",          "Rosuvastatin 20mg",            "Tablet",    60,  130),
    ("Metformin",           "Metformin 500mg",              "Tablet",    5,   14),
    ("Metformin 850",       "Metformin 850mg",              "Tablet",    8,   18),
    ("Glucophage",          "Metformin 500mg (Glucophage)", "Tablet",    8,   18),
    ("Glucophage XR",       "Metformin XR 500mg",          "Tablet",    12,  28),
    ("Glimepiride",         "Glimepiride 2mg",              "Tablet",    10,  25),
    ("Glimepiride 4mg",     "Glimepiride 4mg",              "Tablet",    14,  32),
    ("Diamicron",           "Gliclazide 80mg",              "Tablet",    15,  35),
    ("Diamicron MR",        "Gliclazide MR 30mg",           "Tablet",    20,  45),
    ("Amlodipine",          "Amlodipine 5mg",               "Tablet",    5,   15),
    ("Amlodipine 10",       "Amlodipine 10mg",              "Tablet",    8,   20),
    ("Norvasc",             "Amlodipine 10mg (Norvasc)",    "Tablet",    18,  40),
    ("Lisinopril",          "Lisinopril 10mg",              "Tablet",    8,   20),
    ("Lisinopril 20",       "Lisinopril 20mg",              "Tablet",    12,  28),
    ("Ramipril",            "Ramipril 5mg",                 "Tablet",    12,  28),
    ("Ramipril 10",         "Ramipril 10mg",                "Tablet",    18,  40),
    ("Atenolol",            "Atenolol 50mg",                "Tablet",    5,   14),
    ("Atenolol 100",        "Atenolol 100mg",               "Tablet",    8,   18),
    ("Concor",              "Bisoprolol 5mg",               "Tablet",    20,  45),
    ("Concor 2.5",          "Bisoprolol 2.5mg",             "Tablet",    15,  35),
    ("Lasix",               "Furosemide 40mg",              "Tablet",    5,   14),
    ("Aldactone",           "Spironolactone 25mg",          "Tablet",    8,   20),
    ("Aspirin",             "Aspirin 75mg",                 "Tablet",    5,   12),
    ("Aspirin 150",         "Aspirin 150mg",                "Tablet",    6,   14),
    ("Plavix",              "Clopidogrel 75mg",             "Tablet",    25,  60),
    ("Warfarin",            "Warfarin 5mg",                 "Tablet",    10,  25),
    ("Levothyroxine",       "Levothyroxine 50mcg",          "Tablet",    8,   20),
    ("Euthyrox",            "Levothyroxine 100mcg",         "Tablet",    12,  28),
    ("Prednisolone",        "Prednisolone 5mg",             "Tablet",    5,   14),
    ("Prednisolone 25",     "Prednisolone 25mg",            "Tablet",    10,  25),
    ("Dexamethasone",       "Dexamethasone 0.5mg",          "Tablet",    5,   12),
    ("Dexamethasone 4",     "Dexamethasone 4mg",            "Tablet",    8,   18),
    ("Diclofenac",          "Diclofenac 50mg",              "Tablet",    8,   20),
    ("Voltaren",            "Diclofenac 75mg",              "Tablet",    15,  35),
    ("Naprosyn",            "Naproxen 500mg",               "Tablet",    10,  24),
    ("Celebrex",            "Celecoxib 200mg",              "Tablet",    35,  80),
    ("Tramadol",            "Tramadol 50mg",                "Tablet",    12,  28),
    ("Tramadol 100",        "Tramadol 100mg",               "Tablet",    18,  40),
    ("Lexotanil",           "Bromazepam 3mg",               "Tablet",    8,   20),
    ("Xanax",               "Alprazolam 0.5mg",             "Tablet",    10,  25),
    ("Xanax 1mg",           "Alprazolam 1mg",               "Tablet",    15,  35),
    ("Rivotril",            "Clonazepam 0.5mg",             "Tablet",    15,  35),
    ("Rivotril 2",          "Clonazepam 2mg",               "Tablet",    20,  45),
    ("Quetiapine",          "Quetiapine 25mg",              "Tablet",    15,  35),
    ("Seroquel",            "Quetiapine 100mg",             "Tablet",    55,  120),
    ("Olanzapine",          "Olanzapine 5mg",               "Tablet",    20,  50),
    ("Sertraline",          "Sertraline 50mg",              "Tablet",    15,  35),
    ("Fluoxetine",          "Fluoxetine 20mg",              "Tablet",    10,  25),
    ("Escitalopram",        "Escitalopram 10mg",            "Tablet",    18,  40),
    ("Metoclopramide",      "Metoclopramide 10mg",          "Tablet",    5,   14),
    ("Domperidone",         "Domperidone 10mg",             "Tablet",    5,   12),
    ("Ondansetron",         "Ondansetron 4mg",              "Tablet",    12,  28),
    ("Ondansetron 8",       "Ondansetron 8mg",              "Tablet",    18,  40),
    ("Vitamin C",           "Ascorbic Acid 500mg",          "Tablet",    5,   12),
    ("Calcium D3",          "Calcium+Vit D3 500mg",         "Tablet",    10,  25),
    ("Folic Acid",          "Folic Acid 5mg",               "Tablet",    3,   8),
    ("Iron Tablet",         "Ferrous Sulphate 200mg",       "Tablet",    5,   14),
    ("Zinc Tablet",         "Zinc Sulphate 20mg",           "Tablet",    5,   12),
    ("Multivitamin",        "Multivitamin Complex",         "Tablet",    8,   18),
    ("Azithromycin",        "Azithromycin 500mg",           "Tablet",    20,  50),
    ("Azithromycin 250",    "Azithromycin 250mg",           "Tablet",    12,  30),
    ("Clarithromycin",      "Clarithromycin 500mg",         "Tablet",    25,  60),
    ("Doxycycline",         "Doxycycline 100mg",            "Tablet",    10,  25),
    ("Cotrimoxazole",       "Trimethoprim+Sulfa 480mg",     "Tablet",    5,   14),
    ("Levofloxacin",        "Levofloxacin 500mg",           "Tablet",    18,  45),
    ("Moxifloxacin",        "Moxifloxacin 400mg",           "Tablet",    55,  120),
    ("Hydroxychloroquine",  "Hydroxychloroquine 200mg",     "Tablet",    15,  35),
    ("Allopurinol",         "Allopurinol 100mg",            "Tablet",    5,   14),
    ("Allopurinol 300",     "Allopurinol 300mg",            "Tablet",    8,   20),
    ("Colchicine",          "Colchicine 0.5mg",             "Tablet",    8,   20),
    ("Tamsulosin",          "Tamsulosin 0.4mg",             "Tablet",    20,  45),
    ("Finasteride",         "Finasteride 5mg",              "Tablet",    15,  35),
    ("Sildenafil",          "Sildenafil 50mg",              "Tablet",    30,  70),
    ("Tadalafil",           "Tadalafil 20mg",               "Tablet",    35,  80),
    ("ORS Tablet",          "Oral Rehydration Salts",       "Tablet",    3,   8),
    ("Loperamide",          "Loperamide 2mg",               "Tablet",    5,   14),
    ("Phenobarbitone",      "Phenobarbitone 30mg",          "Tablet",    5,   12),
    ("Phenytoin",           "Phenytoin 100mg",              "Tablet",    5,   12),
    ("Carbamazepine",       "Carbamazepine 200mg",          "Tablet",    8,   20),
    ("Carbamazepine CR",    "Carbamazepine CR 400mg",       "Tablet",    15,  35),
    ("Valproate",           "Sodium Valproate 200mg",       "Tablet",    10,  25),
    ("Valproate 500",       "Sodium Valproate 500mg",       "Tablet",    15,  35),
    ("Levetiracetam",       "Levetiracetam 500mg",          "Tablet",    25,  60),
    ("Gabapentin",          "Gabapentin 300mg",             "Tablet",    15,  35),
    ("Pregabalin",          "Pregabalin 75mg",              "Tablet",    20,  50),
    ("Pregabalin 150",      "Pregabalin 150mg",             "Tablet",    28,  65),
    ("Cetirizine",          "Cetirizine 10mg",              "Tablet",    5,   12),
    ("Loratadine",          "Loratadine 10mg",              "Tablet",    5,   12),
    ("Fexofenadine",        "Fexofenadine 120mg",           "Tablet",    8,   20),
    ("Fexofenadine 180",    "Fexofenadine 180mg",           "Tablet",    12,  28),
    ("Montelukast",         "Montelukast 10mg",             "Tablet",    15,  35),
    ("Montelukast 5",       "Montelukast 5mg",              "Tablet",    10,  25),
    ("Salbutamol Tab",      "Salbutamol 4mg",               "Tablet",    5,   12),
    ("Theophylline",        "Theophylline 200mg SR",        "Tablet",    8,   18),
    ("Digoxin",             "Digoxin 0.25mg",               "Tablet",    5,   14),
    ("Amiodarone",          "Amiodarone 200mg",             "Tablet",    20,  50),
    ("Carvedilol",          "Carvedilol 6.25mg",            "Tablet",    15,  35),
    ("Carvedilol 25",       "Carvedilol 25mg",              "Tablet",    22,  50),
    ("Valsartan",           "Valsartan 80mg",               "Tablet",    18,  40),
    ("Valsartan 160",       "Valsartan 160mg",              "Tablet",    25,  55),
    ("Losartan",            "Losartan 50mg",                "Tablet",    10,  25),
    ("Losartan 100",        "Losartan 100mg",               "Tablet",    15,  35),
    ("Telmisartan",         "Telmisartan 40mg",             "Tablet",    12,  28),
    ("Telmisartan 80",      "Telmisartan 80mg",             "Tablet",    18,  40),
    ("HCTZ",                "Hydrochlorothiazide 25mg",     "Tablet",    3,   8),
    ("Isosorbide",          "Isosorbide Dinitrate 5mg",     "Tablet",    5,   14),
    ("Methotrexate",        "Methotrexate 2.5mg",           "Tablet",    5,   14),
    ("Hydroxyzine",         "Hydroxyzine 25mg",             "Tablet",    8,   20),
    ("Rifampicin",          "Rifampicin 450mg",             "Tablet",    15,  35),
    ("INH",                 "Isoniazid 300mg",              "Tablet",    5,   14),
    ("Pyrazinamide",        "Pyrazinamide 500mg",           "Tablet",    8,   20),
    ("Ethambutol",          "Ethambutol 400mg",             "Tablet",    8,   20),

    # ── Syrups ───────────────────────────────────────────────────
    ("Panadol Syrup",       "Paracetamol 120mg/5ml",        "Syrup",     45,  90),
    ("Calpol",              "Paracetamol 250mg/5ml",        "Syrup",     55,  100),
    ("Brufen Syrup",        "Ibuprofen 100mg/5ml",          "Syrup",     55,  110),
    ("Amoxil Syrup",        "Amoxicillin 125mg/5ml",        "Syrup",     65,  130),
    ("Amoxil DS Syrup",     "Amoxicillin 250mg/5ml",        "Syrup",     90,  170),
    ("Augmentin Syrup",     "Amoxicillin+Clav 228mg/5ml",  "Syrup",     120, 230),
    ("Flagyl Syrup",        "Metronidazole 200mg/5ml",      "Syrup",     50,  90),
    ("Septran Syrup",       "Co-trimoxazole Suspension",    "Syrup",     40,  80),
    ("Benadryl Syrup",      "Diphenhydramine 12.5mg/5ml",   "Syrup",     55,  100),
    ("Phenergan Syrup",     "Promethazine 5mg/5ml",         "Syrup",     60,  110),
    ("Ventolin Syrup",      "Salbutamol 2mg/5ml",           "Syrup",     70,  130),
    ("Clarithromycin Syr",  "Clarithromycin 125mg/5ml",     "Syrup",     180, 320),
    ("Azithromycin Syr",    "Azithromycin 200mg/5ml",       "Syrup",     150, 280),
    ("ORS Sachet",          "Oral Rehydration Salts",       "Syrup",     20,  40),
    ("Lactulose Syr",       "Lactulose 3.35g/5ml",          "Syrup",     90,  160),
    ("Duphalac",            "Lactulose Solution 300ml",     "Syrup",     200, 350),
    ("Gaviscon Syr",        "Alginate Antacid 150ml",       "Syrup",     120, 220),
    ("Maalox Syr",          "Magnesium+Aluminium Susp",     "Syrup",     80,  150),
    ("Gelusil Syr",         "Antacid Mixture 170ml",        "Syrup",     60,  110),
    ("Cetirizine Syr",      "Cetirizine 5mg/5ml",           "Syrup",     70,  130),
    ("Vitamin B Syr",       "B-Complex Syrup 120ml",        "Syrup",     80,  140),
    ("Iron Syrup",          "Ferrous Sulphate 30mg/5ml",    "Syrup",     50,  100),
    ("Zinc Syr",            "Zinc 10mg/5ml",                "Syrup",     60,  110),
    ("Domperidone Syr",     "Domperidone 1mg/ml",           "Syrup",     70,  130),
    ("Ondansetron Syr",     "Ondansetron 4mg/5ml",          "Syrup",     100, 180),
    ("Dexamethasone Syr",   "Dexamethasone 0.5mg/5ml",      "Syrup",     60,  110),
    ("Prednisolone Syr",    "Prednisolone 5mg/5ml",         "Syrup",     70,  130),
    ("Montelukast Syr",     "Montelukast 4mg/5ml",          "Syrup",     130, 240),
    ("Loratadine Syr",      "Loratadine 5mg/5ml",           "Syrup",     80,  150),
    ("Neopeptine Drops",    "Digestive Enzyme Drops",       "Drops",     80,  150),
    ("Gripe Water",         "Dill Oil+NaHCO3 Mixture",      "Syrup",     60,  100),
    ("Cough Syrup",         "Dextromethorphan 15mg/5ml",    "Syrup",     80,  150),
    ("Piriton Syrup",       "Chlorphenamine 2mg/5ml",       "Syrup",     50,  90),
    ("Brufen Orange Syr",   "Ibuprofen 200mg/5ml",          "Syrup",     80,  150),
    ("Tixylix Syrup",       "Pholcodine Linctus",           "Syrup",     70,  130),

    # ── Injections ───────────────────────────────────────────────
    ("Ceftriaxone 1g",      "Ceftriaxone 1g Inj",           "Injection", 120, 250),
    ("Ceftriaxone 500",     "Ceftriaxone 500mg Inj",        "Injection", 80,  160),
    ("Cefotaxime 1g",       "Cefotaxime 1g Inj",            "Injection", 100, 200),
    ("Amoxicillin Inj",     "Amoxicillin 500mg Inj",        "Injection", 60,  120),
    ("Metronidazole Inj",   "Metronidazole 500mg/100ml",    "Injection", 80,  150),
    ("Ciprofloxacin Inj",   "Ciprofloxacin 200mg/100ml",    "Injection", 90,  180),
    ("Gentamicin Inj",      "Gentamicin 80mg/2ml",          "Injection", 40,  80),
    ("Amikacin Inj",        "Amikacin 500mg/2ml",           "Injection", 150, 280),
    ("Dexamethasone Inj",   "Dexamethasone 4mg/ml",         "Injection", 30,  65),
    ("Hydrocortisone Inj",  "Hydrocortisone 100mg",         "Injection", 80,  160),
    ("Diclofenac Inj",      "Diclofenac 75mg/3ml",          "Injection", 25,  55),
    ("Tramadol Inj",        "Tramadol 100mg/2ml",           "Injection", 30,  65),
    ("Ondansetron Inj",     "Ondansetron 4mg/2ml",          "Injection", 60,  120),
    ("Metoclopramide Inj",  "Metoclopramide 10mg/2ml",      "Injection", 20,  45),
    ("Furosemide Inj",      "Furosemide 20mg/2ml",          "Injection", 20,  45),
    ("Ranitidine Inj",      "Ranitidine 50mg/2ml",          "Injection", 15,  35),
    ("Omeprazole Inj",      "Omeprazole 40mg Inj",          "Injection", 120, 220),
    ("Pantoprazole Inj",    "Pantoprazole 40mg Inj",        "Injection", 100, 200),
    ("Insulin Regular",     "Regular Insulin 100IU/ml",     "Injection", 350, 600),
    ("Insulin NPH",         "NPH Insulin 100IU/ml",         "Injection", 350, 600),
    ("Insulin Glargine",    "Insulin Glargine 100IU/ml",    "Injection", 800, 1400),
    ("Vitamin B12 Inj",     "Cyanocobalamin 1000mcg",       "Injection", 20,  45),
    ("Folic Acid Inj",      "Folic Acid 5mg/ml",            "Injection", 15,  35),
    ("Iron Sucrose Inj",    "Iron Sucrose 100mg/5ml",       "Injection", 350, 600),
    ("Atropine Inj",        "Atropine 0.6mg/ml",            "Injection", 15,  35),
    ("Adrenaline Inj",      "Epinephrine 1mg/ml",           "Injection", 40,  80),
    ("Heparin Inj",         "Heparin 5000IU/ml",            "Injection", 180, 320),
    ("Enoxaparin",          "Enoxaparin 40mg/0.4ml",        "Injection", 500, 900),
    ("Lignocaine Inj",      "Lignocaine 2% 30ml",           "Injection", 60,  120),
    ("Oxytocin Inj",        "Oxytocin 10IU/ml",             "Injection", 25,  55),
    ("MgSO4 Inj",           "Magnesium Sulphate 50%",       "Injection", 30,  65),
    ("Morphine Inj",        "Morphine 10mg/ml",             "Injection", 80,  160),
    ("Pethidine Inj",       "Pethidine 100mg/2ml",          "Injection", 60,  130),
    ("Cefazolin Inj",       "Cefazolin 1g",                 "Injection", 90,  180),
    ("Meropenem Inj",       "Meropenem 1g",                 "Injection", 800, 1500),
    ("Piperacillin Inj",    "Pip+Tazobactam 4.5g",          "Injection", 600, 1100),

    # ── Capsules ─────────────────────────────────────────────────
    ("Amoxil Cap",          "Amoxicillin 500mg Cap",        "Capsule",   12,  28),
    ("Omeprazole Cap",      "Omeprazole 20mg Cap",          "Capsule",   8,   20),
    ("Doxycycline Cap",     "Doxycycline 100mg Cap",        "Capsule",   10,  25),
    ("Rifampicin Cap",      "Rifampicin 450mg Cap",         "Capsule",   15,  35),
    ("INH Cap",             "Isoniazid 300mg Cap",          "Capsule",   5,   14),
    ("Duloxetine Cap",      "Duloxetine 30mg Cap",          "Capsule",   25,  60),
    ("Pregabalin Cap",      "Pregabalin 150mg Cap",         "Capsule",   20,  50),
    ("Gabapentin Cap",      "Gabapentin 400mg Cap",         "Capsule",   15,  35),
    ("Vit E Cap",           "Vitamin E 400IU Cap",          "Capsule",   8,   20),
    ("Fish Oil Cap",        "Omega-3 1000mg Cap",           "Capsule",   10,  25),
    ("Evening Primrose",    "Evening Primrose Oil 500mg",   "Capsule",   15,  35),
    ("Fluconazole Cap",     "Fluconazole 150mg Cap",        "Capsule",   20,  50),
    ("Itraconazole Cap",    "Itraconazole 100mg Cap",       "Capsule",   30,  70),
    ("Tetra Cap",           "Tetracycline 250mg Cap",       "Capsule",   5,   14),
    ("Vit D3 Cap",          "Cholecalciferol 50000IU",      "Capsule",   15,  35),
    ("CoQ10 Cap",           "Coenzyme Q10 100mg",           "Capsule",   25,  60),

    # ── Drops ────────────────────────────────────────────────────
    ("Tobradex Drops",      "Tobramycin+Dexameth Eye",      "Drops",     120, 220),
    ("Maxidex Drops",       "Dexamethasone 0.1% Eye",       "Drops",     80,  150),
    ("Timolol Drops",       "Timolol 0.5% Eye",             "Drops",     80,  150),
    ("Xalatan Drops",       "Latanoprost 0.005% Eye",       "Drops",     350, 600),
    ("Otrivin Drops",       "Xylometazoline 0.1% Nasal",    "Drops",     60,  110),
    ("Soframycin Drops",    "Framycetin Ear/Eye",           "Drops",     70,  130),
    ("Ciprodex Ear",        "Cipro+Dexameth Ear Drops",     "Drops",     150, 280),
    ("Naphazoline Drops",   "Naphazoline 0.1% Eye",         "Drops",     40,  80),
    ("Refresh Tears",       "Carboxymethylcellulose Eye",   "Drops",     150, 280),
    ("Artelac Drops",       "Hydroxypropyl Guar Eye",       "Drops",     200, 350),
    ("Flixonase Spray",     "Fluticasone Nasal Spray",      "Drops",     250, 450),
    ("Beconase Spray",      "Beclomethasone Nasal",         "Drops",     200, 380),

    # ── Creams ───────────────────────────────────────────────────
    ("Betnovate Cream",     "Betamethasone 0.1%",           "Cream",     80,  150),
    ("Betnovate N",         "Betamethasone+Neomycin",       "Cream",     90,  170),
    ("Dermovate Cream",     "Clobetasol 0.05%",             "Cream",     90,  170),
    ("Fucidin Cream",       "Fusidic Acid 2%",              "Cream",     120, 220),
    ("Canesten Cream",      "Clotrimazole 1%",              "Cream",     80,  150),
    ("Kenacomb Cream",      "Triamcinolone+Neomycin",       "Cream",     100, 180),
    ("Silver Sulfa Cream",  "Silver Sulfadiazine 1%",       "Cream",     80,  150),
    ("Acyclovir Cream",     "Acyclovir 5%",                 "Cream",     90,  160),
    ("Mupirocin Cream",     "Mupirocin 2%",                 "Cream",     150, 280),
    ("Terbinafine Cream",   "Terbinafine 1%",               "Cream",     100, 180),
    ("Hydrocortisone Crm",  "Hydrocortisone 1%",            "Cream",     60,  110),
    ("Diclofenac Gel",      "Diclofenac 1% Gel 50g",        "Cream",     80,  150),
    ("Emolene Cream",       "Emollient Cream 100g",         "Cream",     120, 200),
    ("Vaseline",            "White Petroleum Jelly 50g",    "Cream",     30,  65),
    ("Calamine Lotion",     "Calamine+ZnO Lotion",          "Cream",     50,  90),

    # ── Other ────────────────────────────────────────────────────
    ("Normal Saline",       "NaCl 0.9% 500ml IV",           "Other",     60,  120),
    ("Ringer Lactate",      "Compound Sodium Lactate 500ml","Other",     70,  130),
    ("Dextrose 5%",         "Dextrose 5% 500ml IV",         "Other",     65,  120),
    ("Dextrose 10%",        "Dextrose 10% 500ml IV",        "Other",     80,  150),
    ("Blood Glucose Strip", "Glucometer Test Strip x50",    "Other",     400, 700),
    ("Insulin Syringe",     "Insulin Syringe 1ml U-100",    "Other",     15,  30),
    ("Surgical Gloves L",   "Latex Exam Gloves Large",      "Other",     20,  40),
    ("Surgical Gloves M",   "Latex Exam Gloves Medium",     "Other",     20,  40),
    ("Gauze Bandage",       "Cotton Gauze Roll 4x4",        "Other",     15,  35),
    ("Micropore Tape",      "Surgical Tape 1inch",          "Other",     30,  60),
    ("Dressing Pad",        "Sterile Wound Dressing 10x10", "Other",     25,  55),
    ("Nebulizer Mask",      "Adult Nebulizer Mask",         "Other",     80,  150),
    ("Salbutamol Inhaler",  "Salbutamol MDI 100mcg 200d",   "Other",     200, 350),
    ("Seretide 250",        "Salmeterol+Fluticasone 250",   "Other",     900, 1600),
    ("Symbicort",           "Budesonide+Formoterol 160/4.5","Other",     1200,2000),
    ("Pregnancy Test Kit",  "Urine hCG Test Strip",         "Other",     80,  150),
    ("HBsAg Test Kit",      "Hepatitis B Surface Ag RDT",   "Other",     120, 220),
    ("Malaria RDT",         "Malaria Ag P.falciparum RDT",  "Other",     150, 280),
    ("Typhoid Test Kit",    "Widal/Typhoid IgM RDT",        "Other",     120, 220),
    ("Blood Sugar Machine", "Glucometer Device",            "Other",     1500,3000),
    ("Pulse Oximeter",      "Fingertip SpO2 Monitor",       "Other",     1500,3000),
    ("Digital Thermometer", "Digital Oral Thermometer",     "Other",     200, 400),
    ("Spacer",              "Metered Dose Inhaler Spacer",  "Other",     150, 280),
    ("IV Cannula 18G",      "IV Cannula 18 Gauge",          "Other",     25,  50),
    ("IV Cannula 20G",      "IV Cannula 20 Gauge",          "Other",     20,  45),
    ("IV Set",              "IV Administration Set",        "Other",     30,  60),
    ("Urine Bag",           "Urinary Drainage Bag 2L",      "Other",     80,  150),
    ("Foley Catheter",      "Foley Catheter 16Fr",          "Other",     80,  150),
    ("Nasogastric Tube",    "NG Tube 16Fr",                 "Other",     60,  120),
    ("Oxygen Mask",         "Oxygen Face Mask Adult",       "Other",     60,  120),
]

SUPPLIERS = [
    ("Ahmed Khan",    "Sami Pharma Karachi",      "0300-1234567", "ahmed@samipharma.pk",    "Saddar, Karachi",         "GSK/Sami distributor"),
    ("Bilal Akhtar",  "GlaxoSmithKline PK",       "0321-9876543", "bilal@gsk.pk",           "Blue Area, Islamabad",    "GSK official rep"),
    ("Naseem Gul",    "Abbott Pakistan Ltd",       "0333-5551234", "naseem@abbott.pk",       "Gulberg III, Lahore",     "Abbott distributor"),
    ("Rashida Bibi",  "Searle Pakistan",           "0345-7654321", "rashida@searle.pk",      "I-8 Markaz, Islamabad",   "Searle rep KPK"),
    ("Tariq Mehmood", "PharmEvo Pvt Ltd",          "0312-3456789", "tariq@pharmevo.pk",      "SITE Area, Karachi",      "PharmEvo KPK rep"),
    ("Shabana Naz",   "Getz Pharma",               "0304-9876543", "shabana@getz.pk",        "Hayatabad, Peshawar",     "Getz Peshawar dist."),
    ("Imran Qureshi", "Hilton Pharma",             "0301-1122334", "imran@hilton.pk",        "Wah Cantt, Rawalpindi",   "Hilton distributor"),
    ("Sara Zubair",   "Ferozsons Laboratories",    "0322-4455667", "sara@ferozsons.pk",      "Gulshan-e-Iqbal, Karachi","Ferozsons rep"),
    ("Usman Farooq",  "Medisave Wholesale Mardan", "0311-8899001", "usman@medisave.pk",      "GT Road, Mardan",         "Local wholesale"),
    ("Hina Khalid",   "National Pharma Lahore",    "0333-2211009", "hina@national.pk",       "Model Town, Lahore",      "National dist."),
]

CUSTOMERS = [
    "Walk-in", "Muhammad Ali", "Fatima Bibi", "Ahmed Raza", "Ayesha Noor",
    "Khalid Hussain", "Zainab Malik", "Tariq Iqbal", "Sana Khan", "Bilal Ahmed",
    "Rukhsana Begum", "Imran Shah", "Nadia Aslam", "Hassan Nawaz", "Amina Gul",
    "Usman Butt", "Rabia Qureshi", "Asif Mehmood", "Samia Farooq", "Faisal Mirza",
    "Gulnaz Bibi", "Shafiq Ahmed", "Mehwish Khan", "Kamran Baig", "Sobia Farhat",
    "Dr. Arif Clinic", "Al-Shifa Dispensary", "City Medical Store",
    "Rehman Medical", "Al-Noor Pharmacy", "Khan Medical Hall",
    "Malik Dispensary", "Pak Medical Center", "Gul Farma",
]

PAYMENT_METHODS = ["Cash", "Bank Transfer", "Cheque", "Online", "Cash"]  # Cash weighted


# ══════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════════

def rand_expiry():
    """
    Random expiry distributed:
    15% already expired (past date)
    10% near expiry (within 60 days)
    75% normal future expiry
    """
    r = random.random()
    today = date.today()
    if r < 0.15:
        # Expired — 1 month to 2 years ago
        days = random.randint(15, 730)
        return (today - timedelta(days=days)).strftime("%Y-%m-%d")
    elif r < 0.25:
        # Near expiry — 1 to 60 days from now
        days = random.randint(1, 60)
        return (today + timedelta(days=days)).strftime("%Y-%m-%d")
    else:
        # Normal — 6 months to 3 years from now
        days = random.randint(180, 1095)
        return (today + timedelta(days=days)).strftime("%Y-%m-%d")


def rand_stock():
    """
    Random stock distributed:
    8%  = 0 (out of stock)
    15% = 1-9 (low stock)
    77% = 10-600 (normal)
    """
    r = random.random()
    if r < 0.08:
        return 0
    elif r < 0.23:
        return random.randint(1, 9)
    else:
        return random.randint(10, 600)


def rand_price(pmin, pmax):
    return round(random.uniform(pmin, pmax), 2)


# ══════════════════════════════════════════════════════════════════
# BUILD MEDICINE LIST  → 10,000+
# ══════════════════════════════════════════════════════════════════

medicines = []
seen      = set()

def add(name, cat, price_min, price_max):
    if name in seen:
        return
    seen.add(name)
    medicines.append((
        name,
        cat,
        rand_price(price_min, price_max),
        rand_stock(),
        rand_expiry(),
    ))

# 1. Add every base brand directly
for brand, generic, cat, pmin, pmax in BRANDS:
    add(brand, cat, pmin, pmax)

# 2. Add generic name versions
for brand, generic, cat, pmin, pmax in BRANDS:
    add(generic, cat, pmin * 0.6, pmax * 0.8)

# 3. Dose/pack size variants — multiply further
DOSE_TAGS   = ["5mg","10mg","25mg","50mg","75mg","100mg","150mg","200mg",
               "250mg","400mg","500mg","1g","2.5mg","20mg","40mg","80mg",
               "160mg","320mg","0.5mg","2mg","4mg"]
PACK_TAGS   = ["Strip/10","Strip/14","Strip/20","Pack/30","Bottle/60",
               "Bottle/100","Box/6","Box/12","Box/30","Box/100"]
FORM_TAGS   = ["SR","MR","XR","Forte","Junior","Plus","DS","ER","CR","Retard"]
MAKER_TAGS  = ["(GSK)","(Abbott)","(Searle)","(Getz)","(PharmEvo)",
               "(Sami)","(Hilton)","(Ferozsons)","(ICI)","(National)"]

# Dose variants
for brand, generic, cat, pmin, pmax in random.sample(BRANDS, len(BRANDS)):
    for dose in random.sample(DOSE_TAGS, 4):
        add(f"{brand} {dose}", cat, pmin * 0.9, pmax * 1.2)
    if len(medicines) >= 4000:
        break

# Form variants
for brand, generic, cat, pmin, pmax in random.sample(BRANDS, len(BRANDS)):
    for form in random.sample(FORM_TAGS, 3):
        add(f"{brand} {form}", cat, pmin, pmax * 1.3)
    if len(medicines) >= 6000:
        break

# Maker variants
for brand, generic, cat, pmin, pmax in random.sample(BRANDS, len(BRANDS)):
    for maker in random.sample(MAKER_TAGS, 3):
        add(f"{brand} {maker}", cat, pmin * 0.8, pmax)
    if len(medicines) >= 8000:
        break

# Pack size variants
for brand, generic, cat, pmin, pmax in random.sample(BRANDS, len(BRANDS)):
    for pack in random.sample(PACK_TAGS, 3):
        add(f"{brand} {pack}", cat, pmin, pmax * 1.5)
    if len(medicines) >= 9500:
        break

# Generic + dose combos to fill remaining
BASE_GENERICS = [
    "Paracetamol","Ibuprofen","Amoxicillin","Omeprazole","Metformin",
    "Ciprofloxacin","Metronidazole","Azithromycin","Cetirizine","Loratadine",
    "Atorvastatin","Amlodipine","Lisinopril","Ramipril","Furosemide",
    "Prednisolone","Dexamethasone","Diclofenac","Ondansetron","Domperidone",
    "Pantoprazole","Losartan","Telmisartan","Bisoprolol","Carvedilol",
    "Sertraline","Fluoxetine","Gabapentin","Pregabalin","Carbamazepine",
]
CATS = ["Tablet","Capsule","Syrup","Injection","Drops","Cream","Other"]
idx  = 0
while len(medicines) < 10200:
    g    = BASE_GENERICS[idx % len(BASE_GENERICS)]
    dose = random.choice(DOSE_TAGS)
    cat  = random.choice(CATS)
    name = f"{g} {dose} {random.choice(MAKER_TAGS)}"
    add(name, cat, 5, 200)
    idx += 1

# Shuffle so data is NOT in sequence
random.shuffle(medicines)

TODAY = date.today().isoformat()
print(f"Medicines prepared : {len(medicines)}")
print(f"  Out of stock (0) : {sum(1 for m in medicines if m[3] == 0)}")
print(f"  Low stock  (1-9) : {sum(1 for m in medicines if 1 <= m[3] <= 9)}")
print(f"  Expired          : {sum(1 for m in medicines if m[4] < TODAY)}")
print(f"  Near expiry      : {sum(1 for m in medicines if TODAY <= m[4] <= (date.today()+timedelta(60)).isoformat())}")


# ══════════════════════════════════════════════════════════════════
# INSERT INTO DATABASE
# ══════════════════════════════════════════════════════════════════

conn = sqlite3.connect(DB_NAME)
c    = conn.cursor()

print("\nClearing old data...")
for tbl in ("bill_items","bills","supplier_payments","suppliers","medicines","sqlite_sequence"):
    try:
        c.execute(f"DELETE FROM {tbl}")
    except Exception:
        pass

# ── Medicines ──
print("Inserting medicines...")
c.executemany(
    "INSERT INTO medicines(name,category,price,stock,expiry) VALUES(?,?,?,?,?)",
    medicines
)

# ── Suppliers ──
print("Inserting suppliers...")
for sup in SUPPLIERS:
    c.execute(
        "INSERT INTO suppliers(name,company,phone,email,address,notes) VALUES(?,?,?,?,?,?)",
        sup)

sup_ids = [r[0] for r in c.execute("SELECT id FROM suppliers").fetchall()]

# ── Supplier Payments — random 3-8 payments each ──
print("Inserting supplier payments...")
descs = ["Monthly invoice","Invoice #{}".format(random.randint(1000,9999)),
         "Advance payment","Balance payment","Quarterly order",
         "Emergency stock","Partial payment","Full settlement"]
for sid in sup_ids:
    for _ in range(random.randint(3, 8)):
        pdate  = (date.today() - timedelta(days=random.randint(1, 365))).strftime("%Y-%m-%d")
        amount = round(random.uniform(8000, 120000), 2)
        c.execute(
            "INSERT INTO supplier_payments(supplier_id,amount,payment_date,method,description) VALUES(?,?,?,?,?)",
            (sid, amount, pdate, random.choice(PAYMENT_METHODS), random.choice(descs)))

# ── Bills — 500+ across last 90 days ──
print("Inserting bills and bill items...")
med_pool = c.execute(
    "SELECT id, name, price FROM medicines WHERE stock > 0 ORDER BY RANDOM() LIMIT 3000"
).fetchall()

bill_count = 0
for day_offset in range(90):
    bdate     = (date.today() - timedelta(days=day_offset)).strftime("%Y-%m-%d")
    # More bills on recent days, fewer on older days
    if day_offset < 7:
        num_bills = random.randint(8, 20)
    elif day_offset < 30:
        num_bills = random.randint(4, 12)
    else:
        num_bills = random.randint(1, 6)

    for _ in range(num_bills):
        customer = random.choice(CUSTOMERS)
        btime    = f"{random.randint(8,21):02d}:{random.randint(0,59):02d}:{random.randint(0,59):02d}"
        n_items  = random.randint(1, 8)
        items    = random.sample(med_pool, min(n_items, len(med_pool)))
        grand    = 0.0
        rows     = []
        for mid, mname, uprice in items:
            qty  = random.randint(1, 6)
            disc = random.choice([0, 0, 0, 0, 5, 10, 15])
            unit = float(uprice)
            tot  = round(unit * qty * (1 - disc / 100), 2)
            grand += tot
            rows.append((mid, mname, qty, unit, disc, tot))

        c.execute(
            "INSERT INTO bills(bill_date,bill_time,customer_name,grand_total) VALUES(?,?,?,?)",
            (bdate, btime, customer, round(grand, 2)))
        bid = c.lastrowid
        for mid, mname, qty, unit, disc, tot in rows:
            c.execute(
                "INSERT INTO bill_items(bill_id,medicine_id,medicine,qty,unit_price,discount,total) VALUES(?,?,?,?,?,?,?)",
                (bid, mid, mname, qty, unit, disc, tot))
        bill_count += 1

conn.commit()
conn.close()

# ── Final summary ──
conn2 = sqlite3.connect(DB_NAME)
print("\n" + "="*50)
print("  ✅  DATABASE SEEDED SUCCESSFULLY")
print("="*50)
print(f"  Medicines    : {conn2.execute('SELECT COUNT(*) FROM medicines').fetchone()[0]:,}")
print(f"  Out of stock : {conn2.execute('SELECT COUNT(*) FROM medicines WHERE stock=0').fetchone()[0]:,}")
print(f"  Low stock    : {conn2.execute('SELECT COUNT(*) FROM medicines WHERE stock BETWEEN 1 AND 9').fetchone()[0]:,}")
exp_count = conn2.execute("SELECT COUNT(*) FROM medicines WHERE expiry<?", (TODAY,)).fetchone()[0]
print(f"  Expired      : {exp_count:,}")
print(f"  Suppliers    : {conn2.execute('SELECT COUNT(*) FROM suppliers').fetchone()[0]:,}")
print(f"  Payments     : {conn2.execute('SELECT COUNT(*) FROM supplier_payments').fetchone()[0]:,}")
print(f"  Bills        : {conn2.execute('SELECT COUNT(*) FROM bills').fetchone()[0]:,}")
print(f"  Bill Items   : {conn2.execute('SELECT COUNT(*) FROM bill_items').fetchone()[0]:,}")
print("="*50)
print("\nNow run:  python main.py")
conn2.close()
