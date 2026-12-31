"""Bundle the card's local dictionaries so it also works offline and from source."""

import json
import re
from pathlib import Path

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "protect_alarm"


def bundle(check=False):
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
