import json
from csv import DictReader
from io import StringIO
from urllib.parse import urlencode

import pytest
from pytest_httpserver import HTTPServer
from requests.exceptions import HTTPError

from _incydr_cli import render as render_module
from _incydr_cli.cmds import instructor as instructor_cmd
from _incydr_cli.main import incydr
from _incydr_sdk.enums import SortDirection
from _incydr_sdk.enums.instructor import LessonCategory
from _incydr_sdk.enums.instructor import LessonMutablePath
from _incydr_sdk.enums.instructor import LessonNotificationStatus
from _incydr_sdk.enums.instructor import MessagingMethod
from _incydr_sdk.enums.instructor import NotificationSortField
from _incydr_sdk.enums.instructor import OriginatingMethod
from _incydr_sdk.enums.instructor import ViewState
from _incydr_sdk.instructor.models import InstructorLesson
from _incydr_sdk.instructor.models import LessonNotificationDetails
from _incydr_sdk.instructor.models import LessonNotificationsPage
from incydr import Client

TEST_LESSON_ID = "lesson-1"

TEST_LESSON_PAYLOAD = {
    "name": "Phishing awareness",
    "description": "How to spot phishing attempts.",
    "category": "Situational",
    "videoUrl": "https://example.com/video.mp4",
    "thumbnailUrl": "https://example.com/thumb.png",
    "emailSubject": "Please watch this lesson",
    "emailMessage": "Take 5 minutes to review.",
    "id": TEST_LESSON_ID,
    "customizedPaths": ["VideoUrl"],
    "lastModifiedAt": "2019-08-24T14:15:22Z",
    "lastModifiedBy": "admin@example.com",
    "createdAt": "2019-08-24T14:15:22Z",
    "createdBy": "admin@example.com",
    "eligibleForTracking": True,
}

TEST_NOTIFICATION_1 = {
    "notificationId": "notif-1",
    "actorId": "actor-1",
    "actorName": "user1@example.com",
    "timeOfNotification": "2019-08-24T14:15:22Z",
    "originatingMethod": "Manual",
    "sentVia": "Email",
    "notificationStatus": "ManualResponse",
    "notificationStatusDetails": "Delivered",
    "respondingActor": "analyst@example.com",
    "respondingActorId": "actor-analyst",
    "originatingEventId": "evt-1",
    "sentFrom": "noreply@example.com",
    "viewInfo": {
        "videoUrl": "https://example.com/video.mp4",
        "thumbnailUrl": "https://example.com/thumb.png",
        "lessonId": TEST_LESSON_ID,
        "lessonTitle": "Phishing awareness",
        "lessonCategory": "Situational",
        "expires": 1700000000,
        "viewState": "Unwatched",
        "watchedTime": 0,
    },
}

TEST_NOTIFICATION_2 = {
    "notificationId": "notif-2",
    "actorId": "actor-2",
    "actorName": "user2@example.com",
    "timeOfNotification": "2019-08-25T10:00:00Z",
    "originatingMethod": "AutomatedViaAlerting",
    "sentVia": "Slack",
    "notificationStatus": "Sent",
    "notificationStatusDetails": None,
    "respondingActor": "system",
    "respondingActorId": "actor-system",
    "originatingEventId": "evt-2",
    "sentFrom": "bot@example.com",
    "viewInfo": None,
}

TEST_NOTIFICATIONS_RESPONSE = {
    "notifications": [TEST_NOTIFICATION_1],
    "totalNotifications": 1,
}


def test_get_lesson_returns_expected_data(httpserver_auth: HTTPServer):
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_json(TEST_LESSON_PAYLOAD)

    client = Client()
    lesson = client.instructor.v1.get_lesson(TEST_LESSON_ID)
    httpserver_auth.check()
    assert isinstance(lesson, InstructorLesson)
    assert lesson.id == TEST_LESSON_ID
    assert lesson.category == LessonCategory.SITUATIONAL
    assert lesson.customized_paths == [LessonMutablePath.VIDEO_URL]
    assert lesson.eligible_for_tracking is True
    assert lesson.json() == json.dumps(TEST_LESSON_PAYLOAD, separators=(",", ":"))


def test_get_lesson_when_optional_fields_missing_uses_defaults(
    httpserver_auth: HTTPServer,
):
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_json({"id": TEST_LESSON_ID, "eligibleForTracking": False})

    client = Client()
    lesson = client.instructor.v1.get_lesson(TEST_LESSON_ID)
    httpserver_auth.check()
    assert isinstance(lesson, InstructorLesson)
    assert lesson.id == TEST_LESSON_ID
    assert lesson.eligible_for_tracking is False
    assert lesson.customized_paths == []
    assert lesson.name is None
    assert lesson.category is None
    assert lesson.last_modified_at is None
    assert lesson.created_at is None


