# Markdown Link Checker · DocPathCheck

**Catch broken local links before you push.** A Python command-line tool by [vbqu](https://github.com/vbqu).

A screenshot named `preview.png` can appear to work as `Preview.png` on your laptop. Someone browsing the repository on another system might see a broken image. DocPathCheck checks spelling against the actual names on disk.

[Download the source](https://github.com/vbqu/markdown-link-checker/archive/refs/heads/main.zip) · [MIT license](LICENSE)

## Example

~~~console
$ docpathcheck .
README.md:8  case mismatch  images/Preview.png  ->  images/preview.png
docs/start.md:17  missing  ../old-guide.md
2 documents | 9 local links | 2 issues
~~~

Suggestions are relative to the project root. The scanner reads files locally, never follows web URLs and does not change your documentation.

## Get started

Extract the ZIP. With Python 3.9 or newer, run the script directly. No package installation is required.

~~~sh
python docpathcheck.py /path/to/your/project
~~~

For a reusable command, install from the extracted directory in a virtual environment.

~~~sh
python -m pip install .
docpathcheck .
docpathcheck . --json
~~~

On Windows, **Install.cmd** optionally installs for the current user using the Python launcher and pip. Then run `py -3 -m docpathcheck .` inside your repository. To remove it, run `py -3 -m pip uninstall docpathcheck`. The Windows installer is unsigned and has not been tested on Windows. The installer may download build tools. The scanner itself uses only the standard library.

## Automate the check

Copy docpathcheck.py to a tools folder inside your project. After checkout, run this step in a CI job with Python available.

~~~yaml
- name: Check documentation links
  run: python tools/docpathcheck.py .
~~~

For a local pre-commit check with the package installed, add this line to your existing hook. It checks the working tree, including unstaged changes.

~~~sh
docpathcheck . || exit 1
~~~

| Exit | Meaning |
| --- | --- |
| 0 | No findings |
| 1 | Missing paths, case mismatches, paths outside the project or read errors |
| 2 | Invalid arguments or root |

## Scope

- Reads UTF-8 .md and .markdown files. Supports common inline links, image links, reference definitions and single-line HTML links with quoted paths.
- Resolves relative paths from each document and leading slashes from the chosen root. Decodes percent escapes and ignores fragments and query strings.
- Skips symbolic links, .git, .venv, .tox, node_modules, vendor and Python cache directories. Links into skipped paths can be reported as missing.
- This is a lightweight scanner. It skips common fenced examples, inline code and comments. Complex nested syntax, indentation-based code blocks, generated routes, anchor validity and remote URL availability are outside its scope.
- Run `python -m unittest -v` from the source directory for the regression tests.

MIT · vbqu
