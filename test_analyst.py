import sys, os, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: import google.genai
except ImportError:
    g, gg, t = types.ModuleType("google"), types.ModuleType("google.genai"), types.ModuleType("google.genai.types")
    class C:
        def __init__(s, **k): s.__dict__.update(k)
    for n in ["Content", "Part", "GenerateContentConfig"]: setattr(t, n, C)
    gg.types = t; gg.Client = lambda api_key=None: None; g.genai = gg
    sys.modules.update({"google": g, "google.genai": gg, "google.genai.types": t})
import engine as E, analyst as A
assert os.path.isabs(E.P) and E.P.endswith("Attendee_Dataset.xlsx") and os.path.dirname(E.P) == os.path.dirname(os.path.abspath(E.__file__)); print("workbook path:", E.P)
d = E.load(); sc = E.preset("base"); ctx = {"d": d, "sc": sc, "asof": None, "tasks": []}; seen = {}
class R:
    def __init__(s, t): s.text = t
class M:
    def generate_content(self, model, contents, config):
        f = {x.__name__: x for x in config.tools}; seen["model"] = model; seen["roles"] = [c.role for c in contents]; seen["sys"] = config.system_instruction
        seen["hist"] = f["get_historical"]()["totals"]["unique_visitors"]; seen["wi"] = f["whatif"]("referral", 40000)["after"]["visitors"]; f["draft_task"]("Cut Paid Social", "Asha", "2026-12-01", "high cost"); return R("answer")
class Fake: models = M()
txt, dr = A.ask([{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "c"}], ctx, "k", client=Fake())
assert txt == "answer" and dr["title"] == "Cut Paid Social" and seen["roles"] == ["user", "model", "user"] and seen["model"] == "gemini-3.1-flash-lite" and "ONLY" in seen["sys"]
assert seen["hist"] == 2050 and round(seen["wi"]) == 2658; print("tools via Gemini-style callables ok:", seen["hist"], round(seen["wi"]), "| draft:", dr["title"])
class Q(Exception): code = 429
assert A.friendly_error(Q("x")) == "Please try again later." and A.friendly_error(Exception("RESOURCE_EXHAUSTED quota")) == "Please try again later." and "unavailable" in A.friendly_error(Exception("boom")); print("quota message ok")
