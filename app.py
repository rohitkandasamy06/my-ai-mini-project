import json
import os
import re
import pandas as pd
import streamlit as st

try:
    from groq import Groq
except ImportError:
    Groq = None

MODEL_NAME = "openai/gpt-oss-20b"
REQUIRED_KEYS = [
    "item_id", "dish_name", "cuisine", "veg",
    "spice_level", "price", "allergens"
]
CUISINES = ["Any", "South Indian", "North Indian", "Chinese", "Continental"]
VEG_OPTIONS = ["Any", "Yes", "No"]
ALLERGEN_OPTIONS = ["none", "nuts", "dairy", "gluten"]

st.set_page_config(page_title="AI Food Recommender", layout="wide")
st.title("AI Food & Menu Recommender")


def get_api_key():
    try:
        key = st.secrets.get("GROQ_API_KEY")
        if key and "paste_your_real_key" not in key:
            return key
    except Exception:
        pass
    env_key = os.getenv("GROQ_API_KEY")
    if env_key and "paste_your_real_key" not in env_key:
        return env_key
    return None


def parse_json_response(raw_text):
    text = raw_text.strip()
    fence = "`" * 3
    if text.startswith(fence):
        lines = text.splitlines()
        lines = [line for line in lines if not line.strip().startswith(fence)]
        text = "\n".join(lines).strip()
    return json.loads(text)


def extract_preferences_local(query):
    q = query.lower()
    prefs = {
        "budget": 600,
        "cuisine": "Any",
        "veg": "Any",
        "max_spice": 5,
        "exclude_allergen": "none",
    }

    budget_match = re.search(
        r"(?:under|below|max|within|budget|rs\.?|inr|₹)\s*(?:rs\.?|inr|₹)?\s*(\d+)", q
    )
    if budget_match:
        prefs["budget"] = int(budget_match.group(1))

    for c in CUISINES[1:]:
        if c.lower() in q:
            prefs["cuisine"] = c
            break

    if re.search(r"\bnon[-\s]?veg\b", q):
        prefs["veg"] = "No"
    elif re.search(r"\bveg(?:etarian)?\b", q):
        prefs["veg"] = "Yes"

    spice_match = re.search(r"(?:spice|level)\s*[:=]?\s*([1-5])", q)
    if spice_match:
        prefs["max_spice"] = int(spice_match.group(1))
    elif "no spice" in q or "very mild" in q:
        prefs["max_spice"] = 1
    elif "mild" in q or "less spicy" in q:
        prefs["max_spice"] = 2
    elif "medium" in q:
        prefs["max_spice"] = 3

    if any(w in q for w in ["nut", "nuts", "peanut"]):
        prefs["exclude_allergen"] = "nuts"
    elif any(w in q for w in ["dairy", "milk", "lactose"]):
        prefs["exclude_allergen"] = "dairy"
    elif "gluten" in q:
        prefs["exclude_allergen"] = "gluten"

    return prefs


def recommend_local(filtered_df, query):
    ranked = filtered_df.sort_values(by=["price", "spice_level"], ascending=[True, True])
    top_rows = ranked.head(3).to_dict(orient="records")
    recs = []
    for row in top_rows:
        reason = (
            f"Matches your filters at Rs. {row['price']} "
            f"({row['cuisine']}, Veg: {row['veg']}, Spice: {row['spice_level']}/5, "
            f"Allergens: {row['allergens']})."
        )
        recs.append({"item_id": row["item_id"], "reason": reason})
    return recs


api_key = get_api_key()
use_offline = st.sidebar.toggle(
    "Run Offline (No Groq API Key)",
    value=(api_key is None or Groq is None),
)

if use_offline:
    st.sidebar.info("Running locally with Python + Pandas (no API key needed).")
else:
    st.sidebar.success(f"Connected to Groq ({MODEL_NAME}).")

# Initialize widget state
defaults = {
    "w_budget": 600,
    "w_cuisine": "Any",
    "w_veg": "Any",
    "w_spice": 5,
    "w_allergen": "none",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# --- 1. Load & Validate JSON Dataset ---
st.subheader("1. Load Dataset")
use_default = st.checkbox("Load default data/dataset.json automatically", value=True)
uploaded_file = st.file_uploader("Or upload a custom JSON dataset", type=["json"])

raw_data = None
if uploaded_file is not None:
    try:
        raw_data = json.load(uploaded_file)
    except Exception as exc:
        st.error(f"Could not read uploaded JSON file: {exc}")
elif use_default:
    if os.path.exists("data/dataset.json"):
        with open("data/dataset.json", "r", encoding="utf-8") as f:
            raw_data = json.load(f)
    else:
        st.error("data/dataset.json not found. Run `python generate_data.py` first.")

if raw_data is None:
    st.stop()

if not isinstance(raw_data, list) or len(raw_data) == 0:
    st.error("Dataset must be a non-empty JSON list.")
    st.stop()

df = pd.DataFrame(raw_data)
missing_keys = [k for k in REQUIRED_KEYS if k not in df.columns]
if missing_keys:
    st.error(f"Dataset is missing required keys: {', '.join(missing_keys)}")
    st.stop()

with st.expander(f"Preview Dataset ({len(df)} items)", expanded=False):
    st.dataframe(df, use_container_width=True)

# --- 2. Extract Structured Preferences ---
st.subheader("2. Describe What You Want")
user_query = st.text_input(
    "Enter your request in plain English",
    placeholder="e.g., Vegetarian South Indian food under 250 with no nuts and mild spice",
)

if st.button("Extract Preferences"):
    if not user_query.strip():
        st.warning("Please enter a request first.")
    else:
        try:
            if use_offline:
                extracted = extract_preferences_local(user_query)
            else:
                if not api_key or Groq is None:
                    raise RuntimeError("Valid GROQ_API_KEY and groq package are required when Offline Mode is off.")
                client = Groq(api_key=api_key)
                extract_prompt = (
                    "Extract food preferences from the user request and return ONLY raw valid JSON "
                    "with these exact keys: "
                    "budget (integer max price in INR, default 600), "
                    "cuisine (one of: Any, South Indian, North Indian, Chinese, Continental), "
                    "veg (one of: Any, Yes, No), "
                    "max_spice (integer 1 to 5, default 5), "
                    "exclude_allergen (one of: none, nuts, dairy, gluten). "
                    f"User request: {user_query}"
                )
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=[{"role": "user", "content": extract_prompt}],
                    temperature=0,
                )
                extracted = parse_json_response(response.choices[0].message.content)

            st.session_state["w_budget"] = max(0, min(2000, int(extracted.get("budget", 600))))
            c_val = extracted.get("cuisine", "Any")
            st.session_state["w_cuisine"] = c_val if c_val in CUISINES else "Any"
            v_val = extracted.get("veg", "Any")
            st.session_state["w_veg"] = v_val if v_val in VEG_OPTIONS else "Any"
            st.session_state["w_spice"] = max(1, min(5, int(extracted.get("max_spice", 5))))
            a_val = extracted.get("exclude_allergen", "none")
            st.session_state["w_allergen"] = a_val if a_val in ALLERGEN_OPTIONS else "none"

            mode_label = "offline parser" if use_offline else "Groq AI"
            st.success(f"Preferences extracted using {mode_label}. Adjust any filter below if needed.")
        except Exception as exc:
            st.error(f"Could not extract preferences: {exc}")

