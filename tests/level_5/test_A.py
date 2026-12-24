#!/usr/bin/env python3
"""Level 5-A の画像付き口コミ投稿の整合性を確認する。"""
from contextlib import closing
from io import BytesIO
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from werkzeug.datastructures import FileStorage

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT_ROOT / 'app'), str(PROJECT_ROOT)]

from app import app
from config import Config
from database.init_db import init_database


class ReviewPhotoTest(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(TemporaryDirectory())
        self.db_path = Path(temp) / 'test.db'
        self.upload_dir = Path(temp) / 'reviews'
        self.enterContext(patch.dict(os.environ, {'DB_PATH': str(self.db_path)}))
        self.enterContext(patch.object(Config, 'UPLOAD_FOLDER', self.upload_dir))
        init_database()
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT INTO users (name, password) VALUES ('Test User', 'test')")
            db.execute("INSERT INTO campus_spots (spot_name) VALUES ('Test Spot')")
        self.client = app.test_client()

    def post_review(self, rating=4, with_photo=True):
        fields = {'user_id': 1, 'spot_id': 1, 'review_content': 'Test review', 'rating': rating}
        if with_photo:
            photo = PROJECT_ROOT / 'frontend/assets/images/reviews/sample-photo-1.png'
            fields['photo'] = (BytesIO(photo.read_bytes()), 'photo.png')
        return self.client.post('/api/reviews', data=fields, content_type='multipart/form-data')

    def review_photos(self):
        with closing(sqlite3.connect(self.db_path)) as db:
            return db.execute('SELECT photo_filename FROM reviews').fetchall()

    def test_partial_upload_failure_removes_file_and_skips_review(self):
        def fail_during_save(_file, output):
            output.write(b'partial')
            raise OSError('write failed')

        with patch.object(FileStorage, 'save', fail_during_save):
            self.assertEqual(self.post_review().status_code, 400)
        self.assertEqual(self.review_photos(), [])
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_database_failure_removes_uploaded_photo(self):
        self.assertEqual(self.post_review(rating=6).status_code, 400)
        self.assertEqual(self.review_photos(), [])
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_success_keeps_review_and_photo(self):
        response = self.post_review()
        self.assertEqual(response.status_code, 201)
        filename = response.json['photo_filename']
        self.assertEqual(self.review_photos(), [(filename,)])
        self.assertTrue((self.upload_dir / filename).is_file())

    def test_review_without_photo(self):
        response = self.post_review(with_photo=False)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.review_photos(), [(None,)])
        self.assertFalse(self.upload_dir.exists())


if __name__ == '__main__':
    unittest.main()
