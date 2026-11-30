
import json
import base64
import re
import math
from datetime import date
from urllib.request import Request, urlopen
from flask import Flask, render_template, request, redirect, jsonify

from database import (
    init_db,
    save_profile,
    get_profile,
    get_water_intake,
    add_water,
    reset_water,
    get_water_history,
    save_ai_food,
    get_ai_food,
    get_all_ai_foods,
    save_meal_plan,
    get_all_meal_plans,
    get_meal_plan,
    delete_meal_plan,
    add_food_log,
    get_food_logs,
    get_food_log,
    update_food_log_status,
    delete_food_log,
    get_daily_nutrition_totals,
    save_nutrition_goals,
    get_nutrition_goals,
    add_workout,
    get_workouts,
    get_all_workouts,
    get_workout,
    update_workout_completion,
    delete_workout,
    get_workout_summary,
    get_workout_history,
    save_sleep,
    get_sleep,
    get_sleep_history,
    delete_sleep,
    save_sleep_goal,
    get_sleep_goal
)

from food_data import search_food

app = Flask(__name__)


# =========================================
# LOCAL AI - TEXT FOOD SEARCH
# =========================================

def ask_local_ai(food_name):
    prompt = f"""
You are DAYORA, an intelligent food and nutrition assistant.

Explain this food: {food_name}

Include:
1. Correct food name
2. Description
3. Country and cuisine of origin
4. Main ingredients
5. Simple preparation method
6. Approximate calories
7. Protein, carbohydrates and fat
8. Dietary and allergen information

Use simple language.
Do not invent facts.
Clearly label nutritional values as estimates.
"""

    payload = {
        "model": "qwen2.5:3b",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 500
        }
    }

    data = json.dumps(payload).encode("utf-8")

    req = Request(
        "http://localhost:11434/api/generate",
        data=data,
        headers={"Content-Type": "application/json"}
    )

    with urlopen(req, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result.get(
        "response",
        "Sorry, I could not generate an answer."
    )


# =========================================
# LOCAL AI - FOOD IMAGE SCANNER
# =========================================

def ask_food_image_ai(image_bytes):
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")

    prompt = """
You are DAYORA AI, an expert food recognition assistant.

Identify the main dish and other visible food items.
Consider Indian regional dishes carefully.
Do not guess when uncertain.
Nutrition values must be approximate.

Consider dishes such as Pav Bhaji, Misal Pav, Vada Pav,
Dosa, Idli, Poha, Biryani, Pani Puri, Thali,
Dal Rice, Samosa and Paneer Butter Masala.

Pav Bhaji contains mashed vegetable curry called bhaji,
usually served with buttered bread rolls called pav.
Do not mistake the entire dish for bread or pastry.

OUTPUT FORMAT:

MAIN FOOD NAME:
[Most likely dish]

CONFIDENCE:
[High / Medium / Low]

OTHER VISIBLE FOOD ITEMS:
[List or None]

FOOD DESCRIPTION:
[Description]

POSSIBLE INGREDIENTS:
[Ingredients]

CUISINE AND ORIGIN:
[Likely cuisine]

APPROXIMATE NUTRITION:
[Calories, protein, carbohydrates and fat]

DIETARY AND ALLERGEN NOTES:
[Relevant notes]

If uncertain, write Unknown.
Accuracy is more important than guessing.
"""

    payload = {
        "model": "qwen2.5vl:3b",
        "prompt": prompt,
        "images": [image_base64],
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 600
        }
    }

    data = json.dumps(payload).encode("utf-8")

    req = Request(
        "http://localhost:11434/api/generate",
        data=data,
        headers={"Content-Type": "application/json"}
    )

    with urlopen(req, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result.get(
        "response",
        "Sorry, I could not identify this food."
    )


# =========================================
# LOCAL AI - MEAL PLANNER
# =========================================

def generate_meal_plan(details):
    prompt = f"""
You are DAYORA, a helpful meal planning assistant.

Create a practical one-day Indian-friendly meal plan.

Diet preference: {details['diet']}
Goal: {details['goal']}
Current weight: {details['weight']} kg
Target weight: {details['target'] or 'Not provided'}
Food allergies: {details['allergy'] or 'Not provided'}

Include:

BREAKFAST:
Food suggestions and approximate calories.

LUNCH:
Food suggestions and approximate calories.

EVENING SNACK:
Food suggestions and approximate calories.

DINNER:
Food suggestions and approximate calories.

DAILY NUTRITION ESTIMATE:
Approximate total calories, protein, carbohydrates and fat.

WHY THIS PLAN:
Explain how the meals support the stated goal.

IMPORTANT:
- Respect the selected diet preference.
- Do not include listed allergens.
- Suggest affordable, easy-to-find foods.
- Include balanced meals.
- Do not recommend crash diets or extreme restrictions.
- Nutrition values are estimates, not medical advice.
- Never promise a specific amount of weight loss.
"""

    payload = {
        "model": "qwen2.5:3b",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 700
        }
    }

    data = json.dumps(payload).encode("utf-8")

    req = Request(
        "http://localhost:11434/api/generate",
        data=data,
        headers={"Content-Type": "application/json"}
    )

    with urlopen(req, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result.get(
        "response",
        "Sorry, I could not generate your meal plan."
    )


# =========================================
# VALIDATION HELPERS
# =========================================

def valid_log_date(value):
    try:
        parsed = date.fromisoformat(value)
        return parsed.isoformat() == value
    except (ValueError, TypeError):
        return False


def valid_nutrition_number(value, maximum=100000):
    try:
        number = float(value)

        if not math.isfinite(number):
            return None

        if number < 0 or number > maximum:
            return None

        return number

    except (ValueError, TypeError):
        return None


# =========================================
# AUTOMATIC WORKOUT CALORIE CALCULATOR
# =========================================

def calculate_workout_calories(weight, exercise_name, category, duration):

    exercise = exercise_name.lower().strip()

    exercise_met = {
        "walking": 3.0,
        "brisk walking": 4.3,
        "running": 8.0,
        "jogging": 7.0,
        "cycling": 6.8,
        "swimming": 6.0,
        "jumping": 8.0,
        "yoga": 2.5,
        "stretching": 2.3,
        "weight training": 4.5,
        "strength training": 4.5,
        "dancing": 5.0,
        "hiking": 6.0
    }

    met = None

    for activity, value in exercise_met.items():
        if activity in exercise:
            met = value
            break

    if met is None:
        category_met = {
            "cardio": 5.0,
            "strength": 4.5,
            "flexibility": 2.5,
            "yoga": 2.5,
            "sports": 6.0,
            "other": 3.0
        }

        met = category_met.get(category, 3.0)

    calories = (met * 3.5 * weight / 200) * duration

    return round(calories, 1)


# =========================================
# HOME
# =========================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================
# DASHBOARD
# =========================================

@app.route("/dashboard")
def dashboard():
    today = date.today().isoformat()

    profile = get_profile()
    intake = get_water_intake()
    totals = get_daily_nutrition_totals(today, "eaten")
    goals = get_nutrition_goals()
    workout_summary = get_workout_summary(today)

    return render_template(
        "dashboard.html",
        profile=profile,
        intake=intake,
        totals=totals,
        goals=goals,
        workout_summary=workout_summary,
        today=today
    )




# =========================================
# SLEEP TRACKER
# =========================================

@app.route("/sleep")
def sleep():
    today = date.today().isoformat()

    selected_date = request.args.get("date", today)

    try:
        date.fromisoformat(selected_date)
    except ValueError:
        selected_date = today

    record = get_sleep(selected_date)
    sleep_goal = get_sleep_goal()
    history = get_sleep_history(7)

    return render_template(
        "sleep.html",
        record=record,
        sleep_goal=sleep_goal,
        history=history,
        selected_date=selected_date,
        today=today,
        error=request.args.get("error"),
        saved=request.args.get("saved")
    )


@app.route("/save-sleep", methods=["POST"])
def save_sleep_route():
    sleep_date = request.form.get("sleep_date", "").strip()
    bedtime = request.form.get("bedtime", "").strip()
    wake_time = request.form.get("wake_time", "").strip()

    try:
        save_sleep(sleep_date, bedtime, wake_time)
        return redirect("/sleep?date=" + sleep_date + "&saved=1")
    except (ValueError, TypeError):
        return redirect("/sleep?error=invalid")


@app.route("/save-sleep-goal", methods=["POST"])
def save_sleep_goal_route():
    target_hours = request.form.get("target_hours", "").strip()

    try:
        save_sleep_goal(target_hours)
        return redirect("/sleep?saved=goal")
    except (ValueError, TypeError):
        return redirect("/sleep?error=goal")


@app.route("/delete-sleep/<sleep_date>", methods=["POST"])
def delete_sleep_route(sleep_date):
    try:
        date.fromisoformat(sleep_date)
        delete_sleep(sleep_date)
    except ValueError:
        pass

    return redirect("/sleep-history")


@app.route("/sleep-history")
def sleep_history():
    history = get_sleep_history(30)

    return render_template(
        "sleep_history.html",
        history=history
    )


# =========================================
# DAILY GOALS
# =========================================

@app.route("/daily-goals")
def daily_goals():
    today = date.today().isoformat()

    water_intake = get_water_intake()
    water_goal = 2000

    nutrition = get_daily_nutrition_totals(today, "eaten")
    nutrition_goals = get_nutrition_goals()

    calorie_goal = (
        nutrition_goals["calories"]
        if nutrition_goals and nutrition_goals["calories"]
        else 2000
    )

    workout_summary = get_workout_summary(today)
    exercise_minutes = workout_summary["total_minutes"] or 0
    exercise_goal = 30

    sleep_record = get_sleep(today)
    sleep_minutes = (
        sleep_record["duration_minutes"]
        if sleep_record else 0
    )

    sleep_goal = get_sleep_goal()

    return render_template(
        "daily_goals.html",
        today=today,
        water_intake=water_intake,
        water_goal=water_goal,
        nutrition=nutrition,
        calorie_goal=calorie_goal,
        exercise_minutes=exercise_minutes,
        exercise_goal=exercise_goal,
        sleep_minutes=sleep_minutes,
        sleep_goal=sleep_goal
    )

# =========================================
# PROFILE
# =========================================

@app.route("/profile")
def profile():
    profile_data = get_profile()

    return render_template(
        "profile.html",
        profile=profile_data
    )


@app.route("/save-profile", methods=["POST"])
def save_profile_route():
    name = request.form.get("name", "")
    age = request.form.get("age", "")
    height = request.form.get("height", "")
    weight = request.form.get("weight", "")
    goal = request.form.get("goal", "")
    activity = request.form.get("activity", "")

    save_profile(name, age, height, weight, goal, activity)

    return redirect("/dashboard")


# =========================================
# WATER TRACKER
# =========================================

@app.route("/water")
def water():
    intake = get_water_intake()
    return render_template("water.html", intake=intake)


@app.route("/add-water", methods=["POST"])
def add_water_route():
    amount = request.form.get("amount", "0")

    try:
        amount = int(amount)

        if amount > 0:
            add_water(amount)

    except (ValueError, TypeError):
        pass

    return redirect("/water")


@app.route("/reset-water", methods=["POST"])
def reset_water_route():
    reset_water()
    return redirect("/water")


# =========================================
# WATER HISTORY
# =========================================

@app.route("/water-history")
def water_history():
    history = get_water_history()

    return render_template(
        "water_history.html",
        history=history
    )


# =========================================
# FOOD EXPLORER
# =========================================

@app.route("/food")
def food():
    return render_template("food.html")


# =========================================
# AI FOOD SEARCH
# =========================================

@app.route("/api/food-search", methods=["POST"])
def food_search_api():
    data = request.get_json(silent=True) or {}
    food_name = str(data.get("food", "")).strip()

    if not food_name:
        return jsonify({
            "error": "Please enter a food name."
        }), 400

    try:
        local_result = search_food(food_name)

        if not local_result.startswith("Sorry!"):
            return jsonify({
                "answer": local_result,
                "source": "DAYORA Food Library",
                "cached": False
            })

        saved_result = get_ai_food(food_name)

        if saved_result:
            return jsonify({
                "answer": saved_result,
                "source": "DAYORA AI Memory",
                "cached": True
            })

        ai_answer = ask_local_ai(food_name)
        save_ai_food(food_name, ai_answer)

        return jsonify({
            "answer": ai_answer,
            "source": "DAYORA Local AI",
            "cached": False
        })

    except Exception as error:
        print("FOOD SEARCH ERROR:", error)

        return jsonify({
            "error": "DAYORA AI could not answer. Check that Ollama is running."
        }), 500


# =========================================
# FOOD IMAGE SCANNER
# =========================================

@app.route("/api/food-scan", methods=["POST"])
def food_scan():
    if "image" not in request.files:
        return jsonify({
            "error": "Please upload or capture a food image."
        }), 400

    image = request.files["image"]

    if not image.filename:
        return jsonify({"error": "No image selected."}), 400

    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if image.mimetype not in allowed_types:
        return jsonify({
            "error": "Please upload a JPG, PNG or WEBP image."
        }), 400

    image_bytes = image.read()

    if not image_bytes:
        return jsonify({"error": "The uploaded image is empty."}), 400

    if len(image_bytes) > 5 * 1024 * 1024:
        return jsonify({
            "error": "Image size must be below 5 MB."
        }), 400

    try:
        answer = ask_food_image_ai(image_bytes)

        match = re.search(
            r"MAIN FOOD NAME:\s*(.+)",
            answer,
            re.IGNORECASE
        )

        if not match:
            match = re.search(
                r"FOOD NAME:\s*(.+)",
                answer,
                re.IGNORECASE
            )

        if match:
            identified_food = match.group(1).strip()

            if identified_food and identified_food.lower() != "unknown":
                save_ai_food(identified_food, answer)

        return jsonify({
            "answer": answer,
            "source": "DAYORA Vision AI"
        })

    except Exception as error:
        print("FOOD SCAN ERROR:", error)

        return jsonify({
            "error": "Food scanning failed. Please check Ollama and the vision model."
        }), 500


# =========================================
# MY AI FOOD LIBRARY
# =========================================

@app.route("/ai-food-library")
def ai_food_library():
    foods = get_all_ai_foods()

    return render_template(
        "ai_food_library.html",
        foods=foods
    )


# =========================================
# MEAL PLANNER
# =========================================

@app.route("/meal-planner")
def meal_planner():
    return render_template("meal_planner.html")


# =========================================
# GENERATE MEAL PLAN API
# =========================================

@app.route("/api/generate-meal-plan", methods=["POST"])
def meal_plan_api():
    data = request.get_json(silent=True) or {}

    diet = str(data.get("diet", "")).strip().lower()
    goal = str(data.get("goal", "")).strip().lower()
    weight = str(data.get("weight", "")).strip()
    target = str(data.get("target", "")).strip()
    allergy = str(data.get("allergy", "")).strip()

    if diet not in ["vegetarian", "non-vegetarian", "vegan"]:
        return jsonify({
            "error": "Please select a valid diet preference."
        }), 400

    if goal not in [
        "weight loss",
        "weight maintenance",
        "healthy lifestyle",
        "muscle gain"
    ]:
        return jsonify({"error": "Please select a valid goal."}), 400

    try:
        weight_value = float(weight)

        if not math.isfinite(weight_value) or not 1 <= weight_value <= 500:
            raise ValueError

        if target:
            target_value = float(target)

            if not math.isfinite(target_value) or not 1 <= target_value <= 500:
                raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "error": "Please enter valid weight details."
        }), 400

    details = {
        "diet": diet,
        "goal": goal,
        "weight": weight_value,
        "target": target,
        "allergy": allergy
    }

    try:
        answer = generate_meal_plan(details)

        return jsonify({
            "answer": answer,
            "source": "DAYORA Local AI"
        })

    except Exception as error:
        print("MEAL PLANNER ERROR:", error)

        return jsonify({
            "error": "Meal generation failed. Please check that Ollama is running."
        }), 500


