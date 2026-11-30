
import sqlite3
from pathlib import Path
from datetime import date, datetime


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "dayora.db"


# =====================================
# DATABASE CONNECTION
# =====================================

def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# =====================================
# DATABASE INITIALIZATION
# =====================================

def init_db():
    connection = get_connection()

    # User Profile
    connection.execute("""
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY,
            name TEXT,
            age TEXT,
            height TEXT,
            weight TEXT,
            goal TEXT,
            activity TEXT
        )
    """)

    # Water Tracker
    connection.execute("""
        CREATE TABLE IF NOT EXISTS water_intake (
            intake_date TEXT PRIMARY KEY,
            amount INTEGER DEFAULT 0
        )
    """)

    # AI Food Memory
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ai_food_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            food_name TEXT NOT NULL UNIQUE,
            ai_answer TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Saved Meal Plans
    connection.execute("""
        CREATE TABLE IF NOT EXISTS meal_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            diet TEXT NOT NULL,
            goal TEXT NOT NULL,
            weight TEXT NOT NULL,
            target TEXT,
            allergy TEXT,
            meal_plan TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Nutrition Tracker: Food Records
    connection.execute("""
        CREATE TABLE IF NOT EXISTS food_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            meal_type TEXT NOT NULL,
            food_name TEXT NOT NULL,
            quantity TEXT,
            calories REAL DEFAULT 0,
            protein REAL DEFAULT 0,
            carbs REAL DEFAULT 0,
            fats REAL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'eaten'
                CHECK(status IN ('planned', 'eaten')),
            source TEXT DEFAULT 'manual',
            meal_plan_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(meal_plan_id)
                REFERENCES meal_plans(id)
                ON DELETE SET NULL
        )
    """)

    # Daily Nutrition Goals
    connection.execute("""
        CREATE TABLE IF NOT EXISTS nutrition_goals (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            calories REAL DEFAULT 2000,
            protein REAL DEFAULT 60,
            carbs REAL DEFAULT 250,
            fats REAL DEFAULT 65
        )
    """)

    # Default Nutrition Goals
    connection.execute("""
        INSERT OR IGNORE INTO nutrition_goals
        (id, calories, protein, carbs, fats)
        VALUES (1, 2000, 60, 250, 65)
    """)

    # Exercise & Fitness Planner
    connection.execute("""
        CREATE TABLE IF NOT EXISTS exercise_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workout_date TEXT NOT NULL,
            workout_name TEXT NOT NULL,
            category TEXT NOT NULL,
            exercise_name TEXT NOT NULL,
            duration INTEGER DEFAULT 0,
            calories_burned REAL DEFAULT 0,
            difficulty TEXT DEFAULT 'Beginner',
            location TEXT DEFAULT 'Home',
            completed INTEGER DEFAULT 1,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Sleep Tracker
    connection.execute("""
        CREATE TABLE IF NOT EXISTS sleep_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sleep_date TEXT NOT NULL UNIQUE,
            bedtime TEXT NOT NULL,
            wake_time TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Sleep Goal Settings
    connection.execute("""
        CREATE TABLE IF NOT EXISTS sleep_settings (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            target_minutes INTEGER DEFAULT 480
        )
    """)

    # Default Sleep Goal: 8 hours
    connection.execute("""
        INSERT OR IGNORE INTO sleep_settings
        (id, target_minutes)
        VALUES (1, 480)
    """)

    connection.commit()
    connection.close()


# =====================================
# PROFILE FUNCTIONS
# =====================================

def save_profile(name, age, height, weight, goal, activity):
    connection = get_connection()

    connection.execute("""
        INSERT INTO profile
        (id, name, age, height, weight, goal, activity)
        VALUES (1, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            age = excluded.age,
            height = excluded.height,
            weight = excluded.weight,
            goal = excluded.goal,
            activity = excluded.activity
    """, (name, age, height, weight, goal, activity))

    connection.commit()
    connection.close()


def get_profile():
    connection = get_connection()

    profile = connection.execute("""
        SELECT *
        FROM profile
        WHERE id = 1
    """).fetchone()

    connection.close()
    return profile


# =====================================
# WATER TRACKER FUNCTIONS
# =====================================

def get_water_intake():
    connection = get_connection()
    today = date.today().isoformat()

    result = connection.execute("""
        SELECT amount
        FROM water_intake
        WHERE intake_date = ?
    """, (today,)).fetchone()

    connection.close()

    return result["amount"] if result else 0


def add_water(amount):
    connection = get_connection()
    today = date.today().isoformat()

    connection.execute("""
        INSERT INTO water_intake (intake_date, amount)
        VALUES (?, ?)
        ON CONFLICT(intake_date)
        DO UPDATE SET amount = amount + excluded.amount
    """, (today, amount))

    connection.commit()
    connection.close()


def reset_water():
    connection = get_connection()
    today = date.today().isoformat()

    connection.execute("""
        DELETE FROM water_intake
        WHERE intake_date = ?
    """, (today,))

    connection.commit()
    connection.close()


def get_water_history():
    connection = get_connection()

    history = connection.execute("""
        SELECT intake_date, amount
        FROM water_intake
        WHERE intake_date >= date('now', '-6 days', 'localtime')
        ORDER BY intake_date DESC
    """).fetchall()

    connection.close()
    return history


# =====================================
# AI FOOD MEMORY FUNCTIONS
# =====================================

def save_ai_food(food_name, ai_answer):
    connection = get_connection()

    connection.execute("""
        INSERT INTO ai_food_memory (food_name, ai_answer)
        VALUES (?, ?)
        ON CONFLICT(food_name)
        DO UPDATE SET
            ai_answer = excluded.ai_answer,
            created_at = CURRENT_TIMESTAMP
    """, (food_name.strip().casefold(), ai_answer))

    connection.commit()
    connection.close()


def get_ai_food(food_name):
    connection = get_connection()

    result = connection.execute("""
        SELECT ai_answer
        FROM ai_food_memory
        WHERE food_name = ?
    """, (food_name.strip().casefold(),)).fetchone()

    connection.close()

    return result["ai_answer"] if result else None


def get_all_ai_foods():
    connection = get_connection()

    foods = connection.execute("""
        SELECT food_name, created_at
        FROM ai_food_memory
        ORDER BY created_at DESC
    """).fetchall()

    connection.close()
    return foods


# =====================================
# MEAL PLAN FUNCTIONS
# =====================================

def save_meal_plan(diet, goal, weight, target, allergy, meal_plan):
    connection = get_connection()

    connection.execute("""
        INSERT INTO meal_plans
        (diet, goal, weight, target, allergy, meal_plan)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        diet,
        goal,
        str(weight),
        target,
        allergy,
        meal_plan
    ))

    connection.commit()
    connection.close()


