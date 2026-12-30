"""python3 -m unittest discover tests"""
import asyncio
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "whisper_cpp/rootfs/usr/lib/whisper_cpp"))
import filters  # noqa: E402
import models  # noqa: E402

PROMPT = "Deckenlampe, Radio, Musik, Küche."


def run(answers, language="de", prompt=PROMPT, only_german=True):
    """Feed prepared answers to the filters, return the text and the requests."""
    calls = []

    async def ask(**fields):
        calls.append(fields)
        answer = answers[len(calls) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer
    return asyncio.run(filters.recognize(ask, language, prompt, only_german)), calls


def german(text):
    return {"text": text, "language": "german"}


class Filters(unittest.TestCase):
    def test_command(self):
        text, calls = run([german(" Mach das Radio aus.")])
        self.assertEqual((text, len(calls)), ("Mach das Radio aus.", 1))

    def test_other_language_dropped(self):
        self.assertEqual(run([{"text": "I love you", "language": "english"}, {"text": "Ich liebe dich", "language_probabilities": {"en": 0.9, "de": 0.01}}])[0], "")

    def test_misdetected_german_kept(self):
        self.assertEqual(run([{"text": "Stop.", "language": "english"}, {"text": "Stopp.", "language_probabilities": {"en": 0.5, "de": 0.4}}])[0], "Stopp.")

    def test_failed_check_keeps_text(self):
        self.assertEqual(run([{"text": "Stop.", "language": "english"}, RuntimeError()])[0], "Stop.")
        self.assertEqual(run([german("Radio."), RuntimeError()])[0], "Radio.")

    def test_failed_recognition_is_an_error(self):
        with self.assertRaises(RuntimeError):
            run([RuntimeError()])

    def test_prompt_echo(self):
        self.assertEqual(run([german("Deckenlampe, Radio, Musik")])[0], "")
        self.assertEqual(run([german("Musik, Radio, Radio und Kü")])[0], "")
        self.assertEqual(run([german("Radio Küche Musik"), german("Radio Küche Musik")])[0], "Radio Küche Musik")
        self.assertEqual(run([german("Radio."), german("Danke.")])[0], "")
        self.assertEqual(run([german("Musik."), german("Musik ein.")])[0], "")
        self.assertEqual(run([german("Radio."), german("Radio.")])[0], "Radio.")

    def test_punctuation_only(self):
        self.assertEqual(run([german(",")])[0], "")

    def test_original_model_has_no_language_check(self):
        text, calls = run([{"text": " Turn on the light"}], "en", "", only_german=False)
        self.assertEqual((text, calls), ("Turn on the light", [{}]))


class Models(unittest.TestCase):
    def test_auto(self):
        self.assertEqual(models.model_name({"model": "auto", "language": "de"}), "tuned-medium-de")
        self.assertEqual(models.model_name({"model": "auto", "language": "fr"}), "original-small")
        with self.assertRaises(SystemExit):
            models.model_name({"model": "tuned-small-de", "language": "en"})

    def test_options_match_table(self):
        config = (Path(__file__).parents[1] / "whisper_cpp/config.yaml").read_text()
        listed = config.split("model: list(")[1].split(")")[0].split("|")
        self.assertEqual(set(listed), {"auto", "custom", *models.MODELS})

    def test_download(self):
        with tempfile.TemporaryDirectory() as folder:
            source, models.MODELS_DIR = Path(folder, "new.bin"), Path(folder, "models")
            source.write_bytes(b"model")
            model = models.Model(source.as_uri(), hashlib.sha256(b"model").hexdigest(), 0)
            models.MODELS_DIR.mkdir()
            old = models.MODELS_DIR / "old.bin"
            old.write_bytes(b"old")
            for broken in (model._replace(sha256="0"), model._replace(url=model.url + "x")):
                with self.assertRaises(SystemExit):
                    models.fetch(broken)
                self.assertEqual([file.name for file in models.MODELS_DIR.iterdir()], ["old.bin"])
            # A finished download that was not renamed yet
            (models.MODELS_DIR / "new.bin.part").write_bytes(b"model")
            self.assertEqual(models.fetch(model).read_bytes(), b"model")
            self.assertFalse(old.exists())
            source.unlink()
            self.assertTrue(models.fetch(model).exists())


if __name__ == "__main__":
    unittest.main()
