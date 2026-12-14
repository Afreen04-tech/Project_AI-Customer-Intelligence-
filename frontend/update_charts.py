from pathlib import Path
import re

path = Path("src/App.jsx")
code = path.read_text(encoding="utf-8")

new_filters = '''  const edaCharts = charts.filter(chart => {
    const title = String(chart.title || "").toLowerCase();

    return (
      title.includes("monthly revenue trend") ||
      title.includes("revenue by product") ||
      title.includes("churn distribution") ||
      title.includes("revenue by customer") ||
      title.includes("tenure vs total spend")
    );
  });

  const mlCharts = charts.filter(chart => {
    const title = String(chart.title || "").toLowerCase();

    return (
      title.includes("revenue model comparison") ||
      title.includes("churn model comparison") ||
      title.includes("customer segment distribution")
    );
  });

  const allCharts = [...edaCharts, ...mlCharts];
'''

pattern = r'  const edaCharts = charts\.filter\(chart => \{.*?  const allCharts = charts;'
code, count = re.subn(pattern, lambda m: new_filters.rstrip(), code, count=1, flags=re.S)

if count != 1:
    raise SystemExit("Chart filter update failed. File not changed.")

code, home_count = re.subn(r'allCharts\.slice\(0,\s*4\)', 'allCharts', code, count=1)

if home_count != 1:
    raise SystemExit("Home dashboard update failed. File not changed.")

path.write_text(code, encoding="utf-8")
print("Successfully updated: 5 EDA + 3 ML = 8 charts.")
