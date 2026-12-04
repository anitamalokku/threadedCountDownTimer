from flask import Flask, jsonify, request
from flask_cors import CORS

from database import DEFAULT_DATABASE_PATH, Database
from repositories.timer_repository import TimerRepository
from services.timer_manager import TimerManager, TimerManagerError


VALID_FILTER_STATUSES = {"Running", "Paused", "Completed"}


def create_app(database_path=DEFAULT_DATABASE_PATH):
    app = Flask(__name__)
    app.config["DATABASE_PATH"] = database_path
    CORS(app)

    database = Database(database_path)
    timer_repository = TimerRepository(database)
    timer_manager = TimerManager(timer_repository)
    timer_manager.recover_after_restart()
    app.extensions["timer_manager"] = timer_manager

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/categories")
    def list_categories():
        return jsonify(timer_repository.get_categories())

    @app.post("/api/categories")
    def add_category():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400
        try:
            category = timer_manager.create_category(data.get("name"))
        except TimerManagerError as error:
            return _timer_error(error)
        return jsonify({"category": category}), 201

    @app.delete("/api/categories")
    def delete_category():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400
        try:
            timer_manager.delete_category(data.get("name"))
        except TimerManagerError as error:
            return _timer_error(error)
        return jsonify({"message": "Category and related timers deleted."})

    @app.get("/api/timers")
    def list_timers():
        status = request.args.get("status")
        if status is not None and status not in VALID_FILTER_STATUSES:
            return jsonify({
                "error": "status must be Running, Paused, or Completed."
            }), 400

        timers = timer_manager.list_timers()
        if status is not None:
            timers = [timer for timer in timers if timer.status == status]
        return jsonify([timer.to_dict() for timer in timers])

    @app.get("/api/timers/<int:timer_id>")
    def get_timer(timer_id):
        try:
            timer = timer_manager.get_timer(timer_id)
        except TimerManagerError as error:
            return _timer_error(error)
        return jsonify({"timer": timer.to_dict()})

    @app.post("/api/timers")
    def add_timer():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400

        try:
            timer = timer_manager.create_timer(
                data.get("name"),
                data.get("duration_seconds"),
                data.get("category"),
            )
        except TimerManagerError as error:
            return _timer_error(error)

        return jsonify({"message": "Timer created.", "timer": timer.to_dict()}), 201

    @app.delete("/api/timers/<int:timer_id>")
    def delete_timer(timer_id):
        try:
            timer_manager.delete(timer_id)
        except TimerManagerError as error:
            return _timer_error(error)
        return jsonify({"message": "Timer deleted."})

    @app.post("/api/timers/<int:timer_id>/start")
    def start_timer(timer_id):
        return _timer_action(lambda: timer_manager.start(timer_id))

    @app.post("/api/timers/<int:timer_id>/pause")
    def pause_timer(timer_id):
        return _timer_action(lambda: timer_manager.pause(timer_id))

    @app.post("/api/timers/<int:timer_id>/resume")
    def resume_timer(timer_id):
        return _timer_action(lambda: timer_manager.resume(timer_id))

    @app.post("/api/timers/<int:timer_id>/reset")
    def reset_timer(timer_id):
        return _timer_action(lambda: timer_manager.reset(timer_id))

    @app.patch("/api/timers/<int:timer_id>")
    def edit_timer(timer_id):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400
        try:
            timer = timer_manager.edit(timer_id, data)
        except TimerManagerError as error:
            return _timer_error(error)
        return jsonify({"message": "Timer updated.", "timer": timer.to_dict()})

    return app


def _timer_action(action):
    try:
        timer = action()
    except TimerManagerError as error:
        return _timer_error(error)
    return jsonify({"message": "Timer updated.", "timer": timer.to_dict()})


def _timer_error(error):
    return jsonify({"error": str(error)}), error.status_code


app = create_app()


if __name__ == "__main__":
    app.run(port=5000, debug=True, use_reloader=False)
