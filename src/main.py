"""
Paso 4: El agente de KPIs como API REST (FastAPI).

Expone los KPIs calculados en kpis.py a través de HTTP, para que
otros sistemas (como SAP Joule) puedan consultarlos.

Arrancar desde la raíz del proyecto:
    uvicorn src.main:app --reload

Documentación interactiva (Swagger):
    http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, HTTPException

from src.kpis import find_alerts, load_data, monthly_sales, sales_vs_budget

app = FastAPI(
    title="Joule Sales KPI Agent",
    description="Agente externo de análisis de KPIs de ventas para SAP Joule.",
    version="0.1.0",
)

# Calculamos los KPIs una vez al arrancar (los datos mock no cambian)
_orders, _budget = load_data()
KPIS = sales_vs_budget(monthly_sales(_orders), _budget)


def to_records(df):
    """Convierte un DataFrame en una lista de diccionarios (JSON).

    NaN no es válido en JSON, así que lo cambiamos por None (null).
    """
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@app.get("/health")
def health():
    """Comprueba que el agente está vivo."""
    return {"status": "ok"}


@app.get("/kpis")
def get_kpis(sales_org: str | None = None, month: str | None = None):
    """KPIs mensuales. Filtros opcionales: sales_org (ej. 1030) y month (ej. 2026-09)."""
    df = KPIS
    if sales_org:
        df = df[df["SalesOrganization"] == sales_org]
    if month:
        df = df[df["Month"] == month]
    if df.empty:
        raise HTTPException(status_code=404, detail="No hay datos para esos filtros")
    return to_records(df)


@app.get("/alerts")
def get_alerts(threshold: float = -30.0):
    """Meses cuya desviación frente al presupuesto es peor que el umbral (en %)."""
    return to_records(find_alerts(KPIS, threshold))


@app.get("/summary")
def get_summary():
    """Resumen global: ventas totales, presupuesto, desviación y nº de alertas."""
    total_sales = float(KPIS["Sales"].sum())
    total_budget = float(KPIS["BudgetAmount"].sum())
    return {
        "total_sales": round(total_sales, 2),
        "total_budget": round(total_budget, 2),
        "deviation_pct": round((total_sales - total_budget) / total_budget * 100, 1),
        "sales_by_region": KPIS.groupby("Region")["Sales"].sum().round(2).to_dict(),
        "alerts": len(find_alerts(KPIS)),
    }