"""Etsy competitor research data (collected December 2026).

Method and limits: Etsy returns HTTP 403 to automated page requests, so listing pages could not be opened directly.
Every listing below was found through web search (Etsy pages indexed by the search engine). Titles and URLs are from
the search results. Price, review count, features and complaints are recorded ONLY when a search result tied them to
that listing; otherwise the field says 'Not visible'. No sales figures are given (sellers' own sales claims excluded).
Features in square brackets are taken from the listing title only.
"""

NV = "Not visible"

COMPETITORS = [
    # (name, url, price, reviews, features, frequencies, compatibility, differentiator, complaints, gaps)
    ("Biweekly Budget Template, Budget by Paycheck Spreadsheet, 3 Paycheck Month, Zero Based Budget Planner",
     "https://www.etsy.com/listing/1215666033/budget-by-paycheck-spreadsheet-google", "$5.99", NV,
     "[Budget by paycheck, zero-based budget, 3-paycheck months]", "Biweekly", "Excel & Google Sheets",
     "Explicitly handles 3-paycheck months", NV, "No sign of automatic pay-date generation or bill-to-paycheck assignment"),
    ("Ultimate Paycheck Budget Template, Incl Debt Payoff Tracker, Sinking Funds Planner & Subscription Dashboard",
     "https://www.etsy.com/listing/1492918869/ultimate-paycheck-budget-template-incl", NV, "4.6 stars, 448 reviews",
     "Paycheck budgeting, sinking funds, debt sheet, subscription dashboard",
     "Monthly, semi-monthly, biweekly, four-weekly, weekly", "Microsoft Excel",
     "Widest frequency support seen; Excel-first", NV, "Debt payoff method comparison not mentioned"),
    ("Paycheck Budget Planner, Google Sheets Budget Template, Monthly Budget Tracker, Weekly & Biweekly Budget",
     "https://www.etsy.com/listing/1599739877/budget-by-paycheck-budget-planner-google", NV, "4.7 stars, 237 reviews",
     "Paycheck planner, monthly budget, expense and spending tracker", "Weekly, biweekly", "Google Sheets (title)",
     "Buyer review credits it with helping pay off a debt", NV, "Google Sheets only per title; no semi-monthly in title"),
    ("Ultimate Budget by Paycheck Spreadsheet Google Sheets & Excel",
     "https://www.etsy.com/listing/1396683725/ultimate-budget-by-paycheck-spreadsheet", NV, "669 reviews",
     "Budget by paycheck, debt snowball calculator, savings planner", NV, "Google Sheets & Excel",
     "Large review base; snowball calculator", NV, "Avalanche option not mentioned"),
    ("Annual Budget Spreadsheet Excel (12 month)", "https://www.etsy.com/listing/1288918681/annual-budget-spreadsheet-excel-12-month",
     NV, "41 reviews", "Paycheck-to-paycheck budget, debt tracker (10 debts), sinking funds tracker (20 funds)", NV, "Excel",
     "Fixed-size trackers stated up front", NV, NV),
    ("Excel Budget by Paycheck Spreadsheet, Paycheck Budget Dashboard, Budget Tracker, Bi-weekly Budget Template Excel",
     "https://www.etsy.com/listing/1210131639/excel-budget-by-paycheck-spreadsheet", NV, NV,
     "[Paycheck budget, dashboard, budget tracker]", "Biweekly", "Excel", "Excel-native paycheck dashboard", NV, NV),
    ("Paycheck Budget Spreadsheet for Excel, Personal Expense Planner With Debt Payoff Tracker",
     "https://www.etsy.com/uk/listing/1590514549/paycheck-budget-spreadsheet-for-excel", "GBP 13.65 (sale GBP 6.82, UK page)", NV,
     "[Paycheck budget, expense planner, debt payoff tracker]", NV, "Excel", "Debt payoff included", NV, NV),
    ("Ultimate Budget by Paycheck Excel Spreadsheet, Debt Snowball, Savings Tracker",
     "https://www.etsy.com/listing/1197181706/ultimate-budget-by-paycheck-excel", NV, NV,
     "[Budget by paycheck, debt snowball, savings tracker]", NV, "Excel", "Snowball + savings in one file", NV, NV),
    ("Budget by Paycheck Spreadsheet, Google Sheets Budget Template, Biweekly Paycheck Budget Planner, Bill Calendar, Budget Tracker",
     "https://www.etsy.com/listing/1072856745/budget-by-paycheck-spreadsheet-google", NV, NV,
     "[Budget by paycheck, bill calendar, budget tracker]", "Biweekly", "Google Sheets", "Bill calendar", NV, "No Excel version per title"),
    ("Budget by Paycheck Google Sheets Template: Weekly, Bi-weekly, Monthly",
     "https://www.etsy.com/listing/1893538401/budget-by-paycheck-google-sheets", NV, NV,
     "[Budget by paycheck]", "Weekly, biweekly, monthly", "Google Sheets", "Three frequencies", NV, "Semi-monthly not listed"),
    ("Budget by Paycheck Spreadsheet, Google Sheets Bi-weekly Budget Template, Bill Calendar, Monthly Budget",
     "https://www.etsy.com/listing/1459401492/budget-by-paycheck-spreadsheet-google", NV, NV,
     "[Budget by paycheck, bill calendar, monthly budget]", "Biweekly", "Google Sheets", "Bill calendar", NV, NV),
    ("Biweekly Budget Spreadsheet: Ultimate Paycheck Template (Google Sheets)",
     "https://www.etsy.com/listing/1468112441/biweekly-budget-spreadsheet-ultimate", NV, NV,
     "[Biweekly paycheck template]", "Biweekly", "Google Sheets", NV, NV, NV),
    ("Paycheck Budget Spreadsheet Google Sheets Budget Template Excel Budget Tracker, Paycheck by Paycheck Weekly Budget Planner",
     "https://www.etsy.com/listing/1257957781/paycheck-budget-spreadsheet-google", NV, NV,
     "[Paycheck by paycheck budget, budget tracker]", "Weekly, biweekly", "Google Sheets & Excel (title)", NV, NV, NV),
    ("Paycheck Budget Spreadsheet Google Sheets Template for Monthly Weekly Biweekly Semi Monthly Budgeting, Income Expenses Subscription Tracker",
     "https://www.etsy.com/listing/1749721281/paycheck-budget-spreadsheet-google", NV, NV,
     "[Paycheck budget, income and expenses, subscription tracker]", "Monthly, weekly, biweekly, semi-monthly", "Google Sheets",
     "All four common frequencies + subscriptions", NV, "Google Sheets only per title"),
    ("Easy Biweekly Budget by Paycheck for Google Sheets, Paycheck Spreadsheet With Savings and Debt",
     "https://www.etsy.com/listing/1489401625/easy-biweekly-budget-by-paycheck-for", NV, NV,
     "[Biweekly paycheck budget, savings, debt]", "Biweekly", "Google Sheets", "Positioned as easy", NV, NV),
    ("Budget by Paycheck Google Sheets Spreadsheet Excel Monthly Budget Paycheck Expense Tracker Financial Planner",
     "https://www.etsy.com/listing/1796270821/budget-by-paycheck-google-sheets", NV, NV,
     "[Paycheck budget, monthly budget, expense tracker]", NV, "Google Sheets & Excel (title)", NV, NV, NV),
    ("Budget by Paycheck Planner Google Sheets Budget Spreadsheet Monthly Weekly Paycheck Budget Tracker Biweekly Bill Tracker",
     "https://www.etsy.com/listing/1877667633/budget-by-paycheck-planner-google-sheets", NV, NV,
     "[Paycheck planner, bill tracker]", "Monthly, weekly, biweekly", "Google Sheets", NV, NV, NV),
    ("Monthly Budget Spreadsheet Google Sheets Budget Planner Paycheck Budget Weekly Budget Template Savings Tracker Debt Tracker",
     "https://www.etsy.com/listing/1278818711/ultimate-paycheck-budget-for-google", NV, NV,
     "[Monthly + paycheck budget, savings tracker, debt tracker]", "Weekly", "Google Sheets", NV, NV, NV),
    ("Bill Calendar and Bill Tracker Spreadsheet for Google Sheets & Excel Monthly Bill Planner Payment Tracker",
     "https://www.etsy.com/listing/4376763290/bill-calendar-and-bill-tracker", NV, NV,
     "Bill calendar that fills every month from one entry; income and spending (search summary)", NV, "Google Sheets & Excel",
     "Enter a bill once, it repeats", NV, "No paycheck assignment mentioned"),
    ("Ongoing Monthly Bill Spreadsheet, ADHD Friendly Budget Tracker for Google Sheets & Excel, No Annual Reset",
     "https://www.etsy.com/listing/4301406396/ongoing-monthly-bill-spreadsheet-adhd", NV, NV,
     "Month and year dropdowns, automatic updates, no annual reset", NV, "Google Sheets & Excel",
     "No annual reset; ADHD-friendly positioning", "Reviewers note it does not work with older Excel versions",
     "Older-Excel compatibility"),
    ("Bill Tracker Budget Spreadsheet, Excel Bill Tracker, Monthly Bill Tracker Google Sheets, Bill Payment Calendar, Annual Expense Tracker",
     "https://www.etsy.com/listing/1295607451/bill-tracker-budget-spreadsheet-excel", NV, NV,
     "[Bill tracker, bill payment calendar, annual expense tracker]", NV, "Excel & Google Sheets", NV, NV, NV),
    ("Monthly Bill Tracker Excel Template", "https://www.etsy.com/listing/770666702/monthly-bill-tracker-excel-template-12",
     NV, NV, "[12-month bill tracker]", NV, "Excel", NV, NV, NV),
    ("Monthly Budget Spreadsheet Excel Google Sheets Budget Template Expense Tracker Digital Budget Planner",
     "https://www.etsy.com/listing/1466316784/monthly-budget-spreadsheet-excel-google", NV, NV,
     "[Monthly budget, expense tracker]", "Monthly", "Excel & Google Sheets", NV, NV, NV),
    ("Personal Finance Dashboard Excel, Income Expense Tracker, Editable Budget Template",
     "https://www.etsy.com/listing/1358486692/personal-finance-dashboard-excel-income", NV, NV,
     "[Dashboard, income and expense tracker]", NV, "Excel", "Dashboard-first", NV, NV),
    ("Monthly Budget Spreadsheet Excel Google Sheets Budget Dashboard Finance Tracker Personal Budget Planner Bill Calendar",
     "https://www.etsy.com/listing/1234074266/monthly-budget-spreadsheet-excel-google", NV, NV,
     "[Monthly budget, dashboard, bill calendar]", "Monthly", "Excel & Google Sheets", NV, NV, NV),
    ("Ultimate Budget Spreadsheet Excel Worksheet Google Sheet Template, Monthly Personal Finance Planner, Bill Tracker, Debt Tracker",
     "https://www.etsy.com/listing/1840615283/ultimate-budget-spreadsheet-excel", NV, NV,
     "[Monthly planner, bill tracker, debt tracker]", "Monthly", "Excel & Google Sheets", NV, NV, NV),
    ("Debt Snowball Excel Spreadsheet, Dave Ramsey Snowball Debt Spreadsheet, Debt Payoff Calculator",
     "https://www.etsy.com/listing/1015511518/debt-snowball-excel-spreadsheet-dave", NV, NV,
     "[Debt snowball, payoff calculator]", "n/a", "Excel", "Single-purpose debt tool", NV, "No budget; snowball only"),
]

