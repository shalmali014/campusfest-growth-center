import copy, json, pandas as pd
P = "data/Attendee_Dataset.xlsx"
IDS = [("Daily Marketing","activity_id","activity_date"),("People","person_id","first_seen_at"),("Registrations","registration_id","registered_at"),("Registration History","history_id","effective_at"),("Check-ins","event_id","occurred_at")]
def load(path=P):
    s = pd.read_excel(path, sheet_name=None); d = {k: s[k] for k in ["Campaigns","Targets"]}
    for k, i, c in IDS:
        t = s[k].drop_duplicates(i).copy(); t[c] = pd.to_datetime(t[c], utc=True, errors="coerce").dt.tz_localize(None); d[k] = t
    return d
def funnel(d, asof=None):
    cut = pd.Timestamp(asof) + pd.Timedelta(days=1) if asof else pd.Timestamp.max
    g = lambda k, c: d[k][d[k][c] < cut]
    p = g("People","first_seen_at"); ext = p[p.person_type=="external"]; ids = set(ext.person_id)
    m = g("Daily Marketing","activity_date"); r = g("Registrations","registered_at"); r = r[r.person_id.isin(ids)]
    h = g("Registration History","effective_at").sort_values("effective_at").groupby("registration_id").tail(1)
    r = r.merge(h[["registration_id","status"]], on="registration_id", how="left")
    c = g("Check-ins","occurred_at"); c = c[(c.result=="admitted")&(c.verification=="verified")&c.person_id.isin(ids)]
    n = d["Campaigns"].set_index("campaign_id").campaign_name
    t = pd.DataFrame({"identified": ext.groupby("first_campaign_id").person_id.nunique(), "registered": r.groupby("campaign_id").person_id.nunique(),
        "confirmed": r[r.status=="confirmed"].groupby("campaign_id").person_id.nunique(), "attended": c.groupby("campaign_id").person_id.nunique()}).reindex(n.index).fillna(0)
    t = t.join(m.groupby("campaign_id")[["impressions","clicks","landing_page_sessions","marketing_spend_inr"]].sum()).fillna(0)
    t.index = n; t = t.rename(columns={"marketing_spend_inr":"spend","landing_page_sessions":"sessions"})
    t["id_to_reg"] = t.registered/t.identified.where(t.identified>0); t["show_up"] = t.attended/t.registered.where(t.registered>0); t["cost_per_attendee"] = t.spend/t.attended.where(t.attended>0)
    att = set(c[c.campaign_id.notna()].person_id); walk = len(set(c.person_id) - att)
    s = dict(external_identified=len(ext), external_registered=int(r.person_id.nunique()), campaign_attended=len(att), walkins=walk, unique_visitors=int(c.person_id.nunique()), spend=float(m.marketing_spend_inr.sum()), impressions=float(m.impressions.sum()), clicks=float(m.clicks.sum()), sessions=float(m.landing_page_sessions.sum()))
    s["cost_per_visitor"] = s["spend"]/s["unique_visitors"] if s["unique_visitors"] else None
    return t, s
BASE = [("Campus Ambassadors",720,.87,.78,50000),("Paid Social",816,.75,.60,58000),("Creator Partners",417,.74,.60,36000),("College Partnerships",700,.90,.86,46000),("Student Referrals",615,.86,.79,30000),("Organic Search",334,.88,.79,16000),("Community Groups",300,.81,.83,21000)]
STRETCH = [("Campus Ambassadors",870,.88,.82,58000),("Paid Social",816,.78,.65,50000),("Creator Partners",417,.77,.65,28000),("College Partnerships",950,.90,.86,64000),("Student Referrals",861,.86,.81,42000),("Organic Search",363,.89,.81,16000),("Community Groups",400,.83,.84,26000)]
WALK = {"base":130,"stretch":170}; ELAS = 0.7; ENGINE = 15000; CAP = 300000
def preset(k):
    return {"preset":k, "walkins":WALK[k], "rows":[dict(channel=a,ref_id=b,reg_rate=c,show_rate=e,ref_budget=f,budget=f) for a,b,c,e,f in (BASE if k=="base" else STRETCH)]}
def forecast(sc):
    o = []
    for r in sc["rows"]:
        i = r["ref_id"]*(r["budget"]/r["ref_budget"])**ELAS; g = i*r["reg_rate"]; o.append({**r,"identified":i,"registered":g,"attended":g*r["show_rate"]})
    df = pd.DataFrame(o); sp = float(df.budget.sum()+ENGINE); v = float(df.attended.sum()+sc["walkins"])
    return df, dict(visitors=v, registrations=float(df.registered.sum()), identified=float(df.identified.sum()+sc["walkins"]), spend=sp, headroom_vs_300k=CAP-sp, cost_per_visitor=sp/v)
def _j(o): return json.loads(json.dumps(o, default=lambda x: x.item() if hasattr(x,"item") else str(x)))
def tool(n, a, ctx):
    d, sc = ctx["d"], ctx["sc"]
    if n == "get_historical":
        t, s = funnel(d, a.get("asof") or ctx["asof"]); return _j({"source":"CampusFest 2025 workbook","asof":str(a.get("asof") or ctx["asof"]),"channels":t.round(3).reset_index().to_dict("records"),"totals":s})
    if n == "get_plan":
        df, s = forecast(sc); return _j({"scenario":sc["preset"],"channels":df.round(2).to_dict("records"),"totals":s,"tasks":ctx["tasks"],"assumptions":{"budget_elasticity":ELAS,"show_up_engine_inr":ENGINE,"cap_inr":CAP,"note":"plan rates are my assumptions, not workbook facts"}})
    if n == "whatif":
        x = copy.deepcopy(sc); hit = [r for r in x["rows"] if a["channel"].lower() in r["channel"].lower()]
        if not hit: return {"error":"unknown channel","valid":[r["channel"] for r in x["rows"]]}
        hit[0]["budget"] = float(a["new_budget"]); return _j({"channel":hit[0]["channel"],"before":forecast(sc)[1],"after":forecast(x)[1]})
    if n == "draft_task":
        ctx["draft"] = {k: a.get(k) for k in ["title","owner","due_date","why"]}; return {"ok":"Draft shown to the user. It is saved only after they click Confirm."}
    return {"error":"unknown tool"}
S_ = lambda p, **r: {"type":"object","properties":p,"required":list(r.get("req",[]))}
TOOLS = [{"name":"get_historical","description":"CampusFest 2025 workbook funnel per channel and totals, optionally as of a date (YYYY-MM-DD).","input_schema":S_({"asof":{"type":"string"}})},
 {"name":"get_plan","description":"Current saved next-edition scenario: per-channel budgets, rates, forecast totals, and open tasks.","input_schema":S_({})},
 {"name":"whatif","description":"Recompute forecast if one channel's budget (INR) changes.","input_schema":S_({"channel":{"type":"string"},"new_budget":{"type":"number"}},req=["channel","new_budget"])},
 {"name":"draft_task","description":"Draft a task for user confirmation. Never claims it is saved.","input_schema":S_({"title":{"type":"string"},"owner":{"type":"string"},"due_date":{"type":"string"},"why":{"type":"string"}},req=["title"])}]
