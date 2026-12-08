"""
Информационная система поддержки решений выбора направления обучения.
Веб-приложение на Flask.
"""
import os
import json
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash, session

import db
from recommender import QUESTIONS, SUBJECTS, make_recommendation

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-key-change-me")
app.config["DATABASE"] = os.environ.get(
    "DATABASE", os.path.join(app.root_path, "instance", "napravlenia.db")
)

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")


@app.before_request
def _open_db():
    db.init_app_db(app.config["DATABASE"])


@app.route("/")
def index():
    stats = db.get_stats(app.config["DATABASE"])
    return render_template("index.html", stats=stats)


@app.route("/directions")
def directions():
    rows = db.get_directions(app.config["DATABASE"])
    return render_template("directions.html", directions=rows)


@app.route("/survey", methods=["GET", "POST"])
def survey():
    if request.method == "POST":
        name = request.form.get("name", "").strip() or "Абитуриент"

        scores = {}
        for code, _title in SUBJECTS:
            val = request.form.get("ege_" + code, "").strip()
            if val:
                try:
                    v = int(val)
                except ValueError:
                    flash("Баллы ЕГЭ должны быть целыми числами", "error")
                    return redirect(url_for("survey"))
                if v < 0 or v > 100:
                    flash("Баллы ЕГЭ должны быть в диапазоне от 0 до 100", "error")
                    return redirect(url_for("survey"))
                scores[code] = v

        answers = {}
        for q in QUESTIONS:
            answers[q["id"]] = int(request.form.get(q["id"], 3))

        only_budget = request.form.get("only_budget") == "on"
        form_study = request.form.get("form_study", "any")

        directions_list = db.get_directions(app.config["DATABASE"])
        result = make_recommendation(
            directions_list, scores, answers,
            only_budget=only_budget, form_study=form_study,
        )

        survey_id = db.save_survey(
            app.config["DATABASE"], name, scores, answers, result[:3]
        )
        session["last_survey"] = survey_id
        return render_template(
            "result.html", name=name, result=result, scores=scores,
            subjects=dict(SUBJECTS),
        )

    return render_template("survey.html", questions=QUESTIONS, subjects=SUBJECTS)


@app.route("/history")
def history():
    rows = db.get_surveys(app.config["DATABASE"])
    items = []
    for r in rows:
        items.append({
            "id": r["id"],
            "name": r["name"],
            "created": r["created_at"],
            "top": json.loads(r["top_json"]),
        })
    return render_template("history.html", items=items)


# ---------------- администрирование справочника ----------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("admin"))
        flash("Неверный пароль", "error")
    return render_template("login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        try:
            data = {
                "code": request.form["code"].strip(),
                "title": request.form["title"].strip(),
                "faculty": request.form["faculty"].strip(),
                "subjects": request.form["subjects"].strip(),
                "min_score": int(request.form["min_score"]),
                "budget_places": int(request.form["budget_places"]),
                "price": int(request.form["price"]),
                "form_study": request.form["form_study"],
                "profile": request.form["profile"].strip(),
                "description": request.form["description"].strip(),
            }
        except (KeyError, ValueError):
            flash("Проверьте правильность заполнения полей", "error")
            return redirect(url_for("admin"))
        db.add_direction(app.config["DATABASE"], data)
        flash("Направление «%s» добавлено" % data["title"], "ok")
        return redirect(url_for("admin"))

    rows = db.get_directions(app.config["DATABASE"])
    return render_template("admin.html", directions=rows)


@app.route("/admin/delete/<int:direction_id>", methods=["POST"])
def admin_delete(direction_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))
    db.delete_direction(app.config["DATABASE"], direction_id)
    flash("Направление удалено", "ok")
    return redirect(url_for("admin"))


@app.context_processor
def inject_now():
    return {"year": datetime.now().year}


if __name__ == "__main__":
    app.run(debug=True)
