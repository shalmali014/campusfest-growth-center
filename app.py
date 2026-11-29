import json, uuid, copy, datetime as dt
import streamlit as st, pandas as pd, plotly.express as px
import engine as E, store as S, analyst as A
st.set_page_config("CampusFest Mumbai Growth Center", page_icon="🎪", layout="wide")
st.markdown("<style>div[data-testid='stMetric']{background:rgba(120,130,160,.12);border-radius:10px;padding:10px 14px}</style>", unsafe_allow_html=True)
D = st.cache_data(E.load)()
LIM, GLIM = 15, 300
sid = st.query_params.get("s")
if not sid: sid = uuid.uuid4().hex[:8]; st.query_params["s"] = sid
P = lambda k: {**E.preset(k), "seeded": True}
sc = S.get_sc(sid) or E.preset("base")
if not sc.get("seeded"):
    for ti, ow, off in E.SEED_TASKS: S.add_task(sid, ti, ow, dt.date.today() + dt.timedelta(days=off))
    sc["seeded"] = True; S.save_sc(sid, sc)
with st.sidebar:
    st.title("Growth Center"); st.caption("CampusFest Mumbai · Challenge A")
    st.write("Your demo scenario code:"); st.code(sid)
    o = st.text_input("Reopen a code")
    if o and o != sid: st.query_params["s"] = o.strip(); st.rerun()
    if not S.DB: st.warning("No database configured: edits last only for this browser session.")
    if st.button("Reset my scenario to Base"): S.save_sc(sid, P("base")); st.rerun()
st.title("🎪 CampusFest Mumbai Growth Center")
st.caption("Track the funnel, plan budgets, manage tasks and ask the AI Analyst. Data: CampusFest 2025 workbook.")
with st.expander("How to use this app"):
    st.markdown("1. **Dashboard**: see what happened in 2025; drag the date slider to replay the campaign.\n2. **Plan & Tasks**: change a budget or rate and watch the forecast move; track the to-do list.\n3. **AI Analyst**: ask questions, or click a suggested one. It can draft a task, which is saved only after you confirm.")
t1, t2, t3 = st.tabs(["📊 Dashboard", "🛠️ Plan & Tasks", "🤖 AI Analyst"])
with t1:
    dmin = D["Daily Marketing"].activity_date.min().date(); dmax = D["Check-ins"].occurred_at.max().date()
    asof = st.slider("Show data available up to", dmin, dmax, dmax)
    f, s = E.funnel(D, asof)
    c = st.columns(5); c[0].metric("Identified (external)", f'{s["external_identified"]:,}'); c[1].metric("Registered", f'{s["external_registered"]:,}')
    c[2].metric("Verified visitors", f'{s["unique_visitors"]:,}', f'{s["walkins"]} walk-ins'); c[3].metric("Spend", f'₹{s["spend"]:,.0f}'); c[4].metric("₹ per visitor", f'{(s["cost_per_visitor"] or 0):,.0f}')
    tg = D["Targets"].sort_values("effective_at").iloc[-1]; pb, pbs = E.forecast(E.preset("base")), E.forecast(E.preset("stretch"))
    st.progress(min(s["unique_visitors"]/float(tg.unique_external_visitors_goal), 1.0), text=f"Verified visitors vs revised-plan goal of {int(tg.unique_external_visitors_goal):,}"); st.subheader("Targets vs actuals"); st.caption("Revised plan = workbook Targets sheet [D]. Base/Stretch = my strategy model [A].")
    st.dataframe(pd.DataFrame({"Metric":["Identified external","Registrations","Verified visitors","Spend (₹)"],"Revised plan":[tg.identified_external_people_goal,tg.registration_goal,tg.unique_external_visitors_goal,tg.marketing_budget_inr],
        "Actual (selected date)":[s["external_identified"],s["external_registered"],s["unique_visitors"],round(s["spend"])],"Base":[round(pb[1]["identified"]),round(pb[1]["registrations"]),round(pb[1]["visitors"]),round(pb[1]["spend"])],"Stretch":[round(pbs[1]["identified"]),round(pbs[1]["registrations"]),round(pbs[1]["visitors"]),round(pbs[1]["spend"])]}), hide_index=True, use_container_width=True)
    a, b = st.columns(2)
    a.plotly_chart(px.funnel(pd.DataFrame({"stage":["Identified","Registered","Confirmed","Attended (campaign)"],"n":[f.identified.sum(),f.registered.sum(),f.confirmed.sum(),f.attended.sum()]}), x="n", y="stage", title="Historical funnel (campaign-attributed)"), use_container_width=True)
    b.plotly_chart(px.bar(f.dropna(subset=["cost_per_attendee"]).reset_index().sort_values("cost_per_attendee"), x="campaign_name", y="cost_per_attendee", title="Cost per attendee (₹)"), use_container_width=True)
    f["status"] = f.apply(lambda r: "Weak" if (r.cost_per_attendee > 200 or r.show_up < .6) else ("Strong" if (r.cost_per_attendee <= 100 and r.show_up >= .75) else "Watch"), axis=1)
    st.subheader("Channel diagnosis"); st.caption("Status thresholds [A]: Strong = ≤₹100 per attendee and ≥75% show-up; Weak = >₹200 or <60% show-up.")
    st.dataframe(f.reset_index().rename(columns={"campaign_name":"channel"})[["channel","identified","registered","attended","spend","id_to_reg","show_up","cost_per_attendee","status"]].style.format({"id_to_reg":"{:.0%}","show_up":"{:.0%}","cost_per_attendee":"₹{:.0f}","spend":"₹{:,.0f}"}).map(lambda v: {"Strong":"background-color:#d1fae5;color:#065f46","Weak":"background-color:#fee2e2;color:#991b1b","Watch":"background-color:#fef3c7;color:#92400e"}.get(v, ""), subset=["status"]), hide_index=True, use_container_width=True)