# =========================================
# SAVE MEAL PLAN API
# =========================================

@app.route("/api/save-meal-plan", methods=["POST"])
def save_meal_plan_api():
    data = request.get_json(silent=True) or {}

    diet = str(data.get("diet", "")).strip()
    goal = str(data.get("goal", "")).strip()
    weight = str(data.get("weight", "")).strip()
    target = str(data.get("target", "")).strip()
    allergy = str(data.get("allergy", "")).strip()
    answer = str(data.get("answer", "")).strip()

    if not all([diet, goal, weight, answer]):
        return jsonify({
            "error": "Meal plan details are incomplete."
        }), 400

    if len(answer) > 20000:
        return jsonify({
            "error": "Meal plan is too long to save."
        }), 400

    try:
        weight_value = float(weight)

        if not math.isfinite(weight_value) or not 1 <= weight_value <= 500:
            raise ValueError

        if target:
            target_value = float(target)

            if not math.isfinite(target_value) or not 1 <= target_value <= 500:
                raise ValueError

        save_meal_plan(
            diet,
            goal,
            weight,
            target,
            allergy,
            answer
        )

        return jsonify({
            "message": "Your meal plan has been saved successfully! 💚"
        })

    except (ValueError, TypeError):
        return jsonify({
            "error": "Please check your weight details."
        }), 400

    except Exception as error:
        print("SAVE MEAL PLAN ERROR:", error)

        return jsonify({
            "error": "Could not save your meal plan."
        }), 500


