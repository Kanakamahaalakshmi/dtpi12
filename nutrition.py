import math
import pandas as pd
import yaml

CAL_PER_G_PROT = 4.0
CAL_PER_G_CARB = 4.0
CAL_PER_G_FAT  = 9.0

def load_config(path="config.yaml"):
    import yaml
    with open(path, "r") as f:
        return yaml.safe_load(f)

def mifflin_st_jeor(sex:str, age:int, height_cm:float, weight_kg:float) -> float:
    # BMR
    if sex.lower() in ["male", "m"]:
        return 10*weight_kg + 6.25*height_cm - 5*age + 5
    else:
        return 10*weight_kg + 6.25*height_cm - 5*age - 161

def tdee(bmr:float, activity_factor:float) -> float:
    return bmr * activity_factor

def goal_calories(tdee_value:float, goal_adj:float) -> float:
    return tdee_value * (1.0 + goal_adj)

def macro_targets(total_cal:float, protein_pct:float, fat_pct:float, carb_pct:float):
    p_cal = total_cal * protein_pct
    f_cal = total_cal * fat_pct
    c_cal = total_cal * carb_pct
    return (
        p_cal / CAL_PER_G_PROT,
        c_cal / CAL_PER_G_CARB,
        f_cal / CAL_PER_G_FAT
    )

def load_foods(path="foods.csv"):
    df = pd.read_csv(path)
    return df

def filter_foods(df, diet_pref:str, allergies:set, cuisine:str|None):
    def ok(row):
        tags = set(str(row["tags"]).split(",")) if pd.notna(row["tags"]) else set()
        allergens = set(str(row["allergens"]).split(",")) if pd.notna(row["allergens"]) else set()
        # diet filter
        dp = diet_pref.lower()
        if dp == "vegan" and ("vegan" not in {t.strip() for t in tags}):
            return False
        if dp == "veg" and ("veg" not in {t.strip() for t in tags}):
            return False
        if dp == "eggetarian" and ("eggs" not in {t.strip() for t in tags} and "veg" not in {t.strip() for t in tags}):
            return False
        # allergy
        if allergies & {a.strip() for a in allergens if a.strip()}:
            return False
        # cuisine
        if cuisine and cuisine.lower() != "any":
            if str(row["cuisine"]).lower() != cuisine.lower():
                return False
        return True
    return df[df.apply(ok, axis=1)].reset_index(drop=True)

def greedy_plan(df, kcal_target, p_g_target, c_g_target, f_g_target, meals=("breakfast","lunch","dinner","snack")):
    # simple approach: pick one item per meal category if possible, scale portion to fit macros
    out = []
    remain_cal = kcal_target
    remain_p = p_g_target
    remain_c = c_g_target
    remain_f = f_g_target

    def pick_for(category):
        subset = df[df["category"]==category]
        if subset.empty:
            return None
        # prioritize items with protein for lunch/dinner, carbs for breakfast
        if category in ["lunch","dinner","protein","veg","grain"]:
            subset = subset.sort_values(by="protein_g", ascending=False)
        elif category in ["breakfast","grain"]:
            subset = subset.sort_values(by="carb_g", ascending=False)
        else:
            subset = subset.sort_values(by="kcal", ascending=True)
        return subset.iloc[0]

    # map meal to preferred categories
    pref = {
        "breakfast": ["breakfast","protein","fruit"],
        "lunch": ["grain","protein","veg"],
        "dinner": ["grain","protein","veg"],
        "snack": ["snack","fruit","dairy","protein"]
    }

    for m in meals:
        chosen = None
        for cat in pref.get(m, ["protein","grain","veg","fruit","snack"]):
            row = pick_for(cat)
            if row is not None:
                chosen = row
                break
        if chosen is None:
            continue
        # portion scaling: aim to use fraction of remaining calories (e.g., breakfast 25%, lunch 30%, dinner 30%, snack 15%)
        share = {"breakfast":0.25,"lunch":0.30,"dinner":0.30,"snack":0.15}.get(m, 0.25)
        target_cal_meal = remain_cal * share
        per = float(chosen["per_grams"])
        kcal_per = float(chosen["kcal"])
        scale = max(0.5, min(3.0, target_cal_meal / max(kcal_per, 1)))  # keep between 0.5x and 3x
        grams = round(per * scale, 0)
        # nutrition for scaled portion
        factor = grams / per
        cal = float(chosen["kcal"]) * factor
        p = float(chosen["protein_g"]) * factor
        c = float(chosen["carb_g"]) * factor
        f = float(chosen["fat_g"]) * factor

        out.append({
            "meal": m,
            "item": chosen["name"],
            "grams": grams,
            "kcal": round(cal,1),
            "protein_g": round(p,1),
            "carb_g": round(c,1),
            "fat_g": round(f,1)
        })
        remain_cal -= cal
        remain_p -= p
        remain_c -= c
        remain_f -= f

    plan = pd.DataFrame(out)
    return plan

def plan_day(profile, cfg, df):
    bmr = mifflin_st_jeor(profile["sex"], profile["age"], profile["height_cm"], profile["weight_kg"])
    tdee_val = tdee(bmr, cfg["activity_factors"][profile["activity"]])
    total_cal = goal_calories(tdee_val, cfg["goals"][profile["goal"]])
    template = cfg["macro_templates"][profile["goal"]]
    p_t, c_t, f_t = macro_targets(total_cal, template["protein_pct"], template["fat_pct"], template["carb_pct"])

    plan = greedy_plan(df, total_cal, p_t, c_t, f_t, cfg.get("default_meals", ["breakfast","lunch","dinner","snack"]))
    summary = plan[["kcal","protein_g","carb_g","fat_g"]].sum().to_dict()
    summary["kcal_target"] = round(total_cal,1)
    summary["protein_target_g"] = round(p_t,1)
    summary["carb_target_g"] = round(c_t,1)
    summary["fat_target_g"] = round(f_t,1)
    return plan, summary
