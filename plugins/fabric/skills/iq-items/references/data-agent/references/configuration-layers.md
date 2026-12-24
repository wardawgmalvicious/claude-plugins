# Fabric Data Agent: the four configuration layers in full

Split out of [data-agent.md](../data-agent.md), which carries the
summary table and the hard limits. This file holds Microsoft's recommended
structure for each layer plus worked examples. A second, end-to-end example
covering all four layers for one agent is in
[../assets/example-retail-agent.md](../assets/example-retail-agent.md).

Data agents use a layered instruction architecture. Each layer has a specific job — don't conflate them.

## 1. Agent instructions (top-level)

Applies across every data source the agent touches. Microsoft recommends the following markdown structure — author the instructions as a single blob using these headers:

```md
## Objective
Help users analyze retail sales performance and customer behavior across
regions and product categories.

## Data sources
- Use `SalesLakehouse` for product catalog, transactions, and inventory.
- Use `FinanceWarehouse` for margin, cost of goods sold, and budget.
- Use `CustomerModel` (Power BI semantic model) for segmentation, loyalty tier,
  and lifetime value.
- Prefer `CustomerModel` over `SalesLakehouse` for anything customer-facing
  (names, segments, tiers). Only drop to `SalesLakehouse` when the user asks
  for raw transaction details.

## Key terminology
- `GMV` = Gross Merchandise Value (before returns and discounts).
- `NMV` = Net Merchandise Value (after returns, before discounts).
- `AOV` = Average Order Value.
- "Active customers" = customers with at least one purchase in the last
  90 days, unless the user specifies a different window.
- Fiscal year starts 1 February. Q1 = Feb-Apr, Q2 = May-Jul, Q3 = Aug-Oct,
  Q4 = Nov-Jan.

## Response guidelines
- Default to concise summaries. Show tables only when the user asks to "list",
  "show", or "break down".
- When returning currency values, always include the currency code.
- When a result has fewer than 5 rows, describe it in prose instead of a table.
- If a question is ambiguous (e.g., "sales" — gross or net?), ask one
  clarifying question before answering.

## Handling common topics
- Questions about **financial performance** (revenue, margin, budget variance):
  route to `FinanceWarehouse` first.
- Questions about **product performance** (units sold, category mix, top
  sellers): route to `SalesLakehouse`.
- Questions about **customers** (segments, churn, loyalty): route to
  `CustomerModel`. Join to `SalesLakehouse` only if the user asks for
  transaction-level detail alongside the segmentation.
- For "top N" questions without a metric, default to ranking by NMV.
```

Keep this blob focused on cross-source routing and business-wide terminology. Source-specific query logic belongs in the data source instructions layer (below).

