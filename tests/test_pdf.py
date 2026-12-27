"""The PDF converter must not load anything a report points to."""

import http.server
import threading

import pytest

try:
    import weasyprint  # noqa: F401
except (ImportError, OSError):
    pytest.skip("weasyprint or Pango is not installed", allow_module_level=True)

from airtable_utils.reporting.markdown_to_pdf import convert_markdown_to_pdf

PIXEL = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"


@pytest.fixture
def server():
    hits = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_response(404)
            self.end_headers()

        def log_message(self, *args):
            pass

    httpd = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}", hits
    httpd.shutdown()


def test_does_not_request_addresses_in_the_report(tmp_path, server):
    url, hits = server
    report = tmp_path / "r.md"
    report.write_text(f'# T\n\n<img src="{url}/a.png">\n\n<link rel="stylesheet" href="{url}/b.css">')
    convert_markdown_to_pdf(str(report))
    assert (tmp_path / "r.pdf").read_bytes().startswith(b"%PDF")
    assert hits == []


def test_does_not_attach_local_files(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("x")
    report = tmp_path / "r.md"
    report.write_text(f'<link rel="attachment" href="{secret.as_uri()}">\n\ntext')
    convert_markdown_to_pdf(str(report))
    assert b"EmbeddedFile" not in (tmp_path / "r.pdf").read_bytes()


def test_embedded_images_still_work(tmp_path):
    report = tmp_path / "r.md"
    report.write_text(f"![dot]({PIXEL})")
    convert_markdown_to_pdf(str(report))
    assert b"/Image" in (tmp_path / "r.pdf").read_bytes()