# =========================================
# MEAL HISTORY
# =========================================

@app.route("/meal-history")
def meal_history():
    plans = get_all_meal_plans()

    return render_template(
        "meal_history.html",
        plans=plans
    )


# =========================================
# VIEW SINGLE SAVED MEAL PLAN
# =========================================

@app.route("/meal-history/<int:plan_id>")
def view_meal_plan(plan_id):
    plan = get_meal_plan(plan_id)

    if plan is None:
        return "Meal plan not found.", 404

    return render_template(
        "meal_plan_detail.html",
        plan=plan
    )


# =========================================
# DELETE SAVED MEAL PLAN
# =========================================

@app.route("/delete-meal-plan/<int:plan_id>", methods=["POST"])
def delete_meal_plan_route(plan_id):
    plan = get_meal_plan(plan_id)

    if plan is None:
        return "Meal plan not found.", 404

    delete_meal_plan(plan_id)

    return redirect("/meal-history")


# =========================================
# NUTRITION TRACKER PAGE
# =========================================

@app.route("/nutrition")
def nutrition():
    today = date.today().isoformat()

    eaten_logs = get_food_logs(today, "eaten")
    planned_logs = get_food_logs(today, "planned")

    totals = get_daily_nutrition_totals(today, "eaten")
    planned_totals = get_daily_nutrition_totals(today, "planned")
    goals = get_nutrition_goals()

    return render_template(
        "nutrition.html",
        eaten_logs=eaten_logs,
        planned_logs=planned_logs,
        totals=totals,
        planned_totals=planned_totals,
        goals=goals,
        today=today
    )


