# domain/qr_request.py
"""Создание анонимной заявки через гостевой виджет QR-ссылки."""

import requests

WIDGET_ID = "174487096090374706"

TOPICS = {
    1: {
        "text": "Неполадка с проектором/ТВ",
        "type_key": "auditorium_type_1",
        "group": "173822703391995789",
        "service_lvl_1": "174291345197423243",
        "service_lvl_2": "173979049797789044",
        "service_lvl_3": "174288905598715512",
    },
    2: {
        "text": "Неполадка с ИТ-оборудованием",
        "type_key": "auditorium_type_2",
        "group": "173822703391995789",
        "service_lvl_1": "174291345197423243",
        "service_lvl_2": "173979049797789044",
        "service_lvl_3": "174288905598715512",
    },
    3: {
        "text": "Неполадка с учётной записью",
        "type_key": "auditorium_type_3",
        "group": "173822703391995789",
        "service_lvl_1": "174291345197423243",
        "service_lvl_2": "173979049797789044",
        "service_lvl_3": "174288905598715512",
    },
    4: {
        "text": "Неполадка с сетью интернет/Wi-Fi",
        "type_key": "auditorium_type_4",
        "group": "173822703391995789",
        "service_lvl_1": "174291345197423243",
        "service_lvl_2": "173979049797789044",
        "service_lvl_3": "174288905598715512",
    },
    5: {
        "text": "Прочее",
        "type_key": "auditorium_type_5",
        "group": "173822703391995789",
        "service_lvl_1": "174291345197423243",
        "service_lvl_2": "173979049797789044",
        "service_lvl_3": "174288906897212663",
    },
}


def fetch_guest_cookies(base_url, record_id, timeout=15):
    """GET страницы QR — получает Set-Cookie (auth, SERVERID)."""
    url = f"{base_url}/guest/request_qr?record_id={record_id}"
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True)
        return r.cookies.get_dict()
    except requests.exceptions.RequestException:
        return {}


def create_request(base_url, record_id, topic_index, cookies, timeout=30):
    """POST к виджету с action=create. Возвращает requestNumber."""
    topic = TOPICS.get(topic_index)
    if not topic:
        raise RuntimeError(f"Неизвестная тема: {topic_index}")

    payload = {
        "action": "create",
        "text": topic["text"],
        "isShowAdditionalInformation": True,
        "isCreateDescription": False,
        "record_id": record_id,
        "result": {"count": 1, "isAdditionalInformation": True},
        "formActions": {
            "type": {
                topic["type_key"]: {
                    "group": topic["group"],
                    "service_lvl_1": topic["service_lvl_1"],
                    "service_lvl_2": topic["service_lvl_2"],
                    "service_lvl_3": topic["service_lvl_3"],
                }
            }
        },
        "attributes": {},
        "isShow": False,
        "isDisabled": False,
    }
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "Origin": base_url,
        "Referer": f"{base_url}/guest/request_qr?record_id={record_id}",
    }
    url = f"{base_url}/v1/widget/run-server-script/{WIDGET_ID}"
    r = requests.post(url, json=payload, headers=headers, cookies=cookies, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    request_number = data.get("data", {}).get("data", {}).get("requestNumber")
    if not request_number:
        raise RuntimeError(f"Виджет не вернул requestNumber: {data}")
    return request_number


def create_anonymous(base_url, record_id, topic_index):
    """
    Полный цикл: cookies → create → requestNumber.
    Ничего не переназначает. Возвращает {'number': ...}.
    """
    cookies = fetch_guest_cookies(base_url, record_id)
    number = create_request(base_url, record_id, topic_index, cookies)
    return {"number": number}