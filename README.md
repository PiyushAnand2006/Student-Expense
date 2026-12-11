# 💰 Student Wallet — Student Spending & Budgeting Survey

An end-to-end data analytics project: we **collected real survey responses from 79 college students**, **cleaned and explored** them in Python, and built an **interactive Power BI dashboard** that shows how students receive, budget, spend and save money.

![Student Wallet dashboard](docs/dashboard.jpg)

---

## Table of contents

1. [Project pipeline](#1-project-pipeline)
2. [Repository structure](#2-repository-structure)
3. [Step 1: Real-world data collection](#3-step-1-real-world-data-collection)
4. [Step 2: Data cleaning (Python / pandas)](#4-step-2-data-cleaning-python--pandas)
5. [Step 3: Exploratory analysis & outlier detection](#5-step-3-exploratory-analysis--outlier-detection)
6. [Step 4: Power BI data model](#6-step-4-power-bi-data-model)
7. [Step 5: The interactive dashboard](#7-step-5-the-interactive-dashboard)
8. [Key insights](#8-key-insights)
9. [How to run it yourself](#9-how-to-run-it-yourself)
10. [Limitations & future work](#10-limitations--future-work)

---

## 1. Project pipeline

```mermaid
flowchart LR
    A["📝 Online survey form<br/>79 student responses"] --> B["📄 Raw CSV export<br/>15 columns"]
    B --> C["🐍 Jupyter notebook<br/>rename · impute · fix types"]
    C --> D["✅ Cleaned CSV<br/>14 columns, no nulls"]
    C --> E["📊 EDA<br/>histograms · boxplots · IQR outliers"]
    D --> F["⚙️ Power Query<br/>final quality fixes · reshape"]
    F --> G["🧮 Semantic model<br/>2 tables · DAX measures"]
    G --> H["📈 Interactive Power BI dashboard"]
```

| Stage | Tool | Input | Output |
|---|---|---|---|
| Collection | Online survey form | Students' answers | `Student Wallet_ Student Spending & Budgeting Survey  .csv` |
| Cleaning | Python, pandas | Raw CSV | `cleaned_Student Wallet & Budgeting Survey.csv` |
| Exploration | seaborn, matplotlib | Cleaned data | Charts and outlier report in `Student expense.ipynb` |
| Modelling | Power Query (M), DAX | Cleaned CSV | `powerbi/StudentWallet.SemanticModel/` |
| Dashboard | Power BI Desktop | Semantic model | `powerbi/StudentWallet.pbip` |

---

## 2. Repository structure

```
Student Wallet_ Student Spending & Budgeting Survey/
├── Student Wallet_ Student Spending & Budgeting Survey  .csv   # raw survey export (untouched)
├── Student expense.ipynb                                       # cleaning + EDA notebook
├── cleaned_Student Wallet & Budgeting Survey.csv               # cleaned dataset (dashboard source)
├── docs/
│   └── dashboard.jpg                                           # dashboard screenshot
└── powerbi/
    ├── StudentWallet.pbip                                      # ▶ open this in Power BI Desktop
    ├── StudentWallet.SemanticModel/                            # data model (TMDL): tables, measures, Power Query
    ├── StudentWallet.Report/                                   # report layout (PBIR): pages, visuals, theme
    └── build_pbip.py                                           # script that generates the model + report
```

The dashboard is saved as a **Power BI Project (`.pbip`)** rather than a single `.pbix` file. The model and report are stored as readable text files, so changes can be reviewed in Git like normal code.

---

## 3. Step 1: Real-world data collection

The data was collected first-hand with an **online questionnaire** shared with college students. Responses came in between **20 and 24 October 2026**. The form's responses were exported to CSV.

- **Responses:** 79 students
- **Questions:** 14, plus an automatic timestamp
- **Currency:** Indian Rupees (₹)

### What we asked

| # | Survey question | Type | Column after cleaning |
|---|---|---|---|
| 1 | Which year of study are you in? | Choice (1st–4th year) | `academic_year` |
| 2 | Where do you currently live? | Choice (With family / Hostel / PG) | `accommodation` |
| 3 | How much money did you receive or earn in total? | Number (₹) | `received_amount` |
| 4 | Food, snacks, cafés and food delivery | Number (₹) | `food_expense` |
| 5 | Transport: fuel, bus/metro, cabs, autos | Number (₹) | `transport_expense` |
| 6 | Shopping, entertainment & subscriptions (clothes, movies, OTT, apps) | Number (₹) | `lifestyle_expenses` |
| 7 | College supplies & learning (stationery, books, courses) | Number (₹) | `education_expenses` |
| 8 | Everything else (personal care, mobile recharge, …) | Number (₹) | `other_expenses` |
| 9 | Housing: hostel / PG rent and mess fees | Number (₹) | `housing_rent` |
| 10 | What was your planned spending budget? | Number (₹) | `monthly_budget` |
| 11 | How much did you save? | Number (₹) | `savings` |
| 12 | Do you usually stay within your budget? | Always / Usually / Sometimes / Rarely / I do not set a budget | `under_budget` |
| 13 | How often do you run out of money before your next allowance or income? | Never / Rarely / Sometimes / Often | `budget_exceed` |
| 14 | Which payment method do you use most often? | UPI / Cash / Debit-Credit card | `payment_mode` |

### Why real-world data is messy

Because the data came from real people typing into a form, it had the usual problems:

- Optional questions were left **blank**. 47 of 79 students skipped the budget question.
- Column headers were the **full question text**, with stray spaces and ₹ symbols.
- Number answers were stored as **text**.
- Some answers were **extreme or joke values**. One student entered a "received amount" hundreds of digits long, which becomes *infinity* when converted to a number.

---

## 4. Step 2: Data cleaning (Python / pandas)

📓 Notebook: [`Student expense.ipynb`](Student%20expense.ipynb), section **"Data Cleaning"**

| Step | What we did | Why |
|---|---|---|
| 1. Load & inspect | `pd.read_csv`, then `df.shape` → **(79, 15)**, `df.isnull().sum()` | Understand size and gaps |
| 2. Rename columns | Long question text → short snake_case names (table above) | Code-friendly, readable column names |
| 3. Drop `Timestamp` | Removed the column | Submission time isn't part of the analysis |
| 4. Missing **housing rent** (1 blank) | Filled with the column **mean (₹10,769)** | Keep the row. Only one value was missing |
| 5. Missing **monthly budget** (47 blanks) | Filled with that student's **`received_amount`** | Assumption: a student's budget ≈ the money they receive |
| 6. Fix data types | `received_amount`, `monthly_budget`, `housing_rent`, `savings` → `float64` | They were stored as text. Float handles very large values that `int64` can't |
| 7. Validate savings | Checked `savings > received_amount` → **0 rows** | No one saved more than they received |
| 8. Missing **savings** (6 blanks) | Filled with **0** | Assume a blank means nothing was left over |
| 9. Final check & export | `isnull().sum()` → all zeros; saved to `cleaned_Student Wallet & Budgeting Survey.csv` | Clean, analysis-ready file |

**Result:** 79 rows × 14 columns with no missing values.

---

## 5. Step 3: Exploratory analysis & outlier detection

📓 Notebook section **"EDA and Outliers Detection"**

**Charts produced:**
- **Histograms + KDE:** the distribution of each money column. All are strongly **right-skewed**: most students spend little, and a few spend a lot.
- **Boxplots & violin plots:** show the outliers visually.
- **Correlation heatmap:** how the financial variables relate to each other.
- **Count plots:** year, accommodation, budgeting habits and payment mode.
- **Scatter plots:** income vs budget, income vs savings, budget vs savings.

**IQR outlier rule:** a value is an outlier if it is below Q1 − 1.5·IQR or above Q3 + 1.5·IQR. It flagged roughly **9–14 % of values** in most money columns. For example, `received_amount` has an upper fence of about ₹28.6K, and the largest answer is ₹10,00,000.

> **Design decision:** we did **not** delete these outliers. Some are genuine (hostel or PG students really do spend more). Removing them would bias a small 79-person sample. Instead, the dashboard uses **medians**, which are robust to extreme values, rather than averages.

---

## 6. Step 4: Power BI data model

The cleaned CSV is loaded with **Power Query**, which applies a few final quality fixes before the data reaches the dashboard. The original CSV files are never modified.

### Power Query steps (`Survey` table)

1. Read the cleaned CSV and promote headers.
2. Replace the single `inf` (the joke "received amount") with **blank** so it can't break calculations.
3. Convert all money columns to numbers, turning any leftover conversion errors into blanks.
4. Add a `Respondent ID` (1–79).
5. Add `Total Expense` = food + transport + lifestyle + education + other + housing.
6. Add hidden **sort-order** columns so answers appear in logical order (*Never → Rarely → Sometimes → Often*), not alphabetical order.
7. Shorten two long labels so they fit on chart axes: *PG / rented accommodation → PG / Rented*, and *I do not set a budget → No budget set*.

### Tables

| Table | Grain | Purpose |
|---|---|---|
| `Survey` | 1 row per student (79) | All answers, plus total expense and sort columns |
| `ExpenseBreakdown` | 1 row per student per category (79 × 6 = 474) | The six expense columns **unpivoted** into `Category` / `Amount`, so one chart can compare categories |

The two tables are joined on `Respondent ID` (many-to-one). Because of this, a filter on `Survey` (year, accommodation, payment mode) also filters the category chart.

### DAX measures

| Measure | Formula (simplified) |
|---|---|
| Respondents | `COUNTROWS(Survey)` |
| Median Monthly Budget | `MEDIAN(Survey[Monthly Budget])` |
| Median Monthly Spend | `MEDIAN(Survey[Total Expense])` |
| Median Money Received | `MEDIAN(Survey[Received Amount])` |
| Median Savings | `MEDIAN(Survey[Savings])` |
| % Saving Something | share of students with savings > 0 |
| % Often Over Budget | share of students who *often* run out of money |
| Median Spend (by category) | `MEDIAN(ExpenseBreakdown[Amount])` |

---

## 7. Step 5: The interactive dashboard

**Layout:**
- **Left sidebar (navy):** the title and three **checkbox filters**: Academic Year, Accommodation and Payment Mode. Each has *Select all*, and Ctrl+click picks several values.
- **KPI cards:** Respondents · Median Monthly Budget · Median Monthly Spend · Median Savings · % Often Over Budget.
- **Charts:**
  - Typical monthly spend by **category** (median ₹)
  - Spend by **accommodation** type
  - **Payment mode** split (donut)
  - **Budget vs spend** by academic year
  - How often students **go over** their budget, and how often they **stay under** it

**Interactivity:**
- Every filter updates every visual.
- Clicking any bar or donut slice **cross-filters** the rest of the page. For example, clicking *Hostel* shows that hostel students' biggest cost is rent (≈ ₹10K median).
- The chart order stays logical when you filter, thanks to the hidden sort columns.

**Design:** a custom theme (indigo/amber palette, rounded white panels with soft shadows, light grey page) is stored in `powerbi/StudentWallet.Report/StaticResources/RegisteredResources/StudentWallet.json`.

---

## 8. Key insights

All figures are for the 79 respondents. ₹ values are medians.

| # | Insight |
|---|---|
| 1 | The **typical student budgets ₹4,000** a month, but the median total spend is **₹8,059**. |
| 2 | **Food is the biggest everyday cost** (₹2,000 median), well ahead of transport and lifestyle (₹500 each). |
| 3 | **Where you live matters most:** students living with family spend about **₹4.3K**, while hostel (**₹14.9K**) and PG (**₹14.3K**) students spend more than 3× as much, mainly because of rent and mess fees. |
| 4 | **UPI dominates:** 72 of 79 students (**91 %**) pay mostly with UPI. Cash and cards are marginal. |
| 5 | **Saving is rare:** the median saving is **₹0**, and only **34 %** of students saved anything. |
| 6 | **Money runs short:** **59 %** of students run out of money *sometimes* or *often* before their next allowance, and **25 %** do so *often*. |
| 7 | From 2nd year onward, median spend is consistently **well above** the median budget. Spending seems to grow faster than planning. |

---

## 9. How to run it yourself

### Re-run the cleaning & EDA
```bash
pip install pandas numpy seaborn matplotlib jupyter
```
```bash
jupyter notebook "Student expense.ipynb"
```
Running all cells regenerates `cleaned_Student Wallet & Budgeting Survey.csv` and the EDA charts.

### Open the dashboard
1. Install **Power BI Desktop** (free, Windows).
2. Open `powerbi/StudentWallet.pbip`.
3. If you see a yellow *"needs to be refreshed"* banner, click **Refresh now** (twice if a second banner appears) to load the CSV.

> ⚠️ **Moved the folder?** The Power Query source uses the CSV's full path. Re-run the generator (below), or change the path in *Transform data → Survey → Source*.

### Regenerate the Power BI project from code
```bash
python powerbi/build_pbip.py
```
This rebuilds the model and report from scratch and points the data source at the CSV in this folder. **Any edits made in Power BI Desktop are overwritten.** Pick one place to make changes: the script or Desktop.

---

## 10. Limitations & future work

**Limitations:**
- **Small, self-selected sample:** 79 students from one survey link, so the results are not representative of all students.
- **Imputation assumptions:**
  - 47 budgets were filled with the amount received, so the "budget" figures are partly estimated.
  - One missing rent value was filled with the mean.
  - Missing savings were set to 0.
- **Self-reported numbers:** some answers are clearly unrealistic (the ₹10L budget, the "infinite" income). We kept them and used medians rather than delete them, but a stricter validation rule in the form would prevent them.
- **The survey doesn't state a time period** (monthly or yearly), so different students may have answered for different periods.

**Possible improvements:**
- Add **number validation** (min/max) and make the budget question **required** in the form.
- Collect data over several months to show **trends** over time.
- Add a *Details* page with a respondent-level table and drill-through.
- Publish to the **Power BI Service** for sharing on the web.

---

*Built with Python (pandas, seaborn), Power Query, DAX and Power BI Desktop.*
