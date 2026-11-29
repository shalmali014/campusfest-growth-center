# CampusFest Mumbai Growth Center (Challenge A: Attendee Growth)
Shalmali Rode, IIT Bombay, Roll no. 23b2440. Streamlit app + Supabase Postgres + Google Gemini (free API tier).

## What it does
- **Dashboard**: workbook funnel, KPIs, targets vs actuals (Revised plan from the workbook Targets sheet [D]; Base and Stretch from my strategy model [A]), channel diagnosis, and a date slider that uses only records dated on or before the chosen day.
- **Plan & Tasks**: edit channel budgets, registration and show-up rates, walk-ins; forecast, spend and headroom vs the ₹3,00,000 cap update at once and save to Supabase. Create, assign and complete tasks. Each reviewer gets a private scenario code (also in the URL as ?s=CODE); the original workbook is never modified.
- **AI Analyst**: Gemini with tools that call the Python analytics functions that read the workbook, the saved scenario and tasks, and compute what-ifs in Python. It drafts tasks and saves them only after you click Confirm. Limits: 15 questions per scenario and 300 per day overall.

## Calculations (all in engine.py)
Duplicates removed by ID; latest registration status; visitor = external person with an admitted and verified check-in, counted once; walk-ins = visitors with no campaign check-in; marketing impressions, clicks and sessions are anonymous events, never summed into people. Forecast = Σ reference identified × (budget / reference budget)^0.7 × registration rate × show-up + walk-ins. The 0.7 elasticity, the ₹15,000 show-up engine, the status thresholds (Strong ≤₹100 and ≥75% show-up; Weak >₹200 or <60%) and all Base/Stretch rates are assumptions [A] from the strategy PDF.

## Checks run (python test_engine.py)
2,800 external registrations; 1,925 campaign attendees; 125 walk-ins; 2,050 unique visitors; ₹2,74,000 spend; per-channel cost per attendee ₹69 to ₹337; Base forecast 2,564 and Stretch 3,296 visitors; a budget edit changes the forecast and the tool output the AI reads; as-of date returns smaller counts.

## Setup
1. Supabase SQL Editor: run schema.sql. Connect > Session pooler: copy the URI.
2. Streamlit Community Cloud: New app > your repo > main file app.py > Advanced settings > Secrets: paste DATABASE_URL, GEMINI_API_KEY and GEMINI_MODEL (see secrets.toml.example) with real values.
3. Keep Attendee_Dataset.xlsx at the repository root next to app.py. The code finds it relative to engine.py, so the dashboard loads it automatically.

## Known limitations
No login; anyone with a scenario code can open it. Plan rates are assumptions. Venue capacity and sponsor uplift are not in the data; the AI is told to say so. Supabase free projects pause after about a week of inactivity.

## Demo script (3 min)
1. Dashboard: drag the date slider back; point out Paid Social ₹274 per attendee flagged Weak.
2. Plan & Tasks: cut Paid Social to ₹30,000; forecast falls to about 2,429.
3. AI Analyst: "Which channel should lose budget?" then "What if I move ₹10k to Referrals?" then "Did sponsors cause extra visitors?" (it says the data cannot show this) then "Create a task for this"; click Confirm.

## Gemini notes
Default model gemini-3.1-flash-lite (override with GEMINI_MODEL). If the free quota is reached the chat shows 'Please try again later.' and the dashboard and tasks keep working.

New scenarios start with 8 suggested tasks from the strategy (reset, reminders, squads, referrals, venue check, budget gate). The AI tab shows technical error details in an expander for debugging.
