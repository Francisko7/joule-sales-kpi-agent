"""
Paso 2: Generador de datos de ventas de ejemplo (mock).

Crea dos ficheros CSV en la carpeta data/:
  - sales_orders.csv -> pedidos de venta (campos con nombres de la API A_SalesOrder de S/4HANA)
  - budget.csv       -> presupuesto mensual por organización de ventas

Ejecutar desde la raíz del proyecto:
    python src/generate_mock_data.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

# Semilla fija: así siempre se generan los MISMOS datos (resultados reproducibles)
random.seed(42)

# --- Datos maestros de ejemplo ------------------------------------------------
SALES_ORGS = {          # Organización de ventas -> región
    "1010": "España",
    "1020": "Portugal",
    "1030": "Francia",
}
CUSTOMERS = ["10100001", "10100002", "10100003", "10100004", "10100005", "10100006"]
MATERIALS = {           # Material -> precio unitario (EUR)
    "TG-1000": 120.0,   # Portátil
    "TG-2000": 45.0,    # Monitor
    "TG-3000": 15.0,    # Teclado
}

START = date(2026, 1, 1)
END = date(2026, 11, 30)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def generate_sales_orders():
    """Genera pedidos de venta aleatorios entre START y END."""
    orders = []
    order_number = 1000000
    day = START
    while day <= END:
        # Entre 8 y 12 pedidos al día
        for _ in range(random.randint(8, 12)):
            order_number += 1
            sales_org = random.choice(list(SALES_ORGS))
            material = random.choice(list(MATERIALS))
            quantity = random.randint(1, 10)
            net_amount = quantity * MATERIALS[material]

            # Tendencia: las ventas crecen un 1% cada mes
            net_amount *= 1 + 0.01 * (day.month - 1)

            # Anomalía intencionada: Francia (1030) cae un 40% en septiembre.
            # El agente deberá detectarla y explicarla en pasos posteriores.
            if sales_org == "1030" and day.month == 9:
                net_amount *= 0.6

            orders.append({
                "SalesOrder": str(order_number),
                "CreationDate": day.isoformat(),
                "SalesOrganization": sales_org,
                "Region": SALES_ORGS[sales_org],
                "SoldToParty": random.choice(CUSTOMERS),
                "Material": material,
                "RequestedQuantity": quantity,
                "NetAmount": round(net_amount, 2),
                "TransactionCurrency": "EUR",
            })
        day += timedelta(days=1)
    return orders


def generate_budget():
    """Presupuesto mensual por organización de ventas."""
    budget = []
    for month in range(1, 12):
        for sales_org in SALES_ORGS:
            budget.append({
                "Month": f"2026-{month:02d}",
                "SalesOrganization": sales_org,
                "BudgetAmount": 33000.0,
            })
    return budget


def save_csv(rows, filename):
    path = DATA_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"✅ {filename}: {len(rows)} filas -> {path}")
    



if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    save_csv(generate_sales_orders(), "sales_orders.csv")
    save_csv(generate_budget(), "budget.csv")