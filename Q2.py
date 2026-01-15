# app.py
import json
from typing import List, Dict, Any, Tuple
import operator
import streamlit as st

# ----------------------------
# 1) Minimal rule engine
# ----------------------------
OPS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
}

def evaluate_condition(facts: Dict[str, Any], cond: List[Any]) -> bool:
    """Evaluate one condition: [field, op, value]."""
    if len(cond) != 3:
        return False
    field, op, value = cond
    if field not in facts or op not in OPS:
        return False
    try:
        return OPS[op](facts[field], value)
    except Exception:
        return False

def rule_matches(facts: Dict[str, Any], rule: Dict[str, Any]) -> bool:
    """All conditions must be true (AND)."""
    return all(evaluate_condition(facts, c) for c in rule.get("conditions", []))

def run_rules(
    facts: Dict[str, Any],
    rules: List[Dict[str, Any]]
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Returns (best_action, fired_rules)
    - best_action: highest priority among fired rules
    - fired_rules: matched rules sorted by priority desc
    """
    fired = [r for r in rules if rule_matches(facts, r)]
    if not fired:
        return ({"ac_mode": "AUTO", "fan_speed": "LOW", "setpoint": None, "reason": "No rule matched"}, [])

    fired_sorted = sorted(fired, key=lambda r: r.get("priority", 0), reverse=True)
    best = fired_sorted[0].get("action", {"ac_mode": "AUTO", "fan_speed": "LOW", "setpoint": None, "reason": "No action"})
    return best, fired_sorted

# ----------------------------
# 2) Load rules (JSON file or upload)
# ----------------------------
def load_rules_from_text(text: str) -> List[Dict[str, Any]]:
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("Rules must be a JSON array (list).")
    return data

def load_rules_from_local_file(path: str) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return load_rules_from_text(f.read())

# ----------------------------
# 3) Streamlit UI
# ----------------------------
st.set_page_config(page_title="Rule-Based AC Controller", layout="wide")
st.title(" Rule-Based Smart Home Air Conditioner Controller")
st.caption("Enter home conditions → the rule engine fires matching rules → highest priority action is selected.")

with st.sidebar:
    st.header("Home Facts (Scenario Inputs)")
    temperature = st.number_input("Temperature (°C)", min_value=-10.0, max_value=60.0, step=0.5, value=22.0)
    humidity = st.number_input("Humidity (%)", min_value=0.0, max_value=100.0, step=1.0, value=46.0)
    occupancy = st.selectbox("Occupancy", ["OCCUPIED", "EMPTY"], index=0)
    time_of_day = st.selectbox("Time of day", ["MORNING", "AFTERNOON", "EVENING", "NIGHT"], index=3)
    windows_open = st.checkbox("Windows open?", value=False)

    st.divider()
    st.header("Rules (JSON)")

    # Option A: Upload JSON
    uploaded = st.file_uploader("Upload rules JSON (optional)", type=["json", "txt"])

    # Option B: Load default local file (json_q2.txt) if present
    rules_text = None
    if uploaded is not None:
        rules_text = uploaded.read().decode("utf-8", errors="replace")
        st.success("Loaded rules from uploaded file.")
    else:
        try:
            rules_text = open("json_q2.txt", "r", encoding="utf-8").read()
            st.info("Loaded rules from local file: json_q2.txt")
        except Exception:
            st.warning("No uploaded file and local json_q2.txt not found. Paste rules below if needed.")
            rules_text = "[]"

    st.caption("You can edit the rules below (optional). Must be a JSON array of rule objects.")
    rules_text = st.text_area("Rules JSON", value=rules_text, height=320)

    run = st.button("Evaluate", type="primary")

facts = {
    "temperature": float(temperature),
    "humidity": float(humidity),
    "occupancy": occupancy,
    "time_of_day": time_of_day,
    "windows_open": bool(windows_open),
}

st.subheader("Current Home Facts")
st.json(facts)

# Parse rules
try:
    rules = load_rules_from_text(rules_text)
except Exception as e:
    st.error(f"Invalid rules JSON: {e}")
    rules = []

st.subheader("Active Rules")
with st.expander("Show rules", expanded=False):
    st.code(json.dumps(rules, indent=2), language="json")

st.divider()

if run:
    action, fired = run_rules(facts, rules)

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Selected AC Setting (Highest Priority Match)")
        st.metric("AC Mode", action.get("ac_mode", "AUTO"))
        st.metric("Fan Speed", action.get("fan_speed", "LOW"))
        setpoint = action.get("setpoint", None)
        st.metric("Setpoint (°C)", "—" if setpoint is None else str(setpoint))
        st.write("**Reason:**", action.get("reason", "-"))

    with col2:
        st.subheader("Matched Rules (by priority)")
        if not fired:
            st.info("No rules matched.")
        else:
            for i, r in enumerate(fired, start=1):
                st.write(f"**{i}. {r.get('name','(unnamed)')}** | priority={r.get('priority',0)}")
                st.caption(f"Action: {r.get('action',{})}")
                with st.expander("Conditions", expanded=False):
                    for cond in r.get("conditions", []):
                        st.code(str(cond))
else:
    st.info("Set the home conditions and click **Evaluate**.")
