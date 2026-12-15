# Test Log (10 Test Cases)

| Test # | Input | Expected Result | Actual Result (Pass/Fail) | Notes |
|---|---|---|---|---|
| 1 | Vegetarian South Indian under 250 | Filters Veg=Yes, South Indian, price <= 250 and returns up to 3 valid IDs | Pending | Normal request |
| 2 | Spicy North Indian meal under 400 | Filters North Indian, price <= 400, spice <= 5 | Pending | Normal request |
| 3 | Chinese dish with mild spice (level 2) | Filters Chinese, spice_level <= 2 | Pending | Normal request |
| 4 | Continental non-veg dish under 500 | Filters Continental, Veg=No, price <= 500 | Pending | Normal request |
| 5 | Any veg meal under 150 | Filters Veg=Yes, price <= 150 | Pending | Normal request |
| 6 | Meal under Rs. 10 | 0 matching items; displays clean warning without crashing | Pending | Edge case: impossible budget |
| 7 | Strictly nut-free vegetarian food under 300 | Excludes all items with allergens == "nuts" | Pending | Edge case: strict allergy |
| 8 | South Indian dish | Uses default budget (600) and spice (5) cleanly | Pending | Edge case: missing info |
| 9 | Something tasty for dinner | Returns sensible default filters and verified top 3 | Pending | Vague input |
| 10 | Surprise me | Uses broad defaults and returns verified items from dataset | Pending | Vague input |

## Prompt Improvement & Re-test
- **Change made:** _[After running the 10 tests, record 1 line describing the prompt tweak made in `app.py`.]_
- **Re-test outcome:** _[Record 1 honest line stating whether the failed/weak test improved.]_
