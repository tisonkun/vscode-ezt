# vscode-ezt

TextMate grammars and Visual Studio Code language support for [EZT (EaZy Templating)](https://github.com/gstein/ezt) templates and ASF Pelican `.ezmd` files.

## Supported Languages

| Language ID | Extensions | Scope Name | Description |
| :--- | :--- | :--- | :--- |
| `html-ezt` | `.ezt` | `text.html.ezt` | HTML with embedded EZT directives (e.g., ASFQuart / STeVe web templates) |
| `ezmd` | `.ezmd` | `text.html.markdown.ezmd` | Markdown with embedded EZT directives and ASF Pelican `[{ ... }]` metadata references |
| `ezt` | `.ezt.txt` | `source.ezt` | Standalone EZT template directives |

## Highlighting Coverage

- Directives aligned with `ezt.py` lexical rules: `[if-any]`, `[if-index]`, `[is]`, `[for]`, `[define]`, `[format]`, `[else]`, `[end]`, `[include]`, `[insertfile]`
- Dotted variable references (`[ob.attr]`), string literals with escape sequences, and substitution placeholders (`%0`, `%%`)
- `[format]` specifiers (`raw`, `html`, `xml`, `js`, `url`) and `[if-index]` predicates (`first`, `last`, `even`, `odd`, integer indices)
- Escaped literal brackets (`[[]`) and single- or multi-line comments (`[# ... ]`)
- ASF Pelican metadata interpolations (`[{ ... }]`) in `.ezmd` files

## Local Development & Verification

Validate the manifest, TextMate grammar JSON files, regexes, and sample fixtures:

```bash
python3 tests/validate_grammars.py
```

To test directly in VS Code, open this directory in VS Code and press `F5` to launch an Extension Development Host.

## GitHub Syntax Highlighting Tip

GitHub Linguist does not currently bundle `.ezt` or `.ezmd`. Adding the following lines to a repository's `.gitattributes` restores host HTML and Markdown highlighting on GitHub:

```gitattributes
*.ezt linguist-language=HTML
*.ezmd linguist-language=Markdown
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