# =========================================
# ADD FOOD API
# =========================================

@app.route("/api/add-food", methods=["POST"])
def add_food_api():
    data = request.get_json(silent=True) or {}

    meal_type = str(data.get("meal_type", "")).strip().lower()
    food_name = str(data.get("food_name", "")).strip()
    quantity = str(data.get("quantity", "")).strip()

    status = str(data.get("status", "eaten")).strip().lower()
    source = str(data.get("source", "manual")).strip().lower()

    meal_plan_id = data.get("meal_plan_id")
    log_date = str(
        data.get("log_date", date.today().isoformat())
    ).strip()

    allowed_meals = ["breakfast", "lunch", "snack", "dinner"]

    if meal_type not in allowed_meals:
        return jsonify({"error": "Please select a valid meal type."}), 400

    if not food_name or len(food_name) > 150:
        return jsonify({"error": "Please enter a valid food name."}), 400

    if len(quantity) > 100:
        return jsonify({
            "error": "Please enter a shorter quantity description."
        }), 400

    if status not in ["planned", "eaten"]:
        return jsonify({"error": "Invalid food status."}), 400

    if source not in ["manual", "meal_planner"]:
        return jsonify({"error": "Invalid food source."}), 400

    if not valid_log_date(log_date):
        return jsonify({"error": "Please select a valid date."}), 400

    calories = valid_nutrition_number(data.get("calories"))
    protein = valid_nutrition_number(data.get("protein"))
    carbs = valid_nutrition_number(data.get("carbs"))
    fats = valid_nutrition_number(data.get("fats"))

    if None in [calories, protein, carbs, fats]:
        return jsonify({
            "error": "Please enter valid non-negative nutrition values."
        }), 400

    if meal_plan_id is not None:
        try:
            meal_plan_id = int(meal_plan_id)

            if get_meal_plan(meal_plan_id) is None:
                return jsonify({"error": "Meal plan not found."}), 404

        except (ValueError, TypeError):
            return jsonify({
                "error": "Invalid meal plan reference."
            }), 400

    try:
        food_id = add_food_log(
            meal_type=meal_type,
            food_name=food_name,
            quantity=quantity,
            calories=calories,
            protein=protein,
            carbs=carbs,
            fats=fats,
            status=status,
            source=source,
            meal_plan_id=meal_plan_id,
            log_date=log_date
        )

        return jsonify({
            "message": "Food added successfully!",
            "food_id": food_id
        }), 201

    except Exception as error:
        print("ADD FOOD ERROR:", error)

        return jsonify({
            "error": "Could not add this food. Please try again."
        }), 500


