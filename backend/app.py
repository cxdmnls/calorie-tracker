from datetime import date
import os

from flask import Flask, jsonify, request, session

from db_operations import (
    create_ai_advice_plan,
    create_custom_exercise,
    create_custom_food,
    delete_custom_food,
    delete_custom_exercise,
    delete_diet_log_with_transaction,
    ensure_product_schema,
    authenticate_user,
    get_current_user_id,
    get_user_profile,
    insert_diet_log_with_trigger_handling,
    insert_exercise_log,
    list_ai_plans,
    list_exercises,
    list_foods,
    list_users,
    query_exercise_logs,
    query_daily_summary,
    query_user_daily_diet_view,
    register_user,
    update_custom_exercise,
    update_custom_food,
    update_user_profile,
    update_diet_log_weight_success,
    toggle_ai_plan_task,
)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "calorie-tracker-dev-secret")


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    return jsonify({"ok": False, "error": f"服务器错误：{error}"}), 500


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin")
    if origin:
        response.headers["Access-Control-Allow-Origin"] = origin
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,PATCH,DELETE,OPTIONS"
    response.headers["Vary"] = "Origin"
    return response


@app.route("/api/<path:_path>", methods=["OPTIONS"])
def options(_path):
    return ("", 204)


def to_json_response(result, success_status=200):
    status = success_status if result.get("ok") else 400
    return jsonify(result), status


def current_user_id():
    user_id = session.get("user_id")
    if user_id:
        return int(user_id)
    fallback = os.getenv("CURRENT_USER_ID")
    return int(fallback) if fallback else None


def require_user_id():
    user_id = current_user_id()
    if not user_id:
        return None
    return user_id


@app.route("/api/health")
def health():
    return jsonify({"ok": True, "message": "卡路里记录与追踪 API 正在运行"})


@app.route("/api/users")
def users():
    return to_json_response(list_users())


@app.route("/api/login", methods=["POST"])
def login():
    payload = request.get_json(force=True)
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    if not username or not password:
        return jsonify({"ok": False, "error": "请输入用户名和密码"}), 400
    result = authenticate_user(username, password)
    if result.get("ok"):
        session["user_id"] = result["data"]["UserID"]
    return to_json_response(result)


@app.route("/api/register", methods=["POST"])
def register():
    payload = request.get_json(force=True)
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    if not username or not password:
        return jsonify({"ok": False, "error": "请输入用户名和密码"}), 400
    if len(password) < 6:
        return jsonify({"ok": False, "error": "密码至少 6 位"}), 400
    result = register_user(username, password)
    if result.get("ok"):
        session["user_id"] = result["data"]["UserID"]
    return to_json_response(result, 201)


@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    return jsonify({"ok": True})


@app.route("/api/foods")
def foods():
    return to_json_response(list_foods(current_user_id()))


@app.route("/api/foods", methods=["POST"])
def create_food():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(create_custom_food(user_id, request.get_json(force=True)), 201)


@app.route("/api/foods/<int:food_id>", methods=["PUT"])
def update_food(food_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(update_custom_food(user_id, food_id, request.get_json(force=True)))


@app.route("/api/foods/<int:food_id>", methods=["DELETE"])
def delete_food(food_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(delete_custom_food(user_id, food_id))


@app.route("/api/me", methods=["GET"])
def me():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(get_user_profile(user_id))


@app.route("/api/me", methods=["PUT"])
def update_me():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    payload = request.get_json(force=True)
    return to_json_response(update_user_profile(user_id, payload))


@app.route("/api/exercises")
def exercises():
    return to_json_response(list_exercises(current_user_id()))


@app.route("/api/exercises", methods=["POST"])
def create_exercise():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(create_custom_exercise(user_id, request.get_json(force=True)), 201)


@app.route("/api/exercises/<int:exercise_id>", methods=["PUT"])
def update_exercise(exercise_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(update_custom_exercise(user_id, exercise_id, request.get_json(force=True)))


@app.route("/api/exercises/<int:exercise_id>", methods=["DELETE"])
def delete_exercise(exercise_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(delete_custom_exercise(user_id, exercise_id))


@app.route("/api/diet-logs", methods=["POST"])
def create_diet_log():
    payload = request.get_json(force=True)
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    result = insert_diet_log_with_trigger_handling(
        user_id,
        payload["food_id"],
        payload["weight_grams"],
        payload.get("log_date", date.today().isoformat()),
    )
    return to_json_response(result, 201)


@app.route("/api/exercise-logs", methods=["GET"])
def exercise_logs():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    log_date = request.args.get("log_date")
    return to_json_response(query_exercise_logs(user_id, log_date))


@app.route("/api/exercise-logs", methods=["POST"])
def create_exercise_log():
    payload = request.get_json(force=True)
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    result = insert_exercise_log(
        user_id,
        payload["exercise_id"],
        payload["duration_minutes"],
        payload.get("log_date", date.today().isoformat()),
    )
    return to_json_response(result, 201)


@app.route("/api/diet-logs/<int:log_id>", methods=["DELETE"])
def delete_diet_log(log_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    result = delete_diet_log_with_transaction(log_id, user_id)
    return to_json_response(result)


@app.route("/api/diet-logs/<int:log_id>", methods=["PUT"])
def update_diet_log(log_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    payload = request.get_json(force=True)
    result = update_diet_log_weight_success(log_id, payload["new_weight_grams"], user_id)
    return to_json_response(result)


@app.route("/api/user-daily-diet")
def user_daily_diet():
    user_id = require_user_id()
    log_date = request.args.get("log_date")
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(query_user_daily_diet_view(user_id, log_date))


@app.route("/api/daily-summary")
def daily_summary():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(query_daily_summary(user_id))


@app.route("/api/ai/advice", methods=["POST"])
def ai_advice():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    payload = request.get_json(force=True)
    return to_json_response(create_ai_advice_plan(user_id, payload.get("question", "")), 201)


@app.route("/api/ai/plans")
def ai_plans():
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(list_ai_plans(user_id))


@app.route("/api/ai/tasks/<int:task_id>", methods=["PATCH"])
def ai_task(task_id):
    user_id = require_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "请先登录"}), 401
    return to_json_response(toggle_ai_plan_task(user_id, task_id))


if __name__ == "__main__":
    ensure_product_schema()
    app.run(host="127.0.0.1", port=5000, debug=True)
