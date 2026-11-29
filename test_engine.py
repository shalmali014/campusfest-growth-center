import engine as E, copy
d = E.load(); f, s = E.funnel(d)
print(f[["identified","registered","attended","spend","cost_per_attendee"]].round(0)); print(s)
assert s["external_registered"]==2800 and s["campaign_attended"]==1925 and s["walkins"]==125 and s["unique_visitors"]==2050 and round(s["spend"])==274000
b = E.forecast(E.preset("base"))[1]; st_ = E.forecast(E.preset("stretch"))[1]; print("base", round(b["visitors"]), "stretch", round(st_["visitors"]), round(b["spend"]), round(st_["spend"]))
sc = E.preset("base"); sc["rows"][1]["budget"] = 30000
ctx = {"d":d,"sc":sc,"asof":None,"tasks":[]}; print("edit Paid Social 58k->30k:", round(E.forecast(sc)[1]["visitors"]), "via tool:", round(E.tool("get_plan",{},ctx)["totals"]["visitors"]))
w = E.tool("whatif",{"channel":"referral","new_budget":40000}, {"d":d,"sc":E.preset("base"),"asof":None,"tasks":[]}); print("whatif", round(w["before"]["visitors"]), "->", round(w["after"]["visitors"]))
f2, s2 = E.funnel(d, "2025-03-01"); print("as of 2025-03-01:", s2["unique_visitors"], s2["external_registered"], round(s2["spend"])); assert s2["spend"]<274000 and s2["external_registered"]<2800
x = {"d":d,"sc":E.preset("base"),"asof":None,"tasks":[]}; E.tool("draft_task",{"title":"t"},x); assert x["draft"]["title"]=="t"; print("draft ok")
