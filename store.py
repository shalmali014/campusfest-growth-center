import json, streamlit as st
def sec(k):
    try: return st.secrets.get(k)
    except Exception: return None
DB = bool(sec("DATABASE_URL"))
def _q(sql, a=(), fetch=False):
    import psycopg2
    c = psycopg2.connect(sec("DATABASE_URL"), connect_timeout=10)
    try:
        with c, c.cursor() as k:
            k.execute(sql, a); return k.fetchall() if fetch else None
    finally: c.close()
M = lambda: st.session_state.setdefault("_mem", {"sc":{}, "tasks":[], "use":{}})
def get_sc(i):
    if DB:
        r = _q("select data from scenarios where id=%s", (i,), True); return json.loads(r[0][0]) if r else None
    return M()["sc"].get(i)
def save_sc(i, s):
    if DB: _q("insert into scenarios(id,data) values(%s,%s) on conflict(id) do update set data=excluded.data, updated=now()", (i, json.dumps(s)))
    else: M()["sc"][i] = s
def tasks(i):
    if DB: return [dict(id=r[0],title=r[1],owner=r[2],due=str(r[3] or ""),status=r[4]) for r in _q("select id,title,owner,due,status from tasks where scenario_id=%s order by id", (i,), True)]
    return [t for t in M()["tasks"] if t["sid"] == i]
def add_task(i, t, o, du):
    if DB: _q("insert into tasks(scenario_id,title,owner,due) values(%s,%s,%s,%s)", (i, t, o, du or None))
    else: M()["tasks"].append(dict(id=len(M()["tasks"])+1, sid=i, title=t, owner=o, due=str(du or ""), status="open"))
def done(i, tid):
    if DB: _q("update tasks set status='done' where id=%s and scenario_id=%s", (tid, i))
    else:
        for t in M()["tasks"]:
            if t["id"] == tid: t["status"] = "done"
def used(i):
    if DB: r = _q("select n from usage where scenario_id=%s and day=current_date", (i,), True); return r[0][0] if r else 0
    return M()["use"].get(i, 0)
def bump(i):
    if DB: _q("insert into usage values(%s,current_date,1) on conflict(scenario_id,day) do update set n=usage.n+1", (i,))
    else: M()["use"][i] = M()["use"].get(i, 0) + 1