def test_get_lesson_when_not_found_raises_http_error(httpserver_auth: HTTPServer):
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_data(status=404)

    client = Client()
    with pytest.raises(HTTPError):
        client.instructor.v1.get_lesson(TEST_LESSON_ID)
    httpserver_auth.check()


def test_get_page_when_default_params_returns_expected_data(
    httpserver_auth: HTTPServer,
):
    query = urlencode({"page": 1, "page_size": 100})
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET", query_string=query
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    client = Client()
    page = client.instructor.v1.get_page()
    httpserver_auth.check()
    assert isinstance(page, LessonNotificationsPage)
    assert page.total_notifications == 1
    assert len(page.notifications) == 1
    notification = page.notifications[0]
    assert isinstance(notification, LessonNotificationDetails)
    assert notification.originating_method == OriginatingMethod.MANUAL
    assert notification.sent_via == MessagingMethod.EMAIL
    assert notification.notification_status == LessonNotificationStatus.MANUAL_RESPONSE
    assert notification.view_info.view_state == ViewState.UNWATCHED


def test_get_page_handles_optional_null_fields(httpserver_auth: HTTPServer):
    notification_with_nulls = {**TEST_NOTIFICATION_2, "actorId": None}
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode({"page": 1, "page_size": 100}),
    ).respond_with_json(
        {"notifications": [notification_with_nulls], "totalNotifications": 1}
    )

    client = Client()
    page = client.instructor.v1.get_page()
    httpserver_auth.check()
    notification = page.notifications[0]
    assert notification.actor_id is None
    assert notification.notification_status_details is None
    assert notification.view_info is None


def test_get_page_with_filters_sends_expected_query_params(
    httpserver_auth: HTTPServer,
):
    query = urlencode(
        [
            ("actor_id", "actor-1"),
            ("lesson_id", TEST_LESSON_ID),
            ("lesson_category", LessonCategory.SITUATIONAL.value),
            ("lesson_category", LessonCategory.CUSTOM.value),
            ("state", ViewState.UNWATCHED.value),
            ("state", ViewState.WATCHED.value),
            ("expires_before", 2000),
            ("expires_on_or_after", 1000),
            ("sent_before", 1500),
            ("sent_on_or_after", 500),
            ("order_by", NotificationSortField.SENT_TIME.value),
            ("sort_direction", "ASC"),
            ("page", 2),
            ("page_size", 25),
        ]
    )
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET", query_string=query
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    client = Client()
    page = client.instructor.v1.get_page(
        actor_id="actor-1",
        lesson_id=TEST_LESSON_ID,
        lesson_category=[LessonCategory.SITUATIONAL, LessonCategory.CUSTOM],
        state=[ViewState.UNWATCHED, ViewState.WATCHED],
        expires_before=2000,
        expires_on_or_after=1000,
        sent_before=1500,
        sent_on_or_after=500,
        order_by=NotificationSortField.SENT_TIME,
        sort_direction=SortDirection.ASC,
        page_num=2,
        page_size=25,
    )
    httpserver_auth.check()
    assert page.total_notifications == 1


@pytest.mark.parametrize(
    "sort_direction,expected",
    [("asc", "ASC"), ("Desc", "DESC"), (SortDirection.DESC, "DESC")],
)
def test_get_page_wraps_single_filter_values_and_normalizes_sort_direction(
    httpserver_auth: HTTPServer, sort_direction, expected
):
    query = urlencode(
        [
            ("lesson_category", LessonCategory.SITUATIONAL.value),
            ("state", ViewState.WATCHED.value),
            ("sort_direction", expected),
            ("page", 1),
            ("page_size", 100),
        ]
    )
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET", query_string=query
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    client = Client()
    page = client.instructor.v1.get_page(
        lesson_category=LessonCategory.SITUATIONAL,
        state="Watched",
        sort_direction=sort_direction,
    )
    httpserver_auth.check()
    assert page.total_notifications == 1


def test_get_page_preserves_zero_timestamp_filters(httpserver_auth: HTTPServer):
    query = urlencode(
        [
            ("expires_before", 0),
            ("expires_on_or_after", 0),
            ("sent_before", 0),
            ("sent_on_or_after", 0),
            ("page", 1),
            ("page_size", 100),
        ]
    )
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET", query_string=query
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    client = Client()
    page = client.instructor.v1.get_page(
        expires_before=0,
        expires_on_or_after=0,
        sent_before=0,
        sent_on_or_after=0,
    )
    httpserver_auth.check()
    assert page.total_notifications == 1