# --- 3. Editable Filter Widgets (Pandas Filtering) ---
st.subheader("3. Confirm Filters (Pandas Filtering)")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    budget = st.number_input("Max Budget", min_value=0, max_value=2000, key="w_budget")
with col2:
    cuisine = st.selectbox("Cuisine", CUISINES, key="w_cuisine")
with col3:
    veg = st.selectbox("Vegetarian", VEG_OPTIONS, key="w_veg")
with col4:
    max_spice = st.slider("Max Spice Level", 1, 5, key="w_spice")
with col5:
    exclude_allergen = st.selectbox("Exclude Allergen", ALLERGEN_OPTIONS, key="w_allergen")

filtered = df[df["price"] <= budget]
filtered = filtered[filtered["spice_level"] <= max_spice]
if cuisine != "Any":
    filtered = filtered[filtered["cuisine"] == cuisine]
if veg != "Any":
    filtered = filtered[filtered["veg"] == veg]
if exclude_allergen != "none":
    filtered = filtered[filtered["allergens"] != exclude_allergen]

match_count = len(filtered)
avg_price = round(float(filtered["price"].mean()), 2) if match_count > 0 else 0.0

m1, m2 = st.columns(2)
m1.metric("Matching Items (Pandas)", match_count)
m2.metric("Average Price (Pandas)", f"Rs. {avg_price}")

if match_count == 0:
    st.warning("No items match your exact filters. Try increasing the budget or relaxing a filter.")
else:
    st.dataframe(filtered, use_container_width=True)

# --- 4. Recommendations + ID Verification ---
st.subheader("4. Get Verified Recommendations")
if st.button("Recommend Top 3 Items"):
    if match_count == 0:
        st.warning("No filtered items available to recommend.")
    else:
        try:
            if use_offline:
                recs = recommend_local(filtered, user_query)
            else:
                if not api_key or Groq is None:
                    raise RuntimeError("Valid GROQ_API_KEY and groq package are required when Offline Mode is off.")
                client = Groq(api_key=api_key)
                candidate_records = filtered.head(25).to_dict(orient="records")
                recommend_prompt = (
                    "You are a strict recommendation assistant. Choose up to 3 best items ONLY from the "
                    "provided filtered JSON list. Never invent items or IDs. Return ONLY raw valid JSON "
                    "as a list of objects with exact keys: item_id, reason. "
                    f"User request: {user_query or 'Best overall options matching filters'}\n"
                    f"Filtered items: {json.dumps(candidate_records)}"
                )
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=[{"role": "user", "content": recommend_prompt}],
                    temperature=0.2,
                )
                recs = parse_json_response(response.choices[0].message.content)

            valid_ids = set(filtered["item_id"].tolist())
            verified = [r for r in recs if isinstance(r, dict) and r.get("item_id") in valid_ids]

            if not verified:
                st.warning("No verified IDs were returned from the filtered dataset.")
            else:
                for rec in verified:
                    row = filtered[filtered["item_id"] == rec["item_id"]].iloc[0]
                    with st.container(border=True):
                        st.markdown(f"### {row['dish_name']} (`{row['item_id']}`)")
                        st.write(
                            f"**Cuisine:** {row['cuisine']} | **Veg:** {row['veg']} | "
                            f"**Spice:** {row['spice_level']}/5 | **Price:** Rs. {row['price']} | "
                            f"**Allergens:** {row['allergens']}"
                        )
                        st.write(f"**Why it fits:** {rec.get('reason', 'Matches your selected criteria.')}")
        except Exception as exc:
            st.error(f"Recommendation error: {exc}")

st.divider()
st.caption(
    "Responsible AI Note: All filtering, counts, and averages are computed deterministically in Python/Pandas. "
    "Every recommended item ID is verified against the filtered dataset before display, and allergen labels "
    "should always be double-checked before consumption."
)
