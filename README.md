# Sales Analytics Dashboard

A professional, dark-themed sales analytics dashboard built with Streamlit, Pandas, and Plotly. Features interactive KPI cards, revenue trends, category breakdowns, top products, regional analysis, and full CSV upload/export capabilities.

---

## Features

### Core Analytics
- **KPI Cards** — Total Revenue, Total Orders, Average Order Value (AOV), Total Customers with period-over-period comparisons
- **Monthly Revenue Trend** — Interactive line chart with hover tooltips
- **Revenue by Category** — Donut chart with percentage contributions
- **Top 10 Products** — Ranked bar chart with detailed table (product, category, units sold, revenue)
- **Regional Sales** — Bar chart and summary table (revenue, orders, customers per region)

### Data Handling
- **CSV Upload** — Drag-and-drop CSV file upload with validation
- **Data Validation** — Checks required columns, handles missing values, converts types, detects duplicates
- **Data Quality Summary** — Reports rows processed, duplicates removed, invalid dates/numerics, negative quantities fixed
- **Filtered CSV Export** — Download currently filtered data with one click

### Interactive Filters (Sidebar)
- Date range picker
- Product category multi-select
- Region multi-select
- Product multi-select
- One-click "Clear All Filters" button

### Design
- Dark, professional theme with teal accent colors
- Responsive grid layout
- Hover effects on KPI cards
- Professional typography and spacing

---

## Installation

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)

### Steps

1. **Clone or navigate to the project directory:**
   ```bash
   cd C:\Users\Ourim\sales-dashboard
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the dashboard:**
   ```bash
   streamlit run app.py
   ```

4. **Open in browser:**
   The dashboard will be available at **http://localhost:8501**

---

## Data Format

The dashboard expects a CSV file with the following columns:

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `order_id` | string | Yes | Unique order identifier |
| `order_date` | date | Yes | Order date (YYYY-MM-DD format) |
| `customer_id` | string | Yes | Unique customer identifier |
| `product` | string | Yes | Product name |
| `category` | string | Yes | Product category |
| `quantity` | integer | Yes | Units sold (must be ≥ 1) |
| `unit_price` | float | Yes | Price per unit (must be > 0) |
| `region` | string | Yes | Sales region |

**Notes:**
- Additional columns are ignored.
- Missing values in required columns will cause those rows to be excluded.
- Negative or zero quantities are automatically corrected to 1.
- Invalid prices (≤ 0) cause the row to be dropped.
- Duplicate rows (same order_id, date, customer, product, category, quantity, price, region) are removed, keeping the first occurrence.
- The `total_revenue` column is computed automatically as `quantity × unit_price`.

---

## Sample Data

A `sample_sales.csv` file is included with ~1,000 realistic records spanning 6 months (January–June 2024), featuring:
- 4 regions: North, South, East, West
- 5 categories: Electronics, Clothing, Home & Garden, Sports, Books
- 25 products across categories
- 100 unique customers
- Realistic pricing and quantities

The dashboard automatically loads this file if no CSV is uploaded.

---

## Usage

1. **Launch** the application with `streamlit run app.py`
2. **Optional:** Upload your own CSV file using the file uploader at the top
3. **Filter** data using the sidebar controls (date range, category, region, product)
4. **Analyze** the KPIs, charts, and tables — all update in real-time
5. **Export** filtered results using the "Download Filtered Data (CSV)" button

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `streamlit: command not found` | Ensure pip installed packages to your PATH. Try `python -m streamlit run app.py` |
| Port 8501 in use | Streamlit will auto-pick another port (e.g., 8502). Check terminal output. |
| CSV upload fails | Verify your CSV has all 8 required columns with correct names. |
| Charts don't update | Check that filters aren't excluding all data. |
| Module import errors | Run `pip install -r requirements.txt` again. |

---

## Project Structure

```
sales-dashboard/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
├── sample_sales.csv    # Sample dataset (~1,000 rows)
└── README.md           # This file
```

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web app framework |
| `pandas` | Data manipulation |
| `numpy` | Numerical operations |
| `plotly` | Interactive visualizations |
| `python-dotenv` | Environment variable loading |

---

## License

This project is provided as-is for educational and professional use.

---

## Commands Quick Reference

```bash
# Install dependencies
pip install -r requirements.txt

# Run dashboard (standard)
streamlit run app.py

# Run dashboard (alternative if streamlit not in PATH)
python -m streamlit run app.py

# Run on specific port
streamlit run app.py --server.port 8501
```