import base64
import binascii
import datetime
import html
import http.server
import json
import os
import re
import secrets
import uuid
from email import message_from_bytes
from pathlib import Path
from urllib.parse import unquote


DATA_DIR = Path(os.environ.get("CERTIFICATE_DATA_DIR", "data"))
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024
ALLOWED_FILES = {
    ".pdf": ("application/pdf", lambda data: data.startswith(b"%PDF-")),
    ".jpg": ("image/jpeg", lambda data: data.startswith(b"\xff\xd8\xff")),
    ".jpeg": ("image/jpeg", lambda data: data.startswith(b"\xff\xd8\xff")),
    ".png": ("image/png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
}


PAGE_STYLE = """
<style>
  :root { color-scheme: light; font-family: system-ui, sans-serif; color: #18332c; background: #f4f7f5; }
  * { box-sizing: border-box; }
  body { margin: 0; }
  header { padding: 1.25rem max(1.25rem, calc((100% - 920px) / 2)); background: #124c3b; color: white; }
  header a { color: white; }
  main { max-width: 760px; margin: 3rem auto; padding: 0 1.25rem; }
  .card { padding: clamp(1.25rem, 4vw, 2.5rem); background: white; border: 1px solid #dce7e0; border-radius: 16px; box-shadow: 0 8px 28px #18332c0c; }
  h1 { margin-top: 0; font-size: clamp(1.7rem, 5vw, 2.35rem); }
  p, small { line-height: 1.6; }
  .intro, .hint { color: #52665f; }
  form { display: grid; gap: 1.15rem; margin-top: 1.75rem; }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
  label { display: grid; gap: .45rem; font-weight: 650; }
  input { width: 100%; min-height: 2.8rem; padding: .65rem .75rem; border: 1px solid #9aada4; border-radius: 8px; font: inherit; }
  input:focus { outline: 3px solid #b9dfce; border-color: #17634c; }
  input[type=file] { height: auto; background: #fbfdfb; }
  button { justify-self: start; min-height: 3rem; padding: .7rem 1.2rem; border: 0; border-radius: 8px; background: #17634c; color: white; font: inherit; font-weight: 700; cursor: pointer; }
  button:hover { background: #104b39; }
  .notice { padding: 1rem; border-left: 4px solid #17634c; background: #eef7f1; }
  .error { border-color: #a32828; background: #fff1f0; }
  table { width: 100%; border-collapse: collapse; text-align: left; }
  th, td { padding: .7rem; border-bottom: 1px solid #dce7e0; overflow-wrap: anywhere; }
  @media (max-width: 560px) { .grid { grid-template-columns: 1fr; } main { margin: 1.5rem auto; } }
</style>
"""


def page(title, content, status=200):
    document = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} · Portal de atestados</title>
  {PAGE_STYLE}
</head>
<body>
  <header><strong>Portal de atestados</strong></header>
  <main><section class="card">{content}</section></main>
</body>
</html>"""
    return status, document.encode("utf-8")


def upload_form(error=None):
    message = (
        f'<p class="notice error" role="alert">{html.escape(error)}</p>'
        if error
        else ""
    )
    content = f"""<h1>Envie seu atestado</h1>
<p class="intro">Preencha seus dados e anexe o documento para encaminhá-lo ao RH.</p>
{message}
<form action="/submit" method="post" enctype="multipart/form-data">
  <label>Nome completo
    <input name="employee_name" autocomplete="name" maxlength="120" required>
  </label>
  <label>E-mail corporativo
    <input name="employee_email" type="email" autocomplete="email" maxlength="254" required>
  </label>
  <div class="grid">
    <label>Início do afastamento
      <input name="absence_start" type="date" required>
    </label>
    <label>Fim do afastamento
      <input name="absence_end" type="date" required>
    </label>
  </div>
  <label>Atestado (PDF, JPG ou PNG; até 10 MB)
    <input name="certificate" type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required>
  </label>
  <p class="hint">Envie somente o documento necessário. Seus dados e o arquivo serão armazenados no servidor configurado pela empresa.</p>
  <button type="submit">Enviar atestado</button>