def get_all_meal_plans():
    connection = get_connection()

    plans = connection.execute("""
        SELECT *
        FROM meal_plans
        ORDER BY id DESC
    """).fetchall()

    connection.close()
    return plans


def get_meal_plan(plan_id):
    connection = get_connection()

    plan = connection.execute("""
        SELECT *
        FROM meal_plans
        WHERE id = ?
    """, (plan_id,)).fetchone()

    connection.close()
    return plan


def delete_meal_plan(plan_id):
    connection = get_connection()

    connection.execute("""
        DELETE FROM meal_plans
        WHERE id = ?
    """, (plan_id,))

    connection.commit()
    connection.close()


# =====================================
# NUTRITION TRACKER FUNCTIONS
# =====================================

def add_food_log(
    meal_type,
    food_name,
    quantity,
    calories,
    protein,
    carbs,
    fats,
    status="eaten",
    source="manual",
    meal_plan_id=None,
    log_date=None
):
    if status not in ("planned", "eaten"):
        raise ValueError("Invalid food status.")

    if log_date is None:
        log_date = date.today().isoformat()

    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO food_logs (
            log_date,
            meal_type,
            food_name,
            quantity,
            calories,
            protein,
            carbs,
            fats,
            status,
            source,
            meal_plan_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        log_date,
        meal_type,
        food_name,
        quantity,
        calories,
        protein,
        carbs,
        fats,
        status,
        source,
        meal_plan_id
    ))

    food_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return food_id


def get_food_logs(log_date=None, status=None):
    if log_date is None:
        log_date = date.today().isoformat()

    connection = get_connection()

    query = """
        SELECT *
        FROM food_logs
        WHERE log_date = ?
    """

    parameters = [log_date]

    if status is not None:
        if status not in ("planned", "eaten"):
            connection.close()
            raise ValueError("Invalid food status.")

        query += " AND status = ?"
        parameters.append(status)

    query += " ORDER BY created_at DESC, id DESC"

    foods = connection.execute(
        query,
        parameters
    ).fetchall()

    connection.close()
    return foods


