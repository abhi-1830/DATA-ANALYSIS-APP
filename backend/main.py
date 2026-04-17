import os
import uuid
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# --------------------------------------------------
# APP SETUP
# --------------------------------------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# EXPLANATION FUNCTIONS
# --------------------------------------------------
def explain_numeric(col_name, stats):
    q1 = stats["25%"]
    q3 = stats["75%"]
    mean = round(stats["mean"], 2)
    outliers = stats["outliers_count"]

    text = (
        f"For '{col_name}', most values lie between {q1} and {q3}. "
        f"The average value is {mean}. "
    )

    if outliers > 0:
        text += f"There are {outliers} unusual values (outliers)."
    else:
        text += "There are no significant outliers."

    return text


def explain_categorical(col_name, stats):
    top = stats["top"]
    freq = stats["freq"]
    total = stats["count"]
    percent = round((freq / total) * 100, 1)

    return (
        f"For '{col_name}', the most common category is '{top}', "
        f"covering about {percent}% of the data."
    )

# --------------------------------------------------
# PLOT FUNCTIONS
# --------------------------------------------------
def create_bar_plot(probs, col_name):
    plt.figure(figsize=(6, 4))
    plt.bar(probs.keys(), probs.values())
    plt.xticks(rotation=45, ha="right")
    plt.title(f"Distribution of {col_name}")
    plt.tight_layout()

    filename = f"{col_name}_bar.png"
    plt.savefig(filename)
    plt.close()
    return filename


def create_boxplot(series, col_name):
    plt.figure(figsize=(5, 3))
    plt.boxplot(series, vert=False)
    plt.title(f"Boxplot of {col_name}")
    plt.tight_layout()

    filename = f"{col_name}_box.png"
    plt.savefig(filename)
    plt.close()
    return filename

# --------------------------------------------------
# CORE ANALYSIS FUNCTION
# --------------------------------------------------
def analyze_dataframe(df: pd.DataFrame):
    report = []

    for col in df.columns:
        col_info = {
            "name": col,
            "dtype": str(df[col].dtype),
            "missing": int(df[col].isna().sum())
        }

        # ---------- NUMERIC ----------
        if pd.api.types.is_numeric_dtype(df[col]):
            desc = df[col].describe()

            Q1 = desc["25%"]
            Q3 = desc["75%"]
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR

            outliers = df[(df[col] < lower) | (df[col] > upper)][col]

            col_info["type"] = "numeric"
            col_info["stats"] = {
                "count": float(desc["count"]),
                "mean": float(desc["mean"]),
                "std": float(desc["std"]),
                "min": float(desc["min"]),
                "25%": float(Q1),
                "50%": float(desc["50%"]),
                "75%": float(Q3),
                "max": float(desc["max"]),
                "outliers_count": int(outliers.shape[0]),
                "lower_bound": float(lower),
                "upper_bound": float(upper),
            }

            col_info["explanation"] = explain_numeric(col, col_info["stats"])

        # ---------- CATEGORICAL ----------
        else:
            desc = df[col].describe()
            probs = df[col].value_counts(normalize=True).round(4).to_dict()

            col_info["type"] = "categorical"
            col_info["stats"] = {
                "count": int(desc["count"]),
                "unique": int(desc["unique"]),
                "top": desc["top"],
                "freq": int(desc["freq"]),
                "probabilities": probs,
            }

            col_info["explanation"] = explain_categorical(col, col_info["stats"])

        report.append(col_info)

    return report

# --------------------------------------------------
# ANALYZE API
# --------------------------------------------------
@app.post("/analyze")
async def analyze_file(file: UploadFile = File(...)):
    if file.filename.endswith(".csv"):
        df = pd.read_csv(file.file)
    elif file.filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(file.file)
    else:
        return {"error": "Only CSV or Excel allowed"}

    analysis = analyze_dataframe(df)

    return {
        "file_name": file.filename,
        "rows": df.shape[0],
        "columns": df.shape[1],
        "analysis": analysis,
    }

# --------------------------------------------------
# PDF DOWNLOAD API (WITH EXPLANATION + PLOTS)
# --------------------------------------------------
@app.post("/download-pdf")
async def download_pdf(file: UploadFile = File(...)):
    if file.filename.endswith(".csv"):
        df = pd.read_csv(file.file)
    elif file.filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(file.file)
    else:
        return {"error": "Invalid file"}

    analysis = analyze_dataframe(df)

    pdf_name = f"report_{uuid.uuid4().hex}.pdf"
    c = canvas.Canvas(pdf_name, pagesize=A4)
    width, height = A4
    y = height - 40

    # Header
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Statistical Analysis Report")
    y -= 30

    c.setFont("Helvetica", 10)
    c.drawString(40, y, f"File Name: {file.filename}")
    y -= 15
    c.drawString(40, y, f"Rows: {df.shape[0]} | Columns: {df.shape[1]}")
    y -= 30

    for col in analysis:
        if y < 200:
            c.showPage()
            y = height - 40

        c.setFont("Helvetica-Bold", 11)
        c.drawString(40, y, f"Column: {col['name']} ({col['dtype']})")
        y -= 15

        c.setFont("Helvetica", 10)
        c.drawString(40, y, f"Missing Values: {col['missing']}")
        y -= 15

        # Stats
        for k, v in col["stats"].items():
            if isinstance(v, dict):
                for sk, sv in v.items():
                    c.drawString(60, y, f"{sk}: {sv}")
                    y -= 12
            else:
                c.drawString(60, y, f"{k}: {v}")
                y -= 12

        y -= 10

        # Explanation
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(40, y, "Explanation:")
        y -= 12
        c.drawString(60, y, col["explanation"])
        y -= 20

        # Plot
        if col["type"] == "numeric":
            plot_file = create_boxplot(df[col["name"]], col["name"])
            c.drawImage(plot_file, 40, y - 120, width=300, height=120)
            y -= 140
        else:
            plot_file = create_bar_plot(col["stats"]["probabilities"], col["name"])
            c.drawImage(plot_file, 40, y - 150, width=300, height=150)
            y -= 170

        if os.path.exists(plot_file):
            os.remove(plot_file)

        y -= 20

    c.save()
    return FileResponse(pdf_name, media_type="application/pdf", filename="analysis_report.pdf")