</form>"""
    return page("Envie seu atestado", content)


def parse_submission(content_type, body):
    message = message_from_bytes(
        b"Content-Type: "
        + content_type.encode("ascii", "strict")
        + b"\r\nMIME-Version: 1.0\r\n\r\n"
        + body
    )
    if not message.is_multipart():
        raise ValueError("Formato de envio inválido.")

    fields = {}
    uploaded_file = None
    for part in message.walk():
        if part.is_multipart():
            continue
        name = part.get_param("name", header="content-disposition")
        if name == "certificate" and part.get_filename():
            uploaded_file = (part.get_filename(), part.get_payload(decode=True) or b"")
        elif name in {"employee_name", "employee_email", "absence_start", "absence_end"}:
            fields[name] = (part.get_payload(decode=True) or b"").decode(
                part.get_content_charset() or "utf-8", errors="replace"
            ).strip()

    required = {"employee_name", "employee_email", "absence_start", "absence_end"}
    if not required.issubset(fields) or not all(fields[key] for key in required):
        raise ValueError("Preencha todos os campos.")
    if len(fields["employee_name"]) > 120 or len(fields["employee_email"]) > 254:
        raise ValueError("Confira o nome e o e-mail informados.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", fields["employee_email"]):
        raise ValueError("Informe um e-mail válido.")

    try:
        start = datetime.date.fromisoformat(fields["absence_start"])
        end = datetime.date.fromisoformat(fields["absence_end"])
    except ValueError as error:
        raise ValueError("Informe datas válidas.") from error
    if end < start:
        raise ValueError("A data final deve ser igual ou posterior à inicial.")

    if uploaded_file is None:
        raise ValueError("Anexe o atestado.")
    original_name, file_data = uploaded_file
    suffix = Path(original_name.replace("\\", "/")).suffix.lower()
    file_type = ALLOWED_FILES.get(suffix)
    if not file_data or len(file_data) > MAX_UPLOAD_BYTES:
        raise ValueError("O arquivo deve ter entre 1 byte e 10 MB.")
    if file_type is None or not file_type[1](file_data):
        raise ValueError("Use um arquivo PDF, JPG ou PNG válido.")

    fields["certificate_type"] = file_type[0]
    return fields, suffix, file_data


def save_submission(fields, suffix, file_data):
    DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    DATA_DIR.chmod(0o700)

    document_id = uuid.uuid4().hex
    filename = f"{document_id}{suffix}"
    document_path = DATA_DIR / filename
    descriptor = os.open(document_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as document:
            document.write(file_data)

        records_path = DATA_DIR / "submissions.json"
        records = []
        if records_path.exists():
            with records_path.open(encoding="utf-8") as records_file:
                records = json.load(records_file)
        records.append(
            {
                "id": document_id,
                "filename": filename,
                "employee_name": fields["employee_name"],
                "employee_email": fields["employee_email"],
                "absence_start": fields["absence_start"],
                "absence_end": fields["absence_end"],
                "certificate_type": fields["certificate_type"],
                "submitted_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
        )
        temporary_path = DATA_DIR / f".{uuid.uuid4().hex}.tmp"
        descriptor = os.open(
            temporary_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as records_file:
            json.dump(records, records_file, ensure_ascii=False)
        os.replace(temporary_path, records_path)
        records_path.chmod(0o600)
    except Exception:
        document_path.unlink(missing_ok=True)
        raise
    return document_id


class IntakeHandler(http.server.BaseHTTPRequestHandler):
    server_version = "CertificatePortal"

    def send_page(self, title, content, status=200):
        status, body = page(title, content, status)
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            status, body = upload_form()
            self._send_html(status, body)
        elif self.path == "/admin":
            if not self.authorize_hr():
                return
            self.show_submissions()
        elif self.path.startswith("/documents/"):
            if not self.authorize_hr():
                return
            self.send_document(unquote(self.path.removeprefix("/documents/")))
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/submit":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self.send_error(411)
            return
        if length <= 0 or length > MAX_REQUEST_BYTES:
            self.send_page("Envio inválido", '<h1>Envio inválido</h1><p>O tamanho máximo do arquivo é 10 MB.</p>', 413 if length > MAX_REQUEST_BYTES else 400)
            return
        try:
            fields, suffix, file_data = parse_submission(
                self.headers.get("Content-Type", ""), self.rfile.read(length)
            )
            save_submission(fields, suffix, file_data)
        except (ValueError, UnicodeError, binascii.Error) as error:
            self.send_page(
                "Confira os dados",
                f'<h1>Não foi possível enviar</h1><p class="notice error" role="alert">{html.escape(str(error))}</p><p><a href="/">Voltar ao formulário</a></p>',
                400,
            )
            return
        except (OSError, json.JSONDecodeError):
            self.send_page(
                "Erro no envio",
                '<h1>Não foi possível concluir o envio</h1><p>Tente novamente mais tarde ou entre em contato com o RH.</p>',
                500,
            )
            return
        self.send_page(
            "Atestado recebido",
            '<h1>Atestado recebido</h1><p class="notice" role="status">Seu documento foi encaminhado ao RH. Guarde esta confirmação para seus registros.</p>',
        )

    def _send_html(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authorize_hr(self):
        username = os.environ.get("HR_USERNAME")
        password = os.environ.get("HR_PASSWORD")
        if not username or not password:
            self.send_error(503, "Acesso do RH não configurado")
            return False
        authorization = self.headers.get("Authorization", "")
        try:
            scheme, encoded = authorization.split(" ", 1)
            credentials = base64.b64decode(encoded, validate=True).decode("utf-8")
            supplied_user, supplied_password = credentials.split(":", 1)
        except (ValueError, UnicodeError, binascii.Error):
            supplied_user, supplied_password = "", ""
            scheme = ""
        user_matches = secrets.compare_digest(supplied_user, username)
        password_matches = secrets.compare_digest(supplied_password, password)
        if scheme.lower() != "basic" or not user_matches or not password_matches:
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="Acesso do RH"')
            self.send_header("Content-Length", "0")
            self.end_headers()
            return False
        return True

    def show_submissions(self):
        records_path = DATA_DIR / "submissions.json"
        if records_path.exists():
            with records_path.open(encoding="utf-8") as records_file:
                records = json.load(records_file)
        else:
            records = []
        rows = "".join(
            "<tr>"
            f"<td>{html.escape(record['employee_name'])}</td>"
            f"<td>{html.escape(record['employee_email'])}</td>"
            f"<td>{html.escape(record['absence_start'])} – {html.escape(record['absence_end'])}</td>"
            f"<td><a href=\"/documents/{html.escape(record['id'], quote=True)}\">Baixar atestado</a></td>"
            "</tr>"
            for record in reversed(records)
        )
        if not rows:
            rows = '<tr><td colspan="4">Nenhum atestado recebido.</td></tr>'
        self.send_page(
            "Atestados recebidos",
            f'<h1>Atestados recebidos</h1><div class="card"><table><thead><tr><th>Funcionário</th><th>E-mail</th><th>Afastamento</th><th>Documento</th></tr></thead><tbody>{rows}</tbody></table></div>',
        )

    def send_document(self, document_id):
        if not re.fullmatch(r"[0-9a-f]{32}", document_id):
            self.send_error(404)
            return
        records_path = DATA_DIR / "submissions.json"
        if not records_path.exists():
            self.send_error(404)
            return
        with records_path.open(encoding="utf-8") as records_file:
            records = json.load(records_file)
        record = next((item for item in records if item["id"] == document_id), None)
        if record is None:
            self.send_error(404)
            return
        document_path = DATA_DIR / record["filename"]
        try:
            with document_path.open("rb") as document:
                contents = document.read(MAX_UPLOAD_BYTES + 1)
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", record.get("certificate_type", "application/octet-stream"))
        self.send_header("Content-Length", str(len(contents)))
        self.send_header("Content-Disposition", f'attachment; filename="atestado-{document_id}"')
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(contents)

    def log_message(self, format, *args):
        # Avoid writing employee details or request data to the console.
        return


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = http.server.HTTPServer((host, port), IntakeHandler)
    print(f"Portal disponível em http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