def get_food_log(food_id):
    connection = get_connection()

    food = connection.execute("""
        SELECT *
        FROM food_logs
        WHERE id = ?
    """, (food_id,)).fetchone()

    connection.close()
    return food


def update_food_log_status(food_id, status):
    if status not in ("planned", "eaten"):
        raise ValueError("Invalid food status.")

    connection = get_connection()

    connection.execute("""
        UPDATE food_logs
        SET status = ?
        WHERE id = ?
    """, (status, food_id))

    connection.commit()
    connection.close()


def delete_food_log(food_id):
    connection = get_connection()

    connection.execute("""
        DELETE FROM food_logs
        WHERE id = ?
    """, (food_id,))

    connection.commit()
    connection.close()


# =====================================
# DAILY NUTRITION TOTALS
# =====================================

def get_daily_nutrition_totals(log_date=None, status="eaten"):
    if log_date is None:
        log_date = date.today().isoformat()

    connection = get_connection()

    query = """
        SELECT
            COALESCE(SUM(calories), 0) AS calories,
            COALESCE(SUM(protein), 0) AS protein,
            COALESCE(SUM(carbs), 0) AS carbs,
            COALESCE(SUM(fats), 0) AS fats
        FROM food_logs
        WHERE log_date = ?
    """

    parameters = [log_date]

    if status is not None:
        if status not in ("planned", "eaten"):
            connection.close()
            raise ValueError("Invalid food status.")

        query += " AND status = ?"
        parameters.append(status)

    totals = connection.execute(
        query,
        parameters
    ).fetchone()

    connection.close()
    return totals


# =====================================
# NUTRITION GOALS
# =====================================

def save_nutrition_goals(calories, protein, carbs, fats):
    connection = get_connection()

    connection.execute("""
        INSERT INTO nutrition_goals
        (id, calories, protein, carbs, fats)
        VALUES (1, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            calories = excluded.calories,
            protein = excluded.protein,
            carbs = excluded.carbs,
            fats = excluded.fats
    """, (calories, protein, carbs, fats))

    connection.commit()
    connection.close()


def get_nutrition_goals():
    connection = get_connection()

    goals = connection.execute("""
        SELECT calories, protein, carbs, fats
        FROM nutrition_goals
        WHERE id = 1
    """).fetchone()

    connection.close()
    return goals


# =====================================
# EXERCISE & FITNESS PLANNER
# =====================================

def add_workout(
    workout_name,
    category,
    exercise_name,
    duration,
    calories_burned=0,
    difficulty="Beginner",
    location="Home",
    completed=1,
    notes="",
    workout_date=None
):
    if workout_date is None:
        workout_date = date.today().isoformat()

    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO exercise_logs (
            workout_date,
            workout_name,
            category,
            exercise_name,
            duration,
            calories_burned,
            difficulty,
            location,
            completed,
            notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        workout_date,
        workout_name,
        category,
        exercise_name,
        duration,
        calories_burned,
        difficulty,
        location,
        completed,
        notes
    ))

    workout_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return workout_id


def get_workouts(workout_date=None):
    if workout_date is None:
        workout_date = date.today().isoformat()

    connection = get_connection()

    workouts = connection.execute("""
        SELECT *
        FROM exercise_logs
        WHERE workout_date = ?
        ORDER BY id DESC
    """, (workout_date,)).fetchall()

    connection.close()
    return workouts


def get_all_workouts():
    connection = get_connection()

    workouts = connection.execute("""
        SELECT *
        FROM exercise_logs
        ORDER BY workout_date DESC, id DESC
    """).fetchall()

    connection.close()
    return workouts


def get_workout(workout_id):
    connection = get_connection()

    workout = connection.execute("""
        SELECT *
        FROM exercise_logs
        WHERE id = ?
    """, (workout_id,)).fetchone()

    connection.close()
    return workout


def update_workout_completion(workout_id, completed):
    connection = get_connection()

    connection.execute("""
        UPDATE exercise_logs
        SET completed = ?
        WHERE id = ?
    """, (completed, workout_id))

    connection.commit()
    connection.close()


