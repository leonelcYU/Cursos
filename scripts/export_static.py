from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import app



def export_home():
    html = app.test_client().get("/").get_data(as_text=True)
    replacements = {
        'href="/static/': 'href="static/',
        'src="/static/': 'src="static/',
        'href="/courses"': 'href="#cursos"',
        'href="/register"': 'href="#demo"',
        'href="/login"': 'href="#demo"',
        'href="/dashboard"': 'href="#demo"',
        'href="/"': 'href="./"',
        'href="/course/1"': 'href="#cursos"',
        'href="/course/2"': 'href="#cursos"',
        'href="/course/3"': 'href="#cursos"',
    }
    for old, new in replacements.items():
        html = html.replace(old, new)

    html = html.replace(
        '<section class="py-5 mb-5">',
        '<section id="cursos" class="py-5 mb-5">',
        1,
    )
    html = html.replace(
        '<section class="cta-section py-5 mb-5">',
        '<section id="demo" class="cta-section py-5 mb-5">',
    )
    (ROOT / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    export_home()
