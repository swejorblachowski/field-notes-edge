"""Build the static GitHub Pages folder from the browser demo source."""

import argparse
import shutil
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "site"


def page(html, start):
    if start is None:
        home, curb, call = "./", "curb-watch/", "call-check/"
    else:
        home, curb, call = "../", "../curb-watch/", "../call-check/"
        html = html.replace('href="styles.css"', 'href="../styles.css"', 1)
        html = html.replace('src="app.mjs"', 'src="../app.mjs"', 1)
        name = "Call Check" if start == "call" else "Curb Watch"
        html = html.replace("Field Notes | Two Edge AI Experiments", f"{name} | Field Notes", 1)
        html = html.replace("<body>", f'<body data-start="{start}">', 1)
    if start == "call":
        html = html.replace('id="curb-link" aria-current="page"', 'id="curb-link"', 1)
        html = html.replace('id="call-link"', 'id="call-link" aria-current="page"', 1)
        html = html.replace('aria-labelledby="curb-title"', 'aria-labelledby="curb-title" hidden', 1)
        html = html.replace('aria-labelledby="call-title" hidden', 'aria-labelledby="call-title"', 1)
    html = html.replace('href="#curb"><span class="mark"', f'href="{home}"><span class="mark"', 1)
    html = html.replace('href="#curb" id="curb-link"', f'href="{curb}" id="curb-link"', 1)
    return html.replace('href="#call" id="call-link"', f'href="{call}" id="call-link"', 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new directory for the compiled site")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new directory so existing files stay intact.")
    shutil.copytree(SOURCE, args.output)
    html = (SOURCE / "index.html").read_text(encoding="utf-8")
    (args.output / "index.html").write_text(page(html, None), encoding="utf-8")
    for folder, start in (("curb-watch", "curb"), ("call-check", "call")):
        output = args.output / folder
        output.mkdir()
        (output / "index.html").write_text(page(html, start), encoding="utf-8")
    (args.output / ".nojekyll").touch()


if __name__ == "__main__":
    main()
