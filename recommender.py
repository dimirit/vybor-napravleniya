"""
Модуль поддержки принятия решения.

Для каждого направления рассчитывается интегральная оценка по методу
взвешенной суммы критериев:

    R = w1 * K1 + w2 * K2 + w3 * K3

K1 - соответствие интересам абитуриента профилю направления (0..1);
K2 - оценка шансов на поступление по баллам ЕГЭ (0..1);
K3 - экономический критерий (наличие бюджетных мест / стоимость) (0..1).
"""

SUBJECTS = [
    ("rus", "Русский язык"),
    ("math", "Математика (профиль)"),
    ("inf", "Информатика и ИКТ"),
    ("phys", "Физика"),
    ("soc", "Обществознание"),
    ("hist", "История"),
    ("eng", "Иностранный язык"),
    ("lit", "Литература"),
    ("creative", "Творческое испытание"),
]

# области интересов, по которым строится профиль
AREAS = {
    "it": "Информационные технологии",
    "math": "Математика и анализ данных",
    "econ": "Экономика и финансы",
    "manage": "Управление и предпринимательство",
    "human": "Языки и гуманитарные науки",
    "law": "Право",
    "design": "Творчество и дизайн",
    "tech": "Техника и физика",
    "comm": "Коммуникации и работа с людьми",
}

QUESTIONS = [
    {"id": "q1", "text": "Мне интересно писать программы и разбираться, как устроены компьютерные системы", "area": "it"},
    {"id": "q2", "text": "Я люблю решать математические задачи и работать с числами", "area": "math"},
    {"id": "q3", "text": "Мне интересно, как работают финансы, рынки и экономика предприятия", "area": "econ"},
    {"id": "q4", "text": "Мне нравится организовывать людей и руководить проектами", "area": "manage"},
    {"id": "q5", "text": "Я с удовольствием изучаю иностранные языки, историю и культуру", "area": "human"},
    {"id": "q6", "text": "Мне интересны законы, права граждан и работа с нормативными документами", "area": "law"},
    {"id": "q7", "text": "Я люблю рисовать, придумывать визуальные решения, работать с графикой", "area": "design"},
    {"id": "q8", "text": "Мне нравятся физика, техника, устройство приборов и механизмов", "area": "tech"},
    {"id": "q9", "text": "Я легко общаюсь с людьми, люблю выступать и убеждать", "area": "comm"},
    {"id": "q10", "text": "Мне интересно анализировать данные и находить в них закономерности", "area": "math"},
    {"id": "q11", "text": "Я хотел бы автоматизировать работу организации с помощью ИТ", "area": "it"},
    {"id": "q12", "text": "Мне интересно создавать собственный бизнес", "area": "manage"},
]

WEIGHTS = {"interest": 0.5, "chance": 0.35, "economy": 0.15}

MAX_PRICE = 400000  # для нормирования стоимости обучения


def interest_vector(answers):
    """Переводит ответы анкеты (1..5) в вектор интересов по областям."""
    sums = {}
    counts = {}
    for q in QUESTIONS:
        val = answers.get(q["id"])
        if val is None:
            continue
        area = q["area"]
        sums[area] = sums.get(area, 0) + val
        counts[area] = counts.get(area, 0) + 1
    vec = {}
    for area in AREAS:
        if counts.get(area):
            vec[area] = sums[area] / counts[area]
        else:
            vec[area] = 3  # нейтральное значение
    return vec


def interest_match(user_vec, profile):
    """K1. Соответствие интересов профилю направления.

    Учитываются только области, значимые для направления (вес >= 3),
    чтобы низкий интерес к «чужим» областям не снижал оценку.
    """
    num = 0.0
    den = 0.0
    for area, weight in profile.items():
        if weight < 3:
            continue
        u = user_vec.get(area, 3)
        num += weight * (u - 1) / 4
        den += weight
    if den == 0:
        return 0.0
    return round(num / den, 4)


def admission_chance(scores, subjects, min_score):
    """K2. Шанс поступления. Возвращает (оценка, сумма баллов, недостающие предметы)."""
    missing = [s for s in subjects if s not in scores]
    if missing:
        return 0.0, None, missing
    total = sum(scores[s] for s in subjects)
    diff = total - min_score
    # при сумме, равной проходному баллу, шанс 0.5; +-50 баллов дают 1 и 0
    chance = 0.5 + diff / 100
    chance = max(0.0, min(1.0, chance))
    return round(chance, 4), total, []


def economy_score(budget_places, price, only_budget=False):
    """K3. Экономический критерий."""
    if budget_places > 0:
        return 1.0
    if only_budget:
        return 0.0
    return round(max(0.0, 1 - price / MAX_PRICE), 4)


def make_recommendation(directions, scores, answers, only_budget=False,
                        form_study="any", weights=None):
    """Формирует отсортированный список направлений с оценками."""
    w = weights or WEIGHTS
    user_vec = interest_vector(answers)
    result = []
    for d in directions:
        if form_study != "any" and d["form_study"] != form_study:
            continue
        if only_budget and d["budget_places"] == 0:
            continue

        k1 = interest_match(user_vec, d["profile"])
        k2, total, missing = admission_chance(scores, d["subjects"], d["min_score"])
        k3 = economy_score(d["budget_places"], d["price"], only_budget)

        r = w["interest"] * k1 + w["chance"] * k2 + w["economy"] * k3
        result.append({
            "direction": d,
            "k1": k1, "k2": k2, "k3": k3,
            "ege_total": total,
            "missing": missing,
            "total": round(r * 100, 1),
            "verdict": _verdict(k2, missing),
        })

    result.sort(key=lambda x: (not x["missing"], x["total"]), reverse=True)
    return result


def _verdict(chance, missing):
    if missing:
        return "не хватает результатов ЕГЭ"
    if chance >= 0.7:
        return "высокие шансы"
    if chance >= 0.45:
        return "шансы средние"
    return "шансы низкие"
