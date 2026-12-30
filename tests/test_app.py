import base64
import http.client
import json
import os
import tempfile
import threading
import unittest
from unittest.mock import patch

import app


class IntakeAppTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_directory = patch.object(
            app, "DATA_DIR", app.Path(self.temporary_directory.name)
        )
        self.data_directory.start()
        self.server = app.http.server.HTTPServer(
            ("127.0.0.1", 0), app.IntakeHandler
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port
        )

    def tearDown(self):
        self.connection.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.data_directory.stop()
        self.temporary_directory.cleanup()

    def multipart_body(self, file_data=b"%PDF-1.7\ncertificate"):
        boundary = "intake-test-boundary"
        fields = {
            "employee_name": "Ana Silva",
            "employee_email": "ana@example.com",
            "absence_start": "2026-12-01",
            "absence_end": "2026-12-02",
        }
        chunks = []
        for name, value in fields.items():
            chunks.extend(
                [
                    f"--{boundary}\r\n".encode(),
                    f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
                    value.encode(),
                    b"\r\n",
                ]
            )
        chunks.extend(
            [
                f"--{boundary}\r\n".encode(),
                b'Content-Disposition: form-data; name="certificate"; filename="medical.pdf"\r\n',
                b"Content-Type: application/pdf\r\n\r\n",
                file_data,
                b"\r\n",
                f"--{boundary}--\r\n".encode(),
            ]
        )
        return boundary, b"".join(chunks)

    def post_upload(self, file_data=b"%PDF-1.7\ncertificate"):
        boundary, body = self.multipart_body(file_data)
        self.connection.request(
            "POST",
            "/submit",
            body,
            {"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        return self.connection.getresponse()

    def test_upload_is_saved_and_confirmation_is_shown(self):
        response = self.post_upload()
        self.assertEqual(response.status, 200)
        self.assertIn(b"Atestado recebido", response.read())
        records = json.loads((app.DATA_DIR / "submissions.json").read_text())
        self.assertEqual(records[0]["employee_name"], "Ana Silva")
        self.assertEqual(records[0]["employee_email"], "ana@example.com")
        self.assertEqual((app.DATA_DIR / records[0]["filename"]).read_bytes(), b"%PDF-1.7\ncertificate")

    def test_rejects_file_with_invalid_content(self):
        response = self.post_upload(b"not a PDF")
        self.assertEqual(response.status, 400)
        self.assertIn(b"PDF, JPG ou PNG v", response.read())
        self.assertFalse((app.DATA_DIR / "submissions.json").exists())

    def test_rejects_end_date_before_start_date(self):
        boundary, body = self.multipart_body()
        body = body.replace(b"2026-12-02", b"2026-11-30")
        with self.assertRaisesRegex(ValueError, "data final"):
            app.parse_submission(
                f"multipart/form-data; boundary={boundary}", body
            )

    def test_hr_listing_requires_authentication(self):
        with patch.dict(os.environ, {"HR_USERNAME": "hr", "HR_PASSWORD": "secret"}):
            self.connection.request("GET", "/admin")
            response = self.connection.getresponse()
            response.read()
        self.assertEqual(response.status, 401)

    def test_document_download_requires_hr_authentication(self):
        response = self.post_upload()
        response.read()
        record = json.loads((app.DATA_DIR / "submissions.json").read_text())[0]
        with patch.dict(os.environ, {"HR_USERNAME": "hr", "HR_PASSWORD": "secret"}):
            self.connection.request("GET", f"/documents/{record['id']}")
            response = self.connection.getresponse()
            response.read()
        self.assertEqual(response.status, 401)

    def test_hr_listing_accepts_configured_credentials(self):
        token = base64.b64encode(b"hr:secret").decode()
        with patch.dict(os.environ, {"HR_USERNAME": "hr", "HR_PASSWORD": "secret"}):
            self.connection.request("GET", "/admin", headers={"Authorization": f"Basic {token}"})
            response = self.connection.getresponse()
            body = response.read()
        self.assertEqual(response.status, 200)
        self.assertIn(b"Nenhum atestado", body)


if __name__ == "__main__":
    unittest.main()