def test_iter_all_paginates_until_total_reached(httpserver_auth: HTTPServer):
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode({"page": 1, "page_size": 1}),
    ).respond_with_json(
        {"notifications": [TEST_NOTIFICATION_1], "totalNotifications": 2}
    )
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode({"page": 2, "page_size": 1}),
    ).respond_with_json(
        {"notifications": [TEST_NOTIFICATION_2], "totalNotifications": 2}
    )

    client = Client()
    results = list(client.instructor.v1.iter_all(page_size=1))
    httpserver_auth.check()
    assert [n.notification_id for n in results] == ["notif-1", "notif-2"]


def test_iter_all_when_empty_stops_after_first_page(httpserver_auth: HTTPServer):
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode({"page": 1, "page_size": 100}),
    ).respond_with_json({"notifications": [], "totalNotifications": 0})

    client = Client()
    results = list(client.instructor.v1.iter_all())
    httpserver_auth.check()
    assert results == []


def test_iter_all_stops_on_short_page_before_total_reached(httpserver_auth: HTTPServer):
    # Guards against looping indefinitely if the API reports more items than it returns.
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode({"page": 1, "page_size": 2}),
    ).respond_with_json(
        {"notifications": [TEST_NOTIFICATION_1], "totalNotifications": 5}
    )

    client = Client()
    results = list(client.instructor.v1.iter_all(page_size=2))
    httpserver_auth.check()
    assert [n.notification_id for n in results] == ["notif-1"]


def test_iter_all_forwards_filters_across_pages(httpserver_auth: HTTPServer):
    base_params = [
        ("actor_id", "actor-1"),
        ("lesson_id", TEST_LESSON_ID),
        ("lesson_category", LessonCategory.SITUATIONAL.value),
        ("state", ViewState.UNWATCHED.value),
        ("expires_before", 2000),
        ("expires_on_or_after", 1000),
        ("sent_before", 1500),
        ("sent_on_or_after", 500),
        ("order_by", NotificationSortField.SENT_TIME.value),
        ("sort_direction", "ASC"),
    ]
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode(base_params + [("page", 1), ("page_size", 1)]),
    ).respond_with_json(
        {"notifications": [TEST_NOTIFICATION_1], "totalNotifications": 2}
    )
    httpserver_auth.expect_request(
        "/v1/instructor/notification",
        method="GET",
        query_string=urlencode(base_params + [("page", 2), ("page_size", 1)]),
    ).respond_with_json(
        {"notifications": [TEST_NOTIFICATION_2], "totalNotifications": 2}
    )

    client = Client()
    results = list(
        client.instructor.v1.iter_all(
            actor_id="actor-1",
            lesson_id=TEST_LESSON_ID,
            lesson_category=LessonCategory.SITUATIONAL,
            state=ViewState.UNWATCHED,
            expires_before=2000,
            expires_on_or_after=1000,
            sent_before=1500,
            sent_on_or_after=500,
            order_by=NotificationSortField.SENT_TIME,
            sort_direction=SortDirection.ASC,
            page_size=1,
        )
    )
    httpserver_auth.check()
    assert [n.notification_id for n in results] == ["notif-1", "notif-2"]


@pytest.mark.parametrize("sort_direction", ["SIDEWAYS", ""])
def test_get_page_rejects_invalid_sort_direction(sort_direction):
    client = Client(
        skip_auth=True,
        url="http://example.com",
        api_client_id="id",
        api_client_secret="secret",
    )
    with pytest.raises(ValueError, match="SortDirection"):
        client.instructor.v1.get_page(sort_direction=sort_direction)


# ************************************************ CLI ************************************************


def test_cli_show_lesson_outputs_json_lines(httpserver_auth: HTTPServer, runner):
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_json(TEST_LESSON_PAYLOAD)

    result = runner.invoke(
        incydr, ["instructor", "show-lesson", TEST_LESSON_ID, "-f", "json-lines"]
    )
    httpserver_auth.check()
    assert result.exit_code == 0
    assert json.loads(result.output.strip())["id"] == TEST_LESSON_ID


def test_cli_show_lesson_outputs_rich_panel(httpserver_auth: HTTPServer, runner):
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_json(TEST_LESSON_PAYLOAD)

    result = runner.invoke(incydr, ["instructor", "show-lesson", TEST_LESSON_ID])
    httpserver_auth.check()
    assert result.exit_code == 0
    assert f"Lesson: {TEST_LESSON_ID}" in result.output
    assert "Phishing awareness" in result.output


def test_cli_show_lesson_when_use_rich_false_outputs_json_lines(
    httpserver_auth: HTTPServer, runner, monkeypatch
):
    monkeypatch.setenv("incydr_use_rich", "false")
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_json(TEST_LESSON_PAYLOAD)

    result = runner.invoke(incydr, ["instructor", "show-lesson", TEST_LESSON_ID])
    httpserver_auth.check()
    assert result.exit_code == 0
    assert json.loads(result.output.strip())["id"] == TEST_LESSON_ID