# =========================================
# GET FOOD LOGS API
# =========================================

@app.route("/api/food-logs", methods=["GET"])
def food_logs_api():
    log_date = request.args.get("date", date.today().isoformat())
    status = request.args.get("status", "eaten")

    if not valid_log_date(log_date):
        return jsonify({"error": "Invalid date."}), 400

    if status not in ["eaten", "planned", "all"]:
        return jsonify({"error": "Invalid status."}), 400

    try:
        selected_status = None if status == "all" else status
        foods = get_food_logs(log_date, selected_status)

        return jsonify({
            "foods": [dict(food) for food in foods]
        })

    except Exception as error:
        print("FOOD LOG ERROR:", error)

        return jsonify({
            "error": "Could not retrieve food records."
        }), 500


# =========================================
# GET DAILY NUTRITION TOTALS API
# =========================================

@app.route("/api/nutrition-totals", methods=["GET"])
def nutrition_totals_api():
    log_date = request.args.get("date", date.today().isoformat())
    status = request.args.get("status", "eaten")

    if not valid_log_date(log_date):
        return jsonify({"error": "Invalid date."}), 400

    if status not in ["eaten", "planned"]:
        return jsonify({"error": "Invalid status."}), 400

    try:
        totals = get_daily_nutrition_totals(log_date, status)

        return jsonify({
            "totals": dict(totals)
        })

    except Exception as error:
        print("NUTRITION TOTALS ERROR:", error)

        return jsonify({
            "error": "Could not calculate nutrition totals."
        }), 500


