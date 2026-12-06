import json
import os
import tempfile


MAX_ENTRIES = 5


def load_ranking(path):
    try:
        with open(path, encoding="utf-8") as file:
            entries = json.load(file)
    except FileNotFoundError:
        return []

    if not isinstance(entries, list):
        raise ValueError("O arquivo de ranking deve conter uma lista.")

    for entry in entries:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("name"), str)
            or not entry["name"].strip()
            or type(entry.get("score")) is not int
            or entry["score"] < 0
        ):
            raise ValueError("O arquivo de ranking contém uma entrada inválida.")

    return sorted(entries, key=lambda entry: entry["score"], reverse=True)[:MAX_ENTRIES]


def save_score(path, name, score):
    name = name.strip()
    if not name or type(score) is not int or score < 0:
        raise ValueError("Nome ou pontuação inválidos.")

    entries = load_ranking(path)
    entries.append({"name": name, "score": score})
    entries.sort(key=lambda entry: entry["score"], reverse=True)
    entries = entries[:MAX_ENTRIES]

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=os.path.dirname(os.path.abspath(path)),
            delete=False
        ) as file:
            temporary_path = file.name
            json.dump(entries, file, ensure_ascii=False, indent=2)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and os.path.exists(temporary_path):
            os.remove(temporary_path)

    return entries
