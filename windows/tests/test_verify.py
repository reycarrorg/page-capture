"""Synthetic tests for the CLI's result, output preservation and OCR capability."""
from contextlib import ExitStack, closing
import json
import os
from pathlib import Path
import sys
import tempfile
import tkinter
from tkinter import ttk
import unittest
from unittest.mock import Mock, patch

from PIL import ImageTk
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main as cli
from pagecapture import core, ocr


def recognizer_for(language, label, requested):
    class Recognizer:
        def __init__(self, engine_language):
            requested.append(engine_language)
            self.language = language

        def recognize(self, _image):
            words = [{"text": label, "x": 80, "y": 150, "width": 350, "height": 60}]
            return {"text": label, "lines": [{"text": label, "words": words}]}

    return Recognizer


class VerificationTests(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory(prefix="pc"))
        self.destination = Path(scratch).resolve()
        self.marker = self.destination / "verification.json"
        self.output = self.destination / "windows-page-capture-sample.pdf"
        window = Mock()
        window.state.return_value = "withdrawn"
        window.tk.call.return_value = "test"
        photo = Mock()
        photo.width.return_value = 12
        style = Mock()
        style.theme_use.return_value = "test"
        stubs = self.enterContext(ExitStack())
        stubs.enter_context(patch.object(tkinter, "Tk", return_value=window))
        stubs.enter_context(patch.object(ttk, "Style", return_value=style))
        stubs.enter_context(patch.object(ttk, "Label"))
        stubs.enter_context(patch.object(ImageTk, "PhotoImage", return_value=photo))

    def read_receipt(self):
        return json.loads(self.marker.read_text(encoding="utf-8"))

    def verify_image_only(self):
        with patch.object(ocr, "_bindings", side_effect=ImportError("Synthetic missing optional bindings")):
            result = cli.verify(self.destination)
        self.assertEqual(result, self.read_receipt())
        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["passed"])
        self.assertFalse(result["ocr_capability"]["available"])
        self.assertIsNone(result["ocr_language"])
        self.assertEqual(result["export"]["searchable_pages"], 0)
        self.assertEqual([page.extract_text() for page in PdfReader(self.output).pages], ["", "", ""])
        return result

    def test_engines_use_english_when_installed_or_the_available_profile(self):
        cases = (
            (["fr-FR", "en-US"], "en-US", "CANARY42", "en-US"),
            (["fr-FR"], "fr-FR", "424242", None),
        )
        for installed, language, label, expected_request in cases:
            with self.subTest(language=language):
                requested = []
                capability = {"available": True, "languages": installed, "reason": ""}
                with patch.object(core, "ocr_available", return_value=capability), \
                     patch.object(ocr, "_Recognizer", recognizer_for(language, label, requested)):
                    result = cli.verify(self.destination)
                self.assertEqual(result, self.read_receipt())
                self.assertEqual(requested, [expected_request])
                self.assertEqual(result["ocr_language"], language)
                self.assertEqual(result["export"]["searchable_pages"], 3)
                self.assertTrue(all(label in page.extract_text() for page in PdfReader(self.output).pages))

    def test_locked_output_preserves_existing_pdf_and_publishes_one_atomic_result_per_run(self):
        prior_input = self.destination / "sample-page-1.png"
        prior_input.write_bytes(b"unrelated prior input")
        prior_error = self.destination / "verification-error.json"
        prior_error.write_bytes(b'{"passed":false,"error":"historical"}')
        first = self.verify_image_only()
        previous = self.output.read_bytes()
        transitions = []
        replace = os.replace

        def track_and_fail(source, target):
            if target == self.marker:
                before = self.read_receipt()
                after = json.loads(Path(source).read_text(encoding="utf-8"))
                transitions.append((before, after))
            if target == self.output:
                raise PermissionError("Synthetic locked PDF")
            replace(source, target)

        with patch.object(ocr, "_bindings", side_effect=ImportError("Synthetic missing optional bindings")), \
             patch.object(os, "replace", side_effect=track_and_fail):
            with self.assertRaisesRegex(PermissionError, "locked PDF"):
                cli.verify(self.destination)
        failed = self.read_receipt()
        self.assertEqual(failed["status"], "failed")
        self.assertFalse(failed["passed"])
        self.assertEqual(failed["error_type"], "PermissionError")
        self.assertEqual([after["status"] for _, after in transitions], ["running", "failed"])
        self.assertEqual(transitions[0][0], first)
        self.assertEqual(transitions[1][0], transitions[0][1])
        self.assertEqual(transitions[0][1]["run_id"], failed["run_id"])
        self.assertNotEqual(first["run_id"], failed["run_id"])
        self.assertEqual(self.output.read_bytes(), previous)
        self.assertFalse(list(self.destination.glob(".pc-verify-*")))

        retry = self.verify_image_only()
        self.assertNotIn("error", retry)
        self.assertNotEqual(retry["run_id"], failed["run_id"])
        self.assertNotEqual(retry["source_directory"], first["source_directory"])
        self.assertTrue((Path(first["source_directory"]) / "sample-page-1.png").is_file())
        self.assertEqual(prior_input.read_bytes(), b"unrelated prior input")
        self.assertEqual(prior_error.read_bytes(), b'{"passed":false,"error":"historical"}')

    def test_invalid_ocr_text_never_replaces_the_previously_verified_pdf(self):
        first = self.verify_image_only()
        previous = self.output.read_bytes()
        requested = []
        with patch.object(core, "ocr_available", return_value={"available": True, "languages": ["fr-FR"]}), \
             patch.object(ocr, "_Recognizer", recognizer_for("fr-FR", "not the check digits", requested)):
            with self.assertRaisesRegex(ValueError, "missing the expected verification text"):
                cli.verify(self.destination)
        self.assertEqual(self.output.read_bytes(), previous)
        self.assertEqual(self.read_receipt()["status"], "failed")
        self.assertNotEqual(first["run_id"], self.read_receipt()["run_id"])
        self.assertFalse(list(self.destination.glob(".pc-verify-*")))

    def test_interrupted_run_is_correlated_and_a_second_writer_cannot_replace_its_receipt(self):
        first = self.verify_image_only()
        previous = self.output.read_bytes()
        with patch.object(cli, "_verify_sample", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                cli.verify(self.destination)
        running = self.read_receipt()
        self.assertEqual(running["status"], "running")
        self.assertFalse(running["passed"])
        self.assertNotEqual(running["run_id"], first["run_id"])
        self.assertEqual(self.output.read_bytes(), previous)
        state = self.destination / ".pagecapture-verification"
        with closing(core._ProjectLock(state)):
            with self.assertRaises(core.ProjectLockedError):
                cli.verify(self.destination)
        self.assertEqual(self.read_receipt(), running)
        self.assertEqual(self.output.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
