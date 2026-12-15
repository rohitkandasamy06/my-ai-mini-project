# AI Mini-Project (Streamlit + Pandas + Groq)

## Problem & 100-Item JSON Dataset Source
Helps users find verified menu items matching budget, cuisine, dietary, spice, and allergen preferences from a 100-item structured JSON dataset (`data/dataset.json`) generated via `generate_data.py` with unique IDs (`ITEM001` to `ITEM100`).

## AI Workflow (JSON Extraction -> Pandas Filter -> Groq Output -> ID Check)
1. **JSON Extraction:** Groq parses the user's plain-English request into structured JSON preferences displayed in editable Streamlit widgets.
2. **Pandas Filter:** Python/Pandas filters the dataset deterministically and computes item counts and average prices before the second AI call.
3. **Groq Output:** Only the filtered rows are sent to Groq to pick up to 3 recommendations with reasons.
4. **ID Check:** Python verifies every returned `item_id` exists in the filtered DataFrame and rejects invented IDs.

## Model Used
`openai/gpt-oss-20b` via the Groq API.

## Test Results Summary
10 test cases (5 normal, 3 edge cases, 2 vague) are tracked in `test-log.md`.

## Prompt Improvement & Re-test
_[Add 1 line summarizing the prompt improvement you made and the re-test result.]_

## Responsible AI Checks
- Deterministic Pandas filtering and numeric aggregation (no AI math).
- Strict Python ID verification to prevent hallucinated items.
- Secret API keys kept out of source control via `.gitignore` and Streamlit Secrets.
- Clear allergy disclaimer shown in the UI.

## Live App Link
_[Paste your public `https://your-app.streamlit.app` URL after deploying on Streamlit Cloud.]_