def delete_workout(workout_id):
    connection = get_connection()

    connection.execute("""
        DELETE FROM exercise_logs
        WHERE id = ?
    """, (workout_id,))

    connection.commit()
    connection.close()


def get_workout_summary(workout_date=None):
    if workout_date is None:
        workout_date = date.today().isoformat()

    connection = get_connection()

    summary = connection.execute("""
        SELECT
            COALESCE(SUM(duration), 0) AS total_minutes,
            COALESCE(SUM(calories_burned), 0) AS total_calories,
            COUNT(*) AS total_exercises,
            COALESCE(SUM(completed), 0) AS completed_exercises
        FROM exercise_logs
        WHERE workout_date = ?
    """, (workout_date,)).fetchone()

    connection.close()
    return summary


def get_workout_history():
    connection = get_connection()

    history = connection.execute("""
        SELECT
            workout_date,
            COUNT(*) AS total_exercises,
            SUM(duration) AS total_minutes,
            SUM(calories_burned) AS total_calories,
            SUM(completed) AS completed_exercises
        FROM exercise_logs
        GROUP BY workout_date
        ORDER BY workout_date DESC
    """).fetchall()

    connection.close()
    return history


# =====================================
# SLEEP TRACKER FUNCTIONS
# =====================================

def calculate_sleep_duration(bedtime, wake_time):
    """
    Calculate sleep duration from HH:MM values.
    Supports sleep that continues past midnight.
    """

    try:
        bed = datetime.strptime(bedtime, "%H:%M")
        wake = datetime.strptime(wake_time, "%H:%M")
    except ValueError:
        raise ValueError("Time must be in HH:MM format.")

    if wake <= bed:
        wake = wake.replace(day=2)

    duration = int((wake - bed).total_seconds() // 60)

    if duration <= 0 or duration > 24 * 60:
        raise ValueError("Invalid sleep duration.")

    return duration


def save_sleep(sleep_date, bedtime, wake_time):
    """
    Save or update one sleep record.
    sleep_date represents the date you woke up.
    """

    # Validate date
    try:
        datetime.strptime(sleep_date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format.")

    duration = calculate_sleep_duration(bedtime, wake_time)

    connection = get_connection()

    connection.execute("""
        INSERT INTO sleep_logs (
            sleep_date,
            bedtime,
            wake_time,
            duration_minutes
        )
        VALUES (?, ?, ?, ?)
        ON CONFLICT(sleep_date)
        DO UPDATE SET
            bedtime = excluded.bedtime,
            wake_time = excluded.wake_time,
            duration_minutes = excluded.duration_minutes
    """, (
        sleep_date,
        bedtime,
        wake_time,
        duration
    ))

    connection.commit()
    connection.close()

    return duration


def get_sleep(sleep_date=None):
    if sleep_date is None:
        sleep_date = date.today().isoformat()

    connection = get_connection()

    record = connection.execute("""
        SELECT *
        FROM sleep_logs
        WHERE sleep_date = ?
    """, (sleep_date,)).fetchone()

    connection.close()
    return record


def get_sleep_history(limit=30):
    connection = get_connection()

    history = connection.execute("""
        SELECT *
        FROM sleep_logs
        ORDER BY sleep_date DESC
        LIMIT ?
    """, (limit,)).fetchall()

    connection.close()
    return history


def delete_sleep(sleep_date):
    connection = get_connection()

    connection.execute("""
        DELETE FROM sleep_logs
        WHERE sleep_date = ?
    """, (sleep_date,))

    connection.commit()
    connection.close()


# =====================================
# SLEEP GOAL FUNCTIONS
# =====================================

def save_sleep_goal(target_hours):
    target_minutes = int(float(target_hours) * 60)

    if target_minutes < 1 or target_minutes > 1440:
        raise ValueError("Sleep goal must be between 1 minute and 24 hours.")

    connection = get_connection()

    connection.execute("""
        INSERT INTO sleep_settings (id, target_minutes)
        VALUES (1, ?)
        ON CONFLICT(id)
        DO UPDATE SET target_minutes = excluded.target_minutes
    """, (target_minutes,))

    connection.commit()
    connection.close()

    return target_minutes


def get_sleep_goal():
    connection = get_connection()

    goal = connection.execute("""
        SELECT target_minutes
        FROM sleep_settings
        WHERE id = 1
    """).fetchone()

    connection.close()

    return goal["target_minutes"] if goal else 480