with t2:
    st.subheader("Next-edition plan: channel budgets and conversion assumptions"); st.caption("Edit any highlighted cell. Changes save automatically and feed the forecast and the AI Analyst.")
    p1, p2, p3 = st.columns(3)
    if p1.button("Load Base preset"): S.save_sc(sid, P("base")); st.rerun()
    if p2.button("Load Stretch preset"): S.save_sc(sid, P("stretch")); st.rerun()
    w = p3.number_input("Walk-ins", 0, 1000, int(sc["walkins"]))
    cur = pd.DataFrame(sc["rows"])[["channel","budget","reg_rate","show_rate"]]
    ed = st.data_editor(cur, disabled=["channel"], hide_index=True, use_container_width=True, column_config={"budget":st.column_config.NumberColumn("Budget ₹",min_value=0,step=1000),"reg_rate":st.column_config.NumberColumn("Identified→registered",min_value=0.0,max_value=1.0,format="%.2f"),"show_rate":st.column_config.NumberColumn("Show-up",min_value=0.0,max_value=1.0,format="%.2f")})
    if not ed.equals(cur) or w != sc["walkins"]:
        for i, r in ed.iterrows(): sc["rows"][i].update(budget=float(r.budget), reg_rate=float(r.reg_rate), show_rate=float(r.show_rate))
        sc["walkins"] = int(w); S.save_sc(sid, sc); st.rerun()
    df, ts = E.forecast(sc); k = st.columns(4); k[0].metric("Forecast visitors", f'{ts["visitors"]:,.0f}'); k[1].metric("Registrations", f'{ts["registrations"]:,.0f}'); k[2].metric("Spend incl. ₹15k show-up engine", f'₹{ts["spend"]:,.0f}'); k[3].metric("Headroom vs ₹3L cap", f'₹{ts["headroom_vs_300k"]:,.0f}')
    if ts["headroom_vs_300k"] < 0: st.error("Over the ₹3,00,000 budget.")
    st.caption("Forecast = Σ reference identified × (budget/reference budget)^0.7 × registration rate × show-up, plus walk-ins [A].")
    st.subheader("Tasks")
    with st.form("nt", clear_on_submit=True):
        a, b, c = st.columns([3, 1, 1]); tt = a.text_input("Task"); ow = b.text_input("Owner"); du = c.date_input("Due", value=None)
        if st.form_submit_button("Add task") and tt: S.add_task(sid, tt, ow, du); st.rerun()
    tl = S.tasks(sid); dn = sum(t["status"] == "done" for t in tl)
    if tl: st.progress(dn/len(tl), text=f"{dn} of {len(tl)} tasks done")
    fl = st.radio("Show", ["All", "Open", "Done"], horizontal=True)
    for t in [t for t in tl if fl == "All" or (fl == "Done") == (t["status"] == "done")]:
        x, y = st.columns([6, 1]); x.write(f'{"✅" if t["status"]=="done" else "⬜"} **{t["title"]}** · {t["owner"] or "unassigned"} · due {t["due"] or "n/a"}')
        if t["status"] != "done" and y.button("Done", key=f'd{t["id"]}'): S.done(sid, t["id"]); st.rerun()
with t3:
    st.session_state.setdefault("h", [])
    n = S.used(sid); st.caption(f"{max(LIM-n, 0)} questions left today. Answers use your saved plan, the workbook and your tasks.")
    ex = ["Which channel should lose budget?", "What budget does the base plan need?", "What if I move ₹10,000 from Paid Social to Student Referrals?", "Create a task to cut Paid Social spend"]
    pick = None
    for i_, (c_, e_) in enumerate(zip(st.columns(len(ex)), ex)):
        if c_.button(e_, key=f"ex{i_}", use_container_width=True): pick = e_
    for m in st.session_state.h: st.chat_message(m["role"]).write(m["content"])
    if st.session_state.get("err"):
        with st.expander("Technical details (for the developer)"): st.code(st.session_state.err)
    q = st.chat_input("Ask about performance, budgets, trade-offs…") or pick
    if q:
        if n >= LIM or S.used("GLOBAL") >= GLIM: st.warning("Daily demo limit reached. Please try again tomorrow.")
        elif not S.sec("GEMINI_API_KEY"): st.error("The AI Analyst is not configured yet.")
        else:
            st.session_state.h.append({"role":"user","content":q}); st.session_state.err = ""
            ctx = {"d":D,"sc":sc,"asof":asof,"tasks":S.tasks(sid)}
            try:
                ans, dr = A.ask(st.session_state.h, ctx, S.sec("GEMINI_API_KEY"), S.sec("GEMINI_MODEL") or A.DEFAULT_MODEL)
                if dr: st.session_state.draft = dr
                try: S.bump(sid); S.bump("GLOBAL")
                except Exception: pass
            except Exception as e: ans = A.friendly_error(e); st.session_state.err = A.detail(e)
            st.session_state.h.append({"role":"assistant","content":ans}); st.rerun()
    if st.session_state.get("draft"):
        dr = st.session_state.draft; st.info(f'Draft task: **{dr["title"]}** · owner {dr.get("owner") or "unassigned"} · due {dr.get("due_date") or "n/a"}\n\nWhy: {dr.get("why") or ""}')
        x, y = st.columns(2)
        if x.button("Confirm and save task"):
            try: du = dt.date.fromisoformat(dr["due_date"]) if dr.get("due_date") else None
            except Exception: du = None
            S.add_task(sid, dr["title"], dr.get("owner"), du); st.session_state.draft = None; st.success("Saved. See Plan & Tasks."); st.rerun()
        if y.button("Discard"): st.session_state.draft = None; st.rerun()
