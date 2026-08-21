# 🛢️ Pipe Flow Pressure Drop Calculator

A Streamlit engineering app that estimates frictional pressure drop in pipe
flow using the Darcy-Weisbach equation. Users select a fluid (water, light
crude oil, or natural gas) and set pipe diameter, length, roughness, and flow
velocity in the sidebar; the app then computes the Reynolds number, Darcy
friction factor (laminar or Swamee-Jain turbulent correlation, chosen
automatically based on flow regime), and pressure drop, displays an
interactive Plotly chart of pressure drop versus velocity, and shows a
Pandas results table swept across a range of velocities — with input
validation so invalid values (e.g. zero diameter) produce a warning instead
of a crash.

**Live app:** _add your Streamlit Community Cloud URL here after deploying,
e.g. `https://your-app-name.streamlit.app`_

## Running locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Files

- `app.py` — the Streamlit application (calculations, chart, table, UI)
- `requirements.txt` — Python dependencies
- `README.md` — this file
