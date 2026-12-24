"""
ファイルアップロード処理
"""
from contextlib import contextmanager
import os
from uuid import uuid4

from config import Config

class FileService:
    """ファイルアップロードに関するビジネスロジック"""

    def validate_image(self, file):
        """画像ファイルのバリデーション"""
        if not file or not file.filename:
            return None

        # ファイル拡張子偽装対策不足
        # ファイル名の拡張子だけチェックしている（.phpを.jpgにリネームすれば通過する）
        # 本来はMIMEタイプやマジックナンバー（ファイルの先頭バイト）で実際のファイル種別を確認すべき
        # ファイル形式チェック
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in Config.ALLOWED_EXTENSIONS:
            return 'jpg, jpeg, png, gifのみ対応しています'

        # ファイルサイズチェック
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)

        if file_size > Config.MAX_CONTENT_LENGTH:
            return '画像ファイルは5MB以下にしてください'

        return None

    def save_review_photo(self, file, review_id):
        """口コミ写真を保存"""
        file_ext = os.path.splitext(file.filename)[1].lower()
        filename = f'review_{review_id}{file_ext}'

        # 保存先ディレクトリの確認（存在しなければ作成）
        upload_dir = Config.UPLOAD_FOLDER
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir, exist_ok=True)

        # ファイル保存
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)

        return filename

    @contextmanager
    def stage_review_photo_deletion(self, filename):
        """口コミ削除が確定するまで写真を退避する。"""
        if not filename:
            yield
            return
        if filename != os.path.basename(filename) or filename in {'.', '..'}:
            raise ValueError('口コミ写真のファイル名が不正です')

        source = os.path.join(Config.UPLOAD_FOLDER, filename)
        staged_name = f'.review-delete-{uuid4().hex}'
        staged = os.path.join(Config.UPLOAD_FOLDER, staged_name)

        try:
            os.replace(source, staged)
        except FileNotFoundError:
            # すでに画像がない口コミはそのまま削除できる。
            yield
            return

        try:
            yield
        except Exception:
            os.replace(staged, source)
            raise
        else:
            self.delete_review_photo(staged_name)

    def delete_review_photo(self, filename):
        """口コミ写真を削除"""
        if not filename:
            return True

        file_path = os.path.join(Config.UPLOAD_FOLDER, filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                return True
            except Exception as e:
                print(f"ファイル削除エラー: {e}")
                return False

        return True
