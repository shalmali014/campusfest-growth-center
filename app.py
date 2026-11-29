import json, uuid, copy, datetime as dt
import streamlit as st, pandas as pd, plotly.express as px
import engine as E, store as S
st.set_page_config("CampusFest Mumbai Growth Center", layout="wide")
D = st.cache_data(E.load)()
LIM, GLIM = 15, 300
sid = st.query_params.get("s")
if not sid: sid = uuid.uuid4().hex[:8]; st.query_params["s"] = sid
sc = S.get_sc(sid) or E.preset("base")
with st.sidebar:
    st.title("Growth Center"); st.caption("CampusFest Mumbai · Challenge A")
    st.write("Your demo scenario code:"); st.code(sid)
    o = st.text_input("Reopen a code")
    if o and o != sid: st.query_params["s"] = o.strip(); st.rerun()
    if not S.DB: st.warning("No database configured: edits last only for this browser session.")
    if st.button("Reset my scenario to Base"): S.save_sc(sid, E.preset("base")); st.rerun()
t1, t2, t3 = st.tabs(["Dashboard", "Campaigns & Tasks", "AI Analyst"])
with t1:
    dmin = D["Daily Marketing"].activity_date.min().date(); dmax = D["Check-ins"].occurred_at.max().date()
    asof = st.slider("Show data available up to", dmin, dmax, dmax)
    f, s = E.funnel(D, asof)
    c = st.columns(5); c[0].metric("Identified (external)", f'{s["external_identified"]:,}'); c[1].metric("Registered", f'{s["external_registered"]:,}')
    c[2].metric("Verified visitors", f'{s["unique_visitors"]:,}', f'{s["walkins"]} walk-ins'); c[3].metric("Spend", f'₹{s["spend"]:,.0f}'); c[4].metric("₹ per visitor", f'{(s["cost_per_visitor"] or 0):,.0f}')
    tg = D["Targets"].sort_values("effective_at").iloc[-1]; pb, pbs = E.forecast(E.preset("base")), E.forecast(E.preset("stretch"))
    st.subheader("Targets vs actuals"); st.caption("Revised plan = workbook Targets sheet [D]. Base/Stretch = my strategy model [A].")
    st.dataframe(pd.DataFrame({"Metric":["Identified external","Registrations","Verified visitors","Spend (₹)"],"Revised plan":[tg.identified_external_people_goal,tg.registration_goal,tg.unique_external_visitors_goal,tg.marketing_budget_inr],
        "Actual (selected date)":[s["external_identified"],s["external_registered"],s["unique_visitors"],round(s["spend"])],"Base":[round(pb[1]["identified"]),round(pb[1]["registrations"]),round(pb[1]["visitors"]),round(pb[1]["spend"])],"Stretch":[round(pbs[1]["identified"]),round(pbs[1]["registrations"]),round(pbs[1]["visitors"]),round(pbs[1]["spend"])]}), hide_index=True, use_container_width=True)
    a, b = st.columns(2)
    a.plotly_chart(px.funnel(pd.DataFrame({"stage":["Identified","Registered","Confirmed","Attended (campaign)"],"n":[f.identified.sum(),f.registered.sum(),f.confirmed.sum(),f.attended.sum()]}), x="n", y="stage", title="Historical funnel (campaign-attributed)"), use_container_width=True)
    b.plotly_chart(px.bar(f.dropna(subset=["cost_per_attendee"]).reset_index().sort_values("cost_per_attendee"), x="campaign_name", y="cost_per_attendee", title="Cost per attendee (₹)"), use_container_width=True)
    f["status"] = f.apply(lambda r: "Weak" if (r.cost_per_attendee > 200 or r.show_up < .6) else ("Strong" if (r.cost_per_attendee <= 100 and r.show_up >= .75) else "Watch"), axis=1)
    st.subheader("Channel diagnosis"); st.caption("Status thresholds [A]: Strong = ≤₹100 per attendee and ≥75% show-up; Weak = >₹200 or <60% show-up.")
    st.dataframe(f.reset_index().rename(columns={"campaign_name":"channel"})[["channel","identified","registered","attended","spend","id_to_reg","show_up","cost_per_attendee","status"]].style.format({"id_to_reg":"{:.0%}","show_up":"{:.0%}","cost_per_attendee":"₹{:.0f}","spend":"₹{:,.0f}"}), hide_index=True, use_container_width=True)
