import pandas as pd
import streamlit as st
import yaml
from nutrition import load_config, load_foods, filter_foods, plan_day

st.set_page_config(page_title="NutriWise — Personalized Diet Recommender", page_icon="🥗")

st.title("🥗 NutriWise — Personalized Diet Recommender (Offline Prototype)")
st.caption("Mifflin–St Jeor calories • Macro templates • Cuisine & allergy filters • Exports")

cfg = load_config("config.yaml")
foods = load_foods("foods.csv")

with st.sidebar:
    st.header("User Profile")
    col1, col2 = st.columns(2)
    with col1:
        age = st.number_input("Age", min_value=12, max_value=100, value=22)
        height = st.number_input("Height (cm)", min_value=120, max_value=220, value=168)
        activity = st.selectbox("Activity", list(cfg["activity_factors"].keys()), index=1)
    with col2:
        sex = st.selectbox("Sex", ["female","male"], index=0)
        weight = st.number_input("Weight (kg)", min_value=35, max_value=200, value=58)
        goal = st.selectbox("Goal", list(cfg["goals"].keys()), index=1)

    st.header("Preferences")
    diet = st.selectbox("Diet", ["veg","vegan","eggetarian","nonveg"], index=0)
    cuisine = st.selectbox("Cuisine", ["any","indian","south_indian","north_indian","asian","western","global"], index=0)
    allergies = st.multiselect("Allergies", ["dairy","soy","peanut","tree_nut","gluten","eggs"], default=[])

filtered = filter_foods(foods, diet, set(allergies), cuisine if cuisine!="any" else None)

st.write(f"**Food pool after filters:** {len(filtered)} items")

if st.button("Generate Plan"):
    profile = {"sex": sex, "age": age, "height_cm": height, "weight_kg": weight, "activity": activity, "goal": goal}
    plan, summary = plan_day(profile, cfg, filtered)
    if plan.empty:
        st.error("No suitable foods matched your filters. Try relaxing cuisine/allergy constraints.")
    else:
        st.subheader("Your Daily Plan")
        st.dataframe(plan, use_container_width=True)

        st.subheader("Nutrition Summary")
        colA, colB = st.columns(2)
        with colA:
            st.write(f"**Calories:** {round(summary['kcal'],1)} / {summary['kcal_target']} kcal")
            st.write(f"**Protein:** {round(summary['protein_g'],1)} / {summary['protein_target_g']} g")
            st.write(f"**Carbs:** {round(summary['carb_g'],1)} / {summary['carb_target_g']} g")
            st.write(f"**Fat:** {round(summary['fat_g'],1)} / {summary['fat_target_g']} g")
        with colB:
            deficit = summary['kcal_target'] - summary['kcal']
            st.write(f"**Kcal Gap:** {round(deficit,1)} (positive = add a snack)")
            st.write("Tip: Adjust portions or add nuts/curd/fruit to close the gap.")

        # Exports
        st.download_button("Download Plan (CSV)", plan.to_csv(index=False).encode("utf-8"), "diet_plan.csv", "text/csv")
        md = f"""# NutriWise Daily Plan

## Summary
- Calories: {round(summary['kcal'],1)} / {summary['kcal_target']} kcal
- Protein: {round(summary['protein_g'],1)} / {summary['protein_target_g']} g
- Carbs: {round(summary['carb_g'],1)} / {summary['carb_target_g']} g
- Fat: {round(summary['fat_g'],1)} / {summary['fat_target_g']} g

## Meals
{plan.to_markdown(index=False)}
"""
        st.download_button("Download Summary (Markdown)", md.encode("utf-8"), "diet_plan.md", "text/markdown")
else:
    st.info("Set profile & preferences, then click **Generate Plan**.")

st.divider()
st.write("**Note:** This prototype provides general planning guidance only and is not a substitute for professional medical advice.")
