"""Bundle the card's local dictionaries so it also works offline and from source."""

import json
import re
from pathlib import Path

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "protect_alarm"


def english_labels(check):
    """Expand local references before HA loads the custom integration."""
    source = json.loads((COMPONENT / "strings.json").read_bytes())

    def expand(value):
        if isinstance(value, dict):
            return {key: expand(item) for key, item in value.items()}
        if not value.startswith("[%key:"):
            return value
        prefix = "[%key:component::protect_alarm::"
        if not value.startswith(prefix) or not value.endswith("%]"):
            raise ValueError(f"Invalid translation reference: {value}")
        label = source
        for key in value[len(prefix) : -2].split("::"):
            label = label[key]
        if not isinstance(label, str) or label.startswith("[%key:"):
            raise ValueError(f"Expected a direct reference to a label: {value}")
        return label

    target = COMPONENT / "translations/en.json"
    labels = expand(source)
    if check:
        if labels != json.loads(target.read_bytes()):
            raise ValueError("Update the translations with python dev/languages.py")
    else:
        target.write_text(json.dumps(labels, ensure_ascii=False, indent=2) + "\n")


def bundle(check=False):
    english_labels(check)
    catalogs = {
        p.stem: json.loads(p.read_bytes())
        for p in sorted((COMPONENT / "ui").glob("*.json"))
    }
    for language, words in catalogs.items():
        if (
            not re.fullmatch("[a-z]{2,3}", language)
            or words.keys() != catalogs["en"].keys()
        ):
            raise ValueError(f"Check the language code and keys in {language}.json")
        for key, word in words.items():
            tokens = re.findall(r"{\w+}", catalogs["en"][key])
            if (
                not isinstance(word, str)
                or not word.strip()
                or "<" in word
                or ">" in word
                or sorted(re.findall(r"{\w+}", word)) != sorted(tokens)
            ):
                raise ValueError(f"Invalid translation in {language}.{key}")
    card = COMPONENT / "protect-alarm-card.js"
    source = card.read_text()
    start = source.index("  const messages = ")
    end = source.index("  const languageOf", start)
    content = json.dumps(catalogs, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    updated = source[:start] + f"  const messages = {content};\n" + source[end:]
    if updated != source:
        if check:
            raise ValueError("Update the translations with python dev/languages.py")
        card.write_text(updated)


if __name__ == "__main__":
    bundle()
