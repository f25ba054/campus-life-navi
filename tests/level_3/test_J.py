#!/usr/bin/env python3
"""Level 3-J の口コミと添付画像の削除を検証する。"""
from contextlib import closing
from io import BytesIO
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT_ROOT / 'app'), str(PROJECT_ROOT)]

from app import app
from config import Config
from database.init_db import init_database
from repositories.database import get_db


class ReviewDeletionTest(unittest.TestCase):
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
        self.client.post('/api/auth', json={'user_id': 1, 'password': 'test'})
        photo = PROJECT_ROOT / 'frontend/assets/images/reviews/sample-photo-1.png'
        response = self.client.post('/api/reviews', data={
            'user_id': 1,
            'spot_id': 1,
            'review_content': 'Photo review',
            'rating': 5,
            'photo': (BytesIO(photo.read_bytes()), 'photo.png'),
        }, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 201)
        self.review_url = f"/api/reviews/{response.json['review_id']}"
        self.photo_path = self.upload_dir / response.json['photo_filename']
        self.assertTrue(self.photo_path.is_file())

    def test_delete_removes_review_and_image(self):
        response = self.client.delete(self.review_url, json={'user_id': 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/api/reviews/1').json, [])
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_image_error_preserves_review_and_image(self):
        with patch('services.file_service.os.replace', side_effect=PermissionError):
            response = self.client.delete(self.review_url, json={'user_id': 1})
        self.assertFalse(response.json['success'])
        self.assertEqual(len(self.client.get('/api/reviews/1').json), 1)
        self.assertTrue(self.photo_path.is_file())

    def test_commit_error_restores_staged_image(self):
        class FailingCommit(sqlite3.Connection):
            def commit(self):
                raise sqlite3.OperationalError('commit failed')

        failing_connection = sqlite3.connect(self.db_path, factory=FailingCommit)
        with patch('repositories.review_repository.get_db', side_effect=[get_db(), failing_connection]):
            response = self.client.delete(self.review_url, json={'user_id': 1})
        self.assertFalse(response.json['success'])
        self.assertEqual(len(self.client.get('/api/reviews/1').json), 1)
        self.assertEqual(list(self.upload_dir.iterdir()), [self.photo_path])

    def test_missing_image_does_not_block_review_deletion(self):
        self.photo_path.unlink()
        response = self.client.delete(self.review_url, json={'user_id': 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/api/reviews/1').json, [])


if __name__ == '__main__':
    unittest.main()