# =========================================
# UPDATE FOOD STATUS API
# =========================================

@app.route("/api/food-logs/<int:food_id>/status", methods=["POST"])
def update_food_status_api(food_id):
    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip().lower()

    if status not in ["planned", "eaten"]:
        return jsonify({"error": "Invalid status."}), 400

    food = get_food_log(food_id)

    if food is None:
        return jsonify({"error": "Food record not found."}), 404

    try:
        update_food_log_status(food_id, status)

        return jsonify({
            "message": "Food status updated successfully."
        })

    except Exception as error:
        print("FOOD STATUS ERROR:", error)

        return jsonify({
            "error": "Could not update food status."
        }), 500


# =========================================
# DELETE FOOD RECORD API
# =========================================

@app.route("/api/food-logs/<int:food_id>", methods=["DELETE"])
def delete_food_api(food_id):
    food = get_food_log(food_id)

    if food is None:
        return jsonify({"error": "Food record not found."}), 404

    try:
        delete_food_log(food_id)

        return jsonify({
            "message": "Food record deleted successfully."
        })

    except Exception as error:
        print("DELETE FOOD ERROR:", error)

        return jsonify({
            "error": "Could not delete food record."
        }), 500


# =========================================
# NUTRITION GOALS API
# =========================================

@app.route("/api/nutrition-goals", methods=["GET"])
def nutrition_goals_api():
    goals = get_nutrition_goals()

    return jsonify({
        "goals": dict(goals)
    })


@app.route("/api/nutrition-goals", methods=["POST"])
def save_nutrition_goals_api():
    data = request.get_json(silent=True) or {}

    calories = valid_nutrition_number(data.get("calories"), 10000)
    protein = valid_nutrition_number(data.get("protein"), 1000)
    carbs = valid_nutrition_number(data.get("carbs"), 2000)
    fats = valid_nutrition_number(data.get("fats"), 1000)

    if None in [calories, protein, carbs, fats]:
        return jsonify({
            "error": "Please enter valid nutrition goals."
        }), 400

    if min(calories, protein, carbs, fats) <= 0:
        return jsonify({
            "error": "Nutrition goals must be greater than zero."
        }), 400

    try:
        save_nutrition_goals(
            calories,
            protein,
            carbs,
            fats
        )

        return jsonify({
            "message": "Nutrition goals saved successfully!"
        })

    except Exception as error:
        print("SAVE NUTRITION GOALS ERROR:", error)

        return jsonify({
            "error": "Could not save nutrition goals."
        }), 500


# =========================================
# EXERCISE & FITNESS PLANNER PAGE
# =========================================

@app.route("/exercise")
def exercise():
    today = date.today().isoformat()

    workouts = get_workouts(today)
    summary = get_workout_summary(today)

    return render_template(
        "exercise.html",
        workouts=workouts,
        summary=summary,
        today=today
    )


# =========================================
# EXERCISE & FITNESS HISTORY PAGE
# =========================================

@app.route("/exercise-history")
def exercise_history():
    history = get_workout_history()

    return render_template(
        "workout_history.html",
        history=history
    )


# =========================================
# DAYORA PERSONALIZED WORKOUT RECOMMENDATIONS
# =========================================

