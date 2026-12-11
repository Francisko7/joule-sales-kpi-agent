"""
Paso 3: Cálculo de KPIs de ventas con pandas.

Lee los CSV de data/ y calcula:
  - Ventas mensuales por organización de ventas
  - Desviación frente al presupuesto (en € y en %)
  - Crecimiento frente al mes anterior (MoM, Month over Month)
  - Alertas: meses con una desviación peor que el umbral

Ejecutar desde la raíz del proyecto:
    python src/kpis.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Si las ventas quedan más de un 30% por debajo del presupuesto -> alerta
ALERT_THRESHOLD_PCT = -30.0


def load_data():
    """Carga los pedidos de venta y el presupuesto desde los CSV."""
    orders = pd.read_csv(
        DATA_DIR / "sales_orders.csv",
        dtype={"SalesOrganization": str, "SoldToParty": str},
        parse_dates=["CreationDate"],
    )
    budget = pd.read_csv(DATA_DIR / "budget.csv", dtype={"SalesOrganization": str})
    return orders, budget


def monthly_sales(orders):
    """Suma las ventas (NetAmount) por mes y organización de ventas."""
    orders = orders.copy()
    # 2026-09-14 -> "2026-09"
    orders["Month"] = orders["CreationDate"].dt.strftime("%Y-%m")
    return (
        orders.groupby(["Month", "SalesOrganization", "Region"], as_index=False)["NetAmount"]
        .sum()
        .rename(columns={"NetAmount": "Sales"})
    )


def sales_vs_budget(sales, budget):
    """Une ventas y presupuesto y calcula la desviación y el crecimiento."""
    df = sales.merge(budget, on=["Month", "SalesOrganization"], how="left")

    # Desviación frente al presupuesto
    df["Deviation"] = df["Sales"] - df["BudgetAmount"]
    df["DeviationPct"] = df["Deviation"] / df["BudgetAmount"] * 100

    # Crecimiento frente al mes anterior, dentro de cada organización
    df = df.sort_values(["SalesOrganization", "Month"])
    df["GrowthPct"] = df.groupby("SalesOrganization")["Sales"].pct_change() * 100

    return df.round(1).reset_index(drop=True)


def find_alerts(kpis, threshold=ALERT_THRESHOLD_PCT):
    """Devuelve los meses en los que la desviación es peor que el umbral."""
    return kpis[kpis["DeviationPct"] < threshold]


if __name__ == "__main__":
    orders, budget = load_data()
    kpis = sales_vs_budget(monthly_sales(orders), budget)

    print("\n📊 KPIs de ventas por mes y organización\n")
    print(kpis.to_string(index=False))

    print("\n💶 Ventas totales por región\n")
    print(kpis.groupby("Region")["Sales"].sum().sort_values(ascending=False).to_string())

    alerts = find_alerts(kpis)
    print(f"\n🚨 Alertas (desviación < {ALERT_THRESHOLD_PCT}%): {len(alerts)}\n")
    for _, row in alerts.iterrows():
        print(
            f"  - {row['Region']} ({row['SalesOrganization']}) en {row['Month']}: "
            f"{row['Sales']:,.0f} € vs presupuesto {row['BudgetAmount']:,.0f} € "
            f"({row['DeviationPct']:+.1f}%)"
        )