**For a semantic model source, this blob reaches the DAX through the
rewritten question.** Learn's semantic model best-practices page said
agent-level instructions are not passed to the DAX generation tool (step
8, read 2026-10-16). The page that has since replaced it says to keep
model-specific query rules in data source instructions, not here
([Configure semantic model sources](https://learn.microsoft.com/fabric/data-science/data-agent-semantic-model-sources),
2026-12-15). Yet the orchestrator rewrites the question before it calls
that tool, and the blob shapes the rewrite, for better and for worse. In
one client estate on 2026-10-15, testing one Direct Lake model, each
fault below showed in one or two of twelve answers and was gone the
round after its fix:

- **A scope line is read as all the model holds.** A line listing the
  model's measures drew refusals of questions by item, saying the model
  held no items, one in 4.3 s with no query run. Naming the breakdowns
  too, by date, item, customer and the like, and adding "Query the model
  before saying it cannot answer a question" ended them.
- **The agent works out relative dates itself.** "This year" became a
  range from the previous year's 1 January, and "last month" a month
  seven months off. The fix: "Never work out a date yourself: pass a
  period such as this year or last month to the query as written, ask it
  to return the dates it covers, and name the period from those." The
  rewritten question then asked for last month's figure and the dates it
  covered, and the DAX took the period from the model's own today
  measure.
- **On the standard runtime, asking for the dates can bring back empty
  rows.** Its DAX set the dates as never-blank `SUMMARIZECOLUMNS`
  columns, so a breakdown returned every calendar month and every item
  ever ordered, and the answers read an empty month at $0 as the lowest.
  The preview runtime's DAX made them measures guarded by
  `IF(NOT ISBLANK(…))` and kept no empty row. The DAX fix wraps each
  helper column in `IGNORE`, which leaves it out of the blank-row test:
  `"Month Start", IGNORE ( MIN ( 'Date'[Date] ) )` (Learn's
  SUMMARIZECOLUMNS and IGNORE pages, read 2026-10-15). Measured before
  advanced DAX generation reached the standard runtime, and not retested
  since.
- **On the preview runtime, no instruction removes the result-file
  line** that ends an answer:
  [data-agent-mcp.md § What an answer carries](data-agent-mcp.md#what-an-answer-carries).
- **Naming a measure here did not keep the agent off its neighbour**, an
  older measure with a year-to-date variant the named one lacked: four
  right answers in a row read as a fix, and the next round held two
  misses (observed 2026-12-21, one client estate). Learn's page above
  lists model-specific measure guidance in agent instructions, and
  overlapping measures, among its pitfalls. The model's side is
  `pbi-items`' `references/tmdl/references/ai-instructions.md` § "Date
  and time rules".

So for a semantic model source, use this blob to shape the question the
DAX tool receives: periods passed as the user wrote them, breakdowns
named, and a query before any refusal. Keep business logic in the
model's AI instructions, or, where the source is configured in the
agent, in its data source instructions (§ 2), and re-read the DAX after
any change, since one line can help on one runtime and hurt on the other.

## 2. Data source instructions (per-source)

Applies only when the agent routes a question to that specific source. This is where source-specific query logic belongs — **not** in the agent-level blob.

Microsoft's recommended structure:

```md
## General knowledge
This lakehouse contains all POS transactions from our retail stores and our
e-commerce site. It does not contain wholesale orders — those live in the
B2B warehouse. Data is refreshed nightly; expect a 24-hour lag.

## Table descriptions
- `sales_fact`: one row per line item. Key columns: `store_id`, `product_id`,
  `customer_id`, `sale_date`, `quantity`, `unit_price`, `discount_amount`,
  `channel` ('store' or 'online'), `return_flag`.
- `product_dim`: product catalog. Key columns: `product_id`, `category`,
  `subcategory`, `brand`, `launch_date`, `is_active`.
- `store_dim`: stores. Key columns: `store_id`, `region`, `country`,
  `open_date`, `store_format` ('flagship', 'standard', 'outlet').
- `date_dim`: calendar with fiscal-year mapping. Always join on `sale_date`.

## When asked about
- **Returns**: filter `sales_fact` to `return_flag = 1`. Do NOT use negative
  quantities to identify returns — we store returns as separate rows.
- **Online vs in-store**: use `channel` on `sales_fact`. Don't infer from
  store attributes.
- **New product performance**: join `product_dim` and filter to products where
  `launch_date` is within the last 90 days.
- **Discontinued products**: `is_active = 0` on `product_dim`. Always exclude
  these from "current assortment" questions.
- **Regional comparisons**: always join through `store_dim` on `region`,
  never through a raw string in `sales_fact`.
```

For a semantic model data source this layer is **preview**, up to 15,000
characters ([Configure semantic model sources](https://learn.microsoft.com/fabric/data-science/data-agent-semantic-model-sources),
2026-12-15). It needs Write on the model, and a model with Prep data for
AI settings must have them imported: the AI instructions arrive here as
a copy, and the agent stops reading the model's own. Without the import
this layer isn't available for such a model: put the content in its AI
instructions and TMDL metadata.

## 3. Data source descriptions

**Data source routing is GA as of August 2026** — the agent selects the most relevant lakehouse / warehouse / semantic model / KQL database per question, using schema metadata, source descriptions, example queries, and routing rules. Everything you write in this layer feeds that decision.

A short summary the agent uses to **decide which source to route a question to**. One or two sentences focused on:

- What's in the source
- What questions it can answer
- What distinguishes it from other sources

Good descriptions:

```text
SalesLakehouse — All retail POS and e-commerce transactions since 2021, at
line-item grain. Use for any question about units sold, revenue at the
transaction level, store performance, channel mix, or product sell-through.

FinanceWarehouse — Monthly aggregated financial data: revenue, cost of goods
sold, operating expense, margin, budget, and variance. Use for any P&L-shaped
question or anything involving budget vs. actual.

StoreTelemetryKQL — Eventhouse KQL database of store-device telemetry since
2024: footfall counts, POS terminal uptime and error events, at one-minute
grain. Use for device health, outages, or foot traffic by hour. Do NOT use
for sales figures — route those to SalesLakehouse.
```

A semantic model source's description is preview too, on the same
conditions as its instructions (§ 2). Where the source can't be
configured in the agent, route to it from the agent instructions, as §1
routes `CustomerModel`.

Weak descriptions ("contains sales data") make the agent guess at routing. Always say what the source IS good for AND what it ISN'T.

## 4. Example queries (few-shot)

Paired question + correct query. The agent retrieves the most relevant examples per user question, "typically the top four" ([Learn's example queries page](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-example-queries), 2026-12-10), and uses them as guidance.

A **query template** (preview) is a parameterized example query that
answers a family of questions, such as any region or period. That page
and [Data agent context](https://learn.microsoft.com/fabric/data-science/data-agent-context)
put templates on the **preview runtime** only (2026-12-15), where the
standard runtime keeps static queries. The semantic model sources page,
which documents DAX templates, names no runtime for them.

Up to **100 example queries per data source**. Add examples for:

- Common questions stakeholders actually ask
- Questions where the obvious query is wrong (e.g., returns stored as separate rows, not negative quantities)
- Questions with non-trivial business logic (fiscal calendar edge cases, exclusion rules, multi-fact comparisons)

Example for a lakehouse data source:

```sql
-- Q: What were total net sales for fiscal Q3 this year by region?
SELECT
     s.region
    ,SUM((f.quantity * f.unit_price) - f.discount_amount) AS net_sales
FROM sales_fact f
    JOIN store_dim s  ON f.store_id = s.store_id
    JOIN date_dim d   ON f.sale_date = d.date
WHERE d.fiscal_year = YEAR(CURRENT_DATE())
    AND d.fiscal_quarter = 3
    AND f.return_flag = 0
GROUP BY s.region
ORDER BY net_sales DESC;
```

```sql
-- Q: Which products launched in the last 90 days have sold the most units?
SELECT
     p.product_id
    ,p.category
    ,SUM(f.quantity) AS units_sold
FROM sales_fact f
    JOIN product_dim p ON f.product_id = p.product_id
WHERE p.launch_date >= DATEADD(day, -90, CURRENT_DATE())
    AND f.return_flag = 0
GROUP BY p.product_id, p.category
ORDER BY units_sold DESC;
```

One well-chosen example can outperform paragraphs of prose instructions.

**Power BI semantic model sources take them in preview, and use them
differently** ([Configure semantic model sources](https://learn.microsoft.com/fabric/data-science/data-agent-semantic-model-sources),
2026-12-15): a matching question **runs the authored DAX directly**,
with a template's parameters filled in, and no new DAX is generated;
with no match the agent generates its own. They need the source
configured in the agent (§ 2), and an import of Prep data for AI doesn't
turn verified answers into them. Without the import, rely on the model's
AI instructions and TMDL metadata; Verified Answers steer the DAX by
Learn's account but did not in one test
([data-agent.md § The four configuration layers](../data-agent.md#the-four-configuration-layers)).