MARKET = [
    "Prices seen in search results for paycheck and budget spreadsheets ran from about $1 to about $35, with most between "
    "$2 and $25. Many listings show 30-50 % 'sale' prices with countdowns, so the list price is rarely the price paid.",
    "The best-reviewed paycheck listings in the results showed 4.6 to 4.8 stars with several hundred reviews "
    "(for example 448, 669 and 237 reviews on three of the listings above). Two shops appeared with 906 and 662 reviews at 4.8 "
    "stars (shop names 255designsCo and CoplentyOfficial in the search summary; their exact listings were not confirmed).",
    "Titles repeat the same phrases: 'budget by paycheck', 'biweekly', 'Google Sheets', 'bill calendar', 'debt snowball'.",
]

COMPLAINTS = [
    "Excel compatibility: many listings are Google-Sheets-only and say so; buyers report 'formulas broke when I tried to move "
    "to Excel', 'won't open in Excel', and a template that 'doesn't work in Excel 2019' (checkboxes not visible).",
    "Older Excel versions: reviewers of one 'no annual reset' bill tracker note it does not work with older Excel versions "
    "(typical cause: newer functions such as dynamic arrays).",
    "Learning curve / setup complexity, and some formulas reported as not working in one bundle.",
    "Cosmetic: chart colours too light (one 4-star review).",
]

COMMON = ["Budget by paycheck (one column or tab per paycheck)", "Monthly budget vs actual", "Bill tracker or bill calendar",
          "Savings / sinking funds tracker", "Debt tracker, usually snowball", "Dashboard with charts",
          "Google Sheets version (most common platform)", "Weekly / biweekly support; fewer mention semi-monthly"]
PREMIUM = ["Many tabs in one file ('ultimate' bundles at the top of the range)", "Debt payoff calculators",
           "Subscription dashboards", "Excel + Google Sheets in one purchase", "Automatic dashboards and charts"]
MISSING = ["Pay dates generated from the real schedule (most ask the buyer to type each paycheck)",
           "Correct semi-monthly handling (fixed days, last day of month, weekend rule) alongside biweekly",
           "Bills assigned to the paycheck that must cover them, automatically",
           "Bill paid / overdue status driven by logged payments instead of a checkbox",
           "One transaction list as the single source of truth (no re-typing amounts in several tabs)",
           "Snowball AND avalanche compared, with stated assumptions",
           "Start in any month (no January-only budget year)",
           "Works in older desktop Excel (2016+) without dynamic arrays"]