@app.route("/api/ai-workout-plan", methods=["GET"])
def ai_workout_plan():

    try:
        profile = get_profile()

        if not profile:
            return jsonify({
                "error": "Please complete your profile first."
            }), 400

        goal = str(profile["goal"] or "").strip().lower()
        activity = str(profile["activity"] or "").strip().lower()

        try:
            age = int(profile["age"])
        except (ValueError, TypeError):
            return jsonify({
                "error": "Please enter a valid age in your profile."
            }), 400

        if age < 13 or age > 120:
            return jsonify({
                "error": "Please update your age in your profile."
            }), 400

        # Default fitness level
        fitness_level = "Intermediate"

        # Recommendations based on fitness goals
        if "weight" in goal:

            exercises = [
                {
                    "name": "Brisk Walking",
                    "duration": "10 minutes",
                    "category": "cardio"
                },
                {
                    "name": "Bodyweight Squats",
                    "duration": "2 sets of 10",
                    "category": "strength"
                },
                {
                    "name": "Standing March",
                    "duration": "2 sets of 30 seconds",
                    "category": "cardio"
                },
                {
                    "name": "Gentle Stretching",
                    "duration": "5 minutes",
                    "category": "flexibility"
                }
            ]

        elif "sleep" in goal:

            exercises = [
                {
                    "name": "Gentle Yoga",
                    "duration": "10 minutes",
                    "category": "yoga"
                },
                {
                    "name": "Light Walking",
                    "duration": "10 minutes",
                    "category": "cardio"
                },
                {
                    "name": "Breathing Exercises",
                    "duration": "5 minutes",
                    "category": "flexibility"
                },
                {
                    "name": "Full Body Stretching",
                    "duration": "5 minutes",
                    "category": "flexibility"
                }
            ]

        else:

            exercises = [
                {
                    "name": "Warm-up Walking",
                    "duration": "5 minutes",
                    "category": "cardio"
                },
                {
                    "name": "Bodyweight Squats",
                    "duration": "2 sets of 10",
                    "category": "strength"
                },
                {
                    "name": "Wall Push-ups",
                    "duration": "2 sets of 8",
                    "category": "strength"
                },
                {
                    "name": "Plank",
                    "duration": "2 sets of 15 seconds",
                    "category": "strength"
                },
                {
                    "name": "Gentle Stretching",
                    "duration": "5 minutes",
                    "category": "flexibility"
                }
            ]

        # Adjust plan for activity level
        if activity == "low":
            exercises = exercises[:3]

        # Extra caution for younger users
        if age < 18:
            exercises = exercises[:3]

        return jsonify({
            "success": True,
            "title": "Your Personalized Workout Plan",
            "goal": profile["goal"],
            "activity": profile["activity"],
            "fitness_level": fitness_level,
            "recommendations": exercises,
            "message": "Your personalized workout plan is ready!",
            "safety_note": (
                "Start gently, use proper form, and stop if you feel "
                "pain, dizziness, or unusual discomfort."
            )
        })

    except Exception as error:

        print("PERSONALIZED WORKOUT ERROR:", error)

        return jsonify({
            "error": "Could not generate your workout plan."
        }), 500

# =========================================
# ADD WORKOUT API
# =========================================

