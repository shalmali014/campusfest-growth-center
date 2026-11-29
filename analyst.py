import engine as E
DEFAULT_MODEL = "gemini-3.1-flash-lite"
SYS = ("You are the growth analyst inside the CampusFest Mumbai Growth Center. Answer ONLY from tool results (workbook history, saved plan scenario, tasks). Never invent numbers; "
    "quote figures returned by the tools and do no arithmetic of your own. Show the supporting figures, label history as workbook facts and plan rates as assumptions, and say plainly when the data cannot answer "
    "(e.g. venue capacity, sponsor uplift, causes). To create a task call draft_task and tell the user to click Confirm; never say it is saved. Be concise.")
def make_tools(ctx):
    def get_historical(asof: str = "") -> dict:
        """CampusFest 2025 workbook funnel per channel and totals. Optional asof date YYYY-MM-DD; default is the dashboard date filter."""
        return E.tool("get_historical", {"asof": asof or None}, ctx)
    def get_plan() -> dict:
        """Current saved next-edition scenario: per-channel budgets and rates, forecast totals, open tasks."""
        return E.tool("get_plan", {}, ctx)
    def whatif(channel: str, new_budget: float) -> dict:
        """Recompute the forecast if one channel's budget (INR) changes."""
        return E.tool("whatif", {"channel": channel, "new_budget": new_budget}, ctx)
    def draft_task(title: str, owner: str = "", due_date: str = "", why: str = "") -> dict:
        """Draft a task for the user to confirm. It is NOT saved until the user clicks Confirm."""
        return E.tool("draft_task", {"title": title, "owner": owner, "due_date": due_date, "why": why}, ctx)
    return [get_historical, get_plan, whatif, draft_task]
def ask(history, ctx, key, model=DEFAULT_MODEL, client=None):
    from google import genai
    from google.genai import types
    client = client or genai.Client(api_key=key)
    contents = [types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part(text=m["content"])]) for m in history[-10:]]
    cfg = types.GenerateContentConfig(system_instruction=SYS, tools=make_tools(ctx), temperature=0.2, max_output_tokens=900)
    r = client.models.generate_content(model=model, contents=contents, config=cfg)
    return (r.text or "I could not produce an answer."), ctx.get("draft")
def friendly_error(e):
    c = getattr(e, "code", None) or getattr(e, "status_code", None); s = str(e).upper()
    if c == 429 or "RESOURCE_EXHAUSTED" in s or "QUOTA" in s: return "Please try again later."
    return "The AI Analyst is unavailable right now. Please try again later."
