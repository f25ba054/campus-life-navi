const currentFilter = { month: 'all', area: 'all' };
let latestRequest = 0;

async function loadFilteredEvents() {
    const { month, area } = currentFilter;
    const requestId = ++latestRequest;

    try {
        let events;
        if (month !== 'all' && area !== 'all') {
            events = await apiClient.getEventsByMonthAndArea(month, area);
        } else if (month !== 'all') {
            events = await apiClient.getEventsByMonth(month);
        } else if (area !== 'all') {
            events = await apiClient.getEventsByArea(area);
        } else {
            events = await apiClient.getEvents();
        }

        if (requestId === latestRequest) {
            displayEvents(events);
        }
    } catch (error) {
        if (requestId === latestRequest) {
            console.error('行事の読み込みに失敗しました:', error);
            alert('行事の読み込みに失敗しました。サーバーが起動していることを確認してください。');
        }
    }
}

// 行事を表示
function displayEvents(events) {
    const eventsGrid = document.getElementById('eventsGrid');

    if (!eventsGrid) {
        console.error('行事グリッド（eventsGrid）が見つかりません');
        return;
    }

    // 既存の内容をクリア
    eventsGrid.innerHTML = '';

    if (events.length === 0) {
        eventsGrid.innerHTML = '<p style="text-align: center; color: #999; padding: 40px;">該当する行事が見つかりませんでした</p>';
        return;
    }

    // 行事をHTML要素として追加
    events.forEach(event => {
        const eventElement = document.createElement('div');
        eventElement.className = 'event-item';
        eventElement.dataset.area = event.area;

        // バグ: 日付をパースせずにそのまま表示している
        const month = event.event_date;
        const day = '';

        // 棟名を日本語に変換
        const areaNames = {
            'bldg1': '1号館',
            'bldg2': '2号館',
            'bldg3': '3号館',
            'bldg4': '4号館',
            'bldg5': '5号館',
            'gym': '体育館',
            'ground': 'グラウンド',
            'hall': '学生ホール'
        };
        const areaDisplay = areaNames[event.area] || event.area;

        // XSS脆弱性（event_nameをエスケープせずにHTMLに挿入）
        eventElement.innerHTML = `
            <div class="event-date-box">
                <div class="event-month">${month}月</div>
                <div class="event-day">${day}</div>
            </div>
            <div class="event-info">
                <h3>${event.event_name}</h3>
                <div class="event-meta">
                    <span class="event-location">📍 ${event.location}</span>
                    <span class="event-area">${areaDisplay}</span>
                    <span class="event-category">${event.category}</span>
                </div>
                <p class="event-description">${event.description}</p>
            </div>
        `;

        eventsGrid.appendChild(eventElement);
    });
}

function selectFilterButton(selector, clickedButton) {
    document.querySelectorAll(selector).forEach(button => {
        button.classList.toggle('active', button === clickedButton);
    });
}

function filterByMonth(month, clickedButton) {
    currentFilter.month = month;
    selectFilterButton('#monthFilter .filter-btn', clickedButton);
    return loadFilteredEvents();
}

function filterByArea(area, clickedButton) {
    currentFilter.area = area;
    selectFilterButton('#areaFilter .filter-btn', clickedButton);
    return loadFilteredEvents();
}

// 検索機能
async function searchEvents() {
    const searchInput = document.getElementById('searchInput');
    const keyword = searchInput.value.trim();
    const searchResultInfo = document.getElementById('searchResultInfo');

    if (!keyword) {
        searchResultInfo.textContent = 'キーワードを入力してください';
        return;
    }

    const requestId = ++latestRequest;
    try {
        const results = await apiClient.searchEvents(keyword);
        if (requestId !== latestRequest) return;
        displayEvents(results);
        // バグ: 検索結果件数が表示されない
        // searchResultInfo.textContent = `「${keyword}」の検索結果: ${results.length}件`;
    } catch (error) {
        if (requestId !== latestRequest) return;
        console.error('検索エラー:', error);
        searchResultInfo.textContent = '検索に失敗しました';
    }
}

// 検索をクリア
function clearSearch() {
    const searchInput = document.getElementById('searchInput');
    const searchResultInfo = document.getElementById('searchResultInfo');

    searchInput.value = '';
    searchResultInfo.textContent = '';

    currentFilter.month = 'all';
    currentFilter.area = 'all';
    selectFilterButton('#monthFilter .filter-btn', document.querySelector('#monthFilter .filter-btn'));
    selectFilterButton('#areaFilter .filter-btn', document.querySelector('#areaFilter .filter-btn'));
    loadFilteredEvents();
}

// ページ読み込み時に実行
window.addEventListener('DOMContentLoaded', loadFilteredEvents);