@app.route("/api/workouts", methods=["POST"])
def add_workout_api():
    data = request.get_json(silent=True) or {}

    workout_name = str(data.get("workout_name", "")).strip()
    category = str(data.get("category", "")).strip().lower()
    exercise_name = str(data.get("exercise_name", "")).strip()
    difficulty = str(data.get("difficulty", "Beginner")).strip()
    location = str(data.get("location", "Home")).strip()
    notes = str(data.get("notes", "")).strip()

    workout_date = str(
        data.get("workout_date", date.today().isoformat())
    ).strip()

    allowed_categories = [
        "strength",
        "cardio",
        "flexibility",
        "yoga",
        "sports",
        "other"
    ]

    allowed_difficulties = [
        "Beginner",
        "Intermediate",
        "Advanced"
    ]

    allowed_locations = [
        "Home",
        "Gym",
        "Outdoor"
    ]

    if not workout_name or len(workout_name) > 100:
        return jsonify({
            "error": "Please enter a valid workout name."
        }), 400

    if category not in allowed_categories:
        return jsonify({
            "error": "Please select a valid workout category."
        }), 400

    if not exercise_name or len(exercise_name) > 150:
        return jsonify({
            "error": "Please enter a valid exercise name."
        }), 400

    if difficulty not in allowed_difficulties:
        return jsonify({
            "error": "Please select a valid difficulty."
        }), 400

    if location not in allowed_locations:
        return jsonify({
            "error": "Please select a valid workout location."
        }), 400

    if len(notes) > 1000:
        return jsonify({"error": "Notes are too long."}), 400

    if not valid_log_date(workout_date):
        return jsonify({
            "error": "Please select a valid workout date."
        }), 400

    try:
        duration = int(data.get("duration", 0))

    except (ValueError, TypeError):
        return jsonify({
            "error": "Duration must be a whole number."
        }), 400

    if duration < 1 or duration > 1440:
        return jsonify({
            "error": "Duration must be between 1 and 1440 minutes."
        }), 400

    # GET WEIGHT FROM USER PROFILE

    profile_data = get_profile()

    if not profile_data:
        return jsonify({
            "error": "Please complete your profile and add your weight first."
        }), 400

    try:
        weight = float(profile_data["weight"])

        if not math.isfinite(weight) or not 1 <= weight <= 500:
            raise ValueError

    except (ValueError, TypeError, KeyError):
        return jsonify({
            "error": "Please enter a valid weight in your profile first."
        }), 400

    # AUTOMATIC CALORIE CALCULATION

    calories_burned = calculate_workout_calories(
        weight=weight,
        exercise_name=exercise_name,
        category=category,
        duration=duration
    )

    completed_value = data.get("completed", True)

    completed = (
        1 if completed_value in [True, 1, "1", "true"] else 0
    )

    try:
        workout_id = add_workout(
            workout_name=workout_name,
            category=category,
            exercise_name=exercise_name,
            duration=duration,
            calories_burned=calories_burned,
            difficulty=difficulty,
            location=location,
            completed=completed,
            notes=notes,
            workout_date=workout_date
        )

        return jsonify({
            "message": "Workout saved successfully!",
            "workout_id": workout_id,
            "calories_burned": calories_burned
        }), 201

    except Exception as error:
        print("ADD WORKOUT ERROR:", error)

        return jsonify({
            "error": "Could not save workout."
        }), 500


# =========================================
# GET WORKOUTS API
# =========================================

@app.route("/api/workouts", methods=["GET"])
def workouts_api():
    workout_date = request.args.get(
        "date",
        date.today().isoformat()
    )

    if not valid_log_date(workout_date):
        return jsonify({
            "error": "Invalid workout date."
        }), 400

    try:
        workouts = get_workouts(workout_date)
        summary = get_workout_summary(workout_date)

        return jsonify({
            "workouts": [dict(workout) for workout in workouts],
            "summary": dict(summary)
        })

    except Exception as error:
        print("GET WORKOUTS ERROR:", error)

        return jsonify({
            "error": "Could not retrieve workouts."
        }), 500


# =========================================
# UPDATE WORKOUT COMPLETION API
# =========================================

@app.route(
    "/api/workouts/<int:workout_id>/completion",
    methods=["POST"]
)
def workout_completion_api(workout_id):
    data = request.get_json(silent=True) or {}

    completed_value = data.get("completed")

    if completed_value not in [True, False, 1, 0, "1", "0"]:
        return jsonify({
            "error": "Invalid completion value."
        }), 400

    workout = get_workout(workout_id)

    if workout is None:
        return jsonify({
            "error": "Workout record not found."
        }), 404

    try:
        completed = (
            1 if completed_value in [True, 1, "1"] else 0
        )

        update_workout_completion(
            workout_id,
            completed
        )

        return jsonify({
            "message": "Workout status updated."
        })

    except Exception as error:
        print("WORKOUT STATUS ERROR:", error)

        return jsonify({
            "error": "Could not update workout status."
        }), 500


# =========================================
# DELETE WORKOUT API
# =========================================

@app.route(
    "/api/workouts/<int:workout_id>",
    methods=["DELETE"]
)
def delete_workout_api(workout_id):
    workout = get_workout(workout_id)

    if workout is None:
        return jsonify({
            "error": "Workout record not found."
        }), 404

    try:
        delete_workout(workout_id)

        return jsonify({
            "message": "Workout deleted successfully."
        })

    except Exception as error:
        print("DELETE WORKOUT ERROR:", error)

        return jsonify({
            "error": "Could not delete workout."
        }), 500


# =========================================
# START APPLICATION
# =========================================

if __name__ == "__main__":
    init_db()

    app.run(
        debug=True,
        port=5001
    )
