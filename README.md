# Sindh Water Dashboard

An interactive Streamlit dashboard and Python analysis of groundwater quality across seven districts of Sindh, Pakistan, built on 1,795 lab-tested water samples.

## Features

- Interactive dashboard with five pages: Overview, Map and Geography, Water Parameters, District Comparison, and Data Explorer
- Sidebar filters for district, drinking status, and WQI range
- District-wise comparison of WQI, TDS, pH, and arsenic
- Failure analysis for 11 water quality parameters
- K-Means clustering of samples with PCA visualization

## Dataset

- **File:** `Sindh_Water_Quality_Master_Analysis.xlsx` (sheet: `Master_Data`)
- **Size:** 1,795 samples, 32 columns
- **Districts:** Dadu, Jacobabad, Khairpur, Mirpurkhas, Naushero Feroze, Sanghar, Shikarpur
- **Parameters:** turbidity, pH, EC, TDS, hardness, nitrate, fluoride, iron, arsenic, total coliform, E. coli

## Key Insights

- 75% of samples are unsuitable for drinking.
- Bacterial contamination is the most common issue (71% fail total coliform, 48% fail E. coli).
- Arsenic is concentrated in Khairpur (average 22 µg/L vs. under 3 µg/L elsewhere).
- Mirpurkhas has the highest average WQI (poorest quality); Shikarpur has the lowest.
- K-Means (K = 2) separates a high-salinity group of 257 samples from the rest.

## Tech Stack

Python, pandas, numpy, matplotlib, seaborn, plotly, scikit-learn, Streamlit

## Installation

```bash
git clone https://github.com/<your-username>/sindh-water-dashboard.git
cd sindh-water-dashboard
pip install pandas numpy matplotlib seaborn plotly scikit-learn streamlit openpyxl
```

## Usage

Run the dashboard:

```bash
streamlit run app.py
```

To view the full analysis, open the Jupyter notebook and run the cells from top to bottom.

## Limitations

- 1,773 of 1,795 samples come from hand pumps, so other water sources cannot be compared.
- Sample counts differ across districts (508 in Khairpur vs. 103 in Sanghar).

## Author

**Nisa Nayab**
