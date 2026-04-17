import { useState } from "react";

/* ===== Chart.js imports ===== */
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend,
} from "chart.js";
import { Bar } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);

  /* ===== Analyze File ===== */
  const analyzeFile = async () => {
    if (!file) {
      alert("Please select a file");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch("http://localhost:8080/analyze", {
      method: "POST",
      body: formData,
    });

    const data = await res.json();
    setResult(data);
  };

  /* ===== Download PDF ===== */
  const downloadPDF = async () => {
    if (!file) {
      alert("Please select a file first");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch("http://localhost:8080/download-pdf", {
      method: "POST",
      body: formData,
    });

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "analysis_report.pdf";
    a.click();

    window.URL.revokeObjectURL(url);
  };
  /* ===== Plain-English Explanation Functions ===== */

const explainNumeric = (col) => {
  const q1 = col.stats["25%"];
  const q3 = col.stats["75%"];
  const mean = col.stats.mean.toFixed(2);
  const outliers = col.stats.outliers_count;

  let explanation = `Most values of "${col.name}" lie between ${q1} and ${q3}. `;
  explanation += `The average value is ${mean}. `;

  if (outliers > 0) {
    explanation += `There are ${outliers} unusual values (outliers).`;
  } else {
    explanation += `There are no significant outliers.`;
  }

  return explanation;
};

const explainCategorical = (col) => {
  const top = col.stats.top;
  const freq = col.stats.freq;
  const total = col.stats.count;
  const percent = ((freq / total) * 100).toFixed(1);

  return `The most common category in "${col.name}" is "${top}", representing about ${percent}% of the data.`;
};

  return (
    <div
      style={{
        padding: 30,
        maxWidth: 1100,
        margin: "auto",
        fontFamily: "Arial",
      }}
    >
      <h1>📊 Data Analysis Tool</h1>

      <input
        type="file"
        accept=".csv,.xlsx,.xls"
        onChange={(e) => setFile(e.target.files[0])}
      />
      <br /><br />

      <button disabled={!file} onClick={analyzeFile}>
        Analyze
      </button>
      <br /><br />

      <button disabled={!file} onClick={downloadPDF}>
        📄 Download PDF Report
      </button>

      {/* ===== RESULT SECTION ===== */}
      {result && (
        <div style={{ marginTop: 30 }}>
          <h2>📌 Dataset Summary</h2>
          <p><b>File:</b> {result.file_name}</p>
          <p><b>Rows:</b> {result.rows}</p>
          <p><b>Columns:</b> {result.columns}</p>

          <h2>📊 Column-wise Analysis</h2>

          {result.analysis.map((c, i) => (
            <div
              key={i}
              style={{
                background: "#f9f9f9",
                borderRadius: 8,
                padding: 15,
                marginBottom: 20,
                boxShadow: "0 2px 6px rgba(0,0,0,0.1)",
              }}
            >
              <h3>
                {c.name} <small>({c.dtype})</small>
              </h3>
              <p><b>Missing values:</b> {c.missing}</p>

              {/* ===== NUMERIC COLUMN ===== */}
              {c.type === "numeric" ? (
                <div>
                  <p>Count: {c.stats.count}</p>
                  <p>Mean: {c.stats.mean.toFixed(2)}</p>
                  <p>Std Dev: {c.stats.std.toFixed(2)}</p>
                  <p>Min: {c.stats.min}</p>
                  <p>25%: {c.stats["25%"]}</p>
                  <p>50% (Median): {c.stats["50%"]}</p>
                  <p>75%: {c.stats["75%"]}</p>
                  <p>Max: {c.stats.max}</p>
                  <p style={{ marginTop: 10, fontStyle: "italic", color: "#333" }}>
                    🧠 {explainNumeric(c)}
                  </p>
                   
                  <div
                    style={{
                      background: "#eef",
                      padding: 10,
                      borderRadius: 6,
                      marginTop: 10,
                    }}
                  >
                    <p>
                      🚨 <b>Outliers:</b> {c.stats.outliers_count}
                    </p>
                    <p>
                      Range: {c.stats.lower_bound} to {c.stats.upper_bound}
                    </p>
                  </div>
                </div>
              ) : (
                /* ===== CATEGORICAL COLUMN ===== */
                <div>
                  <p>
                    <b>Unique:</b> {c.stats.unique} |{" "}
                    <b>Most common:</b> {c.stats.top} ({c.stats.freq})
                  </p>
                  <p style={{ marginTop: 10, fontStyle: "italic", color: "#333" }}>
                    🧠 {explainCategorical(c)}
                  </p>

                  {/* BAR CHART */}
                  <Bar
                    data={{
                      labels: Object.keys(c.stats.probabilities),
                      datasets: [
                        {
                          label: "Probability",
                          data: Object.values(c.stats.probabilities),
                          backgroundColor: "#4e79a7",
                        },
                      ],
                    }}
                    options={{
                      responsive: true,
                      plugins: {
                        legend: { display: false },
                      },
                    }}
                  />

                  {/* TEXT VALUES */}
                  <ul>
                    {Object.entries(c.stats.probabilities).map(([k, v]) => (
                      <li key={k}>
                        {k}: {v}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default App;