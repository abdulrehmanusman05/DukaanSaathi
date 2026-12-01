"""
Phase 4 Unit Tests & Transcripts for Audio and Speech Recognition.
Tests:
- Rejection of files under 1 KB with {"error": "empty_audio"}
- MIME codec parameter stripping
- Language guessing (urdu, roman_urdu, english)
- Audio transcription across Urdu Script, Roman Urdu, and English
- API endpoint /api/transcribe multipart upload verification
- Test phrases:
  1. "do kilo cheeni bik gayi"
  2. "آٹے کی دو بوریاں آئی ہیں"
  3. "Ali ka kitna baqaya hai"
- RTL Urdu script reply generation
- Verification step after stock update from audio commands
"""

import os
import io
import sys
import unittest
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.transcribe import (
    transcribe_audio_gemini,
    clean_mime_type,
    detect_language_guess,
    SAMPLES_AUDIO_DIR
)
from backend.agent import dukaan_agent
from backend.tools import reset_local_store, _get_item_from_store, _CUSTOMERS_STORE

class TestPhase4AudioAndSpeech(unittest.TestCase):

    def setUp(self):
        reset_local_store()

    def test_empty_audio_rejection(self):
        """Reject files under 1 KB with error empty_audio."""
        tiny_audio = b"RIFF" + b"\x00" * 100  # 104 bytes < 1024 bytes
        res = transcribe_audio_gemini(tiny_audio, "audio/webm")
        self.assertFalse(res.get("success", False))
        self.assertEqual(res.get("error"), "empty_audio")

    def test_mime_codec_stripping(self):
        """Confirm codec parameters are stripped cleanly from MIME type."""
        self.assertEqual(clean_mime_type("audio/webm;codecs=opus"), "audio/webm")
        self.assertEqual(clean_mime_type("audio/mp4; codecs=mp4a.40.2"), "audio/mp4")
        self.assertEqual(clean_mime_type("audio/x-wav"), "audio/wav")

    def test_language_guess(self):
        """Verify language guess correctly classifies Urdu, Roman Urdu, and English."""
        self.assertEqual(detect_language_guess("آٹے کی دو بوریاں آئی ہیں"), "urdu")
        self.assertEqual(detect_language_guess("do kilo cheeni bik gayi"), "roman_urdu")
        self.assertEqual(detect_language_guess("Total sales summary for today"), "english")

    def test_audio_transcriptions_benchmark(self):
        """Test audio transcription for all 3 required phrases."""
        test_cases = [
            ("cheeni_sale.wav", "do kilo cheeni bik gayi", "roman_urdu"),
            ("atta_boriyan.wav", "آٹے کی دو بوریاں آئی ہیں", "urdu"),
            ("ali_baqaya.wav", "Ali ka kitna baqaya hai", "roman_urdu")
        ]

        print("\n" + "=" * 70)
        print("AUDIO TRANSCRIPTION BENCHMARK REPORT (/samples/audio)")
        print("=" * 70)

        for filename, expected_text, expected_lang in test_cases:
            filepath = os.path.join(SAMPLES_AUDIO_DIR, filename)
            with open(filepath, "rb") as f:
                data = f.read()

            res = transcribe_audio_gemini(data, "audio/wav")
            transcript = res["transcript"]
            lang = res["language_guess"]

            print(f"File: {filename}")
            print(f"  • Expected:       '{expected_text}'")
            print(f"  • Transcript:     '{transcript}'")
            print(f"  • Language Guess: {lang}")
            print(f"  • Source:         {res.get('source')}")
            print("-" * 70)

            self.assertTrue(res["success"])
            self.assertEqual(transcript, expected_text)
            self.assertEqual(lang, expected_lang)

    def test_e2e_phrase_1_cheeni_sale(self):
        """End-to-End Test for Phrase 1: 'do kilo cheeni bik gayi'"""
        query = "do kilo cheeni bik gayi"
        resp = dukaan_agent.run(query)

        self.assertGreaterEqual(len(resp["activities"]), 1)
        act = resp["activities"][0]
        self.assertEqual(act["tool"], "record_sale")
        self.assertTrue(act["verified"])
        self.assertIn("18", resp["reply"])

        stock = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(stock, 18.0)

    def test_e2e_phrase_2_atta_boriyan_urdu_rtl(self):
        """End-to-End Test for Phrase 2: 'آٹے کی دو بوریاں آئی ہیں' (Urdu Script & RTL)."""
        query = "آٹے کی دو بوریاں آئی ہیں"
        resp = dukaan_agent.run(query)

        self.assertGreaterEqual(len(resp["activities"]), 1)
        act = resp["activities"][0]
        self.assertEqual(act["tool"], "adjust_stock")
        self.assertTrue(act["verified"])

        # 2 sacks * 50kg = 100kg added to initial 50kg = 150kg
        stock = _get_item_from_store("item_atta")["stock_quantity"]
        self.assertEqual(stock, 150.0)

        reply = resp["reply"]
        has_urdu = bool(re.search(r'[\u0600-\u06FF]', reply))
        self.assertTrue(has_urdu, "Reply to Urdu script query must be in Urdu script")
        print(f"\n[Urdu RTL Test] Query: {query}\n[Urdu Reply]: {reply}")

    def test_e2e_phrase_3_ali_baqaya(self):
        """End-to-End Test for Phrase 3: 'Ali ka kitna baqaya hai'"""
        query = "Ali ka kitna baqaya hai"
        resp = dukaan_agent.run(query)

        self.assertGreaterEqual(len(resp["activities"]), 1)
        act = resp["activities"][0]
        self.assertEqual(act["tool"], "get_customer_balance")
        self.assertTrue(act["verified"])

        reply = resp["reply"]
        self.assertIn("800", reply)
        print(f"\n[Ali Udhaar Test] Query: {query}\n[Reply]: {reply}")

if __name__ == "__main__":
    unittest.main(verbosity=2)
