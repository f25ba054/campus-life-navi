"""
ファイルアップロード処理
"""
import os
from tempfile import NamedTemporaryFile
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

    def save_review_photo(self, file):
        """口コミ写真を保存"""
        file_ext = os.path.splitext(file.filename)[1].lower()
        filename = f'review_{uuid4().hex}{file_ext}'
        upload_dir = Config.UPLOAD_FOLDER
        os.makedirs(upload_dir, exist_ok=True)

        temp_path = None
        try:
            with NamedTemporaryFile(dir=upload_dir, prefix='review_', delete=False) as temp_file:
                temp_path = temp_file.name
                file.save(temp_file)
            os.replace(temp_path, os.path.join(upload_dir, filename))
        except Exception:
            if temp_path is not None:
                self.delete_review_photo(os.path.basename(temp_path))
            raise

        return filename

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