def test_cli_show_lesson_outputs_json_pretty(httpserver_auth: HTTPServer, runner):
    httpserver_auth.expect_request(
        f"/v1/instructor/lesson/{TEST_LESSON_ID}", method="GET"
    ).respond_with_json(TEST_LESSON_PAYLOAD)

    result = runner.invoke(
        incydr, ["instructor", "show-lesson", TEST_LESSON_ID, "-f", "json-pretty"]
    )
    httpserver_auth.check()
    assert result.exit_code == 0
    assert json.loads(result.output)["id"] == TEST_LESSON_ID


def test_cli_list_notifications_table_handles_missing_view_info(
    httpserver_auth: HTTPServer, runner
):
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET"
    ).respond_with_json(
        {
            "notifications": [TEST_NOTIFICATION_1, TEST_NOTIFICATION_2],
            "totalNotifications": 2,
        }
    )

    result = runner.invoke(incydr, ["instructor", "list-notifications"])
    httpserver_auth.check()
    assert result.exit_code == 0
    assert "notif-1" in result.output
    assert "notif-2" in result.output
    assert "Phishing awareness" in result.output


def test_cli_list_notifications_outputs_json_pretty(
    httpserver_auth: HTTPServer, runner
):
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET"
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    result = runner.invoke(
        incydr, ["instructor", "list-notifications", "-f", "json-pretty"]
    )
    httpserver_auth.check()
    assert result.exit_code == 0
    assert json.loads(result.output)["notificationId"] == "notif-1"


def test_cli_list_notifications_with_filters_passes_expected_query(
    httpserver_auth: HTTPServer, runner
):
    query = urlencode(
        [
            ("actor_id", "actor-1"),
            ("lesson_id", TEST_LESSON_ID),
            ("lesson_category", "Situational"),
            ("lesson_category", "Custom"),
            ("state", "Unwatched"),
            ("state", "Watched"),
            ("expires_before", 2000),
            ("expires_on_or_after", 1000),
            ("sent_before", 1500),
            ("sent_on_or_after", 500),
            ("order_by", "SentTime"),
            ("sort_direction", "DESC"),
            ("page", 1),
            ("page_size", 100),
        ]
    )
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET", query_string=query
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    result = runner.invoke(
        incydr,
        [
            "instructor",
            "list-notifications",
            "--actor-id",
            "actor-1",
            "--lesson-id",
            TEST_LESSON_ID,
            "--lesson-category",
            "Situational",
            "--lesson-category",
            "Custom",
            "--state",
            "Unwatched",
            "--state",
            "Watched",
            "--expires-before",
            "2000",
            "--expires-on-or-after",
            "1000",
            "--sent-before",
            "1500",
            "--sent-on-or-after",
            "500",
            "--order-by",
            "SentTime",
            "--sort-direction",
            "desc",
            "-f",
            "json-lines",
        ],
    )
    httpserver_auth.check()
    assert result.exit_code == 0
    row = json.loads(result.output.strip())
    assert row["notificationId"] == "notif-1"


def test_cli_list_notifications_csv_outputs_rows(
    httpserver_auth: HTTPServer, runner, monkeypatch
):
    """CSV uses render.csv default file= bound at import time; patch so output is readable."""
    buf = StringIO()
    real_csv = render_module.csv

    def csv_to_buffer(model, models, columns=None, flat=False, file=None):
        return real_csv(model, models, columns=columns, flat=flat, file=buf)

    monkeypatch.setattr(instructor_cmd.render, "csv", csv_to_buffer)
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET"
    ).respond_with_json(TEST_NOTIFICATIONS_RESPONSE)

    result = runner.invoke(incydr, ["instructor", "list-notifications", "-f", "csv"])
    httpserver_auth.check()
    assert result.exit_code == 0
    rows = list(DictReader(StringIO(buf.getvalue())))
    assert len(rows) == 1
    assert rows[0]["notification_id"] == "notif-1"
    assert rows[0]["view_info.lesson_title"] == "Phishing awareness"


@pytest.mark.parametrize("format_", ["table", "csv", "json-pretty", "json-lines"])
def test_cli_list_notifications_when_empty_returns_no_results(
    httpserver_auth: HTTPServer, runner, format_
):
    httpserver_auth.expect_request(
        "/v1/instructor/notification", method="GET"
    ).respond_with_json({"notifications": [], "totalNotifications": 0})

    result = runner.invoke(incydr, ["instructor", "list-notifications", "-f", format_])
    httpserver_auth.check()
    assert result.exit_code == 0
    assert "No results found" in result.output