with t2:
    st.subheader("Next-edition plan (edit and it saves automatically)")
    p1, p2, p3 = st.columns(3)
    if p1.button("Load Base preset"): S.save_sc(sid, E.preset("base")); st.rerun()
    if p2.button("Load Stretch preset"): S.save_sc(sid, E.preset("stretch")); st.rerun()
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
    for t in S.tasks(sid):
        x, y = st.columns([6, 1]); x.write(f'{"✅" if t["status"]=="done" else "⬜"} **{t["title"]}** · {t["owner"] or "unassigned"} · due {t["due"] or "n/a"}')
        if t["status"] != "done" and y.button("Done", key=f'd{t["id"]}'): S.done(sid, t["id"]); st.rerun()
with t3:
    SYS = ("You are the growth analyst inside the CampusFest Mumbai Growth Center. Answer ONLY from tool results (workbook history, saved plan scenario, tasks). Never invent numbers; do arithmetic only via tools or by quoting tool values. "
        "Show the supporting figures, label history as workbook facts and plan rates as assumptions, and say plainly when the data cannot answer (e.g. venue capacity, sponsor uplift, causes). To create a task call draft_task and tell the user to click Confirm; never say it is saved. Be concise.")
    st.session_state.setdefault("h", [])
    n = S.used(sid); st.caption(f"{LIM-n} questions left today for this scenario.")
    for m in st.session_state.h: st.chat_message(m["role"]).write(m["content"])
    q = st.chat_input("Ask about performance, budgets, trade-offs…")
    if q:
        if n >= LIM or S.used("GLOBAL") >= GLIM: st.warning("Demo usage limit reached for today.")
        elif not S.sec("ANTHROPIC_API_KEY"): st.error("ANTHROPIC_API_KEY is not set.")
        else:
            st.session_state.h.append({"role":"user","content":q}); S.bump(sid); S.bump("GLOBAL")
            ctx = {"d":D,"sc":sc,"asof":asof,"tasks":S.tasks(sid)}
            try:
                import anthropic; cl = anthropic.Anthropic(api_key=S.sec("ANTHROPIC_API_KEY")); msgs = [dict(m) for m in st.session_state.h[-10:]]; ans = "I could not finish that analysis."
                for _ in range(6):
                    r = cl.messages.create(model=S.sec("ANTHROPIC_MODEL") or "claude-sonnet-4-6", max_tokens=900, system=SYS, tools=E.TOOLS, messages=msgs)
                    if r.stop_reason != "tool_use": ans = "".join(b.text for b in r.content if b.type == "text"); break
                    msgs.append({"role":"assistant","content":r.content})
                    msgs.append({"role":"user","content":[{"type":"tool_result","tool_use_id":b.id,"content":json.dumps(E.tool(b.name, b.input, ctx))} for b in r.content if b.type == "tool_use"]})
            except Exception as e: ans = f"AI service error: {e}"
            st.session_state.h.append({"role":"assistant","content":ans})
            if ctx.get("draft"): st.session_state.draft = ctx["draft"]
            st.rerun()
    if st.session_state.get("draft"):
        dr = st.session_state.draft; st.info(f'Draft task: **{dr["title"]}** · owner {dr.get("owner") or "unassigned"} · due {dr.get("due_date") or "n/a"}\n\nWhy: {dr.get("why") or ""}')
        x, y = st.columns(2)
        if x.button("Confirm and save task"):
            try: du = dt.date.fromisoformat(dr["due_date"]) if dr.get("due_date") else None
            except Exception: du = None
            S.add_task(sid, dr["title"], dr.get("owner"), du); st.session_state.draft = None; st.success("Saved. See Campaigns & Tasks."); st.rerun()
        if y.button("Discard"): st.session_state.draft = None; st.rerun()
