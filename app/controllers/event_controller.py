"""
行事に関するエンドポイント
"""
from flask import Blueprint, current_app, jsonify, request
from services.event_service import EventService

event_bp = Blueprint('event', __name__)
event_service = EventService()

@event_bp.route('/events', methods=['GET'])
def get_events():
    """行事一覧を取得（フィルター対応）"""
    month = request.args.get('month')
    area = request.args.get('area')

    try:
        if month:
            events = event_service.get_events_by_month(month)
        elif area:
            events = event_service.get_events_by_area(area)
        else:
            events = event_service.get_all_events()
    except Exception:
        current_app.logger.exception('行事の取得に失敗しました')
        return jsonify({'error': '行事の取得に失敗しました'}), 500

    return jsonify(events)

@event_bp.route('/events/search', methods=['GET'])
def search_events():
    """行事を検索"""
    keyword = request.args.get('q', '')
    if not keyword:
        return jsonify({'error': 'キーワードが指定されていません'}), 400

    try:
        events = event_service.search_events(keyword)
    except Exception:
        current_app.logger.exception('行事の検索に失敗しました')
        return jsonify({'error': '行事の検索に失敗しました'}), 500

    return jsonify(events)
