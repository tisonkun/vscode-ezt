"""Validate the EZT grammars and spot-check token boundaries in sample templates."""

import argparse
import json
import re
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SAMPLES = ROOT / "tests" / "fixtures"
SAMPLES = {
    "sample.ezt": [
        '[include "header.ezt"]', '.item[[]data-kind="a"]', "[# comment]",
        "[define label]", "[label]", '[is state "open"]', "[else]", "[end]",
        "[for items]", "[if-index items first]", "[items.id]", '[format "js,html"]',
        "[items.title]", "ITEMS[[]id]", "[items.kind]",
    ],
    "sample.ezmd": [
        "[###\ncomment\n]", '[format "raw"]', "[{ featured[0].logo }]",
        "[{ ci[boardchair][roster] }]", "[[]Treasurer](https://treasurer.apache.org/)",
        "[for projects]", "[if-any projects.site]", "[[][end]", "[projects.name]", "[end]",
    ],
}


def load(path, *keys):
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in keys:
        if not data.get(key):
            raise ValueError(f"{path}: missing or empty {key}")
    return data


def check_regexes(node):
    if isinstance(node, list):
        for child in node:
            check_regexes(child)
    elif isinstance(node, dict):
        for key, value in node.items():
            if key in {"match", "begin", "end", "while"}:
                # Oniguruma's \G anchors at the current scan position. Python lacks it.
                re.compile(value.removeprefix(r"\G"))
                # Catch common nested repeats and ambiguous alternatives like (a|aa)+.
                if re.search(r"\((?:\?:)?(?:(?:\\.|\[[^\]]+\]|[^()\\])[+*]|(\w+)\|\1\w*)\)[+*]", value):
                    raise ValueError(f"unsafe nested repetition: {value}")
            else:
                check_regexes(value)


def load_grammars():
    manifest = load(ROOT / "package.json", "name", "version", "engines", "contributes")
    load(ROOT / "language-configuration.json", "comments", "brackets", "autoClosingPairs", "surroundingPairs")
    grammars = {}
    for path in (ROOT / "syntaxes").glob("*.tmLanguage.json"):
        grammar = load(path, "scopeName", "patterns")
        check_regexes(grammar)
        grammars[path] = grammar
    contributes = manifest["contributes"]
    languages = {item["id"] for item in contributes["languages"]}
    if languages != {"ezt", "html-ezt", "ezmd"}:
        raise ValueError(f"unexpected languages: {languages}")
    result = {}
    for entry in contributes["grammars"]:
        grammar = grammars[ROOT / entry["path"]]
        if entry["scopeName"] != grammar["scopeName"]:
            raise ValueError(f"scope mismatch for {entry['path']}")
        if "language" in entry:
            result[entry["language"]] = grammar
    if result.keys() != languages:
        raise ValueError("missing language grammar")
    return result


def check_sample(path, text, rules):
    start = perf_counter()
    tokens = {}
    pos = 0
    while (pos := text.find("[", pos)) != -1:
        for name, (opening, closing) in rules.items():
            match = opening.match(text, pos)
            if not match:
                continue
            end = match.end()
            if closing:
                close = closing.search(text, end)
                if not close:
                    raise ValueError(f"{path}:{pos}: unterminated {name}")
                end = close.end()
            if end <= pos:
                raise ValueError(f"{path}:{pos}: empty {name}")
            tokens[pos] = (name, text[pos:end])
            pos = end
            break
        else:
            pos += 1
    elapsed = perf_counter() - start
    if elapsed > 1.0:
        raise ValueError(f"{path}: slow scan ({elapsed:.3f}s)")

    for example in SAMPLES[path]:
        if example not in text:
            raise ValueError(f"{path}: missing sample {example}")
        pos = text.index(example) + example.index("[")
        if "[[]" in example:
            expected = ("escaped-bracket", "[[]")
        elif example.startswith("[#"):
            expected = ("comment", example)
        elif example.startswith("[{"):
            expected = ("asf-metadata", example)
            match = rules["asf-metadata"][0].fullmatch(example)
            if not match or match.groups() != ("[{", example[2:-2].strip(), "}]"):
                raise ValueError(f"{path}: incorrect metadata captures for {example}")
        else:
            expected = ("directive", example)
        if tokens.get(pos) != expected:
            raise ValueError(f"{path}:{pos}: expected {expected}, got {tokens.get(pos)}")
    print(f"{path}: {len(tokens)} tokens in {elapsed * 1000:.2f} ms")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples-dir", type=Path, default=DEFAULT_SAMPLES)
    samples = parser.parse_args().samples_dir
    grammars = load_grammars()
    ezt = grammars["ezt"]
    rules = {}
    for grammar in (grammars["ezmd"], ezt):
        for pattern in grammar["patterns"]:
            if pattern["include"].startswith("#"):
                name = pattern["include"][1:]
                rule = grammar["repository"][name]
                rules[name] = (
                    re.compile(rule["match"] if "match" in rule else rule["begin"]),
                    re.compile(rule["end"]) if "end" in rule else None,
                )
    directive = rules["directive"][0]
    for invalid in (
        "[0]", "[ foo]", "[foo: bar]", "[[]Treasurer]",
        "[{featured_projs[0].logo}]", "[{ ci[boardchair][roster] }]",
    ):
        if directive.match(invalid):
            raise ValueError(f"unexpected directive: {invalid}")
    for path in SAMPLES:
        text = (samples / path).read_text(encoding="utf-8")
        if path.endswith(".ezt"):
            active = {name: rule for name, rule in rules.items() if name != "asf-metadata"}
        else:
            active = rules
        check_sample(path, text, active)
    print("OK: JSON, grammar regexes and all samples passed")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, re.error) as error:
        sys.exit(f"Validation failed: {error}")
